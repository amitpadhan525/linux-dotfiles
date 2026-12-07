#!/usr/bin/env python3
import os
import re
import subprocess
import sys

import gi

gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
gi.require_version("GtkLayerShell", "0.1")
from gi.repository import Gtk, Gdk, GtkLayerShell, GLib


def parse_colors():
    """Load monochrome/theme palette from ~/.config/hypr/colors.sh."""
    colors = {
        "accent": "#ffffff",
        "accent_two": "#e5e5e5",
        "bg_color": "#0a0a0a",
        "text_color": "#ffffff",
        "secondary_text": "#a3a3a3",
    }
    colors_file = os.path.expanduser("~/.config/hypr/colors.sh")
    try:
        if os.path.exists(colors_file):
            with open(colors_file, "r") as f:
                for line in f:
                    m = re.match(r'^\s*([a-zA-Z0-9_]+)=[\'"]?([^\'"\s]+)[\'"]?', line)
                    if m:
                        colors[m.group(1)] = m.group(2)
    except Exception as exc:
        print(f"Error parsing colors: {exc}", file=sys.stderr)
    return colors


def get_system_meta():
    """Return compact battery and uptime summary without spawning subprocesses."""
    parts = []
    try:
        bat_dir = "/sys/class/power_supply/BAT0"
        if os.path.isdir(bat_dir):
            with open(os.path.join(bat_dir, "capacity"), "r") as f:
                cap = f.read().strip()
            with open(os.path.join(bat_dir, "status"), "r") as f:
                status = f.read().strip()
            bolt = " ⚡" if status == "Charging" else ""
            parts.append(f"BAT {cap}%{bolt}")
    except OSError:
        pass

    try:
        with open("/proc/uptime", "r") as f:
            total_mins = int(float(f.read().split()[0]) // 60)
        hours, mins = divmod(total_mins, 60)
        up_str = f"{hours}h {mins:02d}m" if hours else f"{mins}m"
        parts.append(f"UP {up_str}")
    except OSError:
        pass

    return "  •  ".join(parts) if parts else "HYPRLAND SESSION"


COLORS = parse_colors()
BG = COLORS.get("bg_color", "#0a0a0a")
FG = COLORS.get("text_color", "#ffffff")
ACCENT = COLORS.get("accent", "#ffffff")
SUB = COLORS.get("secondary_text", "#a3a3a3")

CSS_TEMPLATE = f"""
* {{
    font-family: 'Outfit', 'JetBrainsMono Nerd Font', sans-serif;
}}

.root-box {{
    background-color: transparent;
}}

.powermenu-dialog {{
    background-color: {BG};
    border: 1px solid #363636;
    border-radius: 20px;
    padding: 26px 30px 22px 30px;
    min-width: 560px;
}}

.header-title {{
    font-size: 20px;
    font-weight: 800;
    color: {FG};
    letter-spacing: 4px;
}}

.header-meta {{
    font-family: 'JetBrainsMono Nerd Font', monospace;
    font-size: 11px;
    font-weight: 600;
    color: #808080;
    letter-spacing: 0.8px;
    margin-top: 2px;
}}

.timer-pill {{
    background-color: #141414;
    background-image: none;
    border: 1px solid #303030;
    border-radius: 999px;
    padding: 6px 14px;
    color: {SUB};
    box-shadow: none;
    transition: all 0.15s ease;
}}

.timer-pill:hover,
.timer-pill:focus {{
    background-color: #1f1f1f;
    border-color: #666666;
    color: {FG};
}}

.timer-pill-label {{
    font-family: 'JetBrainsMono Nerd Font', monospace;
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 0.8px;
    color: inherit;
}}

.countdown-bar trough {{
    min-height: 3px;
    background-color: #1c1c1c;
    border: none;
    border-radius: 999px;
}}

.countdown-bar progress {{
    min-height: 3px;
    background-color: {ACCENT};
    border: none;
    border-radius: 999px;
}}

.countdown-bar.paused progress {{
    background-color: #525252;
}}

.power-card {{
    background-color: #141414;
    background-image: none;
    border: 1px solid #2a2a2a;
    border-radius: 14px;
    padding: 16px 18px;
    min-width: 170px;
    min-height: 108px;
    box-shadow: none;
    transition: background-color 0.15s ease, border-color 0.15s ease;
}}

.power-card:hover,
.power-card:focus {{
    background-color: {ACCENT};
    border-color: {ACCENT};
}}

.card-icon {{
    font-family: 'JetBrainsMono Nerd Font';
    font-size: 24px;
    font-weight: 700;
    color: {FG};
}}

.power-card:hover .card-icon,
.power-card:focus .card-icon {{
    color: {BG};
}}

.card-keycap {{
    font-family: 'JetBrainsMono Nerd Font', monospace;
    font-size: 10px;
    font-weight: 800;
    color: #999999;
    background-color: #1f1f1f;
    border: 1px solid #363636;
    border-radius: 6px;
    padding: 2px 7px;
}}

.power-card:hover .card-keycap,
.power-card:focus .card-keycap {{
    color: {BG};
    background-color: #e5e5e5;
    border-color: #cccccc;
}}

.card-title {{
    font-size: 13px;
    font-weight: 800;
    letter-spacing: 1.5px;
    color: {FG};
}}

.power-card:hover .card-title,
.power-card:focus .card-title {{
    color: {BG};
}}

.card-subtitle {{
    font-size: 11px;
    font-weight: 500;
    color: #737373;
    margin-top: 2px;
}}

.power-card:hover .card-subtitle,
.power-card:focus .card-subtitle {{
    color: #404040;
}}

.footer-label {{
    font-family: 'JetBrainsMono Nerd Font', monospace;
    font-size: 10px;
    font-weight: 600;
    color: #595959;
    letter-spacing: 0.6px;
    margin-top: 4px;
}}
"""


class PowerMenuWindow(Gtk.Window):
    def __init__(self):
        super().__init__(title="Power Menu")
        self.set_name("powermenu-window")
        self.total_seconds = 30
        self.countdown_seconds = self.total_seconds
        self.paused = False
        self.timer_id = None

        GtkLayerShell.init_for_window(self)
        GtkLayerShell.set_layer(self, GtkLayerShell.Layer.OVERLAY)
        GtkLayerShell.set_keyboard_mode(self, GtkLayerShell.KeyboardMode.EXCLUSIVE)
        GtkLayerShell.set_namespace(self, "powermenu")

        for edge in (
            GtkLayerShell.Edge.LEFT,
            GtkLayerShell.Edge.RIGHT,
            GtkLayerShell.Edge.TOP,
            GtkLayerShell.Edge.BOTTOM,
        ):
            GtkLayerShell.set_anchor(self, edge, True)

        self.build_ui()
        self.connect("key-press-event", self.on_key_press)
        self.start_timer()

    def build_ui(self):
        root_eb = Gtk.EventBox()
        root_eb.get_style_context().add_class("root-box")
        root_eb.connect("button-press-event", self.on_bg_clicked)
        self.add(root_eb)

        outer_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        outer_box.set_valign(Gtk.Align.CENTER)
        outer_box.set_halign(Gtk.Align.CENTER)
        root_eb.add(outer_box)

        dialog_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16)
        dialog_box.get_style_context().add_class("powermenu-dialog")
        outer_box.pack_start(dialog_box, False, False, 0)

        # Header row: title + meta on left, clickable pause/timer pill on right
        header_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=16)
        dialog_box.pack_start(header_row, False, False, 0)

        title_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        title_lbl = Gtk.Label(label="POWER")
        title_lbl.set_halign(Gtk.Align.START)
        title_lbl.get_style_context().add_class("header-title")
        title_col.pack_start(title_lbl, False, False, 0)

        meta_lbl = Gtk.Label(label=get_system_meta())
        meta_lbl.set_halign(Gtk.Align.START)
        meta_lbl.get_style_context().add_class("header-meta")
        title_col.pack_start(meta_lbl, False, False, 0)
        header_row.pack_start(title_col, True, True, 0)

        self.timer_btn = Gtk.Button()
        self.timer_btn.set_relief(Gtk.ReliefStyle.NONE)
        self.timer_btn.set_valign(Gtk.Align.CENTER)
        self.timer_btn.get_style_context().add_class("timer-pill")
        self.timer_btn.connect("clicked", lambda _w: self.toggle_pause())

        self.timer_lbl = Gtk.Label()
        self.timer_lbl.set_use_markup(True)
        self.timer_lbl.get_style_context().add_class("timer-pill-label")
        self.timer_btn.add(self.timer_lbl)
        header_row.pack_end(self.timer_btn, False, False, 0)

        # Slim countdown progress bar
        self.progress = Gtk.ProgressBar()
        self.progress.get_style_context().add_class("countdown-bar")
        self.progress.set_fraction(1.0)
        dialog_box.pack_start(self.progress, False, False, 0)

        self.update_timer_ui()

        # 3x2 Bento Grid
        grid = Gtk.Grid()
        grid.set_row_spacing(12)
        grid.set_column_spacing(12)
        grid.set_column_homogeneous(True)
        grid.set_row_homogeneous(True)
        dialog_box.pack_start(grid, False, False, 0)

        # (Icon, Title, Subtitle, Keycap, Callback)
        self.actions = [
            ("", "SHUTDOWN", "Power off system", "S", self.action_shutdown),
            ("", "REBOOT", "Restart system", "R", self.action_reboot),
            ("", "LOCK", "Lock screen", "L", self.action_lock),
            ("󰍃", "LOGOUT", "End session", "E", self.action_logout),
            ("󰏤", "HIBERNATE", "Save to disk", "H", self.action_hibernate),
            ("", "CANCEL", "Close menu", "ESC", self.action_cancel),
        ]

        self.card_buttons = []
        for idx, (icon, label, subtitle, hotkey, callback) in enumerate(self.actions):
            btn = self._build_card(icon, label, subtitle, hotkey, callback)
            row, col = divmod(idx, 3)
            grid.attach(btn, col, row, 1, 1)
            self.card_buttons.append(btn)

        # Focus Cancel or Shutdown? Focus Lock/first item cleanly without accidentally powering off on Enter
        # Focusing Cancel by default makes accidental double-Enter safe, while hotkeys remain instant
        self.card_buttons[-1].grab_focus()

        footer_lbl = Gtk.Label(
            label="Arrows / Tab navigate  •  Enter confirm  •  P pause timer  •  Esc cancel"
        )
        footer_lbl.get_style_context().add_class("footer-label")
        footer_lbl.set_halign(Gtk.Align.CENTER)
        dialog_box.pack_start(footer_lbl, False, False, 0)

    def _build_card(self, icon, label, subtitle, hotkey, callback):
        btn = Gtk.Button()
        btn.get_style_context().add_class("power-card")
        btn.set_relief(Gtk.ReliefStyle.NONE)
        btn.connect("clicked", lambda _w, cb=callback: cb())

        card_box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        card_box.set_hexpand(True)
        card_box.set_vexpand(True)

        # Top row: icon left, keycap right
        top_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        icon_lbl = Gtk.Label(label=icon)
        icon_lbl.set_halign(Gtk.Align.START)
        icon_lbl.set_valign(Gtk.Align.CENTER)
        icon_lbl.get_style_context().add_class("card-icon")
        top_row.pack_start(icon_lbl, False, False, 0)

        key_lbl = Gtk.Label(label=hotkey)
        key_lbl.set_halign(Gtk.Align.END)
        key_lbl.set_valign(Gtk.Align.START)
        key_lbl.get_style_context().add_class("card-keycap")
        top_row.pack_end(key_lbl, False, False, 0)
        card_box.pack_start(top_row, True, True, 0)

        # Bottom stack: title + subtitle
        text_col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1)
        text_col.set_valign(Gtk.Align.END)
        title_lbl = Gtk.Label(label=label)
        title_lbl.set_halign(Gtk.Align.START)
        title_lbl.get_style_context().add_class("card-title")
        text_col.pack_start(title_lbl, False, False, 0)

        sub_lbl = Gtk.Label(label=subtitle)
        sub_lbl.set_halign(Gtk.Align.START)
        sub_lbl.get_style_context().add_class("card-subtitle")
        text_col.pack_start(sub_lbl, False, False, 0)
        card_box.pack_end(text_col, False, False, 0)

        btn.add(card_box)
        return btn

    def update_timer_ui(self):
        ctx = self.progress.get_style_context()
        if self.paused:
            ctx.add_class("paused")
            self.timer_lbl.set_markup(
                f"PAUSED  <span foreground='#ffffff'>{self.countdown_seconds}s</span>  ▶"
            )
        else:
            ctx.remove_class("paused")
            self.timer_lbl.set_markup(
                f"AUTO OFF  <span foreground='#ffffff'>{self.countdown_seconds}s</span>  ⏸"
            )
        self.progress.set_fraction(max(0.0, self.countdown_seconds / self.total_seconds))

    def toggle_pause(self):
        self.paused = not self.paused
        self.update_timer_ui()

    def start_timer(self):
        if self.timer_id:
            GLib.source_remove(self.timer_id)
        self.timer_id = GLib.timeout_add_seconds(1, self.on_timer_tick)

    def stop_timer(self):
        if self.timer_id:
            GLib.source_remove(self.timer_id)
            self.timer_id = None

    def on_timer_tick(self):
        if self.paused:
            return True
        self.countdown_seconds -= 1
        if self.countdown_seconds <= 0:
            self.progress.set_fraction(0.0)
            self.timer_lbl.set_text("POWERING OFF...")
            self.action_shutdown()
            return False
        self.update_timer_ui()
        return True

    def on_bg_clicked(self, widget, event):
        if event.window == widget.get_window():
            self.action_cancel()
            return True
        return False

    def on_key_press(self, _widget, event):
        keyname = Gdk.keyval_name(event.keyval)
        key_map = {
            "Escape": self.action_cancel,
            "c": self.action_cancel,
            "C": self.action_cancel,
            "q": self.action_cancel,
            "Q": self.action_cancel,
            "s": self.action_shutdown,
            "S": self.action_shutdown,
            "r": self.action_reboot,
            "R": self.action_reboot,
            "l": self.action_lock,
            "L": self.action_lock,
            "e": self.action_logout,
            "E": self.action_logout,
            "o": self.action_logout,
            "O": self.action_logout,
            "h": self.action_hibernate,
            "H": self.action_hibernate,
            "p": self.toggle_pause,
            "P": self.toggle_pause,
        }
        handler = key_map.get(keyname)
        if handler:
            handler()
            return True
        return False

    def action_shutdown(self):
        self.stop_timer()
        subprocess.run(["systemctl", "poweroff"])
        Gtk.main_quit()

    def action_reboot(self):
        self.stop_timer()
        subprocess.run(["systemctl", "reboot"])
        Gtk.main_quit()

    def action_lock(self):
        self.stop_timer()
        subprocess.Popen(["hyprlock"])
        Gtk.main_quit()

    def action_logout(self):
        self.stop_timer()
        subprocess.run(["hyprctl", "dispatch", "exit", "0"])
        Gtk.main_quit()

    def action_hibernate(self):
        self.stop_timer()
        subprocess.run(["systemctl", "hibernate"])
        Gtk.main_quit()

    def action_cancel(self):
        self.stop_timer()
        Gtk.main_quit()


def main():
    style_provider = Gtk.CssProvider()
    style_provider.load_from_data(CSS_TEMPLATE.encode("utf-8"))
    Gtk.StyleContext.add_provider_for_screen(
        Gdk.Screen.get_default(),
        style_provider,
        Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION,
    )

    win = PowerMenuWindow()
    win.show_all()
    Gtk.main()


if __name__ == "__main__":
    main()
