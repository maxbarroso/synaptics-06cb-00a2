#!/usr/bin/env python3
"""Gera o comando de captura (cmd_02) para o sensor tipo 0x199 (06cb:00a2).

Usa as tabelas e a logica de montagem do python-validity (refs/) com os
factory bits lidos do proprio sensor. Saida: cmd02-{enroll,identify,
calibrate}.bin no diretorio atual. calib-data.bin opcional ao lado.
"""
import struct
import sys
import os

sys.path.insert(0, os.path.expanduser("~/fingerprint-driver/refs/python-validity"))
from validitysensor.sensor import Sensor, CaptureMode
from validitysensor.table_types import SensorCaptureProg, SensorTypeInfo
from validitysensor import generated_tables  # noqa: F401
from validitysensor import timeslot as prgmod


def load_factory_bits(path):
    data = bytes.fromhex(open(path).read().strip())
    rsp = data[2:]
    entries = struct.unpack("<L", rsp[4:8])[0]
    rsp = rsp[8:]
    bits = {}
    for _ in range(entries):
        ptr, l, tag, subtag, flags = struct.unpack("<LHHHH", rsp[:12])
        rsp = rsp[12:]
        bits.setdefault(subtag, rsp[:l])
        rsp = rsp[l:]
    return bits


def main():
    factory_hex = sys.argv[1] if len(sys.argv) > 1 else \
        os.path.expanduser("~/fingerprint-driver/factory-bits.hex")
    bits = load_factory_bits(factory_hex)
    print("subtags:", {k: len(v) for k, v in bits.items()})

    s = Sensor()

    class Rom:
        major = 6; minor = 7; build = 0xa4; product = 0x30; u1 = 1
    s.rom_info = Rom()

    class DI:
        type = 0x199
    s.device_info = DI()
    s.type_info = SensorTypeInfo.get_by_type(0x199)
    s.hardcoded_prog = SensorCaptureProg.get(Rom(), 0x199, 0x18, 0x19)
    lines_2d = [struct.unpack("<L", v)[0]
                for k, v in prgmod.split_chunks(s.hardcoded_prog) if k == 0x2f][0]
    s.lines_per_frame = lines_2d * s.type_info.repeat_multiplier
    s.bytes_per_line = s.type_info.bytes_per_line
    s.factory_calibration_values = bits[3][4:]
    s.calibration_frames = 3
    s.calibration_iterations = 3
    s.key_calibration_line = 0x38

    calib_path = os.path.expanduser("~/fingerprint-driver/calib-data.bin")
    s.calib_data = open(calib_path, "rb").read() if os.path.exists(calib_path) else b""
    print("lines_per_frame:", s.lines_per_frame,
          "factory_values:", len(s.factory_calibration_values),
          "calib_data:", len(s.calib_data))

    for mode in (CaptureMode.ENROLL, CaptureMode.IDENTIFY, CaptureMode.CALIBRATE):
        cmd = s.build_cmd_02(mode)
        out = os.path.expanduser(f"~/fingerprint-driver/cmd02-{mode.name.lower()}.bin")
        open(out, "wb").write(cmd)
        print(mode.name, "len", len(cmd), "->", out)


if __name__ == "__main__":
    main()
