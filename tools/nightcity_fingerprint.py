#!/usr/bin/env python3
"""NIGHT CITY // FINGERPRINT — cadastro grafico do leitor 06cb:00a2.

Banco local de usuarios/dedos, ponta de dedo animada, imagem do scan
revelada de cima para baixo em magenta no tema Cyberpunk.
"""
import json
import math
import os
import re
import subprocess
import threading

import gi
gi.require_version("Gtk", "4.0")
from gi.repository import Gtk, GLib, GdkPixbuf, Gdk

BUILD = "/home/max/fingerprint-driver/src/libfprint-vfs0090/build/examples"
DATA_DIR = os.path.expanduser("~/.local/share/nightcity-fingerprint")
DB_FILE = os.path.join(DATA_DIR, "users.json")
TOTAL_STAGES = 5

FPRINTD_FINGERS = [
    "left-thumb", "left-index-finger", "left-middle-finger",
    "left-ring-finger", "left-little-finger", "right-thumb",
    "right-index-finger", "right-middle-finger", "right-ring-finger",
    "right-little-finger",
]
FINGERS = [
    (0, "Polegar esquerdo"), (1, "Indicador esquerdo"),
    (2, "Medio esquerdo"), (3, "Anelar esquerdo"), (4, "Minimo esquerdo"),
    (5, "Polegar direito"), (6, "Indicador direito"),
    (7, "Medio direito"), (8, "Anelar direito"), (9, "Minimo direito"),
]

CSS = b"""
window { background-color: #0a0a0f;
         background-image: url("file:///home/max/fingerprint-driver/tools/hand_wide.jpg");
         background-size: cover; background-position: center; }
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
entry, dropdown { background: #14141f; color: #e8e8f0; border: 1px solid #00f0ff;
                  font-family: Rajdhani, sans-serif; font-size: 15px; }
.log { color: #8a8aa3; font-family: "JetBrains Mono", monospace; font-size: 11px; }
.big { font-size: 34px; font-weight: bold; letter-spacing: 1px; }
.big-wait { color: #00f0ff; }
.big-lift { color: #fcee0a; }
.big-ok { color: #39ff6a; }
.big-err { color: #ff003c; }
.db { color: #ff2ea6; font-size: 14px; }
"""

COLORS = {
    "idle": (0.35, 0.35, 0.45),
    "wait": (0.0, 0.94, 1.0),
    "scanning": (0.99, 0.93, 0.04),
    "ok": (0.22, 1.0, 0.42),
    "err": (1.0, 0.0, 0.24),
}
MAGENTA = (1.0, 0.18, 0.65)


def load_db():
    try:
        with open(DB_FILE) as f:
            return json.load(f)
    except Exception:
        return {"users": {}}


def save_db(db):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(DB_FILE, "w") as f:
        json.dump(db, f, indent=2, ensure_ascii=False)


def profile_dir(user, finger_idx):
    slug = re.sub(r"[^a-z0-9]+", "-", user.lower()).strip("-") or "usuario"
    path = os.path.join(DATA_DIR, "profiles", f"{slug}-{finger_idx}")
    os.makedirs(path, exist_ok=True)
    return path


class FingerprintApp(Gtk.Application):
    def __init__(self):
        super().__init__(application_id="nightcity.fingerprint")
        self.stages_done = 0
        self.proc = None
        self.scan_state = "idle"
        self.scan_phase = 0.0
        self.capture = None        # (w, h, bytes) da ultima imagem
        self.reveal = 0.0          # 0..1 revelacao de cima para baixo
        self.show_check = False
        self.zoom = 0.0  # 0=mao aberta (tela inicial), 1=ponta do dedo
        self.db = load_db()
        try:
            self.hand_pixbuf = GdkPixbuf.Pixbuf.new_from_file(
                "/home/max/fingerprint-driver/tools/hand_wide.jpg")
        except Exception:
            self.hand_pixbuf = None

    # ---------- janela ----------
    def do_activate(self):
        provider = Gtk.CssProvider()
        provider.load_from_data(CSS)
        Gtk.StyleContext.add_provider_for_display(
            Gtk.Window().get_display(), provider,
            Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

        win = Gtk.ApplicationWindow(application=self,
                                    title="Night City // Fingerprint")
        win.set_default_size(620, 760)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_margin_top(14); box.set_margin_bottom(14)
        box.set_margin_start(32); box.set_margin_end(32)
        win.set_child(box)

        title = Gtk.Label(label="NIGHT CITY // FINGERPRINT")
        title.add_css_class("title"); title.set_xalign(0)
        box.append(title)
        sub = Gtk.Label(label="SYNAPTICS 06CB:00A2 · DRIVER VFS0090 PATCHADO · FREEBSD")
        sub.add_css_class("subtitle"); sub.set_xalign(0)
        box.append(sub)

        # banco de usuarios/dedos
        db_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.user_entry = Gtk.Entry()
        self.user_entry.set_placeholder_text("Nome do usuario")
        self.user_entry.set_text("max")
        db_row.append(self.user_entry)
        self.finger_drop = Gtk.DropDown.new_from_strings(
            [name for _, name in FINGERS])
        self.finger_drop.set_selected(6)
        db_row.append(self.finger_drop)
        box.append(db_row)
        self.db_label = Gtk.Label(label="")
        self.db_label.add_css_class("db"); self.db_label.set_xalign(0)
        self.db_label.set_wrap(True)
        box.append(self.db_label)
        self.refresh_db_label()

        self.drawing = Gtk.DrawingArea()
        self.drawing.set_content_width(260)
        self.drawing.set_content_height(210)
        self.drawing.set_halign(Gtk.Align.CENTER)
        self.drawing.set_draw_func(self.draw_scene)
        box.append(self.drawing)
        GLib.timeout_add(40, self.tick_animation)

        self.big = Gtk.Label(label="PRONTO")
        self.big.add_css_class("big"); self.big.set_xalign(0.5)
        box.append(self.big)
        self.status = Gtk.Label(
            label="Escolhe usuario e dedo, depois CADASTRAR ou TESTAR.")
        self.status.add_css_class("status"); self.status.set_xalign(0.5)
        self.status.set_wrap(True)
        box.append(self.status)

        stages = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        stages.set_halign(Gtk.Align.CENTER)
        self.stage_boxes = []
        for _ in range(TOTAL_STAGES):
            b = Gtk.Box(); b.add_css_class("stage")
            stages.append(b); self.stage_boxes.append(b)
        box.append(stages)

        buttons = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
        buttons.set_halign(Gtk.Align.CENTER)
        self.btn_enroll = Gtk.Button(label="CADASTRAR DEDO")
        self.btn_enroll.connect("clicked", lambda *_: self.start("enroll"))
        buttons.append(self.btn_enroll)
        self.btn_verify = Gtk.Button(label="TESTAR LEITURA")
        self.btn_verify.connect("clicked", lambda *_: self.start("verify"))
        buttons.append(self.btn_verify)
        box.append(buttons)

        self.thumbs = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        self.thumbs.set_halign(Gtk.Align.CENTER)
        self.thumb_pics = []
        for _ in range(6):
            pic = Gtk.Picture()
            pic.set_size_request(72, 72)
            pic.set_content_fit(Gtk.ContentFit.COVER)
            self.thumbs.append(pic)
            self.thumb_pics.append(pic)
        box.append(self.thumbs)

        self.log = Gtk.Label(label="")
        self.log.add_css_class("log"); self.log.set_xalign(0)
        self.log.set_wrap(True)
        box.append(self.log)
        win.present()

    def refresh_db_label(self):
        parts = []
        for user, fingers in self.db.get("users", {}).items():
            names = [FINGERS[int(i)][1] for i in fingers]
            parts.append(f"{user}: {', '.join(names)}")
        self.db_label.set_label(
            "CADASTRADOS · " + " | ".join(parts) if parts
            else "Nenhum dedo cadastrado ainda.")

    def current_profile(self):
        user = self.user_entry.get_text().strip() or "max"
        finger_idx = FINGERS[self.finger_drop.get_selected()][0]
        return user, finger_idx

    # ---------- desenho ----------
    def tick_animation(self):
        changed = False
        if self.scan_state in ("wait", "scanning"):
            self.scan_phase = (self.scan_phase + 0.035) % 1.0
            changed = True
        if 0.0 < self.zoom < 1.0:
            self.zoom = min(1.0, self.zoom + 0.022)
            changed = True
        if self.capture and self.reveal < 1.0:
            self.reveal = min(1.0, self.reveal + 0.045)
            changed = True
        if changed:
            self.drawing.queue_draw()
        return True

    def set_scan_state(self, state, check=False):
        def _set():
            self.scan_state = state
            self.show_check = check
            self.drawing.queue_draw()
        GLib.idle_add(_set)

    def finger_path(self, cr, cx, top, w, h):
        """Silhueta da ponta de um dedo indicador, afunilada."""
        cr.new_path()
        cr.move_to(cx - w * 0.42, top + h)
        cr.curve_to(cx - w * 0.52, top + h * 0.55,
                    cx - w * 0.50, top + h * 0.28,
                    cx - w * 0.38, top + h * 0.10)
        cr.curve_to(cx - w * 0.24, top - h * 0.02,
                    cx + w * 0.24, top - h * 0.02,
                    cx + w * 0.38, top + h * 0.10)
        cr.curve_to(cx + w * 0.50, top + h * 0.28,
                    cx + w * 0.52, top + h * 0.55,
                    cx + w * 0.42, top + h)
        cr.close_path()

    def draw_scene(self, area, cr, width, height):
        cx = width / 2
        r, g, b = COLORS[self.scan_state]
        if self.zoom == 0.0:
            return
        if self.zoom < 1.0:
            self.draw_hand_zoom(cr, width, height)
            return
        # dedo vetorial ampliado
        self.draw_hand_zoom(cr, width, height)
        # linha de varredura sobre o dedo da foto
        if self.scan_state in ("wait", "scanning"):
            y = 14 + self.scan_phase * (height - 28)
            cr.set_source_rgba(r, g, b, 0.95)
            cr.set_line_width(2.5)
            cr.move_to(24, y); cr.line_to(width - 24, y)
            cr.stroke()
            cr.set_source_rgba(r, g, b, 0.16)
            cr.rectangle(24, y - 16, width - 48, 16)
            cr.fill()
        # check gigante
        if self.show_check:
            cr.set_source_rgba(0.22, 1.0, 0.42, 0.95)
            cr.set_line_width(17)
            cr.set_line_cap(1)
            cr.set_line_join(1)
            cr.move_to(cx - 52, 160)
            cr.line_to(cx - 14, 202)
            cr.line_to(cx + 58, 106)
            cr.stroke()

    # posicoes dos dedos na mao aberta (x, largura, altura), palma embaixo
    HAND_FINGERS = [
        (0.16, 30, 95),    # minimo
        (0.34, 34, 140),   # anelar
        (0.52, 36, 155),   # medio
        (0.70, 34, 135),   # indicador
        (0.90, 32, 85),    # polegar
    ]
    # indice libfprint -> posicao na mao (0-4 da esquerda p/ direita)
    FINGER_POS = {4: 0, 3: 1, 2: 2, 1: 3, 0: 4,
                  9: 0, 8: 1, 7: 2, 6: 3, 5: 4}

    # ponta de cada dedo na imagem de referencia (fracao x, y)
    REF_FINGERTIPS = {
        0: (0.445, 0.505), 5: (0.445, 0.505),   # polegar
        1: (0.482, 0.375), 6: (0.482, 0.375),   # indicador
        2: (0.505, 0.360), 7: (0.505, 0.360),   # medio
        3: (0.528, 0.375), 8: (0.528, 0.375),   # anelar
        4: (0.550, 0.425), 9: (0.550, 0.425),   # minimo
    }

    def draw_hand_zoom(self, cr, width, height):
        """Imagem de referencia com zoom suave ate a ponta do dedo."""
        if not self.hand_pixbuf:
            self.draw_vector_hand_zoom(cr, width, height)
            return
        _, finger_idx = self.current_profile()
        tx, ty = self.REF_FINGERTIPS.get(finger_idx, (0.455, 0.335))
        t = self.zoom
        ease = t * t * (3 - 2 * t)
        iw = self.hand_pixbuf.get_width()
        ih = self.hand_pixbuf.get_height()
        # escala base: cobre a area; zoom multiplica
        base = max(width / iw, height / ih)
        scale = base * (1 + ease * 5.0)
        # centro do recorte migra do centro da imagem p/ a ponta do dedo
        cx_img = iw * (0.5 + (tx - 0.5) * ease)
        cy_img = ih * (0.5 + (ty - 0.5) * ease)
        cr.save()
        cr.translate(width / 2 - cx_img * scale,
                     height / 2 - cy_img * scale)
        cr.scale(scale, scale)
        Gdk.cairo_set_source_pixbuf(cr, self.hand_pixbuf, 0, 0)
        cr.paint()
        cr.restore()

    def draw_hand(self, cr, width, height, highlight):
        palm_top = height * 0.62
        # palma
        cr.set_source_rgba(0.0, 0.94, 1.0, 0.10)
        cr.move_to(width * 0.10, height * 0.98)
        cr.line_to(width * 0.10, palm_top)
        cr.line_to(width * 0.84, palm_top)
        cr.line_to(width * 0.84, height * 0.98)
        cr.close_path()
        cr.fill_preserve()
        cr.set_source_rgba(0.0, 0.94, 1.0, 0.85)
        cr.set_line_width(2.5)
        cr.stroke()
        # dedos
        for i, (fx, fw, fh) in enumerate(self.HAND_FINGERS):
            cx = width * fx
            top = palm_top - fh
            if i == 4:  # polegar inclinado
                cr.save()
                cr.translate(cx, palm_top)
                cr.rotate(0.7)
                cr.translate(-cx, -palm_top)
            self.finger_path(cr, cx, top, fw, fh + 30)
            if i == highlight:
                cr.set_source_rgba(0.99, 0.93, 0.04, 0.28)
                cr.fill_preserve()
                cr.set_source_rgba(0.99, 0.93, 0.04, 1.0)
                cr.set_line_width(3.5)
            else:
                cr.set_source_rgba(0.0, 0.94, 1.0, 0.10)
                cr.fill_preserve()
                cr.set_source_rgba(0.0, 0.94, 1.0, 0.85)
                cr.set_line_width(2.5)
            cr.stroke()
            if i == 4:
                cr.restore()


    # dedos vetoriais: (base_x, base_y, angulo, comprimento, largura)
    VECTOR_FINGERS = {
        5: (0.30, 0.72, -0.85, 0.34, 0.085),   # polegar direito
        6: (0.42, 0.52, -0.06, 0.40, 0.070),   # indicador direito
        7: (0.52, 0.50, 0.02, 0.44, 0.072),    # medio direito
        8: (0.62, 0.52, 0.10, 0.40, 0.068),    # anelar direito
        9: (0.71, 0.56, 0.22, 0.30, 0.060),    # minimo direito
        0: (0.70, 0.72, 0.85, 0.34, 0.085),
        1: (0.58, 0.52, 0.06, 0.40, 0.070),
        2: (0.48, 0.50, -0.02, 0.44, 0.072),
        3: (0.38, 0.52, -0.10, 0.40, 0.068),
        4: (0.29, 0.56, -0.22, 0.30, 0.060),
    }

    def draw_vector_hand_zoom(self, cr, width, height):
        _, finger_idx = self.current_profile()
        t = self.zoom
        ease = t * t * (3 - 2 * t)
        bx, by, ang, length, fw = self.VECTOR_FINGERS.get(
            finger_idx, self.VECTOR_FINGERS[6])
        # ponta do dedo escolhido
        tip_x = width * (bx + math.sin(ang) * length)
        tip_y = height * (by - math.cos(ang) * length)
        scale = 1 + ease * 3.2
        cr.save()
        cr.translate(width / 2, height / 2)
        cr.scale(scale, scale)
        cr.translate(-(width / 2 + (tip_x - width / 2) * ease),
                     -(height / 2 + (tip_y - height / 2) * ease))
        self.draw_vector_hand(cr, width, height, finger_idx)
        cr.restore()

    def draw_vector_hand(self, cr, width, height, highlight):
        cyan = (0.0, 0.95, 1.0)
        yellow = (0.99, 0.93, 0.04)
        # fundo circuito
        cr.set_source_rgba(*cyan, 0.16)
        cr.set_line_width(1.2)
        for i in range(7):
            y = height * (0.08 + i * 0.14)
            cr.move_to(0, y); cr.line_to(width * 0.22, y)
            cr.line_to(width * 0.30, y + 14); cr.line_to(width * 0.42, y + 14)
            cr.stroke()
            cr.arc(width * 0.42, y + 14, 3, 0, 2 * math.pi); cr.fill()
            cr.move_to(width, y); cr.line_to(width * 0.78, y)
            cr.line_to(width * 0.70, y + 14); cr.line_to(width * 0.58, y + 14)
            cr.stroke()
            cr.arc(width * 0.58, y + 14, 3, 0, 2 * math.pi); cr.fill()
        # anel tech atras da mao
        cr.set_source_rgba(*cyan, 0.35)
        cr.set_line_width(2)
        cr.arc(width / 2, height * 0.52, width * 0.40, 0, 2 * math.pi)
        cr.stroke()
        cr.set_source_rgba(*cyan, 0.18)
        cr.arc(width / 2, height * 0.52, width * 0.45, 0, 2 * math.pi)
        cr.stroke()
        # palma estilo carimbo
        cr.set_source_rgba(*cyan, 0.92)
        cr.move_to(width * 0.34, height * 0.96)
        cr.curve_to(width * 0.30, height * 0.78, width * 0.32, height * 0.62,
                    width * 0.38, height * 0.52)
        cr.curve_to(width * 0.46, height * 0.46, width * 0.62, height * 0.46,
                    width * 0.70, height * 0.54)
        cr.curve_to(width * 0.76, height * 0.64, width * 0.74, height * 0.82,
                    width * 0.68, height * 0.96)
        cr.close_path()
        cr.fill()
        # dedos segmentados
        right = highlight >= 5
        finger_ids = [5, 6, 7, 8, 9] if right else [0, 1, 2, 3, 4]
        for fid in finger_ids:
            bx, by, ang, length, fw = self.VECTOR_FINGERS[fid]
            color = yellow if fid == highlight else cyan
            cr.save()
            cr.translate(width * bx, height * by)
            cr.rotate(ang)
            w = width * fw
            seg_len = height * length / 3
            for seg in range(3):
                y0 = -seg_len * (seg + 1)
                taper = 1 - seg * 0.13
                sw = w * taper
                cr.set_source_rgba(*color, 0.95)
                cr.move_to(-sw / 2, y0 + seg_len - 4)
                cr.line_to(-sw / 2, y0 + sw / 2)
                cr.arc(0, y0 + sw / 2, sw / 2, math.pi, 0)
                cr.line_to(sw / 2, y0 + seg_len - 4)
                cr.close_path()
                cr.fill()
            cr.restore()

    def draw_ridges(self, cr, cx, ftop, fw, fh, color):
        """Simulacao de impressao digital: verticilo com nucleo
        deslocado, cristas deformadas e quebras naturais."""
        r, g, b = color
        core_x, core_y = cx - 8, ftop + 118
        for i in range(13):
            base = 9 + i * 9.5
            alpha = 0.92 - i * 0.045
            if self.scan_state == "scanning":
                alpha = 1.0 if self.scan_phase * 1.25 >= i / 13 else 0.20
            cr.set_source_rgba(r, g, b, max(alpha, 0.12))
            cr.set_line_width(3.6)
            # cada crista: curva fechada deformada, com uma quebra
            gap_at = (i * 1.7) % (2 * math.pi)
            steps = 90
            started = False
            for k in range(steps + 1):
                t = k / steps * 2 * math.pi
                # deformacao organica da crista
                deform = (1 + 0.16 * math.sin(t + i * 0.55)
                          + 0.07 * math.sin(3 * t + i))
                # alonga para baixo, como digital real
                x = core_x + base * deform * math.cos(t) * 0.92
                y = core_y + base * deform * math.sin(t) * 1.28
                # quebra natural da crista
                d = abs((t - gap_at + math.pi) % (2 * math.pi) - math.pi)
                if d < 0.16 and i % 3 == 0:
                    started = False
                    continue
                if not started:
                    cr.move_to(x, y)
                    started = True
                else:
                    cr.line_to(x, y)
            cr.stroke()
        # delta inferior
        cr.set_source_rgba(r, g, b, 0.75)
        cr.set_line_width(3.2)
        for i in range(4):
            y = ftop + 218 + i * 13
            cr.move_to(cx - fw * 0.34, y + 14)
            cr.curve_to(cx - fw * 0.10, y - 8, cx + fw * 0.10, y - 8,
                        cx + fw * 0.34, y + 14)
            cr.stroke()

    def draw_capture(self, cr, cx, ftop, fw, fh):
        """Imagem do scan: branco some, preto vira magenta, revela
        de cima para baixo."""
        w, h, data = self.capture
        reveal_h = fh * self.reveal
        cell_w = fw / w
        cell_h = fh / h
        mr, mg, mb = MAGENTA
        for y in range(h):
            py = ftop + y * cell_h
            if py > ftop + reveal_h:
                break
            for x in range(w):
                v = data[y * w + x]
                alpha = (255 - v) / 255.0
                if alpha < 0.25:
                    continue
                cr.set_source_rgba(mr, mg, mb, alpha)
                cr.rectangle(cx - fw / 2 + x * cell_w, py,
                             cell_w + 0.6, cell_h + 0.6)
                cr.fill()
        # borda da varredura na frente da revelacao
        if self.reveal < 1.0:
            y = ftop + reveal_h
            cr.set_source_rgba(mr, mg, mb, 0.95)
            cr.set_line_width(2.5)
            cr.move_to(cx - fw / 2, y); cr.line_to(cx + fw / 2, y)
            cr.stroke()

    def load_capture(self, path):
        try:
            raw = open(path, "rb").read()
            parts = raw.split(None, 4)
            w, h = int(parts[1]), int(parts[2])
            data = parts[4][:w * h]
            if len(data) == w * h:
                def _set():
                    self.capture = (w, h, data)
                    self.reveal = 0.0
                    self.drawing.queue_draw()
                GLib.idle_add(_set)
        except Exception:
            pass

    # ---------- texto / estado ----------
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
            self.log.set_label("\n".join(lines[-5:]))
        GLib.idle_add(_add)

    def mark_stage(self, done):
        def _mark():
            for i, bx in enumerate(self.stage_boxes):
                if i < done:
                    bx.add_css_class("stage-done")
        GLib.idle_add(_mark)

    def refresh_thumbs(self):
        def _refresh():
            import glob
            files = sorted(glob.glob("/tmp/nightcity-scan-*.pgm"))[-6:]
            for i, pic in enumerate(self.thumb_pics):
                if i < len(files):
                    try:
                        from gi.repository import GdkPixbuf
                        pb = GdkPixbuf.Pixbuf.new_from_file_at_size(
                            files[i], 72, 72)
                        pic.set_pixbuf(pb)
                    except Exception:
                        pic.set_filename(files[i])
                else:
                    pic.set_filename(None)
        GLib.idle_add(_refresh)

    # ---------- execucao ----------
    def start(self, mode):
        user, finger_idx = self.current_profile()
        if mode == "verify" and str(finger_idx) not in \
                self.db.get("users", {}).get(user, {}):
            self.set_big("SEM CADASTRO", "big-err")
            self.set_status(f"{user} nao tem {FINGERS[finger_idx][1]} "
                            "cadastrado. Cadastra primeiro.")
            return
        self.stages_done = 0
        self.capture = None
        self.zoom = 0.01
        for bx in self.stage_boxes:
            bx.remove_css_class("stage-done")
        self.btn_enroll.set_sensitive(False)
        self.btn_verify.set_sensitive(False)
        self.set_scan_state("wait")
        self.set_big("ENCOSTA O DEDO", "big-wait")
        self.set_status(f"{FINGERS[finger_idx][1]} de {user}, bem no centro do leitor.")
        threading.Thread(target=self.run_mode,
                         args=(mode, user, finger_idx), daemon=True).start()

    def run_mode(self, mode, user, finger_idx):
        import glob, os
        files = glob.glob("/tmp/nightcity-scan-*.pgm")
        if files:
            subprocess.run(["doas", "rm", "-f"] + files)
        self.refresh_thumbs()
        workdir = profile_dir(user, finger_idx)
        cmd = (["stdbuf", "-oL", "-eL", "fprintd-enroll",
                "-f", FPRINTD_FINGERS[finger_idx], user]
               if mode == "enroll" else
               ["stdbuf", "-oL", "-eL", "fprintd-verify",
                "-f", FPRINTD_FINGERS[finger_idx], user])
        try:
            self.proc = subprocess.Popen(
                cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT, text=True, bufsize=1,
                cwd=workdir)
            logf = open("/tmp/nightcity-run.log", "a")
            for line in self.proc.stdout:
                logf.write(line); logf.flush()
                line = line.strip()
                if not line:
                    continue
                if "Enrolling" in line or "Verify" in line and "finger" in line:
                    self.set_scan_state("wait")
                    self.set_big("ENCOSTA O DEDO", "big-wait")
                    self.set_status(f"{FINGERS[finger_idx][1]} de {user}, "
                                    "bem no centro do leitor.")
                    continue
                if "enroll-stage-passed" in line:
                    self.stages_done += 1
                    self.mark_stage(self.stages_done)
                    self.refresh_thumbs()
                    self.set_scan_state("ok", check=True)
                    self.set_big(f"ETAPA {self.stages_done} DE 5 OK!", "big-ok")
                    self.set_status("Levanta o dedo... e encosta de novo, "
                                    "variando o angulo.")
                    continue
                if "enroll-completed" in line:
                    self.stages_done = TOTAL_STAGES
                    self.mark_stage(TOTAL_STAGES)
                    self.refresh_thumbs()
                    continue
                if "verify-match" in line:
                    self.refresh_thumbs()
                    self.set_scan_state("ok", check=True)
                    self.set_big("OK! DEDO CADASTRADO", "big-ok")
                    self.set_status("Leitura aprovada pelo fprintd.")
                    continue
                if "verify-no-match" in line:
                    self.refresh_thumbs()
                    self.set_scan_state("err")
                    self.set_big("DEDO NAO CADASTRADO", "big-err")
                    self.set_status("Essa leitura nao bate com o cadastro.")
                    continue
                if "Finger on sensor" in line:
                    self.capture = None
                    self.set_scan_state("scanning")
                    self.set_big("ESCANEANDO...", "big-lift")
                    self.set_status("Segura o dedo firme no leitor...")
                    continue
                if "Fingerprint scan completed" in line:
                    self.set_scan_state("ok", check=True)
                    self.set_big("LEVANTA O DEDO", "big-ok")
                    self.set_status("Leitura terminada. Levanta o dedo "
                                    "e aguarda a confirmacao da etapa.")
                    continue
                if "Fingerprint scan success" in line:
                    self.set_scan_state("ok", check=True)
                    continue
                if "Failed to verify" in line or                         "Finger not matched" in line:
                    self.set_scan_state("err")
                    self.set_big("DEDO NAO CADASTRADO", "big-err")
                    self.set_status("Essa leitura nao bate com o cadastro. "
                                    "O dedo no leitor e o "
                                    f"{FINGERS[finger_idx][1].lower()} "
                                    f"cadastrado de {user}? Confere o dedo "
                                    "e tenta de novo, bem no centro.")
                    continue
                if "Verified finger" in line:
                    self.add_log(line.split("DEBUG:")[-1].strip())
                    self.refresh_thumbs()
                    if "no-match" not in line and "match" in line:
                        self.set_scan_state("ok", check=True)
                        self.set_big("OK! DEDO CADASTRADO", "big-ok")
                        self.set_status(
                            "Leitura aprovada: esse e o "
                            f"{FINGERS[finger_idx][1].lower()} "
                            f"cadastrado de {user}.")
                    if "no-match" in line:
                        self.set_scan_state("err")
                        self.set_big("DEDO NAO CADASTRADO", "big-err")
                        self.set_status(
                            "Essa leitura nao bate com o cadastro. O dedo "
                            "no leitor e o "
                            f"{FINGERS[finger_idx][1].lower()} cadastrado "
                            f"de {user}? Confere o dedo e tenta de novo, "
                            "bem no centro.")
                    continue
                if "DEBUG" in line or "WARNING" in line or \
                        "LIBUSB" in line:
                    continue
                self.add_log(line)
                if "Scan your finger now" in line or \
                        "Time to verify" in line:
                    self.set_scan_state("wait")
                    self.set_big("ENCOSTA O DEDO", "big-wait")
                    self.set_status(f"{FINGERS[finger_idx][1]} de {user}, "
                                    "bem no centro do leitor.")
                elif "stage" in line and "passed" in line:
                    self.stages_done += 1
                    self.mark_stage(self.stages_done)
                    self.refresh_thumbs()
                    if self.stages_done < TOTAL_STAGES:
                        self.set_scan_state("ok", check=True)
                        self.set_big(
                            f"ETAPA {self.stages_done} DE {TOTAL_STAGES} OK!",
                            "big-ok")
                        self.set_status("Levanta o dedo... e encosta de novo, "
                                        "variando o angulo.")
                        GLib.timeout_add_seconds(
                            2, lambda: (self.set_scan_state("wait"),
                                        self.set_big("ENCOSTA DE NOVO",
                                                     "big-wait"))[0])
                elif "failed with error" in line:
                    self.set_scan_state("err")
                    self.set_big("LEVANTA E TENTA DE NOVO", "big-err")
                    self.set_status("Essa leitura falhou. Levanta o dedo e "
                                    "encosta de novo, bem no centro do leitor.")
                elif line == "MATCH!":
                    self.set_scan_state("ok", check=True)
                    self.set_big("OK! DEDO CADASTRADO", "big-ok")
                    self.set_status(f"Leitura aprovada: esse e o "
                                    f"{FINGERS[finger_idx][1].lower()} "
                                    f"cadastrado de {user}.")
                elif line == "NO MATCH!":
                    self.set_scan_state("err")
                    self.set_big("DEDO NAO CADASTRADO", "big-err")
                    self.set_status("Essa leitura nao bate com o cadastro. "
                                    "O dedo no leitor e o "
                                    f"{FINGERS[finger_idx][1].lower()} "
                                    f"cadastrado de {user}? Confere o dedo "
                                    "e tenta de novo, bem no centro.")
            self.proc.wait()
            if mode == "enroll" and self.stages_done >= TOTAL_STAGES:
                self.db.setdefault("users", {}).setdefault(user, {})[
                    str(finger_idx)] = {"profile": workdir}
                save_db(self.db)
                GLib.idle_add(self.refresh_db_label)
                self.set_scan_state("ok", check=True)
                self.set_big("CADASTRO COMPLETO", "big-ok")
                self.set_status(f"{FINGERS[finger_idx][1]} de {user} "
                                "cadastrado. Testa em TESTAR LEITURA.")
            elif mode == "enroll" and self.stages_done > 0:
                self.set_status(f"Cadastro parou na etapa {self.stages_done}. "
                                "Tenta cadastrar de novo.")
        except Exception as e:  # noqa: BLE001
            self.set_scan_state("err")
            self.set_status(f"Erro ao rodar: {e}")
        finally:
            GLib.idle_add(self.btn_enroll.set_sensitive, True)
            GLib.idle_add(self.btn_verify.set_sensitive, True)


if __name__ == "__main__":
    FingerprintApp().run()
