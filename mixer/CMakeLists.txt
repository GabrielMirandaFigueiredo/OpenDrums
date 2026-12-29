# OpenDrums — esqueleto da tela Mixer SSL: componentes + harness de screenshot.
# JUCE 8.0.9 via FetchContent, como no Mr. M. Para reusar um checkout local
# (offline / build rápido): -DFETCHCONTENT_SOURCE_DIR_JUCE=/caminho/para/JUCE
cmake_minimum_required(VERSION 3.22)
project(OpenDrumsMixerSkeleton VERSION 0.1.0 LANGUAGES C CXX)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
    set(CMAKE_BUILD_TYPE Release)
endif()

include(FetchContent)
FetchContent_Declare(
    JUCE
    URL https://github.com/juce-framework/JUCE/archive/refs/tags/8.0.9.tar.gz)
FetchContent_MakeAvailable(JUCE)

# Componentes desenháveis da tela Mixer (sem APVTS/core ainda). Os módulos
# JUCE compilam DENTRO desta lib (link PRIVATE): quem consome não recompila
# os módulos — no plugin, MixerComponents.cpp entra no target do plugin.
add_library(od_mixer_ui STATIC MixerComponents.cpp)
target_include_directories(od_mixer_ui PUBLIC ${CMAKE_CURRENT_SOURCE_DIR})
target_link_libraries(od_mixer_ui
    PRIVATE juce::juce_gui_basics
            juce::juce_recommended_config_flags juce::juce_recommended_warning_flags)
target_compile_definitions(od_mixer_ui PUBLIC
    JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0
    JUCE_APPLICATION_NAME_STRING="OpenDrumsMixer"
    JUCE_APPLICATION_VERSION_STRING="0.1.0")

# Harness mínimo: renderiza a tela Mixer para PNG (sem janela; usar xvfb-run
# no Linux headless). Uso: mixer_harness [saida.png]
# Não linka os módulos JUCE de novo: só headers + a lib acima + libs de sistema.
add_executable(mixer_harness harness/main.cpp)
target_include_directories(mixer_harness PRIVATE ${juce_SOURCE_DIR}/modules)
target_compile_definitions(mixer_harness PRIVATE
    JUCE_GLOBAL_MODULE_SETTINGS_INCLUDED=1
    JUCE_MODULE_AVAILABLE_juce_core=1 JUCE_MODULE_AVAILABLE_juce_data_structures=1
    JUCE_MODULE_AVAILABLE_juce_events=1 JUCE_MODULE_AVAILABLE_juce_graphics=1
    JUCE_MODULE_AVAILABLE_juce_gui_basics=1)
target_link_libraries(mixer_harness PRIVATE od_mixer_ui)
if(UNIX AND NOT APPLE)
    find_package(PkgConfig REQUIRED)
    pkg_check_modules(OD_SYS REQUIRED freetype2 fontconfig libpng x11 xext xinerama xrandr xcursor)
    target_include_directories(mixer_harness PRIVATE ${OD_SYS_INCLUDE_DIRS})
    target_link_libraries(mixer_harness PRIVATE ${OD_SYS_LIBRARIES} dl pthread rt)
endif()
