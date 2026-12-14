#include "task.hpp"
#include <iostream>

void require(bool condition) {
  if (!condition)
    throw std::runtime_error("test failed");
}

int main(int argc, char **argv) {
  try {
    const std::string name = argc > 1 ? argv[1] : "";
    if (name == "size") {
      Task task(8);
      require(task.size == 8 && task.a.rows() == 8 && !task.solved);
      try {
        Task invalid(0);
        return 1;
      } catch (const std::invalid_argument &) {
      }
    } else {
      nlohmann::json data = {
          {"identifier", 7}, {"size", 2},    {"a", {{3.0, 1.0}, {1.0, 2.0}}},
          {"b", {9.0, 8.0}}, {"x", nullptr}, {"time", 0.0}};
      Task task(data);
      if (name == "json") {
        require(task.identifier == 7 && task.b(1) == 8 && !task.solved);
        data["b"] = {1.0};
        try {
          Task invalid(data);
          return 1;
        } catch (const std::invalid_argument &) {
        }
      } else if (name == "solve") {
        task.work();
        require(std::abs(task.x(0) - 2) < 1e-12 &&
                std::abs(task.x(1) - 3) < 1e-12 && task.time > 0);
      } else if (name == "serialize") {
        require(task.to_json().at("x").is_null());
        task.work();
        Task restored(nlohmann::json::parse(task.to_json().dump()));
        require(restored.to_json() == task.to_json());
      } else {
        return 1;
      }
    }
    return 0;
  } catch (const std::exception &error) {
    std::cerr << error.what() << '\n';
    return 1;
  }
}
