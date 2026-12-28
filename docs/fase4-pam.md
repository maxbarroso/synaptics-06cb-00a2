# Fase 4 — Integração PAM funcionando (28/12/2026)

## Caminho

1. Snapshot de retorno: BE `pam-fingerprint-2026-12-28` +
   snapshot recursivo `zroot@pam-fingerprint-2026-12-28`.
2. Driver portado do fork 1.90 para o **libfprint 1.94.10**
   (mesma versão do sistema): registro no meson, deps NSS/OpenSSL,
   `fpi_ssm_next_state_delayed` sem 3o argumento,
   `dev_class->features` (CAPTURE/VERIFY/IDENTIFY).
3. Instalado em `/usr/local/lib` (backup `.orig` da lib do sistema).
4. fprintd reconheceu o dispositivo; regra polkit para o grupo
   wheel em `/usr/local/etc/polkit-1/rules.d/49-fprintd.rules`;
   criado `/var/lib/fprint`.
5. Bug de enroll: `fpi_print_set_type(NBIS)` precisa rodar antes
   de cada `fpi_print_add_print`, senão o fprintd rejeita com
   "Driver provided incorrect print data".
6. Cadastro oficial via GUI Night City (fprintd-enroll) e
   `fprintd-list max` mostrando `right-index-finger`.
7. PAM: `pam_fprintd.so` sufficient antes do `pam_unix` em
   `/etc/pam.d/system` (backup `system.orig`) e
   `/etc/pam.d/hyprlock` criado. Senha sempre de reserva.
8. Hyprlock com aviso visual "ENCOSTA O DEDO NO LEITOR OU
   DIGITA A SENHA" (backup `hyprlock.conf.orig`).

## Resultado

Desbloqueio do Hyprlock com o dedo confirmado pelo Maxmilla em
28/12/2026. Login no TTY usa `/etc/pam.d/login`, que inclui
`system` — digital também vale lá (prompt do pam_fprintd no
console).

## Pendências

- Mensagens da GUI fora de ordem no fluxo fprintd (buffering).
- Score perto do limiar (12-13): margem a melhorar.
- Limpeza dos patches p/ upstream libfprint.
- `doas` nopass segue sendo o furo maior de segurança.
