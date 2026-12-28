# Roadmap — driver 06cb:00a2

## Fase 0 — Reconhecimento ✅ (28/12/2026)
- [x] Identificar sensor e USB ID (`06cb:00a2`, Metallica MOH)
- [x] Confirmar ausência de suporte (fprintd: "No devices available")
- [x] Mapear endpoints (iguais aos da família 0090/VCSFW)
- [x] Levantar trabalho anterior (Validity90, vfs0090, MR !579, PR #37)

## Fase 1 — Prova de protocolo 🔄
- [x] Clonar referências em `refs/` (Validity90, libfprint-vfs0090, libfprint-tod-vfs0090)
- [ ] Estudar a spec do Validity90 e o driver vfs0090: comandos, init, TLS/pairing, captura
- [x] Escrever ferramenta mínima em Python (pyusb) no thinkpad: `tools/probe_init.py`
- [x] Comparar a resposta com a esperada para o 0090 → **hipótese VCSFW confirmada** em 28/12/2026 (MSG1 38B ✅, MSG2 68B ✅, MSG3 96B vs 84B, mesmo formato) — ver `docs/fase1-prova-de-protocolo.md`
- [ ] Testar sequência de init (blob do PR #37 como referência) e LED/eventos de toque (endpoints interrupt) — requer o dedo do Maxmilla

## Fase 2 — Captura de imagem
- [ ] Reproduzir o fluxo de scan do protótipo Validity90 adaptado ao 00a2
- [ ] Obter uma imagem crua da digital e decodificar o formato (dimensões, profundidade)
- [ ] Calibração básica e repetibilidade de captura

## Fase 3 — Driver libfprint
- [ ] Fork local do libfprint com o driver validity/vfs0090 + ID `06cb:00a2` e parâmetros do sensor
- [ ] Compilar no FreeBSD (meson/ninja) e testar com as ferramentas do fprintd
- [ ] Enroll + verify funcionando com o matching do libfprint (NBIS/sigfm)

## Fase 4 — Integração no thinkpad
- [ ] Snapshot antes de mexer em autenticação
- [ ] PAM: `pam_fprintd` no login/doas (sufficient, com fallback pra senha)
- [ ] Hyprlock desbloqueando com digital
- [ ] Serviço do fprintd no boot (rc.d/dbus)

## Fase 5 — Publicar
- [ ] Limpar o código, testes e documentação
- [ ] Repositório público do Maxmilla + writeup (PT/EN) — material de portfólio/UGC tech
- [ ] Propor o suporte upstream (libfprint MR / issue do 00a2)
