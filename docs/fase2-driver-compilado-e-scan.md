# Fase 2/3 — Driver compilado, handshake TLS e primeiro scan (28/12/2026)

Atalho que funcionou: em vez de reimplementar a criptografia, compilar
o fork libfprint vfs0090 (1.90.1) no FreeBSD com o ID do 00a2 e ajustes
pontuais. Build no thinkpad: `~/fingerprint-driver/src/libfprint-vfs0090/build`
(meson + ninja, `-Ddrivers=vfs0090`, sem introspection/udev/doc).

## Patches aplicados sobre o vfs0090

1. **ID**: `{ .vid = 0x06cb, .pid = 0x00a2, .driver_data = FPI_DEVICE_ACTION_CAPTURE }`
   na `id_table`.
2. **API**: `fpi_ssm_next_state_delayed (ssm, delay, NULL)` (2 lugares) —
   o driver era de uma API anterior à do fork.
3. **DMI no FreeBSD**: `generate_main_seed` lê
   `/sys/class/dmi/id/product_name|product_serial` (Linux). Apontado para
   arquivos gerados de `kenv smbios.system.product|serial`
   (`~/fingerprint-driver/dmi/`, serial com chmod 600, fora do git).
   Solução definitiva: ler kenv/smbios no código com `#ifdef __FreeBSD__`.
4. **MSG3**: `rsp_length` 84 → `-1` (00a2 responde 96).
5. **MSG5**: removida a comparação com RSP5 fixa (`rsp = NULL`,
   `rsp_length = -1`; 00a2 responde 76 bytes).
6. **Ativação SEQ2**: `.weak_match = TRUE` (byte 2 = `0x03`, não `0x02`).
7. **Ativação MSG67**: `rsp_length` 84 → `-1`.
8. **meson.build**: pular `git submodule update` (arquivos do driver
   copiados manualmente para `libfprint/drivers/vfs0090/`).

## Resultado (examples/enroll, indicador direito)

- Driver reconhece `06cb:00a2 | Validity VFS0090`.
- Init completo + **handshake TLS concluído** (`TLS_HANDSHAKE_STATE_LAST
  completed successfully`, `INIT_STATE_LAST completed successfully`).
- Banco interno do sensor consultado: "Enrolled fingers found in the
  internal memory" (cadastros antigos do Windows).
- Ativação completa → `Waiting for finger...` →
  `Finger on sensor... Scan in progress... Fingerprint scan completed...`

Ou seja: **o leitor escaneia no FreeBSD**. Falta o cadastro guiado de
5 etapas com o dedo do Maxmilla e o teste de verify (MATCH).

## Interface gráfica

`tools/nightcity_fingerprint.py` — "NIGHT CITY // FINGERPRINT" (GTK4,
tema do freecyberpunkbsd), instalado no thinkpad com entrada
"Night City Fingerprint" no launcher. Envolve enroll/verify e mostra
as 5 etapas acendendo. Não existe GUI pronta para Hyprland/FreeBSD
(GNOME/KDE têm nas configurações, via fprintd).

## Próximos passos

1. Enroll de 5 etapas pela GUI + verify (MATCH/NO MATCH).
2. Avaliar imagem capturada (dimensões/qualidade) — a tabela MSG3 maior
   pode indicar matriz diferente da do 0090.
3. Integração: fprintd com esta libfprint, PAM/Hyprlock (snapshot antes).
4. Limpar patches (DMI via kenv no código, checks por modelo) e propor
   upstream.
