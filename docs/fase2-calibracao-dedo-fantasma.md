# Fase 2 — Dedo fantasma: falta a calibração do 00a2 (28/12/2026)

## Sintoma (logs do enroll, GUI e terminal)

Sequência de interrupts idêntica em toda tentativa, em ~100 ms:

```
00 00 00 00 00   Waiting for finger
02 00 40 10 00   Finger is on the sensor   (10 ms depois!)
03 40 01 00 00   Scan in progress
03 41 03 00 40   Fingerprint scan completed
(depois: nada — o interrupt de sucesso 03 43 04 00 41 nunca chega)
```

O "dedo detectado" instantâneo, mesmo sem dedo, indica que a
**matriz de calibração/scan do 0090** (`SCAN_MATRIX`, 1593 bytes no
vfs0090.h) não serve para o 00a2: o sensor captura uma imagem
inválida/vazia e nunca emite sucesso nem baixa qualidade.

Instrumentação adicionada localmente: log `interrupt raw` em
`translate_interrupt` (vfs0090.c) para enxergar os códigos crus.

## O que a pesquisa mostrou

- Calibração é **por sensor/modelo**: no ecossistema 009a, o
  python-validity gera `calib-data.bin` e o fork bingch do
  libfprint-tod-vfs0090 consome esse arquivo.
- No python-validity, `hw_tables.py` conhece o nosso sensor:
  versão `0xa2` → tipo **`0x2449`**, nome `86C TM-P3568-001`.
- Mas `Sensor.open()` só suporta os tipos `0x199` e `0xdb`, e não há
  `SensorTypeInfo` nem programa de captura para `0x2449` nas tabelas
  geradas. Ou seja: ninguém publicou a calibração desse modelo.
- A tabela MSG3 maior (96 vs 84 bytes) e o MSG5 diferente (76 vs 78)
  são os parâmetros próprios que precisamos decodificar.

## Próximos passos de engenharia reversa

1. Identificar o sensor pelo comando `0x75` (identify) e ler os
   factory bits (`0x6f`, tag `0x0e00`) — incluem calibração de fábrica.
2. Estudar `sensor.py: calibrate()/capture()` do python-validity e o
   driver validity novo do libfprint (MR !579, tabelas HAL por modelo)
   para entender como o programa de captura é montado a partir dos
   parâmetros do sensor.
3. Gerar a matriz de scan do tipo `0x2449` e testar: o sinal de que
   acertamos é o interrupt de sucesso `03 43 04 00 41` (ou baixa
   qualidade `03 42 04 00 40`) após um toque real — e nenhum
   "dedo fantasma" sem toque.
4. Só então enroll de 5 etapas + verify.

## GUI

`tools/nightcity_fingerprint.py` corrigida: método `run` renomeado
(colidia com Gtk.Application.run), `stdbuf` dentro do `doas` (o doas
limpa o ambiente), aviso grande ENCOSTA/LEVANTA O DEDO com cores e
log visível das tentativas.
