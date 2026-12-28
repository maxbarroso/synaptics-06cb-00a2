# Night City // Fingerprint Driver 🫆

Projeto do Maxmilla + Ted: fazer o leitor de digital do thinkpad
funcionar no FreeBSD (e, por consequência, no Linux).
**Funcionando**: cadastro, reconhecimento, login e desbloqueio
de tela com o dedo (28/12/2026).

## Hardware

- Sensor: **Synaptics Metallica MOH Touch Fingerprint Reader**
- USB ID: `06cb:00a2`, bcdDevice `0x0164`, Full Speed (12 Mbps)
- Tipo: **Match-on-Host** — o sensor captura a imagem; o matching é feito no host
- Tipo interno identificado: `0x0199` (`57K0 FM-3380-001`)
- Interface única, vendor-specific, 5 endpoints:
  - `0x01` BULK OUT (comandos)
  - `0x81` BULK IN (respostas)
  - `0x82` BULK IN (dados/imagem)
  - `0x83` INTERRUPT IN, 8 bytes (eventos)
  - `0x84` INTERRUPT IN, 16 bytes (eventos)
- Protocolo **VCSFW**, como a família Validity `138a:0090`.

## Estado atual (28/12/2026) ✅

- Driver `vfs0090` adaptado ao `06cb:00a2` em `driver/`,
  compilando no **libfprint 1.94.10** no FreeBSD 15.2.
- Calibração gerada a partir dos factory bits do próprio sensor
  (`tools/gen_cmd02.py`, `tools/calibrate_probe.py`) — sem ela,
  o sensor reporta "dedo fantasma".
- Imagem 112×112 com **filtro de Gabor orientado** no driver:
  score de matching BZ3 de 0 para 12–13.
- Enroll + verify funcionando; GUI **Night City Fingerprint**
  (`tools/nightcity_fingerprint.py`, GTK4) com banco de
  usuários/dedos, zoom na mão e miniaturas das capturas.
- **PAM integrado**: `pam_fprintd` sufficient no login (TTY
  inclusive) e no Hyprlock, senha sempre de reserva.
  Desbloqueio com o dedo confirmado.

Detalhes por fase em `docs/` e `ROADMAP.md`.

## Trabalho anterior reaproveitado

- **Validity90** (nmikhailov): especificação do protocolo VCSFW.
- **libfprint fork do 3v1n0, branch `vfs0090`**: driver
  Match-on-Host do `138a:0090`, base deste driver.
- **python-validity**: tabelas de tipos/calibração e lógica do
  `cmd_02`; PR #37 já apontava a semelhança `00a2` ≈ `0090`.
- **libfprint MR !579** (draft): driver `validity` upstream,
  ainda sem o `00a2`.

## Regras do projeto

- Engenharia reversa só no hardware do próprio Maxmilla, para interoperabilidade.
- Nada de redistribuir blob proprietário da Synaptics/DigitalPersona; se algum blob for indispensável, ele é extraído localmente pelo usuário, nunca commitado.
- Templates de digital nunca saem da máquina; capturas de teste ficam fora do git.
- Snapshot do FreeBSD antes de mexer em PAM/login.
