cmake_minimum_required(VERSION 3.22)
project(kuss-hub-stm32-boot LANGUAGES C ASM)
set(CMAKE_EXPORT_COMPILE_COMMANDS ON)
add_executable(${PROJECT_NAME}
    startup_stm32f103xb.s
    Core/Src/system_stm32f1xx.c
    Core/Src/main.c
    Core/Src/iap.c
)
target_compile_features(${PROJECT_NAME} PRIVATE c_std_11)
target_compile_definitions(${PROJECT_NAME} PRIVATE STM32F103xB HSE_VALUE=16000000U)
target_include_directories(${PROJECT_NAME} PRIVATE
    Core/Inc
    Drivers/CMSIS/Include
    Drivers/CMSIS/Device/ST/STM32F1xx/Include
)
list(REMOVE_ITEM CMAKE_C_IMPLICIT_LINK_LIBRARIES ob)
set(LINKER_SCRIPT ${CMAKE_CURRENT_SOURCE_DIR}/STM32F103XX_FLASH.ld)
target_link_options(${PROJECT_NAME} PRIVATE -T${LINKER_SCRIPT} -Wl,-Map=${PROJECT_NAME}.map)
set_property(TARGET ${PROJECT_NAME} APPEND PROPERTY LINK_DEPENDS ${LINKER_SCRIPT})
add_custom_command(OUTPUT ${PROJECT_NAME}.bin ${PROJECT_NAME}.hex
    COMMAND ${CMAKE_OBJCOPY} -O binary $<TARGET_FILE:${PROJECT_NAME}> ${PROJECT_NAME}.bin
    COMMAND ${CMAKE_OBJCOPY} -O ihex $<TARGET_FILE:${PROJECT_NAME}> ${PROJECT_NAME}.hex
    DEPENDS ${PROJECT_NAME} VERBATIM)
add_custom_target(boot_images ALL DEPENDS ${PROJECT_NAME}.bin ${PROJECT_NAME}.hex)
