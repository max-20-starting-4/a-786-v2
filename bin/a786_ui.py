#!/usr/bin/env python3
"""Shared theme loader, CSS styling, and anchored popup helpers for a-786 UI."""
import fcntl
import importlib.machinery
import importlib.util
import json
import os
import sys
from pathlib import Path

HOME = Path.home()
APP = Path(__file__).resolve().parent.parent
STATE = Path(os.environ.get("XDG_STATE_HOME", HOME / ".local/state")) / "a-786"
CACHE = Path(os.environ.get("XDG_CACHE_HOME", HOME / ".cache")) / "a-786"
CURRENT = STATE / "current"


def _load_theme_mod():
    path = str(APP / "bin/a-786-theme")
    loader = importlib.machinery.SourceFileLoader("a786_theme_mod", path)
    spec = importlib.util.spec_from_loader("a786_theme_mod", loader)
    mod = importlib.util.module_from_spec(spec)
    loader.exec_module(mod)
    return mod


def load_palette(theme_name=None):
    """Return normalized palette dict for the active (or named) theme."""
    if theme_name is None:
        pj = CURRENT / "palette.json"
        if pj.is_file():
            try:
                return json.loads(pj.read_text())
            except (OSError, ValueError):
                pass
    mod = _load_theme_mod()
    all_themes = mod.themes()
    name = theme_name or mod.current() or "tokyo-night"
    if name not in all_themes:
        name = next(iter(all_themes), None)
    if not name:
        return {
            "background": "#1a1b26",
            "surface": "#24283b",
            "lighter_background": "#24283b",
            "dark_background": "#13141c",
            "foreground": "#a9b1d6",
            "bright_foreground": "#c0caf5",
            "muted": "#565f89",
            "dim": "#565f89",
            "accent": "#7aa2f7",
            "on_accent": "#1a1b26",
            "selection": "#292e42",
            "border_inactive": "#414868",
            "red": "#f7768e",
            "green": "#9ece6a",
            "yellow": "#e0af68",
            "blue": "#7aa2f7",
            "magenta": "#ad8ee6",
            "cyan": "#449dab",
            "mode": "dark",
        }
    return mod.palette(all_themes[name])


def hex_to_rgb(hex_color):
    h = (hex_color or "#000000").lstrip("#")
    if len(h) != 6:
        h = "000000"
    return tuple(int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))


def hex_to_rgba_css(hex_color, alpha=1.0):
    h = (hex_color or "#000000").lstrip("#")
    if len(h) != 6:
        h = "000000"
    r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
    return f"rgba({r}, {g}, {b}, {alpha:.3f})"


def toggle_lock(name):
    """Acquire an exclusive lock for a popup. If already open, kill it and exit."""
    STATE.mkdir(parents=True, exist_ok=True)
    lock_path = STATE / f"ui-{name}.lock"
    pid_path = STATE / f"ui-{name}.pid"
    if pid_path.is_file():
        try:
            old_pid = int(pid_path.read_text().strip())
            if old_pid != os.getpid():
                os.kill(old_pid, 0)
                os.kill(old_pid, 15)  # SIGTERM to toggle closed
                sys.exit(0)
        except (ValueError, ProcessLookupError, PermissionError, OSError):
            pass
    fh = open(lock_path, "w")
    try:
        fcntl.flock(fh, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        sys.exit(0)
    pid_path.write_text(str(os.getpid()))
    return fh, pid_path


def cleanup_lock(fh, pid_path):
    try:
        if pid_path.is_file() and pid_path.read_text().strip() == str(os.getpid()):
            pid_path.unlink(missing_ok=True)
    except OSError:
        pass
    try:
        fh.close()
    except OSError:
        pass


def build_gtk_css(p):
    bg = p["background"]
    surface = p.get("surface", p.get("lighter_background", bg))
    fg = p["foreground"]
    fg_bright = p.get("bright_foreground", fg)
    muted = p.get("dim", p.get("muted", fg))
    accent = p["accent"]
    on_accent = p.get("on_accent", bg)
    border = p.get("border_inactive", muted)
    sel = p.get("selection", surface)
    red = p.get("red", "#f7768e")
    green = p.get("green", "#9ece6a")
    bg_alpha = hex_to_rgba_css(bg, 0.96)
    surface_alpha = hex_to_rgba_css(surface, 0.92)
    accent_dim = hex_to_rgba_css(accent, 0.18)

    return f"""
window.a786-popup {{
    background-color: {bg_alpha};
    color: {fg};
    border: 2px solid {accent};
    border-radius: 0px;
    font-family: "JetBrainsMono Nerd Font", "Noto Sans Mono", monospace;
    font-size: 12px;
}}

.a786-root {{
    padding: 14px;
}}

.a786-title {{
    color: {fg_bright};
    font-size: 14px;
    font-weight: bold;
}}

.a786-subtitle {{
    color: {muted};
    font-size: 10px;
    letter-spacing: 1px;
}}

.a786-section {{
    color: {muted};
    font-size: 10px;
    font-weight: bold;
    letter-spacing: 1px;
    margin-top: 8px;
    margin-bottom: 4px;
}}

.a786-stat-label {{
    color: {muted};
    font-size: 11px;
}}

.a786-stat-value {{
    color: {fg_bright};
    font-size: 11px;
}}

.a786-sep {{
    background-color: {hex_to_rgba_css(border, 0.45)};
    min-height: 1px;
    margin-top: 8px;
    margin-bottom: 8px;
}}

button.a786-btn {{
    background-color: {surface_alpha};
    background-image: none;
    color: {fg};
    border: 1px solid {hex_to_rgba_css(border, 0.6)};
    border-radius: 0px;
    padding: 5px 10px;
    box-shadow: none;
    font-size: 11px;
}}

button.a786-btn:hover {{
    background-color: {sel};
    border-color: {accent};
    color: {fg_bright};
}}

button.a786-btn-active {{
    background-color: {accent_dim};
    border: 1px solid {accent};
    color: {fg_bright};
    font-weight: bold;
}}

button.a786-icon-btn {{
    background: transparent;
    background-image: none;
    border: 1px solid transparent;
    border-radius: 0px;
    color: {muted};
    padding: 4px 7px;
    box-shadow: none;
    font-size: 14px;
}}

button.a786-icon-btn:hover {{
    color: {accent};
    border-color: {hex_to_rgba_css(accent, 0.5)};
    background-color: {accent_dim};
}}

button.a786-row {{
    background-color: transparent;
    background-image: none;
    border: 1px solid transparent;
    border-radius: 0px;
    color: {fg};
    padding: 7px 10px;
    box-shadow: none;
}}

button.a786-row:hover {{
    background-color: {surface_alpha};
    border-color: {hex_to_rgba_css(border, 0.5)};
}}

button.a786-row-connected {{
    background-color: {hex_to_rgba_css(surface, 0.95)};
    border: 1px solid {hex_to_rgba_css(accent, 0.55)};
}}

button.a786-danger {{
    color: {red};
    border-color: {hex_to_rgba_css(red, 0.45)};
}}

button.a786-danger:hover {{
    background-color: {hex_to_rgba_css(red, 0.18)};
    border-color: {red};
}}

switch {{
    background-color: {surface};
    border: 1px solid {border};
    border-radius: 2px;
    min-width: 40px;
    min-height: 20px;
}}

switch:checked {{
    background-color: {accent};
    border-color: {accent};
}}

switch slider {{
    background-color: {fg_bright};
    border-radius: 1px;
    min-width: 16px;
    min-height: 16px;
    margin: 1px;
}}

switch:checked slider {{
    background-color: {on_accent};
}}

entry.a786-entry {{
    background-color: {surface};
    color: {fg_bright};
    border: 1px solid {border};
    border-radius: 0px;
    padding: 5px 8px;
    caret-color: {accent};
}}

entry.a786-entry:focus {{
    border-color: {accent};
}}

scale trough {{
    background-color: {surface};
    border: 1px solid {hex_to_rgba_css(border, 0.5)};
    border-radius: 0px;
    min-height: 6px;
}}

scale highlight {{
    background-color: {accent};
    border-radius: 0px;
}}

scale slider {{
    background-color: {fg_bright};
    border: 1px solid {accent};
    border-radius: 0px;
    min-width: 12px;
    min-height: 16px;
}}

.a786-ok {{ color: {green}; }}
.a786-err {{ color: {red}; }}
.a786-accent {{ color: {accent}; }}

calendar {{
    background-color: {bg};
    color: {fg};
    border: 1px solid {hex_to_rgba_css(border, 0.4)};
    padding: 4px;
}}

calendar:selected {{
    background-color: {accent};
    color: {on_accent};
    font-weight: bold;
}}

calendar.header {{
    background-color: {surface};
    color: {fg_bright};
    font-weight: bold;
}}

scrolledwindow scrollbar slider {{
    background-color: {hex_to_rgba_css(border, 0.7)};
    border-radius: 0px;
    min-width: 5px;
}}

scrolledwindow scrollbar slider:hover {{
    background-color: {accent};
}}
"""


def get_monitor_geometry(window):
    """Return (x, y, width, height) of the monitor under the mouse pointer."""
    from gi.repository import Gdk
    display = Gdk.Display.get_default()
    seat = display.get_default_seat()
    pointer = seat.get_pointer()
    _, px, py = pointer.get_position()
    mon = display.get_monitor_at_point(px, py) or display.get_primary_monitor() or display.get_monitor(0)
    geo = mon.get_geometry()
    return geo.x, geo.y, geo.width, geo.height


def position_under_bar(window, anchor="right", width=380, bar_height=34, margin=10):
    """Move popup window neatly beneath the Polybar on the active monitor."""
    mx, my, mw, _mh = get_monitor_geometry(window)
    if anchor == "center":
        x = mx + (mw - width) // 2
    elif anchor == "left":
        x = mx + margin
    else:
        x = mx + mw - width - margin
    y = my + bar_height + 6
    window.move(x, y)
