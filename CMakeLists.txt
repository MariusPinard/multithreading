cmake_minimum_required(VERSION 3.24)
project(low_level LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

include(FetchContent)
set(CPR_USE_SYSTEM_CURL ON CACHE BOOL "Use Ubuntu libcurl")
set(CPR_BUILD_TESTS OFF CACHE BOOL "")
set(JSON_BuildTests OFF CACHE BOOL "")
set(BUILD_TESTING OFF CACHE BOOL "Disable dependency tests")
set(EIGEN_BUILD_DOC OFF CACHE BOOL "")
FetchContent_Declare(json
  URL https://github.com/nlohmann/json/releases/download/v3.11.3/json.tar.xz
  DOWNLOAD_EXTRACT_TIMESTAMP TRUE)
FetchContent_Declare(cpr
  URL https://github.com/libcpr/cpr/archive/refs/tags/1.10.5.tar.gz
  DOWNLOAD_EXTRACT_TIMESTAMP TRUE)
FetchContent_Declare(eigen
  URL https://gitlab.com/libeigen/eigen/-/archive/3.4.0/eigen-3.4.0.tar.gz
  DOWNLOAD_EXTRACT_TIMESTAMP TRUE)
FetchContent_MakeAvailable(json eigen cpr)
find_package(OpenMP REQUIRED COMPONENTS CXX)

add_executable(low_level low_level.cpp)
target_link_libraries(low_level PRIVATE nlohmann_json::nlohmann_json cpr::cpr
  Eigen3::Eigen OpenMP::OpenMP_CXX)

enable_testing()
add_executable(test_task_cpp test_task.cpp)
target_link_libraries(test_task_cpp PRIVATE nlohmann_json::nlohmann_json Eigen3::Eigen OpenMP::OpenMP_CXX)
foreach(case size json solve serialize)
  add_test(NAME task_${case} COMMAND test_task_cpp ${case})
endforeach()
