# Assets binarios versionados como .b64 (texto): o conector de push do
# GitHub so aceita UTF-8 (padrao Mr. M). Decodifica p/ <build>/decoded
# na configuracao, via tools/decode_assets.py (Python 3, sem dependencias).
# OD_DECODED_DIR fica disponivel p/ quem inclui este modulo.
find_program(OD_PYTHON NAMES python3 python REQUIRED)
get_filename_component(OD_REPO_ROOT "${CMAKE_CURRENT_LIST_DIR}/.." ABSOLUTE)
set(OD_DECODED_DIR "${CMAKE_BINARY_DIR}/decoded")
execute_process(
    COMMAND "${OD_PYTHON}" "${OD_REPO_ROOT}/tools/decode_assets.py"
            --root "${OD_REPO_ROOT}" --out "${OD_DECODED_DIR}"
    RESULT_VARIABLE OD_DECODE_RC
    OUTPUT_VARIABLE OD_DECODE_OUT
    ERROR_VARIABLE OD_DECODE_ERR)
if(NOT OD_DECODE_RC EQUAL 0)
    message(FATAL_ERROR
        "Falha ao decodificar assets .b64:\n${OD_DECODE_OUT}\n${OD_DECODE_ERR}")
endif()
message(STATUS "${OD_DECODE_OUT}")
