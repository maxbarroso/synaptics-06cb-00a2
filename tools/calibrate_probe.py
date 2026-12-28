#!/usr/bin/env python3
"""Probe de calibracao do 06cb:00a2 via python-validity (refs/).

Uso:
  calibrate_probe.py readonly   # abre TLS, identifica, le factory bits
  calibrate_probe.py calibrate  # roda sensor.open() (calibracao completa)

Nao chama init_flash nem upload_fwext: nada de reparticionar flash
nem trocar firmware. A calibracao grava apenas a particao de
calibracao (clean slate), como o procedimento padrao da familia.
"""
import logging
import os
import sys

sys.path.insert(0, "/home/max/fingerprint-driver/refs/python-validity")
logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")

from validitysensor.usb import usb
from validitysensor.flash import read_tls_flash
from validitysensor.tls import tls
from validitysensor.sensor import sensor, identify_sensor, get_factory_bits, RomInfo


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "readonly"
    usb.open()
    try:
        usb.dev.reset()
    except Exception:
        pass
    import time
    time.sleep(1)
    usb.open()
    usb.send_init()
    product = open("/home/max/fingerprint-driver/dmi/product_name").read().strip()
    serial = open("/home/max/fingerprint-driver/dmi/product_serial").read().strip()
    tls.set_hwkey(product_name=product, serial_number=serial)
    tls.parse_tls_flash(read_tls_flash())
    tls.open()
    print("TLS aberto")
    print("rom:", RomInfo.get())
    print("sensor:", identify_sensor())
    bits = get_factory_bits(0x0e00)
    print("factory bits subtags:", {k: len(v) for k, v in bits.items()})
    if mode == "calibrate":
        sensor.open()
        print("calibracao concluida, calib_data:", len(sensor.calib_data))
        out = "/home/max/fingerprint-driver/calib-data.bin"
        with open(out, "wb") as f:
            f.write(sensor.calib_data)
        print("salvo em", out)


if __name__ == "__main__":
    main()
