#pragma once
#include <Eigen/Dense>
#include <chrono>
#include <cmath>
#include <nlohmann/json.hpp>
#include <random>
#include <stdexcept>
#include <string>
#include <vector>

class Task {
public:
  int identifier = 0;
  int size;
  Eigen::MatrixXd a;
  Eigen::VectorXd b, x;
  double time = 0.0;
  bool solved = false;
  std::string worker;

  explicit Task(int n) : size(n) {
    if (n <= 0)
      throw std::invalid_argument("size must be positive");
    a.resize(n, n);
    b.resize(n);
    std::mt19937 generator(42);
    std::uniform_real_distribution<double> random(0, 1);
    for (int i = 0; i < n; ++i) {
      b(i) = random(generator);
      for (int j = 0; j < n; ++j)
        a(i, j) = random(generator);
      a(i, i) += n; // Système autonome bien conditionné.
    }
  }

  explicit Task(const nlohmann::json &data) : size(data.at("size").get<int>()) {
    if (size <= 0)
      throw std::invalid_argument("size must be positive");
    a.resize(size, size);
    b.resize(size);
    identifier = data.at("identifier").get<int>();
    const auto &matrix = data.at("a");
    const auto &rhs = data.at("b");
    if (matrix.size() != static_cast<size_t>(size) ||
        rhs.size() != static_cast<size_t>(size))
      throw std::invalid_argument("invalid dimensions");
    for (int i = 0; i < size; ++i) {
      if (matrix.at(i).size() != static_cast<size_t>(size))
        throw std::invalid_argument("invalid row size");
      b(i) = rhs.at(i).get<double>();
      for (int j = 0; j < size; ++j)
        a(i, j) = matrix.at(i).at(j).get<double>();
    }
    if (!data.at("x").is_null()) {
      if (data.at("x").size() != static_cast<size_t>(size))
        throw std::invalid_argument("invalid solution size");
      x.resize(size);
      for (int i = 0; i < size; ++i)
        x(i) = data.at("x").at(i).get<double>();
      solved = true;
    }
    time = data.at("time").get<double>();
    worker = data.value("worker", std::string{});
    if (!a.allFinite() || !b.allFinite() || (solved && !x.allFinite()) ||
        !std::isfinite(time) || time < 0)
      throw std::invalid_argument("non-finite data or invalid time");
  }

  void work() {
    const auto start = std::chrono::steady_clock::now();
    x = a.partialPivLu().solve(b);
    time =
        std::chrono::duration<double>(std::chrono::steady_clock::now() - start)
            .count();
    solved = true;
    if (!x.allFinite() || (a * x - b).lpNorm<Eigen::Infinity>() >
                              1e-8 + 1e-5 * b.lpNorm<Eigen::Infinity>())
      throw std::runtime_error("invalid numerical solution");
  }

  nlohmann::json to_json() const {
    std::vector<std::vector<double>> matrix(size, std::vector<double>(size));
    for (int i = 0; i < size; ++i)
      for (int j = 0; j < size; ++j)
        matrix[i][j] = a(i, j);
    nlohmann::json data = {
        {"identifier", identifier},
        {"size", size},
        {"a", matrix},
        {"b", std::vector<double>(b.data(), b.data() + size)},
        {"x", nullptr},
        {"time", time},
        {"worker", worker}};
    if (solved)
      data["x"] = std::vector<double>(x.data(), x.data() + size);
    return data;
  }
};
