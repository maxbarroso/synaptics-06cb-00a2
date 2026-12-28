# Roadmap — driver 06cb:00a2

## Fase 0 — Reconhecimento ✅ (28/12/2026)
- [x] Identificar sensor e USB ID (`06cb:00a2`, Metallica MOH)
- [x] Confirmar ausência de suporte (fprintd: "No devices available")
- [x] Mapear endpoints (iguais aos da família 0090/VCSFW)
- [x] Levantar trabalho anterior (Validity90, vfs0090, MR !579, PR #37)

## Fase 1 — Prova de protocolo ✅ (28/12/2026)
- [x] Sonda pyusb: MSG1/MSG2 idênticos ao 0090, MSG3 mesmo formato
- [x] Init completo MSG1–MSG6, sensor já pareado (byte `0x07`)
- Ver `docs/fase1-prova-de-protocolo.md` e `docs/fase1-init-completo.md`

## Fase 2 — Captura de imagem ✅ (28/12/2026)
- [x] Driver vfs0090 compilado no FreeBSD com o ID do 00a2, TLS ok
- [x] Calibração gerada dos factory bits (tipo `0x0199`): dedo fantasma resolvido
- [x] Imagem 112×112 baixada; enroll de 5 etapas completando
- Ver `docs/fase2-*.md`

## Fase 3 — Matching ✅ (28/12/2026)
- [x] Filtro de Gabor orientado no driver: score BZ3 0 → 12–13
- [x] Verify com MATCH repetido; GUI Night City Fingerprint
- Ver `docs/fase3-match-gabor.md`

## Fase 4 — Integração PAM ✅ (28/12/2026)
- [x] Snapshot antes de mexer em autenticação
- [x] Driver portado para o libfprint 1.94.10 do sistema
- [x] fprintd + polkit + cadastro oficial
- [x] `pam_fprintd` sufficient no login/TTY e no Hyprlock
- [x] Aviso visual + animação de scan na tela de bloqueio
- Ver `docs/fase4-pam.md`

## Fase 5 — Publicar 🔄
- [x] Repositório público com docs, ferramentas e driver
- [ ] Limpar patches (remover sondas/debug, DMI via kenv no código)
- [ ] Melhorar margem do score (parâmetros do Gabor, mais etapas)
- [ ] Mensagens da GUI em ordem no fluxo fprintd
- [ ] Writeup PT/EN — material de portfólio/UGC tech
- [ ] Propor suporte upstream (libfprint MR / issue do 00a2)
