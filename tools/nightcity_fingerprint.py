#!/usr/bin/env python3
"""NIGHT CITY // FINGERPRINT — cadastro grafico do leitor 06cb:00a2.

Envolve o exemplo enroll/verify do libfprint patchado e mostra as
etapas na tela, no tema Cyberpunk do freecyberpunkbsd.
"""
import subprocess
import threading

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib

BUILD = "/home/max/fingerprint-driver/src/libfprint-vfs0090/build/examples"
TOTAL_STAGES = 5

CSS = b"""
window { background: #0a0a0f; }
label { color: #e8e8f0; font-family: Rajdhani, sans-serif; }
.title { color: #fcee0a; font-size: 26px; font-weight: bold; letter-spacing: 2px; }
.subtitle { color: #00f0ff; font-size: 13px; letter-spacing: 1px; }
.status { font-size: 17px; }
.stage { background: #1a1a26; border: 1px solid #00f0ff; min-width: 52px; min-height: 18px; }
.stage-done { background: #fcee0a; border: 1px solid #fcee0a; }
button { background: #14141f; color: #fcee0a; border: 1px solid #fcee0a;
         font-family: Rajdhani, sans-serif; font-size: 16px; font-weight: bold;
         padding: 10px 22px; border-radius: 0; }
button:hover { background: #fcee0a; color: #0a0a0f; }
button:disabled { color: #55556a; border-color: #33334a; background: #101018; }
.log { color: #8a8aa3; font-family: "JetBrains Mono", monospace; font-size: 11px; }
.big { font-size: 34px; font-weight: bold; letter-spacing: 1px; }
.big-wait { color: #00f0ff; }
.big-lift { color: #fcee0a; }
.big-ok { color: #39ff6a; }
.big-err { color: #ff003c; }
"""


class FingerprintApp(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="nightcity.fingerprint")
        self.stages_done = 0
        self.proc = None

    def do_activate(self):
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_display(
            self.get_display() if hasattr(self, "get_display") else
            Gtk.Window().get_display(),
            provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        win = Gtk.ApplicationWindow(application=self, title="Night City // Fingerprint")
        win.set_default_size(560, 430)

        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        box.set_margin_top(28); box.set_margin_bottom(28)
        box.set_margin_start(32); box.set_margin_end(32)
        win.set_child(box)

        title = Gtk.Label(label="NIGHT CITY // FINGERPRINT")
        title.add_css_class("title"); title.set_xalign(0)
        box.append(title)

        sub = Gtk.Label(label="SYNAPTICS 06CB:00A2 · DRIVER VFS0090 PATCHADO · FREEBSD")
        sub.add_css_class("subtitle"); sub.set_xalign(0)
        box.append(sub)

        self.big = Gtk.Label(label="PRONTO")
        self.big.add_css_class("big"); self.big.set_xalign(0)
        box.append(self.big)

        self.status = Gtk.Label(
            label="Pronto. O cadastro pede o indicador direito 5 vezes.")
        self.status.add_css_class("status"); self.status.set_xalign(0)
        self.status.set_wrap(True)
        box.append(self.status)

        stages = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.stage_boxes = []
        for _ in range(TOTAL_STAGES):
            b = Gtk.Box()
            b.add_css_class("stage")
            stages.append(b)
            self.stage_boxes.append(b)
        box.append(stages)

        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        self.btn_enroll = Gtk.Button(label="CADASTRAR DEDO")
        self.btn_enroll.connect("clicked", lambda *_: self.start("enroll"))
        buttons.append(self.btn_enroll)
        self.btn_verify = Gtk.Button(label="TESTAR LEITURA")
        self.btn_verify.connect("clicked", lambda *_: self.start("verify"))
        buttons.append(self.btn_verify)
        box.append(buttons)

        self.log = Gtk.Label(label="")
        self.log.add_css_class("log"); self.log.set_xalign(0)
        self.log.set_wrap(True)
        box.append(self.log)

        win.present()

    def set_status(self, text):
        GLib.idle_add(self.status.set_label, text)

    def set_big(self, text, cls="big-wait"):
        def _set():
            for c in ("big-wait", "big-lift", "big-ok", "big-err"):
                self.big.remove_css_class(c)
            self.big.add_css_class(cls)
            self.big.set_label(text)
        GLib.idle_add(_set)

    def add_log(self, line):
        def _add():
            lines = (self.log.get_label() + "\n" + line).strip().split("\n")
            self.log.set_label("\n".join(lines[-6:]))
        GLib.idle_add(_add)

    def mark_stage(self, done):
        def _mark():
            for i, b in enumerate(self.stage_boxes):
                if i < done:
                    b.add_css_class("stage-done")
        GLib.idle_add(_mark)

    def start(self, mode):
        self.stages_done = 0
        for b in self.stage_boxes:
            b.remove_css_class("stage-done")
        self.btn_enroll.set_sensitive(False)
        self.btn_verify.set_sensitive(False)
        self.set_status("Abrindo o sensor..." if mode == "enroll"
                        else "Abrindo o sensor para testar...")
        threading.Thread(target=self.run_mode, args=(mode,), daemon=True).start()

    def run_mode(self, mode):
        try:
            self.proc = subprocess.Popen(
                ["doas", "stdbuf", "-oL", "-eL", f"{BUILD}/{mode}"],
                stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True, bufsize=1)
            # dedo 6 = indicador direito; verify tambem responde "n" ao repetir
            self.proc.stdin.write("\n6\n" if mode == "enroll" else "6\nn\n")
            self.proc.stdin.flush()
            for line in self.proc.stdout:
                line = line.strip()
                if not line or "DEBUG" in line or "WARNING" in line:
                    continue
                self.add_log(line)
                if "Scan your finger now" in line:
                    self.set_big("ENCOSTA O DEDO", "big-wait")
                    self.set_status("Indicador direito, bem no centro do leitor. "
                                    "Segura ate o aviso mudar.")
                elif "stage" in line and "passed" in line:
                    self.stages_done += 1
                    self.mark_stage(self.stages_done)
                    if self.stages_done < TOTAL_STAGES:
                        self.set_big("LEVANTA O DEDO", "big-lift")
                        self.set_status(
                            f"Etapa {self.stages_done} de {TOTAL_STAGES} ok! "
                            "Levanta o dedo... e encosta de novo, variando o angulo.")
                        GLib.timeout_add_seconds(
                            2, lambda: self.set_big("ENCOSTA DE NOVO", "big-wait"))
                elif "failed with error" in line:
                    self.set_big("LEVANTA E TENTA DE NOVO", "big-err")
                    self.set_status("Essa leitura falhou. Levanta o dedo e "
                                    "encosta de novo, bem no centro do leitor.")
                elif "successfully enrolled" in line.lower() or \
                        "enroll complete" in line.lower():
                    self.mark_stage(TOTAL_STAGES)
                    self.set_status("Cadastro completo. Teu dedo agora "
                                    "abre o thinkpad.")
                elif line == "MATCH!":
                    self.set_big("MATCH!", "big-ok")
                    self.set_status("O sensor reconheceu teu dedo.")
                elif line == "NO MATCH!":
                    self.set_big("NAO RECONHECEU", "big-err")
                    self.set_status("Levanta o dedo e tenta de novo, dedo no centro.")
                elif "Time to verify" in line:
                    self.set_big("ENCOSTA O DEDO", "big-wait")
                    self.set_status("Indicador direito, bem no centro do leitor.")
            self.proc.wait()
            if mode == "enroll" and self.stages_done >= TOTAL_STAGES:
                self.set_big("CADASTRO COMPLETO", "big-ok")
                self.set_status("Teu dedo agora abre o thinkpad. Testa em TESTAR LEITURA.")
            elif self.proc.returncode not in (0, None) and self.stages_done == 0:
                self.set_status("Algo falhou antes da leitura. Olha o log abaixo.")
        except Exception as e:  # noqa: BLE001
            self.set_status(f"Erro ao rodar: {e}")
        finally:
            GLib.idle_add(self.btn_enroll.set_sensitive, True)
            GLib.idle_add(self.btn_verify.set_sensitive, True)


if __name__ == "__main__":
    FingerprintApp().run()
