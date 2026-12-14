#include <chrono>
#include <iostream>
#include <string>
#include <vector>

#include <Eigen/Dense>
#include <cpr/cpr.h>
#include <nlohmann/json.hpp>

int main() {
  const std::string url = "http://localhost:8000";

  while (true) {
    cpr::Response get_res = cpr::Get(cpr::Url{url});
    if (get_res.status_code != 200) {
      std::cerr << "[C++] Erreur HTTP GET : " << get_res.status_code << "\n";
      break;
    }

    nlohmann::json j = nlohmann::json::parse(get_res.text);
    if (j.is_null()) {
      std::cout << "[C++] Plus aucune tâche disponible, arrêt du worker.\n";
      break;
    }

    int identifier = j.at("identifier").get<int>();
    int size = j.at("size").get<int>();
    std::cout << "[C++] Traitement de la tâche " << identifier << " (taille "
              << size << ")...\n";

    Eigen::MatrixXd a(size, size);
    Eigen::VectorXd b(size);
    for (int i = 0; i < size; ++i) {
      b(i) = j["b"][i].get<double>();
      for (int k = 0; k < size; ++k) {
        a(i, k) = j["a"][i][k].get<double>();
      }
    }

    auto start = std::chrono::steady_clock::now();
    Eigen::VectorXd x = a.lu().solve(b);
    auto end = std::chrono::steady_clock::now();
    double elapsed = std::chrono::duration<double>(end - start).count();

    std::vector<double> x_vec(x.data(), x.data() + x.size());
    j["x"] = x_vec;
    j["time"] = elapsed;

    cpr::Response post_res =
        cpr::Post(cpr::Url{url}, cpr::Body{j.dump()},
                  cpr::Header{{"Content-Type", "application/json"}});

    if (post_res.status_code != 200) {
      std::cerr << "[C++] Erreur HTTP POST : " << post_res.status_code << "\n";
      break;
    }

    std::cout << "[C++] Tâche " << identifier << " terminée en " << elapsed
              << "s.\n";
  }

  return 0;
}
