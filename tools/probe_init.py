#!/usr/bin/env python3
"""Sonda de protocolo do sensor 06cb:00a2 (Metallica MOH).

Envia os 3 primeiros comandos da sequência de init do driver vfs0090
(família Validity 138a:0090, protocolo VCSFW) e compara os tamanhos
das respostas com os esperados naquele driver:

  MSG1 = 01       -> ~38 bytes
  MSG2 = 19       ->  68 bytes
  MSG3 = 43 02    ->  84 bytes

Se os tamanhos baterem, o sensor fala VCSFW como o 0090.
Somente leitura/identificação: nenhum comando de enroll, escrita em
flash ou pareamento é enviado.
"""
import sys
import usb.core
import usb.util

VID, PID = 0x06CB, 0x00A2
EP_OUT, EP_IN = 0x01, 0x81

SEQUENCE = [
    ("MSG1", bytes([0x01]), 38),
    ("MSG2", bytes([0x19]), 68),
    ("MSG3", bytes([0x43, 0x02]), 84),
]


def hexdump(data: bytes) -> str:
    lines = []
    for i in range(0, len(data), 16):
        chunk = data[i:i + 16]
        lines.append("  " + " ".join(f"{b:02x}" for b in chunk))
    return "\n".join(lines)


def main() -> int:
    dev = usb.core.find(idVendor=VID, idProduct=PID)
    if dev is None:
        print("Sensor 06cb:00a2 nao encontrado")
        return 1
    print(f"Sensor encontrado: {dev.idVendor:04x}:{dev.idProduct:04x} "
          f"bcdDevice={dev.bcdDevice:04x}")
    try:
        dev.set_configuration()
    except usb.core.USBError as e:
        print(f"set_configuration: {e} (seguindo mesmo assim)")
    usb.util.claim_interface(dev, 0)

    ok = True
    for name, msg, expected in SEQUENCE:
        print(f"\n{name}: enviando {msg.hex(' ')} (esperado ~{expected} bytes)")
        try:
            dev.write(EP_OUT, msg, timeout=2000)
            data = bytes(dev.read(EP_IN, 512, timeout=2000))
        except usb.core.USBError as e:
            print(f"  ERRO USB: {e}")
            ok = False
            break
        match = "BATEU" if len(data) == expected else "DIFERENTE"
        if len(data) != expected:
            ok = False
        print(f"  resposta: {len(data)} bytes [{match}]")
        print(hexdump(data))

    usb.util.release_interface(dev, 0)
    print("\nResultado:", "protocolo compativel com VCSFW/vfs0090"
          if ok else "respostas divergem do vfs0090 - analisar dumps")
    return 0 if ok else 2


if __name__ == "__main__":
    sys.exit(main())
