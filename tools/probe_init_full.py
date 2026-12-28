#!/usr/bin/env python3
"""Sonda completa de init do 06cb:00a2: MSG1..MSG6 do driver vfs0090.

MSG4 e um blob grande; em vez de copia-lo aqui, esta sonda le os arrays
INIT_SEQUENCE_MSG4/5/6 e INIT_SEQUENCE_RSP5 direto do vfs0090.h da
referencia (refs/libfprint-tod-vfs0090), passado como argumento.

Esperado (138a:0090):
  MSG1 01     -> 38 bytes, ultimo byte 0x07 = sensor inicializado
  MSG2 19     -> 68 bytes
  MSG3 43 02  -> 84 bytes (00a2 respondeu 96)
  MSG4 blob   -> 2 bytes
  MSG5 3e     -> resposta fixa conhecida (RSP5)
  MSG6        -> variavel (certificado/chave do sensor)
"""
import re
import sys
import usb.core
import usb.util

VID, PID = 0x06CB, 0x00A2
EP_OUT, EP_IN = 0x01, 0x81


def extract_array(header: str, name: str) -> bytes:
    m = re.search(name + r"\[\] = \{(.*?)\};", header, re.S)
    if not m:
        raise SystemExit(f"array {name} nao encontrado no header")
    return bytes(int(x, 16) for x in re.findall(r"0x[0-9a-fA-F]+", m.group(1)))


def hexdump(data: bytes, limit: int = 128) -> str:
    lines = []
    for i in range(0, min(len(data), limit), 16):
        chunk = data[i:i + 16]
        lines.append("  " + " ".join(f"{b:02x}" for b in chunk))
    if len(data) > limit:
        lines.append(f"  ... ({len(data) - limit} bytes omitidos)")
    return "\n".join(lines)


def main() -> int:
    if len(sys.argv) < 2:
        print("uso: probe_init_full.py <caminho-do-vfs0090.h>")
        return 1
    header = open(sys.argv[1]).read()
    sequence = [
        ("MSG1", bytes([0x01]), 38),
        ("MSG2", bytes([0x19]), 68),
        ("MSG3", bytes([0x43, 0x02]), 84),
        ("MSG4", extract_array(header, "INIT_SEQUENCE_MSG4"), 2),
        ("MSG5", extract_array(header, "INIT_SEQUENCE_MSG5"), None),
        ("MSG6", extract_array(header, "INIT_SEQUENCE_MSG6"), None),
    ]
    rsp5 = extract_array(header, "INIT_SEQUENCE_RSP5")

    dev = usb.core.find(idVendor=VID, idProduct=PID)
    if dev is None:
        print("Sensor nao encontrado")
        return 1
    try:
        dev.set_configuration()
    except usb.core.USBError:
        pass
    usb.util.claim_interface(dev, 0)

    for name, msg, expected in sequence:
        print(f"\n{name}: enviando {len(msg)} bytes"
              + (f" (esperado {expected})" if expected else ""))
        try:
            dev.write(EP_OUT, msg, timeout=3000)
            data = bytes(dev.read(EP_IN, 4096, timeout=3000))
        except usb.core.USBError as e:
            print(f"  ERRO USB: {e}")
            usb.util.release_interface(dev, 0)
            return 2
        print(f"  resposta: {len(data)} bytes")
        print(hexdump(data))
        if name == "MSG1":
            print(f"  byte de init: 0x{data[-1]:02x} "
                  + ("(inicializado/pareado)" if data[-1] == 0x07
                     else "(NAO inicializado)"))
        if name == "MSG5":
            print("  RSP5 confere com o 0090:", data == rsp5)

    usb.util.release_interface(dev, 0)
    print("\nInit completo executado sem erro USB.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
