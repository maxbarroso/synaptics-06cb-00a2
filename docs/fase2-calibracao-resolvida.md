# Fase 2 — Calibração resolvida, dedo fantasma morto (28/12/2026)

## Identificação real do sensor

Comandos embutidos no driver C após o handshake TLS:

- Identify (`0x75`): major `0x0190`, versão `0x6a` →
  tipo **`0x0199`**, nome **`57K0 FM-3380-001`** nas tabelas do
  python-validity. É um dos dois tipos que a lógica de calibração
  dele suporta.
- Factory bits (`0x6f`, tag `0x0e00`): 1594 bytes, 12 entradas;
  subtag 3 = valores de calibração de fábrica (112 bytes),
  subtag 12 = 560 bytes, subtag 15 = 20 bytes.

## Calibração completa

`tools/calibrate_probe.py` roda o python-validity no FreeBSD com
ajustes mínimos:

- `DEV_A2 = (0x06cb, 0x00a2)` em `usb.py`; blobs do 0090 para o 00a2
  em `blobs.py` (o MSG4/init já era aceito).
- hwkey TLS a partir dos arquivos DMI gerados via `kenv`
  (mesma derivação produto+serial do driver C e do Windows).
- Sem `init_flash` nem `upload_fwext`: nada de reparticionar flash
  nem trocar firmware.
- Reset USB antes do init (sensor fica em estado TLS da sessão
  anterior e responde `0x1503`).

Resultado: TLS aberto, `sensor.open()` calibrou (3 iterações +
clean slate gravado na partição de calibração) e gerou
**`calib-data.bin` de 13440 bytes** (112 linhas × 120 bytes).

## Comando de captura com calibração

`tools/gen_cmd02.py` monta o cmd_02 (enroll/identify/calibrate) com
as tabelas do python-validity + factory bits + calib-data:
**13729 bytes** (antes, sem calibração: 961).

O driver C, na sequência de ativação, pula as sequências MSG345/MSG67
do 0090 e envia o cmd_02 gerado no lugar da `SCAN_MATRIX`.

## Resultado

Teste sem dedo: `Waiting for finger...` por 15 s, **sem falso
positivo**. O dedo fantasma era a ausência de calibração.

Próximo passo: enroll de 5 etapas pela GUI Night City Fingerprint
e verify (MATCH).
