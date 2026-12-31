cmake_minimum_required(VERSION 3.22)
project(OpenDrums VERSION 0.1.8 LANGUAGES C CXX)

# Processor JUCE do OpenDrums (Yaguareté Audio), stack do Mr. M:
# C++17 + JUCE 8.0.9, VST3 + Standalone (+AU no macOS). Nada publicado.
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)
if(NOT CMAKE_BUILD_TYPE AND NOT CMAKE_CONFIGURATION_TYPES)
    set(CMAKE_BUILD_TYPE Release)
endif()
if(MSVC)
    set(CMAKE_MSVC_RUNTIME_LIBRARY "MultiThreaded$<$<CONFIG:Debug>:Debug>")
endif()

# TRIM (18º knob): Gabriel ainda não decidiu 17 x 18. Ligado = DSP e
# tela usam o trim; desligado = parâmetro existe mas fica dormente
# (preset/automação não quebram nos dois sentidos).
option(OPENDRUMS_ENABLE_TRIM "TRIM de entrada por strip (18 knobs)" ON)

# JUCE: baixa como no Mr. M, ou reaproveita uma cópia local (offline):
#   -DOPENDRUMS_JUCE_DIR=/caminho/para/JUCE
# Xrandr (multi-monitor Linux): sem o header de desenvolvimento nesta
# máquina, compila sem ele em vez de quebrar (runtime não precisa).
include(CheckIncludeFileCXX)
check_include_file_cxx("X11/extensions/Xrandr.h" OPENDRUMS_HAVE_XRANDR)
if(NOT OPENDRUMS_HAVE_XRANDR)
    message(STATUS "Xrandr.h ausente: JUCE_USE_XRANDR=0 nos alvos OpenDrums")
endif()

include(FetchContent)
if(OPENDRUMS_JUCE_DIR)
    FetchContent_Declare(JUCE SOURCE_DIR "${OPENDRUMS_JUCE_DIR}")
else()
    FetchContent_Declare(JUCE
        URL https://github.com/juce-framework/JUCE/archive/refs/tags/8.0.9.tar.gz)
endif()
FetchContent_MakeAvailable(JUCE)

if(APPLE)
    set(OD_FORMATS VST3 AU Standalone)
else()
    set(OD_FORMATS VST3 Standalone)
endif()

# Icone oficial aprovado por Gabriel em 31/12/2026 (opcao 3: kit
# vermelho visto de cima, onca dourada no bumbo). Assets .b64
# decodificados antes p/ o JUCE gerar .ico (Windows standalone) e
# .icns (macOS .app) a partir dos PNGs.
include(${CMAKE_CURRENT_SOURCE_DIR}/../cmake/OpenDrumsAssets.cmake)

juce_add_plugin(OpenDrums
    ICON_BIG "${OD_DECODED_DIR}/interface/assets/icon/opendrums-icon-1024.png"
    ICON_SMALL "${OD_DECODED_DIR}/interface/assets/icon/opendrums-icon-256.png"
    COMPANY_NAME "Yaguareté Audio"
    PLUGIN_MANUFACTURER_CODE Gabr
    PLUGIN_CODE Odrm
    BUNDLE_ID "com.YaguareteAudio.OpenDrums"
    FORMATS ${OD_FORMATS}
    PRODUCT_NAME "OpenDrums"
    IS_SYNTH TRUE
    NEEDS_MIDI_INPUT TRUE
    NEEDS_MIDI_OUTPUT FALSE
    IS_MIDI_EFFECT FALSE
    VST3_CATEGORIES "Instrument|Drum"
    COPY_PLUGIN_AFTER_BUILD FALSE)

juce_generate_juce_header(OpenDrums)

# Assets .b64 ja decodificados acima (icone) p/ <build>/decoded.

# Interface final hospedada (../interface): Kit/Grooves/Settings +
# Mixer v5 (Source/MixerPage.h). Assets da cena/logo embutidos.
file(GLOB OPENDRUMS_UI_ASSETS CONFIGURE_DEPENDS
    ${OD_DECODED_DIR}/interface/assets/kit-real/fundos/*.jpg
    ${OD_DECODED_DIR}/interface/assets/kit-real/camadas/*.png
    ${OD_DECODED_DIR}/interface/assets/kit-real/manifesto.json
    ${OD_DECODED_DIR}/interface/assets/mixer-v5/*.png
    ${OD_DECODED_DIR}/interface/assets/mixer-v5/*.ttf
    ${OD_DECODED_DIR}/interface/assets/logo-yaguarete.png)
if(NOT OD_PYTHON)
    find_program(OD_PYTHON NAMES python3 python REQUIRED)
endif()
juce_add_binary_data(OpenDrumsAssets SOURCES ${OPENDRUMS_UI_ASSETS})

# Dados de fabrica embutidos (presets + grooves): zip gerado no build e
# ligado como BinaryData proprio; extraido em runtime p/ a pasta de
# dados do usuario (interface/Source/EmbeddedData.h). Sem isto, preset
# e groove so existiam em caminho da maquina de build (bugs v0.1.6).
if(EXISTS ${CMAKE_CURRENT_SOURCE_DIR}/../grooves/biblioteca/index.json)
    set(OD_GROOVES_DATA_DIR ${CMAKE_CURRENT_SOURCE_DIR}/../grooves)
else()
    set(OD_GROOVES_DATA_DIR ${OD_DECODED_DIR}/grooves)
endif()
file(GLOB_RECURSE OD_PRESET_JSONS CONFIGURE_DEPENDS
    ${CMAKE_CURRENT_SOURCE_DIR}/../presets/*.json)
file(GLOB_RECURSE OD_GROOVE_DATA CONFIGURE_DEPENDS
    ${OD_GROOVES_DATA_DIR}/biblioteca/*.mid
    ${OD_GROOVES_DATA_DIR}/biblioteca/index.json
    ${OD_GROOVES_DATA_DIR}/humanizados/*.mid)
set(OD_DATA_ZIP ${CMAKE_CURRENT_BINARY_DIR}/opendrums-data.zip)
add_custom_command(OUTPUT ${OD_DATA_ZIP}
    COMMAND ${OD_PYTHON} ${CMAKE_CURRENT_SOURCE_DIR}/../tools/make_embedded_data.py
        --presets ${CMAKE_CURRENT_SOURCE_DIR}/../presets
        --grooves ${OD_GROOVES_DATA_DIR}
        --out ${OD_DATA_ZIP}
    DEPENDS ${OD_PRESET_JSONS} ${OD_GROOVE_DATA}
        ${CMAKE_CURRENT_SOURCE_DIR}/../tools/make_embedded_data.py
    COMMENT "Zip de dados de fabrica (presets + grooves)")
juce_add_binary_data(OpenDrumsData
    NAMESPACE OpenDrumsDataBin
    HEADER_NAME OpenDrumsDataBin.h
    SOURCES ${OD_DATA_ZIP})

set(OPENDRUMS_BIBLIOTECA_DIR "${OD_DECODED_DIR}/grooves/biblioteca"
    CACHE PATH "Pasta da biblioteca de grooves (index.json)")
set(OPENDRUMS_DEV_PACKS_DIR "${CMAKE_CURRENT_SOURCE_DIR}/../packs"
    CACHE PATH "Packs convertidos em dev (release: passar vazio)")
set(OPENDRUMS_DEV_PRESETS_DIR "${CMAKE_CURRENT_SOURCE_DIR}/../presets"
    CACHE PATH "Presets de fabrica em dev (release: passar vazio; instalador entrega presets/ irma de packs/)")

target_sources(OpenDrums PRIVATE
    Source/PluginProcessor.cpp
    Source/PluginProcessor.h
    Source/PluginEditor.h
    Source/FactoryPreset.h
    Source/GrooveSync.h
    Source/Loudness.h
    Source/MixerPage.h
    Source/KitCatalog.h
    Source/Params.h
    Source/Preset.h
    Source/ImportedKit.h
    Source/MixerCore.h
    Source/SfzImporter.cpp
    Source/SfzImporter.h
    ../interface/Source/OpenDrumsEditor.cpp
    ../interface/Source/SfzImport.cpp
    ../interface/Source/RealSfzImportService.cpp
    ../interface/Source/ImportWizard.cpp
    ../interface/Source/KitScene.cpp
    ../interface/Source/AuditionPlayer.cpp
    ../interface/Source/UpdateService.cpp)

target_include_directories(OpenDrums PRIVATE
    ${CMAKE_CURRENT_SOURCE_DIR}/../motor/include)

target_compile_definitions(OpenDrums PUBLIC
    OPENDRUMS_VERSION_STRING="${PROJECT_VERSION}"
    OPENDRUMS_HAS_EMBEDDED_DATA=1
    JUCE_WEB_BROWSER=0
    JUCE_USE_CURL=0
    JUCE_VST3_CAN_REPLACE_VST2=0
    JUCE_MODAL_LOOPS_PERMITTED=1
    OPENDRUMS_ENABLE_TRIM=$<BOOL:${OPENDRUMS_ENABLE_TRIM}>
    OPENDRUMS_GROOVES_DIR="${OD_DECODED_DIR}/grooves/humanizados"
    OPENDRUMS_BIBLIOTECA_DIR="${OPENDRUMS_BIBLIOTECA_DIR}"
    OPENDRUMS_PACK_DIR="${CMAKE_CURRENT_SOURCE_DIR}/../packs/studio-kit"
    OPENDRUMS_DEV_PACKS_DIR="${OPENDRUMS_DEV_PACKS_DIR}"
    OPENDRUMS_DEV_PRESETS_DIR="${OPENDRUMS_DEV_PRESETS_DIR}"
    $<$<NOT:$<BOOL:${OPENDRUMS_HAVE_XRANDR}>>:JUCE_USE_XRANDR=0;JUCE_USE_XINERAMA=0;JUCE_USE_XCURSOR=0;JUCE_USE_XRENDER=0;JUCE_USE_XSHM=0>)

target_link_libraries(OpenDrums
    PRIVATE OpenDrumsAssets OpenDrumsData juce::juce_audio_utils juce::juce_audio_formats
            juce::juce_audio_devices juce::juce_dsp
    PUBLIC
        juce::juce_recommended_config_flags
        juce::juce_recommended_warning_flags)

# Teste do processor (sem display): instancia, carrega o pack sintético
# do motor, renderiza MIDI, confere mute/solo/sends/rota/preset/estado/
# troca de Rig. Não usa sample nenhum do clone antigo.
option(OPENDRUMS_BUILD_TESTS "Build processor tests" ON)
if(OPENDRUMS_BUILD_TESTS)
    enable_testing()
    # PluginProcessor.cpp referencia o editor hospedado: o teste linka
    # as mesmas fontes da interface que o plugin/test_hosted_editor.
    add_executable(test_processor tests/test_processor.cpp
        Source/PluginProcessor.cpp Source/SfzImporter.cpp
        ../interface/Source/OpenDrumsEditor.cpp
        ../interface/Source/SfzImport.cpp
        ../interface/Source/RealSfzImportService.cpp
        ../interface/Source/ImportWizard.cpp
        ../interface/Source/KitScene.cpp
        ../interface/Source/AuditionPlayer.cpp
    ../interface/Source/UpdateService.cpp)
    target_include_directories(test_processor PRIVATE
        Source ${CMAKE_CURRENT_SOURCE_DIR}/../motor/include)
    target_compile_definitions(test_processor PRIVATE
        OPENDRUMS_VERSION_STRING="${PROJECT_VERSION}"
        OPENDRUMS_HAS_EMBEDDED_DATA=1
        JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0
        JUCE_STANDALONE_APPLICATION=1 JUCE_MODAL_LOOPS_PERMITTED=1
        OPENDRUMS_ENABLE_TRIM=$<BOOL:${OPENDRUMS_ENABLE_TRIM}>
        OPENDRUMS_GROOVES_DIR="${OD_DECODED_DIR}/grooves/humanizados"
        OPENDRUMS_BIBLIOTECA_DIR="${OPENDRUMS_BIBLIOTECA_DIR}"
        OPENDRUMS_PACK_DIR="${CMAKE_CURRENT_SOURCE_DIR}/../packs/studio-kit"
        OPENDRUMS_DEV_PACKS_DIR="${OPENDRUMS_DEV_PACKS_DIR}"
    OPENDRUMS_DEV_PRESETS_DIR="${OPENDRUMS_DEV_PRESETS_DIR}"
        OD_SYNTHETIC_KIT="${CMAKE_CURRENT_SOURCE_DIR}/../motor/testdata/synthetic-kit"
        OPENDRUMS_PRESETS_DIR_TEST="${CMAKE_CURRENT_SOURCE_DIR}/../presets")
    target_link_libraries(test_processor PRIVATE
        OpenDrumsAssets OpenDrumsData juce::juce_audio_utils juce::juce_audio_formats
        juce::juce_audio_devices juce::juce_dsp
        juce::juce_recommended_config_flags)
    add_test(NAME test_processor COMMAND test_processor)

    # Teste do importador SFZ (v1): kit sintético gerado no teste,
    # inspect/import/validação/loadPack, sandbox, cancelamento, job.
    add_executable(test_sfz_importer tests/test_sfz_importer.cpp
        Source/SfzImporter.cpp)
    target_include_directories(test_sfz_importer PRIVATE
        Source ${CMAKE_CURRENT_SOURCE_DIR}/../motor/include)
    target_compile_definitions(test_sfz_importer PRIVATE
        JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0
        JUCE_STANDALONE_APPLICATION=1 JUCE_MODAL_LOOPS_PERMITTED=1)
    target_link_libraries(test_sfz_importer PRIVATE
        juce::juce_audio_formats
        juce::juce_recommended_config_flags)
    add_test(NAME test_sfz_importer COMMAND test_sfz_importer)

    # Teste puro do Check for Updates/Donate (UpdateChecker.h):
    # versoes, parse de release fake, URL permitida/proibida, escolha
    # de asset por sistema. Sem JUCE e sem rede.
    add_executable(test_update_checker tests/test_update_checker.cpp)
    add_test(NAME test_update_checker COMMAND test_update_checker)

    # Selftest/screenshot da interface HOSPEDADA no processor: instancia
    # processor+editor reais, carrega packs convertidos (sem bleed,
    # Bleed C) um a um liberando o anterior, troca de peça, audition por
    # zona, groove, MIDI Learn e screenshots rotuladas das 4 telas.
    # Precisa de display (xvfb-run) p/ o editor JUCE.
    add_executable(test_hosted_editor tests/test_hosted_editor.cpp
        Source/PluginProcessor.cpp Source/SfzImporter.cpp
        ../interface/Source/OpenDrumsEditor.cpp
        ../interface/Source/SfzImport.cpp
        ../interface/Source/RealSfzImportService.cpp
        ../interface/Source/ImportWizard.cpp
        ../interface/Source/KitScene.cpp
        ../interface/Source/AuditionPlayer.cpp
    ../interface/Source/UpdateService.cpp)
    target_include_directories(test_hosted_editor PRIVATE
        Source ${CMAKE_CURRENT_SOURCE_DIR}/../motor/include)
    target_compile_definitions(test_hosted_editor PRIVATE
        OPENDRUMS_VERSION_STRING="${PROJECT_VERSION}"
        OPENDRUMS_HAS_EMBEDDED_DATA=1
        JUCE_WEB_BROWSER=0 JUCE_USE_CURL=0
        JUCE_STANDALONE_APPLICATION=1 JUCE_MODAL_LOOPS_PERMITTED=1
        OPENDRUMS_ENABLE_TRIM=$<BOOL:${OPENDRUMS_ENABLE_TRIM}>
        OPENDRUMS_GROOVES_DIR="${OD_DECODED_DIR}/grooves/humanizados"
        OPENDRUMS_BIBLIOTECA_DIR="${OPENDRUMS_BIBLIOTECA_DIR}"
        OPENDRUMS_PACK_DIR="${CMAKE_CURRENT_SOURCE_DIR}/../packs/studio-kit"
        OPENDRUMS_DEV_PACKS_DIR="${OPENDRUMS_DEV_PACKS_DIR}"
    OPENDRUMS_DEV_PRESETS_DIR="${OPENDRUMS_DEV_PRESETS_DIR}"
        $<$<NOT:$<BOOL:${OPENDRUMS_HAVE_XRANDR}>>:JUCE_USE_XRANDR=0;JUCE_USE_XINERAMA=0;JUCE_USE_XCURSOR=0;JUCE_USE_XRENDER=0;JUCE_USE_XSHM=0>)
    target_link_libraries(test_hosted_editor PRIVATE
        OpenDrumsAssets OpenDrumsData juce::juce_audio_utils juce::juce_audio_formats
        juce::juce_audio_devices juce::juce_dsp
        juce::juce_recommended_config_flags)
endif()
