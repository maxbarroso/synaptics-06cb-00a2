# Fase 1 — Prova de protocolo (28/12/2026)

Ferramenta: `tools/probe_init.py` (pyusb, rodando no thinkpad como root).
Sequência: os 3 primeiros comandos de init do driver vfs0090 (138a:0090).

## Resultado

| Comando | Enviado | Esperado (0090) | Recebido (00a2) | Veredito |
|---|---|---|---|---|
| MSG1 | `01` | ~38 bytes | **38 bytes** | ✅ idêntico |
| MSG2 | `19` | 68 bytes | **68 bytes** | ✅ idêntico |
| MSG3 | `43 02` | 84 bytes | **96 bytes** | ⚠️ mesmo formato, tabela maior |

## Dumps

MSG1 (38 bytes) — identificação do sensor:
```
00 00 f0 b0 5e 54 a4 00 00 00 06 07 01 30 00 01
00 00 4a ea 4b 68 7a cf 00 23 00 00 00 00 01 00
00 00 03 d1 00 07
```

MSG2 (68 bytes) — capacidades/estado:
```
00 00 00 03 01 02 00 01 00 00 00 00 00 00 00 00
00 00 00 00 24 6d 12 31 00 00 00 00 b0 cd 7e 50
00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
00 00 00 00 00 00 00 00 00 00 00 00 00 00 00 00
00 00 00 00
```

MSG3 (96 bytes) — tabela de parâmetros do sensor (entradas de 8 bytes,
mais entradas que o 0090 → dimensões/calibração próprias):
```
00 00 01 00 03 00 07 00 6e cf 2e 5e 01 00 34 46
02 00 07 00 c0 3f 00 00 01 00 84 08 01 00 07 00
30 05 00 00 02 00 84 28 03 00 12 00 40 10 00 00
01 00 86 47 00 00 01 00 50 5a 00 00 02 00 23 77
00 00 01 00 c0 2f 00 00 02 00 00 37 00 00 01 00
30 07 02 00 01 00 25 56 00 00 01 00 60 04 00 00
```

## Conclusão

O `06cb:00a2` fala o mesmo protocolo VCSFW da família 0090.
A hipótese central do projeto está confirmada: o caminho é adaptar o
driver validity/vfs0090 (ID + parâmetros), não engenharia reversa do zero.

## Próximos passos

1. Estudar no vfs0090.c o restante do init (MSG4 blob, MSG5, MSG6,
   derivação de chave, handshake TLS) e o fluxo de captura.
2. Estender a sonda: completar o init e tentar o comando de scan/LED,
   observando os endpoints interrupt 0x83/0x84 (precisa do dedo do Maxmilla).
3. Comparar o blob de init do 0090 com o `blobs_a2.py` do PR #37 do
   python-validity — o MSG4 pode ser específico do modelo.
