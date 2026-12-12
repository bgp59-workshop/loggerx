cmake_minimum_required(VERSION 3.20)

# The version is that of the project's SEMVER file; see AGENTS.md. CMake
# takes only its MAJOR.MINOR.PATCH part.
file(STRINGS "${CMAKE_CURRENT_SOURCE_DIR}/../../../SEMVER" LOGGERX_SEMVER
  LIMIT_COUNT 1)
string(REGEX MATCH "^[0-9]+\\.[0-9]+\\.[0-9]+" LOGGERX_VERSION "${LOGGERX_SEMVER}")
project(loggerx VERSION ${LOGGERX_VERSION} LANGUAGES CXX)

# Header-only until the implementation adds its sources, and its private
# dependency on spdlog; see the Package section of AGENTS.md.
add_library(loggerx INTERFACE)
add_library(loggerx::loggerx ALIAS loggerx)
target_compile_features(loggerx INTERFACE cxx_std_20)
target_include_directories(loggerx INTERFACE
  $<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>
  $<INSTALL_INTERFACE:include>)
