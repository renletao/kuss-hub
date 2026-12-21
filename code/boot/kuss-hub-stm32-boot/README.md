# Kuss Hub STM32F103C8 I²C 升级

## 编译与首次烧录

Boot 是独立工程，自带 CMSIS、启动文件、链接脚本和 CMake 配置。在本目录执行（需完整 Arm GNU Toolchain、CMake、Ninja）：

```sh
cmake --preset Release
cmake --build --preset Release
```

`build/Release/` 下的 `kuss-hub-stm32-boot.elf`、`.bin`、`.hex` 仅包含 Boot。单独烧录时使用 HEX，或把 BIN 写到 `0x08000000`，按页擦除以保留已有 App。若没有有效 App，Boot 在 `0x54` 等待升级。`ARM_GCC_BIN` 可指定工具链的 bin 目录。`.ioc` 记录 Boot 硬件配置；入口、I²C2 中断及引脚采样时序由 `Core/Src/main.c` 手工维护。

## 合并发布

Boot、App 各自编译，打包脚本读取两个工程的 Release BIN。从仓库根目录执行：

```sh
(cd code/boot/kuss-hub-stm32-boot && cmake --preset Release && cmake --build --preset Release)
(cd code/kuss-hub-stm32 && cmake --preset Release && cmake --build --preset Release)
python3 firmware_packaging/pack_firmware.py -o build/firmware --name kuss-hub
```

产物位于仓库根目录的 `build/firmware/`：

- 首次使用 SWD 烧录 `kuss-hub.hex`，或将 `kuss-hub.bin` 从 `0x08000000` 写入（48 KiB）。旧版单独的 App 未安装 Boot，必须先执行这一步。
- I²C 更新用 `app.bin`（42 KiB，已含填充和 CRC）或 `app_without_flash.h` / `app_with_flash.h` 中的 `appHexData`，两个头文件内容相同，二选一。不要发送合并镜像或构建目录下未打包的原始 App BIN。
- `bootloader.h` 只包含 Boot 区。单独通过调试器更新 App ELF 后，原 CRC 会失效，应重新打包烧录。

从仓库根目录执行 `python3 firmware_packaging/pack_firmware.py` 可另存带日期和版本的 Release 产物；`--iap`、`--app` 指定原始 BIN，`-o` 指定目录。

## I²C2 时序（7 位地址）

1. App 地址 `0x33`，100 kHz。读 `0xE0` 的 12 字节 UID，读 `0xFE` 的两个字节 `[软件版本, 从机地址]`。原 `0xF0` 单字节版本号仍可用。
2. 写 `FD 01` 并 STOP。App 由 PT 请求关闭七路电源和 LED 后复位。主机立即将 PB10/SCL、PB11/SDA 同时拉低 100 ms，再释放。Boot 在启动约 30 ms 后采样，双低则打开 500 ms 升级窗口；否则校验并启动有效 App。
3. 切换至 `0x54`，400 kHz。发 `06 08 00 18 00 00 00`，失败每 10 ms 重试，最多 40 次。零长度命令只续期，不擦写。每次有效 `06` 将窗口延长至 500 秒。App 无效时直接从此步重试。
4. 从 `0x08001800` 开始，按地址递增发送 21 个块。每块前发上述续期帧确认设备就绪，随后在**一次写事务**内发送 `06 | 地址 BE32 | 08 00 | FF | 2048 字节数据`，共 2056 字节，以 STOP 结束。Boot 每块擦两页并按半字写入、回读。块间等待 300 ms；就绪探测可每 10 ms 重试，超时 3 秒。ACK 仅说明收到传输，不代表 Flash 回读和整包校验成功。
5. 再次确认就绪，单独发送 `77`，等待约 800 ms 后读回 App 身份及版本。校验失败或无有效 App 时继续驻留 `0x54`，重新发送完整升级包。单槽升级没有旧版本回滚。

## 存储布局

- `0x08000000–0x080017FF`：Boot，最后一字节为 IAP 版本，默认 `01`。
- `0x08001800–0x0800BFFF`：App，右侧填 `FF`。对前 `0xA7FC` 字节计算 CRC-32/ISO-HDLC（与 Python `binascii.crc32` 一致），小端写入 `0x0800BFFC`。跳转前还检查 SRAM 栈顶和 Thumb 复位向量。
- `0x0800C000–0x0800FFFF`：保留，普通升级不写入。仅全区模式扩展至 29 块，按主机提供的内容覆盖保留区，不能写 Boot。只使用本机型的固件，CRC 不区分产品型号。

## 主机侧协议测试

从仓库根目录运行：

```sh
boot=code/boot/kuss-hub-stm32-boot/Core
app=code/kuss-hub-stm32/build
cc -std=c11 -I"$boot/Inc" firmware_packaging/test_iap.c "$boot/Src/iap.c" -o "$app/test_iap"
"$app/test_iap" "$app/Release/firmware/app.bin"
```

测试复用 Boot 的帧解析和镜像校验代码，模拟内存写入。实际 I²C 时序、Flash 擦写、输出关断和复位跳转需上板验证。
