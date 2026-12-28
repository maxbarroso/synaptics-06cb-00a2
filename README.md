# Night City // Fingerprint Driver 🫆

Projeto do Maxmilla + Ted: fazer o leitor de digital do thinkpad funcionar no FreeBSD (e, por consequência, no Linux).

## Hardware

- Sensor: **Synaptics Metallica MOH Touch Fingerprint Reader**
- USB ID: `06cb:00a2`, bcdDevice `0x0164`, Full Speed (12 Mbps)
- Tipo: **Match-on-Host** — o sensor captura a imagem; o matching é feito no host
- Interface única, vendor-specific, 5 endpoints:
  - `0x01` BULK OUT (comandos)
  - `0x81` BULK IN (respostas)
  - `0x82` BULK IN (dados/imagem)
  - `0x83` INTERRUPT IN, 8 bytes (eventos)
  - `0x84` INTERRUPT IN, 16 bytes (eventos)
- Mesma topologia de endpoints da família Validity `138a:0090` — forte indício de protocolo **VCSFW** compartilhado.

## Estado atual (28/12/2026)

- `libfprint 1.94.10` + `fprintd 1.94.4` instalados no thinkpad: `fprintd-list max` → **"No devices available"**.
- O `06cb:00a2` consta na lista de dispositivos **não suportados** do libfprint.
- `python-validity` não serve: só faz Match-on-Chip.

## Trabalho anterior que vamos reaproveitar

- **Validity90** (nmikhailov): especificação e protótipo do protocolo dos `138a:0090/0094/0097`, `06cb:0081/009a`.
- **libfprint fork do 3v1n0, branch `vfs0090`**: driver Match-on-Host funcional para o `138a:0090` — captura imagem e usa o matching do próprio libfprint.
- **libfprint MR !579** (draft): novo driver `validity` (VCSFW) para `138a:0090/0097/009d` e `06cb:009a`, com TLS, calibração, enroll e verify. O `00a2` ainda não está na lista.
- **python-validity PR #37**: tentativa de suporte ao `00a2`; extraiu o blob de init (`blobs_a2.py`) e confirmou a semelhança com o `0090`. O INF do driver Lenovo trata `06cb:00a2` e `138a:0090` como o mesmo dispositivo.

## Hipótese central

O `00a2` fala VCSFW como o `0090`, com parâmetros próprios (dimensões de imagem, calibração, blob de init). Se a hipótese se confirmar, o trabalho é: adicionar o ID + parâmetros ao driver validity/vfs0090, ajustar init/captura e validar enroll/verify — não escrever um driver do zero.

## Regras do projeto

- Engenharia reversa só no hardware do próprio Maxmilla, para interoperabilidade.
- Nada de redistribuir blob proprietário da Synaptics/DigitalPersona; se algum blob for indispensável, ele é extraído localmente pelo usuário, nunca commitado.
- Templates de digital nunca saem da máquina; capturas de teste ficam fora do git.
- Snapshot do FreeBSD antes de mexer em PAM/login (o Snapshot Manager já cuida disso).
