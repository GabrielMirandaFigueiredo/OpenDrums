cmake_minimum_required(VERSION 3.22)
project(OpenDrumsInterfaceSkeleton VERSION 0.1.8 LANGUAGES C CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
    set(CMAKE_BUILD_TYPE Release)
endif()

# JUCE 8.0.9 (mesma versao do Mr. M). Reaproveita a copia local ja baixada
# quando presente; senao baixa a tag oficial.
# Xrandr (multi-monitor Linux): sem o header de desenvolvimento nesta
# máquina, compila sem ele em vez de quebrar (runtime não precisa).
include(CheckIncludeFileCXX)
check_include_file_cxx("X11/extensions/Xrandr.h" OPENDRUMS_HAVE_XRANDR)
if(NOT OPENDRUMS_HAVE_XRANDR)
    message(STATUS "Xrandr.h ausente: JUCE_USE_XRANDR=0 nos alvos OpenDrums")
endif()

set(OPENDRUMS_JUCE_DIR ""
    CACHE PATH "Copia local do JUCE (opcional; vazio = baixar a tag 8.0.9)")
if(EXISTS "${OPENDRUMS_JUCE_DIR}/CMakeLists.txt")
    add_subdirectory("${OPENDRUMS_JUCE_DIR}" "${CMAKE_BINARY_DIR}/JUCE" EXCLUDE_FROM_ALL)
else()
    include(FetchContent)
    FetchContent_Declare(JUCE
        URL https://github.com/juce-framework/JUCE/archive/refs/tags/8.0.9.tar.gz)
    FetchContent_MakeAvailable(JUCE)
endif()

# Assets da tela Kit real (tools/gerar-assets-kit.py): cenas por kit/sala,
# sprites por slot + manifesto. ~2,9 MB.
# Assets .b64 -> <build>/decoded (padrao Mr. M; ver tools/decode_assets.py).
include(${CMAKE_CURRENT_SOURCE_DIR}/../cmake/OpenDrumsAssets.cmake)
file(GLOB KIT_REAL_ASSETS CONFIGURE_DEPENDS
    ${OD_DECODED_DIR}/interface/assets/kit-real/fundos/*.jpg
    ${OD_DECODED_DIR}/interface/assets/kit-real/camadas/*.png
    ${OD_DECODED_DIR}/interface/assets/kit-real/manifesto.json
    ${OD_DECODED_DIR}/interface/assets/logo-yaguarete.png)
juce_add_binary_data(OpenDrumsAssets SOURCES ${KIT_REAL_ASSETS})

set(OPENDRUMS_BIBLIOTECA_DIR "${OD_DECODED_DIR}/grooves/biblioteca"
    CACHE PATH "Pasta da biblioteca de grooves (index.json)")

# Esqueleto standalone: o Editor e o mesmo componente que o plugin VST3
# vai hospedar (trocar juce_add_gui_app por juce_add_plugin na integracao).
juce_add_gui_app(OpenDrumsInterface
    PRODUCT_NAME "OpenDrums Interface (esqueleto)"
    COMPANY_NAME "Yaguarete Audio")

target_sources(OpenDrumsInterface PRIVATE
    Source/Main.cpp
    Source/OpenDrumsEditor.cpp
    Source/SfzImport.cpp
    Source/RealSfzImportService.cpp
    ../processor/Source/SfzImporter.cpp
    Source/ImportWizard.cpp
    Source/KitScene.cpp
    Source/AuditionPlayer.cpp
    Source/UpdateService.cpp)

target_compile_definitions(OpenDrumsInterface PRIVATE
    OPENDRUMS_VERSION_STRING="${PROJECT_VERSION}"
    # Selftest/screenshot bombeiam o dispatch loop esperando analyse/
    # convert assincronos do servico SFZ real (Main.cpp pumpUntil).
    JUCE_MODAL_LOOPS_PERMITTED=1
    JUCE_WEB_BROWSER=0
    JUCE_USE_CURL=0
    JUCE_APPLICATION_NAME_STRING="$<TARGET_PROPERTY:OpenDrumsInterface,JUCE_PRODUCT_NAME>"
    JUCE_APPLICATION_VERSION_STRING="$<TARGET_PROPERTY:OpenDrumsInterface,JUCE_VERSION>"
    # MIDI humanizado real p/ arrastar p/ DAW (so no esqueleto standalone;
    # no plugin os .mid vao embutidos como BinaryData).
    OPENDRUMS_GROOVES_DIR="${OD_DECODED_DIR}/grooves/humanizados"
    # Biblioteca real de grooves (index.json + .mid por variante).
    # Configuravel: -DOPENDRUMS_BIBLIOTECA_DIR=<pasta> ou env
    # OPENDRUMS_BIBLIOTECA em runtime (ver Source/GrooveLibrary.h).
    OPENDRUMS_BIBLIOTECA_DIR="${OPENDRUMS_BIBLIOTECA_DIR}"
    # Pack Studio convertido p/ audicao por clique no standalone
    # (no plugin quem toca e o processor/motor).
    OPENDRUMS_PACK_DIR="${CMAKE_CURRENT_SOURCE_DIR}/../packs/studio-kit"
    $<$<NOT:$<BOOL:${OPENDRUMS_HAVE_XRANDR}>>:JUCE_USE_XRANDR=0;JUCE_USE_XINERAMA=0;JUCE_USE_XCURSOR=0;JUCE_USE_XRENDER=0;JUCE_USE_XSHM=0>)

target_link_libraries(OpenDrumsInterface PRIVATE
    OpenDrumsAssets
    juce::juce_gui_basics
    juce::juce_audio_basics
    juce::juce_audio_devices
    juce::juce_audio_formats
    juce::juce_recommended_config_flags
    juce::juce_recommended_warning_flags)
