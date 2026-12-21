#!/usr/bin/env python3
"""Merge the Kuss Hub STM32 IAP and APP images into a release firmware."""

from __future__ import annotations

import argparse
import binascii
import re
import struct
import sys
from datetime import date, datetime
from pathlib import Path


FLASH_BASE = 0x08000000
APP_START = 0x08001800
APP_END = 0x0800C000
FLASH_END = 0x0800C000
IAP_VERSION_ADDRESS = APP_START - 1
APP_CRC_ADDRESS = APP_END - 4
SRAM_START = 0x20000000
SRAM_END = 0x20005000
ERASED_BYTE = 0xFF

DEFAULT_IAP_VERSION = 1
DEFAULT_PRODUCT_NAME = "Kuss-Hub-STM32"
FIRMWARE_VERSION_PATTERN = re.compile(
    r"^\s*#define\s+USER_I2C_SW_VERSION\s+\(?\s*"
    r"(0[xX][0-9A-Fa-f]+|[0-9]+)[uUlL]*\s*\)?",
    re.MULTILINE,
)


class PackagingError(Exception):
    """Raised when an input image cannot be packaged safely."""


def parse_byte(value: str) -> int:
    try:
        parsed = int(value, 0)
    except ValueError as exc:
        raise argparse.ArgumentTypeError(f"invalid byte value: {value}") from exc
    if not 0 <= parsed <= 0xFF:
        raise argparse.ArgumentTypeError("value must be between 0 and 255")
    return parsed


def parse_date(value: str) -> date:
    try:
        return datetime.strptime(value, "%Y%m%d").date()
    except ValueError as exc:
        raise argparse.ArgumentTypeError("date must use YYYYMMDD format") from exc


def load_binary(path: Path, label: str, maximum_size: int) -> bytes:
    if not path.is_file():
        raise PackagingError(f"{label} binary does not exist: {path}")

    data = path.read_bytes()
    if not data:
        raise PackagingError(f"{label} binary is empty: {path}")
    if len(data) > maximum_size:
        raise PackagingError(
            f"{label} binary is too large: {len(data)} bytes, "
            f"maximum is {maximum_size} bytes"
        )
    return data


def read_firmware_version(path: Path) -> int:
    if not path.is_file():
        raise PackagingError(f"firmware version source does not exist: {path}")

    match = FIRMWARE_VERSION_PATTERN.search(path.read_text(encoding="utf-8"))
    if match is None:
        raise PackagingError(f"USER_I2C_SW_VERSION was not found in: {path}")

    version = int(match.group(1), 0)
    if not 0 <= version <= 0xFF:
        raise PackagingError(
            f"USER_I2C_SW_VERSION must fit in one byte: 0x{version:X}"
        )
    return version


def validate_vector_table(
    data: bytes, image_start: int, image_end: int, label: str
) -> None:
    if len(data) < 8:
        raise PackagingError(f"{label} binary does not contain a vector table")

    initial_msp, reset_handler = struct.unpack_from("<II", data)
    reset_address = reset_handler & ~1
    if initial_msp % 4 != 0 or not SRAM_START < initial_msp <= SRAM_END:
        raise PackagingError(f"{label} has an invalid initial MSP: 0x{initial_msp:08X}")
    if reset_handler & 1 == 0 or not image_start <= reset_address < min(image_end, image_start + len(data)):
        raise PackagingError(
            f"{label} reset handler 0x{reset_handler:08X} is outside "
            f"0x{image_start:08X}-0x{image_end - 1:08X}"
        )


def package_images(
    iap: bytes, app: bytes, iap_version: int
) -> tuple[bytes, bytes, bytes, bytes, int]:
    iap_padding = IAP_VERSION_ADDRESS - FLASH_BASE - len(iap)
    iap_region = iap + bytes([ERASED_BYTE]) * iap_padding + bytes([iap_version])

    app_payload_size = APP_CRC_ADDRESS - APP_START
    app_payload = app + bytes([ERASED_BYTE]) * (app_payload_size - len(app))
    app_crc = binascii.crc32(app_payload) & 0xFFFFFFFF
    app_region = app_payload + struct.pack("<I", app_crc)

    # Preserve the final 16 KiB. Both host header variants carry just the APP.
    app_with_flash = app_region
    firmware = iap_region + app_with_flash
    if len(firmware) != FLASH_END - FLASH_BASE:
        raise PackagingError(
            f"internal image size error: {len(firmware)} bytes, "
            f"expected {FLASH_END - FLASH_BASE} bytes"
        )
    return firmware, iap_region, app_region, app_with_flash, app_crc


def intel_hex_record(address: int, record_type: int, data: bytes) -> str:
    record = bytes(
        [len(data), (address >> 8) & 0xFF, address & 0xFF, record_type]
    ) + data
    checksum = (-sum(record)) & 0xFF
    return ":" + (record + bytes([checksum])).hex().upper()


def binary_to_intel_hex(data: bytes, base_address: int) -> str:
    lines: list[str] = []
    current_upper_address: int | None = None

    for offset in range(0, len(data), 32):
        absolute_address = base_address + offset
        upper_address = absolute_address >> 16
        if upper_address != current_upper_address:
            lines.append(
                intel_hex_record(0, 0x04, upper_address.to_bytes(2, "big"))
            )
            current_upper_address = upper_address
        lines.append(
            intel_hex_record(
                absolute_address & 0xFFFF, 0x00, data[offset : offset + 32]
            )
        )

    lines.append(intel_hex_record(0, 0x01, b""))
    return "\r\n".join(lines) + "\r\n"


def c_array_header(
    data: bytes,
    start_address: int,
    end_address: int,
    length_name: str,
    data_name: str,
) -> str:
    rows = []
    for offset in range(0, len(data), 16):
        rows.append(",".join(f"0x{value:02X}" for value in data[offset : offset + 16]))

    return (
        "#pragma once\n\n"
        "#include <stdint.h>\n"
        f"// address:0x{start_address:X} - 0x{end_address:X}\n"
        f"unsigned long {length_name} = 0x{len(data):X};\n"
        f"static const unsigned char {data_name}[] = \n"
        "{\n"
        + ",\n".join(rows)
        + "\n};\n"
    )


def build_argument_parser(repo_root: Path) -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Merge Kuss Hub STM32 IAP and APP Release binaries."
    )
    parser.add_argument(
        "--iap",
        type=Path,
        default=repo_root
        / "code"
        / "boot"
        / "kuss-hub-stm32-boot"
        / "build"
        / "Release"
        / "kuss-hub-stm32-boot.bin",
        help="IAP/bootloader Release BIN path",
    )
    parser.add_argument(
        "--app",
        type=Path,
        default=repo_root
        / "code"
        / "kuss-hub-stm32"
        / "build"
        / "Release"
        / "kuss-hub-stm32.bin",
        help="application Release BIN path",
    )
    parser.add_argument(
        "-o",
        "--output-dir",
        type=Path,
        help="output directory (default: FW/YYYY-MM-DD-0xVV)",
    )
    parser.add_argument(
        "--name",
        help="output filename without an extension; generated by default",
    )
    parser.add_argument(
        "--date",
        type=parse_date,
        default=date.today(),
        help="release date in YYYYMMDD format",
    )
    parser.add_argument(
        "--firmware-version",
        type=parse_byte,
        help="override USER_I2C_SW_VERSION for the output directory name",
    )
    parser.add_argument(
        "--version-source",
        type=Path,
        default=repo_root
        / "code"
        / "kuss-hub-stm32"
        / "Core"
        / "User"
        / "sys"
        / "user_sys.h",
        help="header containing USER_I2C_SW_VERSION",
    )
    parser.add_argument(
        "--iap-version",
        type=parse_byte,
        default=DEFAULT_IAP_VERSION,
        help="version byte stored immediately before the APP image",
    )
    return parser


def main() -> int:
    repo_root = Path(__file__).resolve().parent.parent
    args = build_argument_parser(repo_root).parse_args()

    try:
        firmware_version = (
            args.firmware_version
            if args.firmware_version is not None
            else read_firmware_version(args.version_source.resolve())
        )
        firmware_name = args.name or (
            f"{DEFAULT_PRODUCT_NAME}-0x{firmware_version:02X}-"
            f"{args.date:%Y%m%d}_0x{FLASH_BASE:X}"
        )
        output_dir = args.output_dir or (
            repo_root / "FW" / f"{args.date.isoformat()}-0x{firmware_version:02X}"
        )
        iap = load_binary(
            args.iap.resolve(),
            "IAP",
            IAP_VERSION_ADDRESS - FLASH_BASE,
        )
        app = load_binary(
            args.app.resolve(),
            "APP",
            APP_CRC_ADDRESS - APP_START,
        )
        validate_vector_table(iap, FLASH_BASE, APP_START, "IAP")
        validate_vector_table(app, APP_START, APP_END, "APP")
        firmware, iap_region, app_region, app_with_flash, app_crc = package_images(
            iap, app, args.iap_version
        )

        output_dir = output_dir.resolve()
        output_dir.mkdir(parents=True, exist_ok=True)
        bin_path = output_dir / f"{firmware_name}.bin"
        hex_path = output_dir / f"{firmware_name}.hex"
        bootloader_header_path = output_dir / "bootloader.h"
        app_without_flash_header_path = output_dir / "app_without_flash.h"
        app_with_flash_header_path = output_dir / "app_with_flash.h"
        bin_path.write_bytes(firmware)
        (output_dir / "app.bin").write_bytes(app_region)
        hex_path.write_bytes(binary_to_intel_hex(firmware, FLASH_BASE).encode("ascii"))
        bootloader_header_path.write_text(
            c_array_header(
                iap_region,
                FLASH_BASE,
                APP_START,
                "bootloaderHexLength",
                "bootloaderHexData",
            ),
            encoding="ascii",
        )
        app_without_flash_header_path.write_text(
            c_array_header(
                app_region,
                APP_START,
                APP_END,
                "appHexLength",
                "appHexData",
            ),
            encoding="ascii",
        )
        app_with_flash_header_path.write_text(
            c_array_header(
                app_with_flash,
                APP_START,
                FLASH_END,
                "appHexLength",
                "appHexData",
            ),
            encoding="ascii",
        )
    except (OSError, PackagingError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(f"IAP:   {args.iap.resolve()} ({len(iap)} bytes)")
    print(f"APP:   {args.app.resolve()} ({len(app)} bytes)")
    print(f"FWVer: 0x{firmware_version:02X} (USER_I2C_SW_VERSION)")
    print(f"CRC32: 0x{app_crc:08X} @ 0x{APP_CRC_ADDRESS:08X}")
    print(f"BIN:   {bin_path} ({len(firmware)} bytes)")
    print(f"HEX:   {hex_path}")
    print(f"C/H:   {bootloader_header_path} ({len(iap_region)} bytes)")
    print(f"C/H:   {app_without_flash_header_path} ({len(app_region)} bytes)")
    print(f"C/H:   {app_with_flash_header_path} ({len(app_with_flash)} bytes)")
    print(f"Range: 0x{FLASH_BASE:08X}-0x{FLASH_END - 1:08X}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
