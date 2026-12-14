#include "task.hpp"
#include <cpr/cpr.h>
#include <iostream>
#include <iterator>
#include <omp.h>
#include <thread>
#include <unistd.h>

using Clock = std::chrono::steady_clock;
double seconds(Clock::time_point start) {
  return std::chrono::duration<double>(Clock::now() - start).count();
}

// Mode hors HTTP pour comparer exactement les mêmes matrices qu'en Python.
int batch() {
  std::string text((std::istreambuf_iterator<char>(std::cin)), {});
  auto start = Clock::now();
  auto parse_start = Clock::now();
  auto input = nlohmann::json::parse(text);
  std::vector<Task> tasks;
  for (const auto &data : input)
    tasks.emplace_back(data);
  double parse = seconds(parse_start);
  double solve = 0;
  for (auto &task : tasks) {
    task.work();
    solve += task.time;
  }
  auto serialize_start = Clock::now();
  nlohmann::json results = nlohmann::json::array();
  for (const auto &task : tasks)
    results.push_back(task.to_json());
  auto serialized = results.dump();
  double serialize = seconds(serialize_start);
  nlohmann::json output = {
      {"parse_s", parse},
      {"solve_s", solve},
      {"serialize_s", serialize},
      {"total_s", seconds(start)},
      {"eigen_threads", Eigen::nbThreads()},
      {"openmp", _OPENMP},
      {"eigen_version", std::to_string(EIGEN_WORLD_VERSION) + "." +
                            std::to_string(EIGEN_MAJOR_VERSION) + "." +
                            std::to_string(EIGEN_MINOR_VERSION)}};
  auto metadata = output.dump();
  metadata.pop_back();
  std::cout << metadata << ",\"results\":" << serialized << "}\n";
  return 0;
}

int main(int argc, char **argv) {
  std::ios::sync_with_stdio(false);
  std::cin.tie(nullptr);
  try {
    bool local = argc > 1 && std::string(argv[1]) == "--batch";
    int threads = argc > 2 ? std::stoi(argv[2]) : 1;
    if (threads <= 0)
      throw std::invalid_argument("threads must be positive");
    Eigen::setNbThreads(threads);
    omp_set_num_threads(threads);
    if (local)
      return batch();
    const std::string url = argc > 1 ? argv[1] : "http://localhost:8000";
    auto deadline = Clock::now() + std::chrono::seconds(300);
    while (true) {
      auto response = cpr::Get(cpr::Url{url}, cpr::Timeout{5000});
      if (response.status_code == 204) {
        if (Clock::now() > deadline)
          throw std::runtime_error("no task received for 300 seconds");
        continue;
      }
      if (response.status_code != 200)
        throw std::runtime_error("HTTP GET failed: " +
                                 std::to_string(response.status_code));
      auto data = nlohmann::json::parse(response.text);
      if (data.is_null())
        return 0; // Marqueur consommé, jamais réinséré.
      Task task(data);
      task.work();
      task.worker = "cpp-" + std::to_string(getpid());
      auto result = cpr::Post(cpr::Url{url}, cpr::Body{task.to_json().dump()},
                              cpr::Header{{"Content-Type", "application/json"}},
                              cpr::Timeout{30000});
      if (result.status_code != 200)
        throw std::runtime_error("HTTP POST failed: " +
                                 std::to_string(result.status_code));
      deadline = Clock::now() + std::chrono::seconds(300);
    }
  } catch (const std::exception &error) {
    std::cerr << error.what() << '\n';
    return 1;
  }
}
