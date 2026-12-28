# Fase 3 — MATCH: filtro de Gabor destrava o matching (28/12/2026)

## O problema

Enroll completava, mas o verify sempre dava no-match com score
BZ3 0-5 (limiar 12), mesmo dedo, mesma posição. As imagens cruas
são digitais nítidas e o padrão bate visualmente — o NBIS é que
extrai minúcias inconsistentes das cristas grossas do 00a2.

Testes offline (`tools/match_test.c`, score entre cadastro e
leitura do mesmo dedo):

| tratamento | score |
|---|---|
| crua escala 2x/3x/4x, invertida, flip | 0 |
| CLAHE | 0 (e minúcias caem: 5/13) |
| **Gabor orientado** | **9-12** |

## A solução

Banco de filtros de Gabor orientados (12 orientações, período de
crista ~9px) implementado em C no driver (`gabor_112`), imagem
ampliada 2x. Protótipo em `tools/enhance_test.py`.

Resultado ao vivo: verify com **score 13 e 12, match duas vezes
seguidas** (28/12/2026 18:17). GUI mostra "OK! DEDO CADASTRADO".

Notas:
- Miniaturas da GUI mostram a captura crua (salva antes do
  Gabor); a imagem filtrada é abstrata.
- Sondas de diagnóstico antigas (identify/factory) disparavam
  comandos no meio da captura e quebravam o verify — removidas
  do caminho de ativação.
- Score ainda perto do limiar: margem a melhorar (parâmetros do
  Gabor, mais etapas de enroll, limiar).

## Próxima fase

Integração PAM: fprintd com o driver local, `pam_fprintd`
sufficient com fallback de senha, Hyprlock. Snapshot antes.
