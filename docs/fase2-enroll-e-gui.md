# Fase 2 — Enroll funcionando, imagem 112x112 e GUI Night City (28/12/2026)

## Scan success e download da imagem

Com a calibração gerada, o interrupt de sucesso
(`03 43 04 00 41`) passou a chegar ~5-8 s após encostar e levantar
o dedo. O download da imagem falhava com "Unexpected image size":
o sensor entrega **112x112** (não 144x144 do 0090).
`VFS_IMAGE_SIZE` ajustado para 112.

A imagem capturada tem as cristas bem visíveis, mas o NBIS achava
**1 minúcia** — verify sempre no-match com score 0. Testes offline
(`tools/minutiae_test.c`) com a imagem salva:

| variante | minúcias |
|---|---|
| original / invertida / stretch / ppmm variado | 1 |
| escala 2x | 8-9 |
| **escala 3x** | **22** |
| escala 4x | 21 |

Correção no driver: imagem ampliada 3x (nearest) em
`finger_image_submit`, `ppmm = 19.685 * 3`. Template de enroll
cresceu de ~278 para ~1682 bytes.

## GUI Night City Fingerprint

`tools/nightcity_fingerprint.py` (GTK4, tema Cyberpunk):

- Banco local de usuários/dedos (`~/.local/share/nightcity-fingerprint/users.json`
  + perfil por usuário/dedo com seu template).
- Tela inicial: arte de mão direita em ciano com textura de digital
  (`tools/hand_art.jpg`, gerada); ao clicar, zoom suave até a ponta
  do dedo escolhido.
- Linha de varredura durante o scan; **check verde gigante +
  "LEVANTA O DEDO"** no fim de cada leitura; "ETAPA X DE 5 OK!".
- TESTAR LEITURA com veredito: "OK! DEDO CADASTRADO" ou
  "DEDO NAO CADASTRADO" (inclui o caminho de retry do verify, que
  sai por warning e antes não mostrava nada).

Nota: imagem em webp não carrega no gdk-pixbuf do FreeBSD; usar jpg.
