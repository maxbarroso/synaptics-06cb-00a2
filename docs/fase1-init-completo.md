# Fase 1 — Init completo MSG1..MSG6 (28/12/2026)

Ferramenta: `tools/probe_init_full.py`, lendo os arrays do `vfs0090.h`
da referência (o blob MSG4 não é copiado para este repositório).

## Resultado

| Comando | Enviado | Esperado (0090) | Recebido (00a2) | Veredito |
|---|---|---|---|---|
| MSG1 | `01` | 38 B, último byte `0x07` | 38 B, último byte **`0x07`** | ✅ sensor inicializado/pareado |
| MSG2 | `19` | 68 B | 68 B | ✅ |
| MSG3 | `43 02` | 84 B | 96 B | ⚠️ tabela de parâmetros maior |
| MSG4 | blob de 485 B | 2 B (`00 00`) | **`00 00`** | ✅ blob do 0090 aceito |
| MSG5 | `3e` | RSP5 fixa (78 B) | 76 B, quase idêntica | ⚠️ difere no trecho final |
| MSG6 | 13 B | certificado + chave pública | ≥4096 B (leitura truncada no buffer) | ✅ formato esperado |

## Leitura dos resultados

- **Byte de init `0x07`**: segundo o driver vfs0090, `0x07` = sensor
  inicializado/pareado; `0x02` exigiria pareamento externo (Windows ou
  validity-sensors-tools). O sensor do thinkpad **já está pareado** —
  nenhuma etapa de Windows é necessária.
- **MSG4 aceito**: o blob de init do 0090 serve para o 00a2 sem ajuste.
- **MSG5**: resposta de capacidades praticamente igual à do 0090,
  com diferença pequena no final (76 vs 78 bytes) — parâmetros próprios.
- **MSG6**: devolve o bloco grande de certificado/chave que o driver
  usa para montar o certificado TLS e extrair a chave pública do sensor
  (offsets `0x116`, `0x600`, `0x640` no vfs0090.c). A sonda leu só os
  primeiros 4096 bytes; a próxima versão lê em loop até o fim.

## Próximos passos

1. Sonda v3: leitura completa do MSG6 + derivação de chave
   (TLS_PRF com PRE_KEY, seed do sistema) e handshake TLS modificado,
   seguindo `init_ssm`/`start_handshake_ssm` do vfs0090.c.
2. Com o canal TLS aberto: comando de scan/LED e eventos de toque nos
   endpoints interrupt `0x83`/`0x84` (precisa do dedo do Maxmilla).
3. Captura de imagem crua (Fase 2).
