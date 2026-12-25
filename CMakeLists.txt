cmake_minimum_required(VERSION 3.20)
project(fh2chs VERSION 1.0.0 LANGUAGES C CXX RC)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

foreach(font fh2 ff)
    if(NOT EXISTS ${CMAKE_CURRENT_SOURCE_DIR}/res/${font}.vfont)
        message(FATAL_ERROR "res/${font}.vfont is missing: make it with tools/make_chs_font.py")
    endif()
endforeach()

add_subdirectory(platform EXCLUDE_FROM_ALL)   # fh2mod_platform and fh2mod_api

add_library(fh2chs SHARED src/chs.cpp src/chs.rc)
target_link_libraries(fh2chs PRIVATE fh2mod_api)
target_compile_definitions(fh2chs PRIVATE CHS_VERSION="${PROJECT_VERSION}")
set_target_properties(fh2chs PROPERTIES OUTPUT_NAME FH2CHS PREFIX "")
set_source_files_properties(src/chs.rc PROPERTIES OBJECT_DEPENDS
    "${CMAKE_CURRENT_SOURCE_DIR}/res/fh2.vfont;${CMAKE_CURRENT_SOURCE_DIR}/res/ff.vfont")
if(MSVC)
    target_compile_options(fh2chs PRIVATE /W4 /permissive- /utf-8)
else()
    target_compile_options(fh2chs PRIVATE -Wall -Wextra -Wno-missing-field-initializers)
    target_link_options(fh2chs PRIVATE -static)
endif()
