#!/usr/bin/env python3
"""
Cohesive 16-bit Pokemon Pixel-Art Desktop Widgets for Ubuntu 22.04 (GTK3 + Cairo)
Uses official animated Pokemon game sprites in ./assets/ with nearest-neighbor scaling.
Widgets:
  1. Solrock/Lunatone Analog + Digital Clock (left-top)
  2. Actual Red Pokedex System Monitor: CPU, RAM, Storage (left-mid)
  3. Weather Institute + Animated Castform (left-bottom)
  4. Compact Animated Pikachu Battery Buddy (top-right status bar)
  5. Pokeball Jukebox + Animated Singing Jigglypuff (right-top)
  6. Porygon Task Manager (right-mid)
  7. Battle Spectrum Visualizer (right-lower, clear of bottom-right folders)
"""

import glob
import json
import math
import os
import random
import shutil
import subprocess
import threading
import time
import urllib.request

import gi
gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import Gtk, Gdk, GdkPixbuf, GLib, Pango

ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")


# ---------------------------------------------------------------------------
# Animated Sprite Helper (Nearest-Neighbor Pixel-Art Scaling)
# ---------------------------------------------------------------------------

class AnimatedPixelSprite:
    """Loads an animated GIF (or PNG) and renders crisp nearest-neighbor frames."""

    def __init__(self, filename, target_height=48):
        path = os.path.join(ASSETS_DIR, filename)
        self.anim = None
        self.iter = None
        self.static_pb = None
        self.target_height = target_height

        if os.path.exists(path):
            if path.lower().endswith(".gif"):
                self.anim = GdkPixbuf.PixbufAnimation.new_from_file(path)
                self.iter = self.anim.get_iter(None)
            else:
                pb = GdkPixbuf.Pixbuf.new_from_file(path)
                self.static_pb = self._scale_nearest(pb, target_height)

    @staticmethod
    def _scale_nearest(pb, target_h):
        if pb is None:
            return None
        w, h = pb.get_width(), pb.get_height()
        if h <= 0 or h == target_h:
            return pb
        target_w = max(1, int(round(w * (target_h / h))))
        return pb.scale_simple(target_w, target_h, GdkPixbuf.InterpType.NEAREST)

    def get_frame(self):
        if self.iter is not None:
            self.iter.advance(None)
            pb = self.iter.get_pixbuf()
            return self._scale_nearest(pb, self.target_height)
        return self.static_pb


# ---------------------------------------------------------------------------
# System, Battery, Process, Media & Weather Helpers
# ---------------------------------------------------------------------------

def read_cpu_usage():
    if not hasattr(read_cpu_usage, "prev"):
        read_cpu_usage.prev = (0, 0)
    try:
        with open("/proc/stat", "r") as f:
            line = f.readline()
        parts = [int(x) for x in line.split()[1:8]]
        idle = parts[3] + parts[4]
        total = sum(parts)
        prev_idle, prev_total = read_cpu_usage.prev
        read_cpu_usage.prev = (idle, total)
        diff_total = total - prev_total
        diff_idle = idle - prev_idle
        if diff_total <= 0:
            return 0.0
        return max(0.0, min(100.0, 100.0 * (diff_total - diff_idle) / diff_total))
    except Exception:
        return 0.0


def read_ram_usage():
    try:
        info = {}
        with open("/proc/meminfo", "r") as f:
            for line in f:
                k, v = line.split(":", 1)
                info[k.strip()] = int(v.strip().split()[0])
        total_kb = info.get("MemTotal", 1)
        avail_kb = info.get("MemAvailable", info.get("MemFree", 0))
        used_kb = max(0, total_kb - avail_kb)
        return 100.0 * used_kb / total_kb, used_kb / (1024 * 1024), total_kb / (1024 * 1024)
    except Exception:
        return 0.0, 0.0, 0.0


def read_disk_usage():
    try:
        st = shutil.disk_usage("/")
        return 100.0 * st.used / st.total, st.used / (1024 ** 3), st.total / (1024 ** 3)
    except Exception:
        return 0.0, 0.0, 0.0


def read_battery():
    try:
        bats = sorted(glob.glob("/sys/class/power_supply/BAT*"))
        if not bats:
            return None, "ac"
        bat = bats[0]
        with open(f"{bat}/capacity", "r") as f:
            cap = int(f.read().strip())
        with open(f"{bat}/status", "r") as f:
            status = f.read().strip().lower()
        return cap, status
    except Exception:
        return None, "unknown"


def read_top_processes(limit=4):
    try:
        res = subprocess.run(
            ["ps", "-eo", "%cpu,%mem,comm", "--sort=-%cpu", "--no-headers"],
            capture_output=True,
            text=True,
            timeout=1.0,
        )
        rows = []
        for line in res.stdout.splitlines():
            parts = line.split(None, 2)
            if len(parts) >= 3:
                cpu, mem, name = parts[0], parts[1], parts[2].strip()[:13]
                if name in ("ps", "widgets.py"):
                    continue
                rows.append((name, cpu, mem))
            if len(rows) >= limit:
                break
        return rows
    except Exception:
        return []


def read_network_status():
    """Return (state, name) where state is 'connected', 'connecting', or 'offline'."""
    if shutil.which("nmcli"):
        try:
            res = subprocess.run(
                ["nmcli", "-t", "-f", "TYPE,STATE,CONNECTION", "dev", "status"],
                capture_output=True,
                text=True,
                timeout=1.5,
            )
            for line in res.stdout.splitlines():
                parts = line.split(":", 2)
                if len(parts) == 3:
                    dev_type, state, conn = parts
                    if dev_type in ("wifi", "ethernet"):
                        if state == "connected":
                            return "connected", (conn or dev_type.upper())[:12]
                        if state.startswith("connecting"):
                            return "connecting", "CONNECTING"
        except Exception:
            pass
    try:
        for path in glob.glob("/sys/class/net/*/operstate"):
            iface = path.split("/")[-2]
            if iface == "lo":
                continue
            with open(path, "r") as f:
                if f.read().strip() == "up":
                    return "connected", iface[:12]
    except Exception:
        pass
    return "offline", "OFFLINE"


def read_system_temp():
    """Read highest valid thermal_zone temperature in Celsius."""
    temps = []
    for path in glob.glob("/sys/class/thermal/thermal_zone*/temp"):
        try:
            with open(path, "r") as f:
                val = int(f.read().strip()) / 1000.0
            if 10.0 <= val <= 115.0:
                temps.append(val)
        except Exception:
            pass
    if temps:
        return max(temps)
    for path in glob.glob("/sys/class/hwmon/hwmon*/temp*_input"):
        try:
            with open(path, "r") as f:
                val = int(f.read().strip()) / 1000.0
            if 10.0 <= val <= 115.0:
                temps.append(val)
        except Exception:
            pass
    return max(temps) if temps else None


def run_playerctl(args):
    if not shutil.which("playerctl"):
        return None
    try:
        res = subprocess.run(["playerctl"] + args, capture_output=True, text=True, timeout=1.0)
        if res.returncode == 0:
            return res.stdout.strip()
    except Exception:
        pass
    return None


def fetch_weather():
    try:
        req = urllib.request.Request(
            "https://wttr.in/?format=j1",
            headers={"User-Agent": "curl/7.81.0"},
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        cur = data["current_condition"][0]
        return {
            "temp": f"{cur.get('temp_C', '--')}°C",
            "desc": cur.get("weatherDesc", [{"value": "Clear"}])[0]["value"],
            "humidity": f"{cur.get('humidity', '--')}%",
            "area": data.get("nearest_area", [{}])[0].get("areaName", [{"value": "Local"}])[0]["value"],
        }
    except Exception:
        return None


# ---------------------------------------------------------------------------
# Base 16-bit Draggable Window (Strict Size Enforcement)
# ---------------------------------------------------------------------------

class PixelWidgetWindow(Gtk.Window):
    def __init__(self, title, width, height, x, y, keep_above=False):
        super().__init__(title=title)
        self.set_decorated(False)
        self.set_resizable(False)
        self.set_size_request(width, height)
        self.set_default_size(width, height)
        self.resize(width, height)

        geom = Gdk.Geometry()
        geom.min_width = width
        geom.max_width = width
        geom.min_height = height
        geom.max_height = height
        self.set_geometry_hints(None, geom, Gdk.WindowHints.MIN_SIZE | Gdk.WindowHints.MAX_SIZE)

        self.set_skip_taskbar_hint(True)
        self.set_skip_pager_hint(True)
        self.set_accept_focus(False)
        self.set_keep_below(True)
        self.stick()
        self.set_type_hint(Gdk.WindowTypeHint.DESKTOP)
        self.set_app_paintable(True)

        screen = self.get_screen()
        visual = screen.get_rgba_visual()
        if visual and screen.is_composited():
            self.set_visual(visual)

        self.move(x, y)
        self._dragging = False
        self._drag_x = 0
        self._drag_y = 0

        self.add_events(
            Gdk.EventMask.BUTTON_PRESS_MASK
            | Gdk.EventMask.BUTTON_RELEASE_MASK
            | Gdk.EventMask.POINTER_MOTION_MASK
        )
        self.connect("button-press-event", self._on_button_press)
        self.connect("button-release-event", self._on_button_release)
        self.connect("motion-notify-event", self._on_motion)

    def _on_button_press(self, widget, event):
        if event.button == 1:
            self._dragging = True
            self._drag_x = event.x_root
            self._drag_y = event.y_root

    def _on_button_release(self, widget, event):
        if event.button == 1:
            self._dragging = False

    def _on_motion(self, widget, event):
        if self._dragging:
            wx, wy = self.get_position()
            self.move(wx + int(event.x_root - self._drag_x), wy + int(event.y_root - self._drag_y))
            self._drag_x = event.x_root
            self._drag_y = event.y_root

    @staticmethod
    def draw_16bit_panel(cr, w, h, accent=(248, 208, 48), header_h=22, bg_alpha=0.88):
        cr.set_source_rgba(0.07, 0.08, 0.13, 0.96)
        cr.rectangle(3, 0, w - 6, h)
        cr.rectangle(0, 3, w, h - 6)
        cr.fill()

        cr.set_source_rgba(accent[0] / 255, accent[1] / 255, accent[2] / 255, 0.95)
        cr.rectangle(3, 3, w - 6, h - 6)
        cr.fill()

        cr.set_source_rgba(0.18, 0.22, 0.32, 1.0)
        cr.rectangle(6, 6, w - 12, h - 12)
        cr.fill()

        cr.set_source_rgba(0.08, 0.10, 0.16, bg_alpha)
        cr.rectangle(8, 8, w - 16, h - 16)
        cr.fill()

        if header_h > 0:
            cr.set_source_rgba(accent[0] / 255, accent[1] / 255, accent[2] / 255, 0.20)
            cr.rectangle(8, 8, w - 16, header_h)
            cr.fill()
            cr.set_source_rgba(accent[0] / 255, accent[1] / 255, accent[2] / 255, 0.65)
            cr.rectangle(8, 8 + header_h, w - 16, 2)
            cr.fill()


# ---------------------------------------------------------------------------
# 1. Solrock / Lunatone Analog + Digital Clock
# ---------------------------------------------------------------------------

class SolrockLunatoneClockWidget(PixelWidgetWindow):
    def __init__(self, x=76, y=38):
        super().__init__("Pokemon Day/Night Clock", 280, 188, x, y)
        self.solrock = AnimatedPixelSprite("solrock.gif", target_height=58)
        self.lunatone = AnimatedPixelSprite("lunatone.gif", target_height=58)
        self.area = Gtk.DrawingArea()
        self.area.connect("draw", self.on_draw)
        self.add(self.area)
        GLib.timeout_add(140, self._tick)

    def _tick(self):
        self.area.queue_draw()
        return True

    def on_draw(self, widget, cr):
        w = widget.get_allocated_width()
        h = widget.get_allocated_height()

        now = time.localtime()
        is_day = 6 <= now.tm_hour < 18
        accent = (248, 192, 48) if is_day else (140, 168, 248)
        self.draw_16bit_panel(cr, w, h, accent=accent, header_h=22)

        cr.set_source_rgba(accent[0] / 255, accent[1] / 255, accent[2] / 255, 1.0)
        cr.select_font_face("Monospace", 0, 1)
        cr.set_font_size(10)
        cr.move_to(16, 23)
        cr.show_text("POKéGEAR • DAY/NIGHT CLOCK")

        # 16-bit Pixel-Stepped Analog Clock Dial
        cx, cy, r = 68, 86, 40
        for dy in range(-r, r + 1, 3):
            for dx in range(-r, r + 1, 3):
                dist = math.hypot(dx, dy)
                if dist <= r:
                    if dist >= r - 4:
                        cr.set_source_rgba(accent[0] / 255, accent[1] / 255, accent[2] / 255, 0.95)
                    elif dy < 0:
                        cr.set_source_rgba(0.82, 0.22, 0.24, 0.30)
                    else:
                        cr.set_source_rgba(0.12, 0.15, 0.23, 1.0)
                    cr.rectangle(cx + dx - 1, cy + dy - 1, 3, 3)
                    cr.fill()

        for i in range(12):
            ang = i * (math.pi / 6) - math.pi / 2
            x1 = cx + (r - 7) * math.cos(ang)
            y1 = cy + (r - 7) * math.sin(ang)
            x2 = cx + (r - 2) * math.cos(ang)
            y2 = cy + (r - 2) * math.sin(ang)
            cr.set_source_rgba(0.95, 0.95, 0.98, 0.85)
            cr.set_line_width(2 if i % 3 == 0 else 1)
            cr.move_to(x1, y1)
            cr.line_to(x2, y2)
            cr.stroke()

        sec = now.tm_sec
        mins = now.tm_min + sec / 60.0
        hrs = (now.tm_hour % 12) + mins / 60.0

        ang_h = hrs * (math.pi / 6) - math.pi / 2
        cr.set_source_rgba(0.98, 0.98, 0.98, 1.0)
        cr.set_line_width(3)
        cr.move_to(cx, cy)
        cr.line_to(cx + 20 * math.cos(ang_h), cy + 20 * math.sin(ang_h))
        cr.stroke()

        ang_m = mins * (math.pi / 30) - math.pi / 2
        cr.set_source_rgba(0.45, 0.85, 0.98, 1.0)
        cr.set_line_width(2)
        cr.move_to(cx, cy)
        cr.line_to(cx + 30 * math.cos(ang_m), cy + 30 * math.sin(ang_m))
        cr.stroke()

        ang_s = sec * (math.pi / 30) - math.pi / 2
        cr.set_source_rgba(0.95, 0.30, 0.32, 1.0)
        cr.set_line_width(1.5)
        cr.move_to(cx, cy)
        cr.line_to(cx + 34 * math.cos(ang_s), cy + 34 * math.sin(ang_s))
        cr.stroke()

        cr.set_source_rgba(0.98, 0.82, 0.20, 1.0)
        cr.rectangle(cx - 2, cy - 2, 4, 4)
        cr.fill()

        # Animated Solrock / Lunatone sprite
        pb = (self.solrock if is_day else self.lunatone).get_frame()
        if pb:
            sx = 195 - pb.get_width() // 2
            sy = 72 - pb.get_height() // 2
            Gdk.cairo_set_source_pixbuf(cr, pb, sx, sy)
            cr.paint()

        cr.set_source_rgba(accent[0] / 255, accent[1] / 255, accent[2] / 255, 1.0)
        cr.set_font_size(10)
        cr.move_to(150, 114)
        cr.show_text("SOLROCK • DAY" if is_day else "LUNATONE • NIGHT")

        # Written Digital Time & Date below
        cr.set_source_rgba(0.98, 0.98, 0.99, 1.0)
        cr.set_font_size(20)
        cr.move_to(26, 156)
        cr.show_text(time.strftime("%H:%M:%S", now))

        cr.set_source_rgba(0.68, 0.84, 0.98, 1.0)
        cr.set_font_size(11)
        cr.move_to(144, 155)
        cr.show_text(time.strftime("%a %b %d", now).upper())

        cr.set_source_rgba(0.55, 0.65, 0.78, 1.0)
        cr.set_font_size(9)
        cr.move_to(26, 172)
        cr.show_text(time.strftime("%Y-%m-%d  •  JOHTO STANDARD", now))


# ---------------------------------------------------------------------------
# 2. Actual Classic Red Pokedex (CPU, RAM & Storage)
# ---------------------------------------------------------------------------

class PokedexMonitorWidget(PixelWidgetWindow):
    def __init__(self, x=76, y=236):
        super().__init__("Pokedex System Monitor", 280, 224, x, y)
        self.cpu = 0.0
        self.ram_pct = 0.0
        self.ram_used = 0.0
        self.ram_total = 0.0
        self.disk_pct = 0.0
        self.disk_used = 0.0
        self.disk_total = 0.0

        self.area = Gtk.DrawingArea()
        self.area.connect("draw", self.on_draw)
        self.add(self.area)
        GLib.timeout_add(1200, self._update)

    def _update(self):
        self.cpu = read_cpu_usage()
        self.ram_pct, self.ram_used, self.ram_total = read_ram_usage()
        self.disk_pct, self.disk_used, self.disk_total = read_disk_usage()
        self.area.queue_draw()
        return True

    @staticmethod
    def _draw_bar(cr, x, y, width, height, pct, color):
        cr.set_source_rgba(0.05, 0.08, 0.10, 1.0)
        cr.rectangle(x, y, width, height)
        cr.fill()
        cr.set_source_rgba(0.65, 0.78, 0.76, 0.9)
        cr.set_line_width(1.5)
        cr.rectangle(x, y, width, height)
        cr.stroke()
        fill_w = max(0, int((width - 4) * (pct / 100.0)))
        cr.set_source_rgba(*color)
        cr.rectangle(x + 2, y + 2, fill_w, height - 4)
        cr.fill()

    def on_draw(self, widget, cr):
        w = widget.get_allocated_width()
        h = widget.get_allocated_height()

        # Classic Pokedex Outer Silhouette (stepped crown + body + right hinge)
        cr.set_source_rgba(0.08, 0.06, 0.09, 0.96)
        cr.rectangle(0, 0, w, h)
        cr.fill()

        # Main Red Pokedex Casing
        cr.set_source_rgba(0.84, 0.14, 0.18, 1.0)
        cr.rectangle(4, 4, w - 22, h - 8)
        cr.fill()

        # Pokedex Hinge on the right side
        cr.set_source_rgba(0.62, 0.09, 0.12, 1.0)
        cr.rectangle(w - 18, 22, 14, h - 26)
        cr.fill()
        cr.set_source_rgba(0.12, 0.08, 0.10, 1.0)
        cr.rectangle(w - 18, 62, 14, 4)
        cr.rectangle(w - 18, h - 48, 14, 4)
        cr.fill()

        # Top Camera Lens (Big Cyan Lens with white bezel)
        cr.set_source_rgba(0.95, 0.95, 0.96, 1.0)
        cr.rectangle(16, 12, 24, 20)
        cr.rectangle(18, 10, 20, 24)
        cr.fill()
        cr.set_source_rgba(0.18, 0.76, 0.98, 1.0)
        cr.rectangle(19, 14, 18, 16)
        cr.rectangle(21, 12, 14, 20)
        cr.fill()
        cr.set_source_rgba(0.78, 0.96, 1.0, 1.0)
        cr.rectangle(22, 15, 5, 5)
        cr.fill()

        # 3 Indicator LEDs (Red, Yellow, Green)
        for idx, col in enumerate([(0.98, 0.25, 0.25), (0.98, 0.82, 0.20), (0.30, 0.88, 0.42)]):
            cr.set_source_rgba(*col, 1.0)
            cr.rectangle(50 + idx * 14, 14, 8, 8)
            cr.fill()

        cr.set_source_rgba(0.98, 0.92, 0.86, 1.0)
        cr.select_font_face("Monospace", 0, 1)
        cr.set_font_size(10)
        cr.move_to(102, 22)
        cr.show_text("KANTO POKéDEX")

        # Stepped divider line under Pokedex crown
        cr.set_source_rgba(0.42, 0.06, 0.08, 1.0)
        cr.rectangle(4, 38, 80, 3)
        cr.rectangle(84, 30, 12, 11)
        cr.rectangle(84, 30, w - 102, 3)
        cr.fill()

        # Silver/Cream Pokedex Screen Bezel (with classic cut bottom-left corner)
        cr.set_source_rgba(0.86, 0.88, 0.90, 1.0)
        cr.rectangle(16, 48, w - 46, 126)
        cr.fill()
        # Dark inner LCD Screen
        cr.set_source_rgba(0.08, 0.14, 0.17, 1.0)
        cr.rectangle(22, 54, w - 58, 114)
        cr.fill()

        # CPU HP
        cr.set_source_rgba(0.97, 0.82, 0.19, 1.0)
        cr.set_font_size(10)
        cr.move_to(30, 72)
        cr.show_text(f"CPU HP    {self.cpu:5.1f}%")
        hp_col = (0.35, 0.85, 0.42, 1.0) if self.cpu < 50 else ((0.97, 0.82, 0.19, 1.0) if self.cpu < 80 else (0.92, 0.25, 0.25, 1.0))
        self._draw_bar(cr, 30, 78, w - 74, 11, self.cpu, hp_col)

        # RAM EXP
        cr.set_source_rgba(0.35, 0.82, 0.98, 1.0)
        cr.move_to(30, 108)
        cr.show_text(f"RAM EXP   {self.ram_used:.1f}/{self.ram_total:.1f} GB")
        self._draw_bar(cr, 30, 114, w - 74, 11, self.ram_pct, (0.28, 0.78, 0.98, 1.0))

        # DISK / STORAGE
        cr.set_source_rgba(0.68, 0.92, 0.48, 1.0)
        cr.move_to(30, 144)
        cr.show_text(f"BAG DISK  {self.disk_used:.0f}/{self.disk_total:.0f} GB")
        self._draw_bar(cr, 30, 150, w - 74, 11, self.disk_pct, (0.58, 0.88, 0.35, 1.0))

        # Pokedex Bottom Controls (Blue button, Red/Green pills, Black D-Pad)
        cr.set_source_rgba(0.16, 0.36, 0.72, 1.0)
        cr.rectangle(20, 186, 16, 16)
        cr.fill()
        cr.set_source_rgba(0.92, 0.24, 0.24, 1.0)
        cr.rectangle(46, 186, 26, 6)
        cr.fill()
        cr.set_source_rgba(0.24, 0.78, 0.38, 1.0)
        cr.rectangle(80, 186, 26, 6)
        cr.fill()
        # Green mini status screen
        cr.set_source_rgba(0.36, 0.76, 0.44, 1.0)
        cr.rectangle(46, 198, 60, 14)
        cr.fill()
        # Black D-Pad
        cr.set_source_rgba(0.14, 0.16, 0.20, 1.0)
        cr.rectangle(w - 72, 184, 10, 28)
        cr.rectangle(w - 81, 193, 28, 10)
        cr.fill()


# ---------------------------------------------------------------------------
# 3. Weather Institute + Animated Castform
# ---------------------------------------------------------------------------

class WeatherInstituteWidget(PixelWidgetWindow):
    def __init__(self, x=76, y=470):
        super().__init__("Weather Institute", 280, 118, x, y)
        self.weather = None
        self.sprites = {
            "normal": AnimatedPixelSprite("castform_normal.gif", target_height=56),
            "sunny": AnimatedPixelSprite("castform_sunny.gif", target_height=56),
            "rainy": AnimatedPixelSprite("castform_rainy.gif", target_height=56),
            "snowy": AnimatedPixelSprite("castform_snowy.gif", target_height=56),
        }
        self.tick = 0
        self.area = Gtk.DrawingArea()
        self.area.connect("draw", self.on_draw)
        self.add(self.area)
        self._refresh_async()
        GLib.timeout_add(120, self._anim_tick)
        GLib.timeout_add_seconds(900, self._refresh_async)

    def _anim_tick(self):
        self.tick += 1
        self.area.queue_draw()
        return True

    def _refresh_async(self):
        def worker():
            data = fetch_weather()
            if data:
                self.weather = data
                GLib.idle_add(self.area.queue_draw)
        threading.Thread(target=worker, daemon=True).start()
        return True

    def _pick_castform_key(self):
        if not self.weather:
            return "normal"
        d = self.weather["desc"].lower()
        if any(k in d for k in ("sun", "clear")):
            return "sunny"
        if any(k in d for k in ("rain", "drizzle", "shower", "thunder", "storm")):
            return "rainy"
        if any(k in d for k in ("snow", "sleet", "ice", "blizzard")):
            return "snowy"
        return "normal"

    def on_draw(self, widget, cr):
        w = widget.get_allocated_width()
        h = widget.get_allocated_height()
        key = self._pick_castform_key()
        accent_map = {
            "sunny": (248, 176, 48),
            "rainy": (68, 172, 248),
            "snowy": (188, 232, 255),
            "normal": (68, 196, 244),
        }
        self.draw_16bit_panel(cr, w, h, accent=accent_map[key], header_h=22)

        cr.set_source_rgba(0.45, 0.88, 1.0, 1.0)
        cr.select_font_face("Monospace", 0, 1)
        cr.set_font_size(10)
        cr.move_to(16, 23)
        cr.show_text("WEATHER INSTITUTE • CASTFORM")

        # Animated weather particles behind/around Castform
        if key == "sunny":
            cr.set_source_rgba(1.0, 0.85, 0.25, 0.85)
            for i in range(6):
                ang = (self.tick * 0.15) + i * (math.pi / 3)
                px = 44 + int(24 * math.cos(ang))
                py = 72 + int(22 * math.sin(ang))
                cr.rectangle(px, py, 3, 3)
                cr.fill()
        elif key == "rainy":
            cr.set_source_rgba(0.40, 0.82, 1.0, 0.85)
            for i in range(5):
                rx = 18 + i * 12
                ry = 40 + ((self.tick * 5 + i * 13) % 56)
                cr.rectangle(rx, ry, 2, 6)
                cr.fill()
        elif key == "snowy":
            cr.set_source_rgba(0.95, 0.98, 1.0, 0.9)
            for i in range(6):
                sx = 16 + i * 11 + int(3 * math.sin(self.tick * 0.2 + i))
                sy = 40 + ((self.tick * 2 + i * 11) % 56)
                cr.rectangle(sx, sy, 3, 3)
                cr.fill()
        else:
            cr.set_source_rgba(0.75, 0.85, 0.95, 0.45)
            ox = int(4 * math.sin(self.tick * 0.12))
            cr.rectangle(20 + ox, 44, 14, 4)
            cr.rectangle(46 - ox, 92, 16, 4)
            cr.fill()

        pb = self.sprites[key].get_frame()
        if pb:
            bob = int(2 * math.sin(self.tick * 0.25))
            Gdk.cairo_set_source_pixbuf(cr, pb, 44 - pb.get_width() // 2, 72 - pb.get_height() // 2 + bob)
            cr.paint()

        if self.weather:
            cr.set_source_rgba(0.97, 0.82, 0.19, 1.0)
            cr.set_font_size(22)
            cr.move_to(84, 64)
            cr.show_text(self.weather["temp"])

            cr.set_source_rgba(0.92, 0.96, 1.0, 1.0)
            cr.set_font_size(11)
            cr.move_to(84, 83)
            cr.show_text(self.weather["desc"][:20])

            cr.set_source_rgba(0.55, 0.78, 0.95, 1.0)
            cr.set_font_size(10)
            cr.move_to(84, 100)
            cr.show_text(f"{self.weather['area']} • HUM {self.weather['humidity']}")
        else:
            cr.set_source_rgba(0.85, 0.90, 0.95, 1.0)
            cr.set_font_size(12)
            cr.move_to(84, 70)
            cr.show_text("Forecasting...")


# ---------------------------------------------------------------------------
# 4. Compact Animated Pikachu Battery Buddy (Top-Right Status Bar)
# ---------------------------------------------------------------------------

class PikachuBatteryWidget(PixelWidgetWindow):
    def __init__(self, x=1740, y=30):
        super().__init__("Pikachu Battery Buddy", 160, 46, x, y, keep_above=True)
        self.pika = AnimatedPixelSprite("pikachu.gif", target_height=34)
        self.cap, self.bat_status = read_battery()
        self.tick = 0
        self.area = Gtk.DrawingArea()
        self.area.connect("draw", self.on_draw)
        self.add(self.area)
        GLib.timeout_add(100, self._tick_anim)
        GLib.timeout_add(2000, self._update_bat)

    def _state(self):
        if self.bat_status == "full" or (self.cap is not None and self.cap >= 99 and self.bat_status == "charging"):
            return "full"
        if self.bat_status == "charging":
            return "charging"
        if self.cap is not None and self.cap <= 20:
            return "low"
        return "idle"

    def _tick_anim(self):
        self.tick += 1
        st = self._state()
        if st == "low" and (self.tick % 4 != 0):
            return True
        if st == "idle" and (self.tick % 2 != 0):
            return True
        self.area.queue_draw()
        return True

    def _update_bat(self):
        self.cap, self.bat_status = read_battery()
        return True

    def on_draw(self, widget, cr):
        w = widget.get_allocated_width()
        h = widget.get_allocated_height()
        st = self._state()

        if st == "full":
            accent = (255, 224, 64)
            status_txt = "FULL POWER!"
        elif st == "charging":
            accent = (248, 208, 48)
            status_txt = "⚡ CHARGING"
        elif st == "low":
            accent = (232, 62, 62)
            status_txt = "TIRED... LOW"
        else:
            accent = (72, 196, 108)
            status_txt = "PIKA-IDLE"

        self.draw_16bit_panel(cr, w, h, accent=accent, header_h=0, bg_alpha=0.90)

        # State-specific electric effects
        if st == "charging":
            cr.set_source_rgba(1.0, 0.90, 0.25, 0.95)
            sparks = [(8, 8), (44, 10), (10, 34), (42, 32)]
            sx, sy = sparks[self.tick % len(sparks)]
            cr.rectangle(sx, sy, 3, 3)
            cr.rectangle(sx + 2, sy + 2, 2, 4)
            cr.fill()
        elif st == "full":
            cr.set_source_rgba(1.0, 0.92, 0.35, 0.35 if self.tick % 2 == 0 else 0.65)
            cr.rectangle(9, 5, 38, 36)
            cr.fill()

        pb = self.pika.get_frame()
        if pb:
            if st == "charging":
                oy = -2 if self.tick % 2 == 0 else 0
            elif st == "full":
                oy = -1 if self.tick % 3 == 0 else 0
            elif st == "low":
                oy = 2
            else:
                oy = 0
            Gdk.cairo_set_source_pixbuf(cr, pb, 10, 6 + oy)
            cr.paint()

        if st == "low":
            # Little tired sweat drop
            cr.set_source_rgba(0.45, 0.85, 1.0, 0.95)
            cr.rectangle(42, 10 + (self.tick % 3), 3, 5)
            cr.fill()

        cr.set_source_rgba(accent[0] / 255, accent[1] / 255, accent[2] / 255, 1.0)
        cr.select_font_face("Monospace", 0, 1)
        cr.set_font_size(12)
        cr.move_to(54, 22)
        bat_txt = f"{self.cap}%" if self.cap is not None else "AC"
        bolt = "⚡" if st in ("charging", "full") else ""
        cr.show_text(f"{bolt}{bat_txt}")

        cr.set_source_rgba(0.84, 0.92, 0.98, 1.0)
        cr.set_font_size(9)
        cr.move_to(54, 35)
        cr.show_text(status_txt)


# ---------------------------------------------------------------------------
# 5. Pokeball Jukebox + Animated Singing Jigglypuff
# ---------------------------------------------------------------------------

class PokeballJukeboxWidget(PixelWidgetWindow):
    def __init__(self, x=1584, y=84):
        super().__init__("Pokeball Jukebox", 300, 134, x, y)
        self.jiggly = AnimatedPixelSprite("jigglypuff.gif", target_height=52)
        self.jiggly_paused_pb = self.jiggly.get_frame()
        self.pokeball = AnimatedPixelSprite("pokeball.png", target_height=18)
        self.is_playing = False
        self.tick = 0

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        root.set_margin_top(10)
        root.set_margin_bottom(8)
        root.set_margin_start(14)
        root.set_margin_end(14)

        hdr = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        pb_ball = self.pokeball.get_frame()
        if pb_ball:
            hdr.pack_start(Gtk.Image.new_from_pixbuf(pb_ball), False, False, 0)
        lbl_hdr = Gtk.Label()
        lbl_hdr.set_markup("<span font='Monospace Bold 9' foreground='#F8B0C6'>POKéBALL JUKEBOX • JIGGLYPUFF</span>")
        lbl_hdr.set_xalign(0)
        hdr.pack_start(lbl_hdr, False, False, 0)
        root.pack_start(hdr, False, False, 0)

        mid = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        self.sprite_area = Gtk.DrawingArea()
        self.sprite_area.set_size_request(58, 56)
        self.sprite_area.connect("draw", self._on_draw_jiggly)
        mid.pack_start(self.sprite_area, False, False, 0)

        info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        info.set_valign(Gtk.Align.CENTER)
        self.lbl_title = Gtk.Label(label="No Media Playing")
        self.lbl_title.set_ellipsize(Pango.EllipsizeMode.END)
        self.lbl_title.set_max_width_chars(22)
        self.lbl_title.set_xalign(0)

        self.lbl_artist = Gtk.Label(label="Spotify / VLC / Browser")
        self.lbl_artist.set_ellipsize(Pango.EllipsizeMode.END)
        self.lbl_artist.set_max_width_chars(24)
        self.lbl_artist.set_xalign(0)

        self.lbl_notes = Gtk.Label()
        self.lbl_notes.set_xalign(0)

        info.pack_start(self.lbl_title, False, False, 0)
        info.pack_start(self.lbl_artist, False, False, 0)
        info.pack_start(self.lbl_notes, False, False, 0)
        mid.pack_start(info, True, True, 0)
        root.pack_start(mid, True, True, 0)

        ctrl = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        ctrl.set_halign(Gtk.Align.CENTER)
        btn_prev = self._make_btn("◀ PREV", lambda _: run_playerctl(["previous"]))
        self.btn_play = self._make_btn("▶ PLAY", lambda _: run_playerctl(["play-pause"]))
        btn_next = self._make_btn("NEXT ▶", lambda _: run_playerctl(["next"]))
        ctrl.pack_start(btn_prev, False, False, 0)
        ctrl.pack_start(self.btn_play, False, False, 0)
        ctrl.pack_start(btn_next, False, False, 0)
        root.pack_start(ctrl, False, False, 0)

        overlay = Gtk.Overlay()
        bg = Gtk.DrawingArea()
        bg.connect("draw", self.on_draw_bg)
        overlay.add(bg)
        overlay.add_overlay(root)
        self.add(overlay)

        GLib.timeout_add(140, self._anim_tick)
        GLib.timeout_add(800, self._update_media)

    @staticmethod
    def _make_btn(label, cb):
        btn = Gtk.Button(label=label)
        btn.set_relief(Gtk.ReliefStyle.NONE)
        btn.connect("clicked", cb)
        return btn

    def _anim_tick(self):
        self.tick += 1
        self.sprite_area.queue_draw()
        return True

    def _on_draw_jiggly(self, widget, cr):
        pb = self.jiggly.get_frame() if self.is_playing else self.jiggly_paused_pb
        if pb:
            bounce = int(3 * math.sin(self.tick * 0.5)) if self.is_playing else int(1 * math.sin(self.tick * 0.12))
            Gdk.cairo_set_source_pixbuf(cr, pb, 29 - pb.get_width() // 2, 28 - pb.get_height() // 2 + bounce)
            cr.paint()

        if self.is_playing:
            # Floating animated singing notes & microphone spark
            cr.set_source_rgba(0.98, 0.85, 0.25, 0.95)
            cr.select_font_face("Monospace", 0, 1)
            cr.set_font_size(11)
            ny1 = 16 - (self.tick % 8)
            ny2 = 24 - ((self.tick + 4) % 8)
            cr.move_to(4, ny1)
            cr.show_text("♪")
            cr.move_to(46, ny2)
            cr.show_text("♫")

    def on_draw_bg(self, widget, cr):
        w = widget.get_allocated_width()
        h = widget.get_allocated_height()
        self.draw_16bit_panel(cr, w, h, accent=(248, 176, 198), header_h=22)

    def _update_media(self):
        status = run_playerctl(["status"])
        self.is_playing = (status == "Playing")

        if status:
            title = run_playerctl(["metadata", "title"]) or "Unknown Track"
            artist = run_playerctl(["metadata", "artist"]) or "Unknown Artist"
            self.lbl_title.set_markup(f"<span font='Monospace Bold 10' foreground='#F8F8F8'>{GLib.markup_escape_text(title)}</span>")
            self.lbl_artist.set_markup(f"<span font='Monospace 9' foreground='#A8C8E8'>{GLib.markup_escape_text(artist)}</span>")
            self.btn_play.set_label("⏸ PAUSE" if self.is_playing else "▶ PLAY")
        else:
            self.lbl_title.set_markup("<span font='Monospace Bold 10' foreground='#F8F8F8'>No Media Playing</span>")
            self.lbl_artist.set_markup("<span font='Monospace 9' foreground='#8898B0'>Spotify / VLC / Browser</span>")
            self.btn_play.set_label("▶ PLAY")

        if self.is_playing:
            notes = "♪  ♫  ♪" if (self.tick % 2 == 0) else "  ♫  ♪  ♫"
            self.lbl_notes.set_markup(f"<span font='Monospace Bold 9' foreground='#F8D030'>{notes}</span>")
        else:
            self.lbl_notes.set_markup("<span font='Monospace 8' foreground='#708098'>zZz (paused)</span>")
        return True


# ---------------------------------------------------------------------------
# 6. Porygon Task Manager (Animated Porygon)
# ---------------------------------------------------------------------------

class PorygonTaskManagerWidget(PixelWidgetWindow):
    def __init__(self, x=1584, y=228):
        super().__init__("Porygon Task Manager", 300, 148, x, y)
        self.porygon = AnimatedPixelSprite("porygon.gif", target_height=34)
        self.procs = read_top_processes(4)
        self.area = Gtk.DrawingArea()
        self.area.connect("draw", self.on_draw)
        self.add(self.area)
        GLib.timeout_add(160, self._anim_tick)
        GLib.timeout_add(2500, self._update)

    def _anim_tick(self):
        self.area.queue_draw()
        return True

    def _update(self):
        self.procs = read_top_processes(4)
        return True

    def on_draw(self, widget, cr):
        w = widget.get_allocated_width()
        h = widget.get_allocated_height()
        self.draw_16bit_panel(cr, w, h, accent=(68, 196, 244), header_h=26)

        pb = self.porygon.get_frame()
        if pb:
            Gdk.cairo_set_source_pixbuf(cr, pb, 12, 4)
            cr.paint()

        cr.set_source_rgba(0.45, 0.88, 1.0, 1.0)
        cr.select_font_face("Monospace", 0, 1)
        cr.set_font_size(10)
        cr.move_to(56, 25)
        cr.show_text("PORYGON TASK MGR")

        cr.set_source_rgba(0.97, 0.82, 0.19, 1.0)
        cr.set_font_size(9)
        cr.move_to(16, 52)
        cr.show_text("PROCESS         CPU%    MEM%")

        y = 70
        for name, cpu, mem in self.procs:
            cr.set_source_rgba(0.92, 0.95, 0.98, 1.0)
            cr.set_font_size(10)
            cr.move_to(16, y)
            cr.show_text(f"{name:<14} {cpu:>5}%  {mem:>5}%")
            y += 18


# ---------------------------------------------------------------------------
# 7. Battle Spectrum Visualizer
# ---------------------------------------------------------------------------

class BattleVisualizerWidget(PixelWidgetWindow):
    NUM_BARS = 16

    def __init__(self, x=1584, y=386):
        super().__init__("Battle Visualizer", 300, 112, x, y)
        self.bars = [0.15] * self.NUM_BARS
        self.peaks = [0.15] * self.NUM_BARS
        self.cava_bars = None
        self.phase = 0.0

        self.area = Gtk.DrawingArea()
        self.area.connect("draw", self.on_draw)
        self.add(self.area)

        self._start_cava_thread()
        GLib.timeout_add(45, self._update)

    def _start_cava_thread(self):
        if not shutil.which("cava"):
            return

        def reader():
            cfg_path = "/tmp/pokemon_cava_config"
            with open(cfg_path, "w") as f:
                f.write(
                    "[general]\nbars = 16\nframerate = 25\n"
                    "[input]\nmethod = pulse\n"
                    "[output]\nmethod = raw\nraw_target = /dev/stdout\n"
                    "data_format = ascii\nascii_max_range = 100\n"
                )
            try:
                proc = subprocess.Popen(
                    ["cava", "-p", cfg_path],
                    stdout=subprocess.PIPE,
                    stderr=subprocess.DEVNULL,
                    text=True,
                )
                for line in proc.stdout:
                    vals = [int(v) / 100.0 for v in line.strip().split(";") if v.isdigit()]
                    if len(vals) == self.NUM_BARS:
                        self.cava_bars = vals
            except Exception:
                pass

        threading.Thread(target=reader, daemon=True).start()

    def _update(self):
        self.phase += 0.16
        if self.cava_bars is not None and any(v > 0.01 for v in self.cava_bars):
            target = self.cava_bars
        else:
            target = [
                0.18 + 0.14 * math.sin(self.phase + i * 0.45) + 0.05 * random.random()
                for i in range(self.NUM_BARS)
            ]

        for i in range(self.NUM_BARS):
            self.bars[i] = self.bars[i] * 0.55 + target[i] * 0.45
            if self.bars[i] > self.peaks[i]:
                self.peaks[i] = self.bars[i]
            else:
                self.peaks[i] = max(0.06, self.peaks[i] - 0.015)

        self.area.queue_draw()
        return True

    def on_draw(self, widget, cr):
        w = widget.get_allocated_width()
        h = widget.get_allocated_height()
        self.draw_16bit_panel(cr, w, h, accent=(72, 196, 108), header_h=22)

        cr.set_source_rgba(0.45, 0.92, 0.58, 1.0)
        cr.select_font_face("Monospace", 0, 1)
        cr.set_font_size(10)
        cr.move_to(16, 23)
        cr.show_text("GYM ARENA • BATTLE SPECTRUM")

        pad_x = 16
        base_y = h - 14
        max_h = h - 48
        bar_w = (w - 2 * pad_x) / self.NUM_BARS

        for i in range(self.NUM_BARS):
            bx = int(pad_x + i * bar_w + 2)
            bw = max(4, int(bar_w - 4))
            bh = int(max(4, self.bars[i] * max_h))

            if i < 6:
                cr.set_source_rgba(0.35, 0.85, 0.42, 0.95)
            elif i < 11:
                cr.set_source_rgba(0.97, 0.82, 0.19, 0.95)
            else:
                cr.set_source_rgba(0.92, 0.30, 0.30, 0.95)

            cr.rectangle(bx, base_y - bh, bw, bh)
            cr.fill()

            py = int(base_y - self.peaks[i] * max_h - 4)
            cr.set_source_rgba(0.98, 0.98, 0.98, 0.95)
            cr.rectangle(bx, py, bw, 2.5)
            cr.fill()


class MagnemiteNetworkWidget(PixelWidgetWindow):
    def __init__(self, x=1568, y=30):
        super().__init__("Magnemite Network", 164, 46, x, y, keep_above=False)
        self.magnemite = AnimatedPixelSprite("magnemite.gif", target_height=32)
        self.net_state, self.net_name = read_network_status()
        self.tick = 0
        self.area = Gtk.DrawingArea()
        self.area.connect("draw", self.on_draw)
        self.add(self.area)
        GLib.timeout_add(130, self._anim_tick)
        GLib.timeout_add(3000, self._update_net)

    def _anim_tick(self):
        self.tick += 1
        if self.net_state == "offline" and (self.tick % 4 != 0):
            return True
        self.area.queue_draw()
        return True

    def _update_net(self):
        self.net_state, self.net_name = read_network_status()
        return True

    def on_draw(self, widget, cr):
        w = widget.get_allocated_width()
        h = widget.get_allocated_height()

        if self.net_state == "connected":
            accent = (68, 196, 244)
        elif self.net_state == "connecting":
            accent = (248, 208, 48)
        else:
            accent = (232, 62, 62)

        self.draw_16bit_panel(cr, w, h, accent=accent, header_h=0, bg_alpha=0.90)

        # Animated signal waves or offline sparks
        if self.net_state == "connected":
            wave_idx = self.tick % 3
            cr.set_source_rgba(0.40, 0.88, 1.0, 0.9)
            for i in range(wave_idx + 1):
                cr.rectangle(42 + i * 4, 14 - i * 2, 2, 6 + i * 4)
            cr.fill()
        elif self.net_state == "connecting":
            if self.tick % 2 == 0:
                cr.set_source_rgba(0.98, 0.82, 0.20, 0.95)
                cr.rectangle(44, 12, 4, 4)
                cr.fill()

        pb = self.magnemite.get_frame()
        if pb:
            hover = int(2 * math.sin(self.tick * 0.35)) if self.net_state == "connected" else 0
            Gdk.cairo_set_source_pixbuf(cr, pb, 10, 7 + hover)
            cr.paint()

        cr.set_source_rgba(accent[0] / 255, accent[1] / 255, accent[2] / 255, 1.0)
        cr.select_font_face("Monospace", 0, 1)
        cr.set_font_size(10)
        cr.move_to(56, 21)
        cr.show_text(self.net_name)

        cr.set_source_rgba(0.82, 0.90, 0.98, 1.0)
        cr.set_font_size(8)
        cr.move_to(56, 34)
        cr.show_text("MAGNE-LINK" if self.net_state == "connected" else self.net_state.upper())


class MagmarTempWidget(PixelWidgetWindow):
    def __init__(self, x=76, y=598):
        super().__init__("Magmar System Temp", 280, 92, x, y)
        self.magmar = AnimatedPixelSprite("magmar.gif", target_height=50)
        self.temp = read_system_temp()
        self.tick = 0
        self.area = Gtk.DrawingArea()
        self.area.connect("draw", self.on_draw)
        self.add(self.area)
        GLib.timeout_add(120, self._anim_tick)
        GLib.timeout_add(2500, self._update_temp)

    def _anim_tick(self):
        self.tick += 1
        self.area.queue_draw()
        return True

    def _update_temp(self):
        self.temp = read_system_temp()
        return True

    def on_draw(self, widget, cr):
        w = widget.get_allocated_width()
        h = widget.get_allocated_height()
        t = self.temp if self.temp is not None else 45.0

        if t < 55.0:
            accent = (72, 196, 244)
            state_txt = "COOL"
        elif t < 75.0:
            accent = (248, 148, 48)
            state_txt = "WARM"
        else:
            accent = (238, 58, 48)
            state_txt = "HOT!"

        self.draw_16bit_panel(cr, w, h, accent=accent, header_h=20)

        cr.set_source_rgba(accent[0] / 255, accent[1] / 255, accent[2] / 255, 1.0)
        cr.select_font_face("Monospace", 0, 1)
        cr.set_font_size(10)
        cr.move_to(16, 22)
        cr.show_text("CINNABAR THERMO • MAGMAR")

        # Rising pixel embers when warm/hot
        if t >= 55.0:
            num_embers = 3 if t < 75.0 else 6
            cr.set_source_rgba(1.0, 0.45, 0.15, 0.9)
            for i in range(num_embers):
                ex = 20 + ((i * 11 + self.tick * 2) % 44)
                ey = 80 - ((self.tick * (3 if t >= 75.0 else 2) + i * 9) % 42)
                cr.rectangle(ex, ey, 3, 3)
                cr.fill()

        pb = self.magmar.get_frame()
        if pb:
            bob = -2 if (t >= 75.0 and self.tick % 2 == 0) else 0
            Gdk.cairo_set_source_pixbuf(cr, pb, 44 - pb.get_width() // 2, 58 - pb.get_height() // 2 + bob)
            cr.paint()

        cr.set_source_rgba(accent[0] / 255, accent[1] / 255, accent[2] / 255, 1.0)
        cr.set_font_size(22)
        cr.move_to(86, 62)
        cr.show_text(f"{t:.0f}°C" if self.temp is not None else "--°C")

        cr.set_source_rgba(0.92, 0.95, 0.98, 1.0)
        cr.set_font_size(10)
        cr.move_to(86, 78)
        cr.show_text(f"CORE STATUS: {state_txt}")


# ---------------------------------------------------------------------------
# Main Entrypoint
# ---------------------------------------------------------------------------

def main():
    display = Gdk.Display.get_default()
    monitor = display.get_primary_monitor() or display.get_monitor(0)
    geom = monitor.get_geometry()
    sw, _ = geom.width, geom.height

    right_x = max(360, sw - 316)

    clock = SolrockLunatoneClockWidget(x=76, y=38)
    mon = PokedexMonitorWidget(x=76, y=236)
    weather = WeatherInstituteWidget(x=76, y=470)
    temp = MagmarTempWidget(x=76, y=598)

    net = MagnemiteNetworkWidget(x=max(360, sw - 344), y=30)
    pika = PikachuBatteryWidget(x=max(360, sw - 172), y=30)
    music = PokeballJukeboxWidget(x=right_x, y=84)
    tasks = PorygonTaskManagerWidget(x=right_x, y=228)
    viz = BattleVisualizerWidget(x=right_x, y=386)

    for w in (clock, mon, weather, temp, net, pika, music, tasks, viz):
        w.show_all()

    Gtk.main()


if __name__ == "__main__":
    main()
