#!/usr/bin/env python3
"""Render crisp miniature desktop preview cards for any theme (built-in or community).

Generates a 640x400 PNG showing a realistic Omarchy-style desktop layout:
top bar, terminal with colored code, btop system monitor with live-style graphs,
and a file manager with folders — all colored strictly from the theme palette.
"""
import importlib.machinery
import importlib.util
import math
import os
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

APP = Path(__file__).resolve().parent.parent
CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "a-786" / "previews"
W, H = 640, 360
S = 2  # draw at twice the size so the large preview stays sharp


def _up(v):
    return [_up(i) for i in v] if isinstance(v, (list, tuple)) else v * S


class _Scaled:
    """ImageDraw that takes 640x360 coordinates."""

    def __init__(self, draw):
        self.draw = draw

    def __getattr__(self, name):
        def call(xy, *a, **k):
            for key in ("width", "radius"):
                if key in k:
                    k[key] *= S
            flat = _up(xy)
            if isinstance(flat, list):
                flat = [tuple(i) if isinstance(i, list) else i for i in flat]
            return getattr(self.draw, name)(flat, *a, **k)
        return call


def _rgb(hex_c, alpha=255):
    h = (hex_c or "#1a1b26").lstrip("#")
    if len(h) != 6:
        h = "1a1b26"
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)


def _mix(a, b, t):
    ra, ga, ba, _ = _rgb(a)
    rb, gb, bb, _ = _rgb(b)
    return (int(ra * (1 - t) + rb * t), int(ga * (1 - t) + gb * t), int(ba * (1 - t) + bb * t), 255)


def _font(size, bold=False):
    size *= S
    candidates = [
        "/usr/share/fonts/TTF/JetBrainsMonoNerdFont-Regular.ttf",
        "/usr/share/fonts/TTF/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    if bold:
        candidates = [
            "/usr/share/fonts/TTF/JetBrainsMonoNerdFont-Bold.ttf",
            "/usr/share/fonts/TTF/DejaVuSansMono-Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf",
        ] + candidates
    for c in candidates:
        if os.path.isfile(c):
            try:
                return ImageFont.truetype(c, size)
            except OSError:
                pass
    return ImageFont.load_default()


def render_theme_preview(colors, wallpaper_path=None, out_path=None):
    """Render a 640x400 desktop mockup preview image and return PIL Image (and optionally save)."""
    bg = colors["background"]
    surf = colors.get("surface", colors.get("lighter_background", bg))
    fg = colors["foreground"]
    fg_b = colors.get("bright_foreground", fg)
    muted = colors.get("dim", colors.get("muted", fg))
    accent = colors["accent"]
    on_accent = colors.get("on_accent", bg)
    red = colors.get("red", accent)
    green = colors.get("green", accent)
    yellow = colors.get("yellow", accent)
    blue = colors.get("blue", accent)
    magenta = colors.get("magenta", accent)
    cyan = colors.get("cyan", accent)

    # Backdrop: wallpaper if available, otherwise subtle palette gradient
    canvas = None
    if wallpaper_path and Path(wallpaper_path).is_file():
        try:
            wp = Image.open(wallpaper_path).convert("RGBA")
            scale = max(W * S / wp.width, H * S / wp.height)
            nw, nh = int(wp.width * scale) + 1, int(wp.height * scale) + 1
            wp = wp.resize((nw, nh), Image.Resampling.LANCZOS)
            left, top = (nw - W * S) // 2, (nh - H * S) // 2
            canvas = wp.crop((left, top, left + W * S, top + H * S)).filter(ImageFilter.GaussianBlur(1.5))
            # Darken slightly for crisp window separation
            tint = Image.new("RGBA", (W * S, H * S), _rgb(bg, 65))
            canvas = Image.alpha_composite(canvas, tint)
        except Exception:
            canvas = None

    if canvas is None:
        canvas = Image.new("RGBA", (W * S, H * S))
        px = canvas.load()
        c_top = _rgb(colors.get("dark_background", bg))
        c_bot = _mix(bg, accent, 0.25)
        for y in range(H * S):
            t = y / (H * S)
            r = int(c_top[0] * (1 - t) + c_bot[0] * t)
            g = int(c_top[1] * (1 - t) + c_bot[1] * t)
            b = int(c_top[2] * (1 - t) + c_bot[2] * t)
            for x in range(W * S):
                px[x, y] = (r, g, b, 255)

    draw = _Scaled(ImageDraw.Draw(canvas, "RGBA"))
    f_sm = _font(9)
    f_xs = _font(8)
    f_md = _font(10, bold=True)

    # Top bar
    bar_h = 20
    draw.rectangle((0, 0, W, bar_h), fill=_rgb(bg, 240))
    for i in range(1, 6):
        wx = 10 + (i - 1) * 16
        if i == 1:
            draw.rectangle((wx - 2, 3, wx + 10, bar_h - 3), fill=_rgb(accent))
            draw.text((wx + 1, 5), str(i), fill=_rgb(on_accent), font=f_xs)
        else:
            draw.text((wx + 1, 5), str(i), fill=_rgb(muted), font=f_xs)
    draw.text((W // 2 - 28, 5), "Tue  16:00", fill=_rgb(fg_b), font=f_xs)
    for idx, col in enumerate((muted, muted, accent, fg)):
        rx = W - 18 - idx * 14
        draw.ellipse((rx - 3, 7, rx + 3, 13), fill=_rgb(col))

    # Window geometry (matching Omarchy preview layout: left terminal, top-right btop, bottom-right files)
    pad = 10
    top_y = bar_h + pad
    left_w = 300
    right_x = pad + left_w + pad
    right_w = W - right_x - pad
    full_h = H - top_y - pad
    btop_h = int(full_h * 0.56)
    fm_y = top_y + btop_h + pad
    fm_h = H - fm_y - pad

    def win_frame(x, y, w, h, border_c):
        draw.rectangle((x, y, x + w, y + h), fill=_rgb(bg, 232), outline=_rgb(border_c), width=2)

    # 1. Left Terminal Window (focused with accent border)
    win_frame(pad, top_y, left_w, full_h, accent)
    tx, ty = pad + 10, top_y + 10
    code_lines = [
        (muted, "# a-786 theme engine"),
        (magenta, "def "), (blue, "apply_theme"), (fg, "(name):"),
        (cyan, "    palette "), (fg, "= load("), (green, '"colors.toml"'), (fg, ")"),
        (magenta, "    for "), (fg, "app "), (magenta, "in "), (yellow, "TARGETS"), (fg, ":"),
        (blue, "        render"), (fg, "(app, palette)"),
        (blue, "        reload"), (fg, "(app)"),
        (muted, "# switch wallpaper smoothly"),
        (cyan, "    wall "), (fg, "= next_image(name)"),
        (blue, "    set_background"), (fg, "(wall)"),
        (green, '    return "done"'),
    ]
    row_tokens = [
        [(muted, "# a-786 theme engine")],
        [(magenta, "def "), (blue, "apply_theme"), (fg, "(name):")],
        [(cyan, "  palette "), (fg, "= load("), (green, '"colors.toml"'), (fg, ")")],
        [(magenta, "  for "), (fg, "app "), (magenta, "in "), (yellow, "TARGETS"), (fg, ":")],
        [(blue, "    render"), (fg, "(app, palette)")],
        [(blue, "    reload"), (fg, "(app)")],
        [(muted, "")],
        [(muted, "# wallpaper & gtk sync")],
        [(cyan, "  wall "), (fg, "= pick_wallpaper(name)")],
        [(blue, "  set_bg"), (fg, "(wall)")],
        [(blue, "  update_gtk"), (fg, "(palette[", ), (green, "'mode'"), (fg, "])")],
        [(green, '  return "ok"')],
        [(muted, "")],
        [(accent, "❯ "), (fg_b, "a-786-theme list")],
        [(cyan, "afterglow  "), (yellow, "catppuccin  "), (green, "ethereal")],
        [(magenta, "everforest "), (blue, "gruvbox     "), (red, "hackerman")],
        [(fg, "kanagawa   "), (accent, "nord        "), (green, "rose-pine")],
        [(yellow, "starship   "), (cyan, "tokyo-night "), (muted, "vantablack")],
        [(muted, "")],
        [(accent, "❯ "), (fg_b, "ls -la ~/.config/a-786")],
        [(blue, "drwxr-xr-x "), (fg, "backgrounds/")],
        [(green, "-rwxr-xr-x "), (fg, "a-786-carousel")],
        [(green, "-rwxr-xr-x "), (fg, "a-786-panel")],
        [(fg, "-rw-r--r-- "), (yellow, "palette.json")],
    ]
    del code_lines
    cy = ty
    for tokens in row_tokens:
        if cy + 12 > top_y + full_h - 10:
            break
        cx = tx
        for col, txt in tokens:
            draw.text((cx, cy), txt, fill=_rgb(col), font=f_sm)
            cx += len(txt) * 5.4
        cy += 13

    # 2. Top-Right btop window
    win_frame(right_x, top_y, right_w, btop_h, colors.get("border_inactive", muted))
    # CPU box
    bx, by, bw, bh = right_x + 8, top_y + 8, right_w - 16, int(btop_h * 0.45)
    draw.rectangle((bx, by, bx + bw, by + bh), outline=_rgb(magenta), width=1)
    draw.rectangle((bx + 6, by - 5, bx + 32, by + 5), fill=_rgb(bg))
    draw.text((bx + 8, by - 5), "cpu", fill=_rgb(magenta), font=f_xs)
    # Graph waves inside CPU box
    pts = []
    for i in range(0, bw - 8, 4):
        amp = 0.25 + 0.45 * abs(math.sin(i * 0.08)) * math.cos(i * 0.03)
        gy = max(by + 10, min(by + bh - 6, by + bh - 8 - int(amp * (bh - 22))))
        pts.append((bx + 4 + i, gy))
    if len(pts) >= 2:
        draw.line(pts, fill=_rgb(cyan), width=2)
        draw.line([(x, min(y + 5, by + bh - 5)) for x, y in pts], fill=_rgb(magenta), width=1)

    # Mem box (bottom left of btop)
    my = by + bh + 8
    mh = top_y + btop_h - my - 8
    mw = (bw - 8) // 2
    draw.rectangle((bx, my, bx + mw, my + mh), outline=_rgb(green), width=1)
    draw.rectangle((bx + 6, my - 5, bx + 32, my + 5), fill=_rgb(bg))
    draw.text((bx + 8, my - 5), "mem", fill=_rgb(green), font=f_xs)
    for r, (lbl, frac, col) in enumerate([("Used", 0.42, green), ("Buff", 0.25, cyan), ("Free", 0.78, blue)]):
        ry = my + 12 + r * 18
        if ry + 8 > my + mh:
            break
        draw.text((bx + 6, ry), lbl, fill=_rgb(fg), font=f_xs)
        bar_x, bar_w = bx + 34, mw - 42
        draw.rectangle((bar_x, ry + 1, bar_x + bar_w, ry + 7), fill=_rgb(surf))
        draw.rectangle((bar_x, ry + 1, bar_x + int(bar_w * frac), ry + 7), fill=_rgb(col))

    # Net box (bottom right of btop)
    nx = bx + mw + 8
    draw.rectangle((nx, my, nx + mw, my + mh), outline=_rgb(red), width=1)
    draw.rectangle((nx + 6, my - 5, nx + 30, my + 5), fill=_rgb(bg))
    draw.text((nx + 8, my - 5), "net", fill=_rgb(red), font=f_xs)
    npts = []
    for i in range(0, mw - 10, 4):
        amp = 0.2 + 0.5 * abs(math.sin(i * 0.14 + 1.0))
        npts.append((nx + 5 + i, my + mh - 6 - int(amp * max(mh - 20, 8))))
    if len(npts) >= 2:
        draw.line(npts, fill=_rgb(yellow), width=2)

    # 3. Bottom-Right File Manager window
    win_frame(right_x, fm_y, right_w, fm_h, colors.get("border_inactive", muted))
    sb_w = 72
    draw.rectangle((right_x + 2, fm_y + 2, right_x + sb_w, fm_y + fm_h - 2), fill=_rgb(surf, 240))
    for i, item in enumerate(("Home", "Desktop", "Docs", "Music", "Pictures")):
        iy = fm_y + 12 + i * 20
        if iy + 12 > fm_y + fm_h:
            break
        if i == 0:
            draw.rectangle((right_x + 6, iy - 2, right_x + sb_w - 6, iy + 13), fill=_rgb(accent, 60))
        draw.text((right_x + 12, iy), item, fill=_rgb(fg_b if i == 0 else muted), font=f_xs)

    draw.text((right_x + sb_w + 12, fm_y + 8), "Home", fill=_rgb(fg_b), font=f_md)
    folders = ["Desktop", "Documents", "Downloads", "Music", "Pictures", "Videos"]
    col_w = (right_w - sb_w - 20) // 3
    for idx, fname in enumerate(folders):
        fc, fr = idx % 3, idx // 3
        fx = right_x + sb_w + 14 + fc * col_w
        fy = fm_y + 30 + fr * 52
        if fy + 40 > fm_y + fm_h:
            break
        # Folder glyph
        draw.rectangle((fx, fy + 4, fx + 34, fy + 26), fill=_rgb(accent), outline=_rgb(colors.get("dark_background", bg)), width=1)
        draw.rectangle((fx, fy, fx + 14, fy + 6), fill=_rgb(accent))
        draw.text((fx - 2, fy + 29), fname, fill=_rgb(fg), font=f_xs)

    out = canvas.convert("RGB")
    if out_path is not None:
        out_path = Path(out_path)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out.save(out_path, "PNG", optimize=True)
    return out


def ensure_preview(name, colors, wallpaper_path=None):
    """Get cached preview PNG path for theme `name`, regenerating if key changed."""
    CACHE.mkdir(parents=True, exist_ok=True)
    png = CACHE / f"{name}.png"
    tag = CACHE / f"{name}.key"
    key = f"v2|{wallpaper_path or ''}|{colors['background']}|{colors['accent']}|{colors['foreground']}|{colors.get('red', '')}"
    if png.is_file() and tag.is_file():
        try:
            if tag.read_text() == key:
                return png
        except OSError:
            pass
    render_theme_preview(colors, wallpaper_path=wallpaper_path, out_path=png)
    tag.write_text(key)
    return png


if __name__ == "__main__":
    import sys
    loader = importlib.machinery.SourceFileLoader("t", str(APP / "bin/a-786-theme"))
    t = importlib.util.module_from_spec(importlib.util.spec_from_loader("t", loader))
    loader.exec_module(t)
    names = sys.argv[1:] or list(t.themes())
    for n in names:
        d = t.themes().get(n)
        if not d:
            continue
        walls = t.wallpapers(n)
        p = ensure_preview(n, t.palette(d), walls[0] if walls else None)
        print(f"{n}\t{p}")
