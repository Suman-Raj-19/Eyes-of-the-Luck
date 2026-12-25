#!/usr/bin/env python3
"""
Eyes of the Luck — Color ASCII Animation Generator
--------------------------------------------------
Features:
  - Full-color high-density ASCII eyes (default COLS=188) with smooth
    highlight rolloff (zero blown-out white center patch) and soft cell glow.
  - Real pixel-aligned CLOSED -> OPEN -> BLINK eye animation using
    assets/eyes_closed.png + assets/eyes.png with subtle eyelid sweep.
  - Subtle radial edge vignette + delicate catchlight twinkle + breathing glow.
  - Elegant fade-in caption ("Eyes of the Luck") after eyes open.
  - Authentic dark-theme VS Code window live-typing the script.
  - Exports both Mobile (9:16, 1080x1920) & Laptop (16:9, 1920x1080) MP4s
    plus dual-frame JSON for the responsive standalone index.html viewer.

No audio is required; pass --audio assets/ruposh.mp3 to mux synced music.
Requirements: Python 3.9+, numpy, Pillow, ffmpeg (on PATH).
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
RAMP = " .':,;i!t+?*%#@"
BG_CANVAS = np.array([5, 5, 16], dtype=np.float32)       # Deep navy-black
BG_TINT = 0.28                                          # Soft cell halo (silky texture)
BG_FRAME = (13, 13, 18)                                 # Outer shell bg
WIN_BG = (10, 10, 16)
WIN_BAR = (28, 28, 36)
WIN_BORDER = (46, 46, 58)

VSC_TITLE = (46, 46, 50)
VSC_ACTIVITY = (37, 37, 41)
VSC_TAB = (37, 37, 38)
VSC_TAB_ACTIVE = (30, 30, 30)
VSC_EDITOR = (30, 30, 30)
VSC_STATUS = (0, 122, 204)
VSC_GUTTER = (110, 118, 129)

FPS = 30
DURATION = 21.6
INTRO_SEC = 4.2
COLS_DEFAULT = 188
SEED = 7
TITLE_DEFAULT = "Eyes of the Luck — color ascii"
CAPTION_DEFAULT = "Eyes of the Luck"

MONO_CANDIDATES = [
    "/System/Library/Fonts/Menlo.ttc",
    "/System/Library/Fonts/Supplemental/Andale Mono.ttf",
    "/System/Library/Fonts/Supplemental/Courier New.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf",
    "C:/Windows/Fonts/consola.ttf",
    "C:/Windows/Fonts/cour.ttf",
]

UI_CANDIDATES = [
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "C:/Windows/Fonts/segoeui.ttf",
]

SHOWCASE_CODE = '''import numpy as np
from PIL import Image

# Eyes of the Luck — Color ASCII Config
OPEN_PATH = "assets/eyes.png"
CLOSED_PATH = "assets/eyes_closed.png"
RAMP = " .':,;i!t+?*%#@"
COLS = 188
INTRO = 4.2
SEED = 7
BG_TINT = 0.28

def balance_skin(rgb):
    """Soft highlight rolloff keeps warm tones silky."""
    lum = (
        0.299 * rgb[..., 0]
        + 0.587 * rgb[..., 1]
        + 0.114 * rgb[..., 2]
    )
    hi = np.clip((lum - 135.0) / 65.0, 0.0, 1.0)
    bal = rgb * (1.0 - 0.16 * hi[..., None])
    bal[..., 0] *= 1.04
    bal[..., 1] *= 0.96
    bal[..., 2] *= 0.88
    return bal

def eye_openness(t):
    """Smooth closed -> open -> double-blink curve."""
    if t < 4.3:
        return 0.0  # Softly closed during reveal
    if t < 5.4:
        p = (t - 4.3) / 1.1
        return p * p * (3.0 - 2.0 * p)  # Open
    # Natural blinks synced across Ruposh (21.6s)
    b1 = np.exp(-((t - 8.0) / 0.14) ** 2)
    b2 = np.exp(-((t - 12.6) / 0.14) ** 2)
    b3 = np.exp(-((t - 17.2) / 0.14) ** 2)
    return float(np.clip(1.0 - max(b1, b2, b3), 0.0, 1.0))

def blend_eyes(open_rgb, closed_rgb, openness):
    """Blend aligned eyelids smoothly frame-by-frame."""
    return closed_rgb + (open_rgb - closed_rgb) * openness

def render_ascii(img_open, img_closed, t):
    op = eye_openness(t)
    frame = blend_eyes(img_open, img_closed, op)
    # Seeded random cell-by-cell reveal + vignette
    prog = min(1.0, t / INTRO)
    alpha = np.clip((prog * 1.18 - order) / 0.16, 0, 1)
    return frame, alpha  # -> Eyes of the Luck

if __name__ == "__main__":
    print("Rendering Eyes of the Luck...")
    # Mobile 9:16 + Laptop 16:9 + Ruposh audio
'''


# ---------------------------------------------------------------------------
# Font & glyph atlas helpers
# ---------------------------------------------------------------------------
def load_font(candidates: List[str], size: int) -> ImageFont.FreeTypeFont:
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def build_glyph_atlas(font: ImageFont.FreeTypeFont, font_size: int) -> Tuple[np.ndarray, int, int]:
    """Pre-render grayscale alpha masks for every glyph in RAMP."""
    probe_draw = ImageDraw.Draw(Image.new("L", (64, 64), 0))
    cell_w = max(3, int(round(probe_draw.textlength("M", font=font))))
    cell_h = max(5, int(round(font_size * 1.08)))

    atlas = np.zeros((len(RAMP), cell_h, cell_w), dtype=np.float32)
    y_off = -max(0, int(round(font_size * 0.10)))
    for i, ch in enumerate(RAMP):
        tile = Image.new("L", (cell_w, cell_h), 0)
        ImageDraw.Draw(tile).text((0, y_off), ch, font=font, fill=255)
        atlas[i] = np.array(tile, dtype=np.float32) / 255.0

    atlas = np.power(np.clip(atlas * 1.18, 0.0, 1.0), 0.86)
    return atlas, cell_w, cell_h


# ---------------------------------------------------------------------------
# Image balancing & ASCII math
# ---------------------------------------------------------------------------
def auto_crop(img: Image.Image, threshold: int = 12) -> Image.Image:
    gray = np.array(img.convert("L"))
    ys, xs = np.where(gray > threshold)
    if len(ys) == 0:
        return img
    return img.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))


def balance_tone(rgb: np.ndarray) -> np.ndarray:
    """Warm highlight-safe skin curve (zero flat white forehead/nose glare)."""
    lum_raw = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    hi_mask = np.clip((lum_raw - 135.0) / 65.0, 0.0, 1.0)
    balanced = rgb * (1.0 - 0.16 * hi_mask[..., None])
    balanced[..., 0] *= 1.04
    balanced[..., 1] *= 0.96
    balanced[..., 2] *= 0.88
    return balanced


def build_dual_grids(
    img_open: Image.Image,
    img_closed: Optional[Image.Image],
    cols: int,
    char_aspect: float,
) -> Dict[str, np.ndarray]:
    """
    Build pixel-locked open & closed color ASCII grids sharing exact
    luminance normalization bounds, vignette, and reveal schedule.
    """
    w, h = img_open.size
    rows = max(16, int(round(cols * (h / w) * char_aspect)))

    small_open = np.array(img_open.resize((cols, rows), Image.Resampling.LANCZOS), dtype=np.float32)
    bal_open = balance_tone(small_open)
    lum_open = 0.299 * bal_open[..., 0] + 0.587 * bal_open[..., 1] + 0.114 * bal_open[..., 2]
    lo = float(np.percentile(lum_open, 1.5))
    hi = float(np.percentile(lum_open, 99.5))
    span = max(hi - lo, 1.0)

    def to_grid(bal: np.ndarray) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        lum = 0.299 * bal[..., 0] + 0.587 * bal[..., 1] + 0.114 * bal[..., 2]
        lum_n = np.clip((lum - lo) / span, 0.0, 1.0)
        density = np.clip(0.08 + 0.80 * np.power(lum_n, 1.05), 0.0, 1.0)
        idx = np.clip(np.round(density * (len(RAMP) - 1)).astype(np.int32), 0, len(RAMP) - 1)
        rgb = np.clip(bal * 1.09 + 3.0, 0.0, 216.0)
        return rgb.astype(np.float32), idx.astype(np.int32), lum_n.astype(np.float32)

    rgb_open, idx_open, lum_n_open = to_grid(bal_open)

    if img_closed is not None:
        if img_closed.size != img_open.size:
            img_closed = img_closed.resize(img_open.size, Image.Resampling.LANCZOS)
        small_closed = np.array(img_closed.resize((cols, rows), Image.Resampling.LANCZOS), dtype=np.float32)
        rgb_closed, idx_closed, lum_n_closed = to_grid(balance_tone(small_closed))
    else:
        rgb_closed, idx_closed, lum_n_closed = rgb_open.copy(), idx_open.copy(), lum_n_open.copy()

    # Soft elliptical edge vignette keeps viewer's focus warmly centered on both eyes
    yy, xx = np.mgrid[0:rows, 0:cols]
    ny = (yy - rows * 0.54) / max(rows * 0.62, 1.0)
    nx = (xx - cols * 0.49) / max(cols * 0.62, 1.0)
    dist2 = nx * nx + ny * ny
    vignette = np.clip(1.0 - 0.28 * np.maximum(dist2 - 0.35, 0.0), 0.62, 1.0).astype(np.float32)

    # Subtle eye-band catchlight mask for delicate iris sparkle when open
    eye_band = (
        np.exp(-((yy - rows * 0.66) / max(rows * 0.16, 1.0)) ** 2)
        * (np.exp(-((xx - cols * 0.25) / max(cols * 0.12, 1.0)) ** 2)
           + np.exp(-((xx - cols * 0.72) / max(cols * 0.12, 1.0)) ** 2))
    ).astype(np.float32)

    rng = np.random.default_rng(SEED)
    order = rng.random((rows, cols)).astype(np.float32)

    return {
        "rows": rows,
        "cols": cols,
        "rgb_open": rgb_open,
        "idx_open": idx_open,
        "lum_open": lum_n_open,
        "rgb_closed": rgb_closed,
        "idx_closed": idx_closed,
        "lum_closed": lum_n_closed,
        "vignette": vignette,
        "eye_band": eye_band,
        "order": order,
    }


def eye_openness_at(t: float, duration: float, intro: float) -> float:
    """
    Smooth closed -> open -> natural double-blink curve:
      - Closed during cell-by-cell reveal intro
      - Slowly awakens open right after intro completes
      - Natural blink #1 around ~8.0s and blink #2 around ~10.8s
    """
    open_start = intro + 0.1
    open_end = open_start + 1.15
    if t <= open_start:
        return 0.0
    if t < open_end:
        p = (t - open_start) / (open_end - open_start)
        return p * p * (3.0 - 2.0 * p)

    # Natural blinks spaced evenly across the song duration
    blinks = [8.0, 12.6, 17.2] if duration >= 19.0 else [min(duration - 3.6, 8.0), min(duration - 1.5, 10.8)]
    dip = max(math.exp(-((t - bc) / 0.14) ** 2) for bc in blinks)
    return float(max(0.0, min(1.0, 1.0 - dip)))


def render_ascii_panel(
    atlas: np.ndarray,
    grid: Dict[str, np.ndarray],
    t: float,
    duration: float,
    intro: float,
    panel_w: int,
    panel_h: int,
    cell_w: int,
    cell_h: int,
    caption: str,
    caption_font: ImageFont.FreeTypeFont,
) -> np.ndarray:
    rows, cols = grid["rows"], grid["cols"]
    grid_h = rows * cell_h
    grid_w = cols * cell_w

    # 1. Seeded random reveal progress (0..1)
    prog = min(1.0, t / max(intro, 0.001))
    prog_eased = 1.0 - (1.0 - prog) ** 1.35
    order = grid["order"]
    alpha = np.clip((prog_eased * 1.18 - order) / 0.16, 0.0, 1.0)
    alpha = alpha * alpha * (3.0 - 2.0 * alpha)
    spark = np.exp(-((prog_eased * 1.18 - order - 0.06) / 0.045) ** 2) * (1.0 if prog < 1.0 else 0.0)

    # 2. Smooth dual-frame eyelid openness with subtle vertical lid-sweep
    op = eye_openness_at(t, duration, intro)
    if op <= 0.001:
        rgb = grid["rgb_closed"]
        idx = grid["idx_closed"]
        lum_n = grid["lum_closed"]
    elif op >= 0.999:
        rgb = grid["rgb_open"]
        idx = grid["idx_open"]
        lum_n = grid["lum_open"]
    else:
        # Slight upward-to-downward eyelid wipe across eye rows for organic feel
        rr_norm = np.linspace(0.0, 1.0, rows, dtype=np.float32)[:, None]
        local_op = np.clip((op * 1.25 - (1.0 - rr_norm) * 0.25), 0.0, 1.0)
        rgb = grid["rgb_closed"] + (grid["rgb_open"] - grid["rgb_closed"]) * local_op[..., None]
        lum_n = grid["lum_closed"] + (grid["lum_open"] - grid["lum_closed"]) * local_op
        # Crossfade glyph index smoothly
        idx = np.round(grid["idx_closed"] + (grid["idx_open"] - grid["idx_closed"]) * local_op).astype(np.int32)
        idx = np.clip(idx, 0, len(RAMP) - 1)

    # 3. Living breathing luminosity, vignette, & subtle eye sparkle
    rr, cc = np.ogrid[:rows, :cols]
    wave = 1.0 + 0.035 * np.sin(t * 1.6 + cc * 0.08 - rr * 0.12)
    iris_lift = 1.0 + 0.08 * op * grid["eye_band"]
    twinkle = np.where((lum_n > 0.78) & (op > 0.5), 1.0 + 0.09 * np.sin(t * 4.2 + cc * 0.6), 1.0)

    spark_rgb = np.array([232.0, 192.0, 160.0], dtype=np.float32)
    cell_rgb = rgb * (wave * iris_lift * twinkle * grid["vignette"])[..., None]
    cell_rgb = cell_rgb + spark[..., None] * spark_rgb * 0.22
    cell_rgb = np.clip(cell_rgb, 0.0, 232.0)
    cell_alpha = np.clip(alpha + spark * 0.12, 0.0, 1.0)

    glyphs = atlas[idx] * cell_alpha[:, :, None, None]
    mask = glyphs.transpose(0, 2, 1, 3).reshape(grid_h, grid_w, 1)
    color_grid = np.repeat(np.repeat(cell_rgb, cell_h, axis=0), cell_w, axis=1)
    alpha_grid = np.repeat(np.repeat(cell_alpha, cell_h, axis=0), cell_w, axis=1)[..., None]

    cell_bg = BG_CANVAS * (1.0 - BG_TINT * alpha_grid) + color_grid * (BG_TINT * alpha_grid)
    rendered_u8 = np.clip(cell_bg * (1.0 - mask) + color_grid * mask, 0, 255).astype(np.uint8)

    # Center inside panel with sleek letterbox bars
    canvas = np.empty((panel_h, panel_w, 3), dtype=np.uint8)
    canvas[:] = (5, 5, 14)

    ox = (panel_w - grid_w) // 2
    oy = (panel_h - grid_h) // 2 - int(round(panel_h * 0.02))
    src_x0, src_y0 = max(0, -ox), max(0, -oy)
    dst_x0, dst_y0 = max(0, ox), max(0, oy)
    copy_w = min(grid_w - src_x0, panel_w - dst_x0)
    copy_h = min(grid_h - src_y0, panel_h - dst_y0)
    canvas[dst_y0 : dst_y0 + copy_h, dst_x0 : dst_x0 + copy_w] = rendered_u8[
        src_y0 : src_y0 + copy_h, src_x0 : src_x0 + copy_w
    ]

    # Subtle fade-in caption below eyes once they open
    if caption and t > intro + 1.0:
        cap_a = min(1.0, (t - (intro + 1.0)) / 1.4)
        cap_a = cap_a * cap_a * (3.0 - 2.0 * cap_a)
        pil_c = Image.fromarray(canvas)
        d = ImageDraw.Draw(pil_c)
        spaced = "  ".join(list(caption))
        tw = d.textlength(spaced, font=caption_font)
        cy = min(panel_h - 46, dst_y0 + copy_h + max(24, int(round(panel_h * 0.045))))
        # Subtle warm silver-peach tint blended against dark canvas
        fg = (
            int(5 + (214 - 5) * cap_a * 0.78),
            int(5 + (182 - 5) * cap_a * 0.78),
            int(14 + (164 - 14) * cap_a * 0.78),
        )
        d.text(((panel_w - tw) / 2, cy), spaced, font=caption_font, fill=fg)
        canvas = np.array(pil_c)

    return canvas


# ---------------------------------------------------------------------------
# VS Code live typing renderer
# ---------------------------------------------------------------------------
PY_KEYWORDS = {
    "import", "from", "def", "return", "if", "else", "elif", "for", "in",
    "as", "with", "not", "and", "or", "True", "False", "None", "pass",
}
PY_BUILTINS = {
    "np", "Image", "len", "max", "min", "int", "float", "print", "clip", "exp",
}
TOKEN_RE = re.compile(
    r'(#.*$)|(""".*?"""|"[^"]*"|\'[^\']*\')|(\b\d+(?:\.\d+)?\b)|(\b[A-Za-z_][A-Za-z0-9_]*\b)'
)


def tokenize_line(line: str) -> List[Tuple[str, Tuple[int, int, int]]]:
    tokens: List[Tuple[str, Tuple[int, int, int]]] = []
    pos = 0
    for m in TOKEN_RE.finditer(line):
        if m.start() > pos:
            tokens.append((line[pos : m.start()], (212, 212, 212)))
        txt = m.group(0)
        if m.group(1):
            col = (106, 153, 85)
        elif m.group(2):
            col = (206, 145, 120)
        elif m.group(3):
            col = (181, 206, 168)
        else:
            if txt in PY_KEYWORDS:
                col = (197, 134, 192) if txt in {"import", "from", "return", "if", "else", "elif", "for", "in"} else (86, 156, 214)
            elif txt in PY_BUILTINS:
                col = (78, 201, 176)
            elif txt.isupper() and len(txt) > 1:
                col = (79, 193, 255)
            else:
                after = line[m.end() : m.end() + 1]
                col = (220, 220, 170) if after == "(" else (156, 220, 254)
        tokens.append((txt, col))
        pos = m.end()
    if pos < len(line):
        tokens.append((line[pos:], (212, 212, 212)))
    return tokens


def draw_macos_chrome(
    draw: ImageDraw.ImageDraw, x: int, y: int, w: int, h: int, title: str, ui_font: ImageFont.FreeTypeFont
) -> Tuple[int, int, int, int]:
    bar_h = max(34, int(round(h * 0.052)))
    radius = 16
    draw.rounded_rectangle([x, y, x + w, y + h], radius=radius, fill=WIN_BG, outline=WIN_BORDER, width=2)
    draw.rounded_rectangle([x + 1, y + 1, x + w - 1, y + bar_h], radius=radius, fill=WIN_BAR)
    draw.rectangle([x + 1, y + bar_h - radius, x + w - 1, y + bar_h], fill=WIN_BAR)
    draw.line([(x + 1, y + bar_h), (x + w - 1, y + bar_h)], fill=WIN_BORDER, width=1)

    dot_r = max(6, bar_h // 6)
    cy = y + bar_h // 2
    for i, color in enumerate([(255, 95, 87), (254, 188, 46), (40, 200, 64)]):
        cx = x + 22 + i * (dot_r * 3)
        draw.ellipse([cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r], fill=color)

    tw = draw.textlength(title, font=ui_font)
    th = int(bar_h * 0.42)
    draw.text((x + (w - tw) / 2, y + (bar_h - th) / 2 - 2), title, font=ui_font, fill=(165, 168, 184))
    return x + 4, y + bar_h + 2, w - 8, h - bar_h - 6


class VSCodePanelRenderer:
    def __init__(self, x: int, y: int, w: int, h: int, code: str, code_font_size: int):
        self.x, self.y, self.w, self.h = x, y, w, h
        self.lines = code.strip("\n").splitlines()
        self.total_chars = sum(len(ln) + 1 for ln in self.lines)
        self.tokenized = [tokenize_line(ln) for ln in self.lines]

        self.mono = load_font(MONO_CANDIDATES, code_font_size)
        self.ui = load_font(UI_CANDIDATES, max(13, code_font_size - 1))
        self.ui_sm = load_font(UI_CANDIDATES, max(12, code_font_size - 3))
        self.line_h = int(round(code_font_size * 1.48))

        self.title_h = max(28, int(round(h * 0.044)))
        self.tab_h = max(32, int(round(h * 0.048)))
        self.status_h = max(24, int(round(h * 0.036)))
        self.act_w = max(36, int(round(w * 0.046)))
        self.gutter_w = max(42, int(round(code_font_size * 3.1)))

        self.base = Image.new("RGB", (w, h), VSC_EDITOR)
        d = ImageDraw.Draw(self.base)
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=14, fill=VSC_EDITOR, outline=(52, 52, 60), width=2)
        d.rounded_rectangle([1, 1, w - 2, self.title_h], radius=14, fill=VSC_TITLE)
        d.rectangle([1, self.title_h - 12, w - 2, self.title_h], fill=VSC_TITLE)
        title = "ascii_eyes.py — Visual Studio Code"
        tw = d.textlength(title, font=self.ui_sm)
        d.text(((w - tw) / 2, (self.title_h - 12) / 2 - 1), title, font=self.ui_sm, fill=(195, 195, 200))

        d.rectangle([1, self.title_h, self.act_w, h - self.status_h], fill=VSC_ACTIVITY)
        ix0 = (self.act_w - 16) // 2
        for i in range(4):
            iy0 = self.title_h + 22 + i * 42
            col = (225, 225, 230) if i == 0 else (115, 118, 128)
            d.rectangle([ix0, iy0, ix0 + 16, iy0 + 16], outline=col, width=2)
            if i == 0:
                d.line([(2, iy0 - 4), (2, iy0 + 20)], fill=(0, 122, 204), width=3)

        d.rectangle([self.act_w, self.title_h, w - 2, self.title_h + self.tab_h], fill=VSC_TAB)
        tab_w = max(145, int(round(w * 0.22)))
        d.rectangle([self.act_w, self.title_h, self.act_w + tab_w, self.title_h + self.tab_h], fill=VSC_TAB_ACTIVE)
        d.line([(self.act_w, self.title_h), (self.act_w + tab_w, self.title_h)], fill=(0, 122, 204), width=2)
        d.text((self.act_w + 18, self.title_h + (self.tab_h - 14) // 2 - 1), "ascii_eyes.py", font=self.ui, fill=(230, 230, 235))
        d.ellipse([self.act_w + tab_w - 22, self.title_h + self.tab_h // 2 - 4, self.act_w + tab_w - 14, self.title_h + self.tab_h // 2 + 4], fill=(205, 205, 210))

        self.ed_x = self.act_w
        self.ed_y = self.title_h + self.tab_h
        self.ed_h = h - self.ed_y - self.status_h
        self.vis_lines = max(5, (self.ed_h - 18) // self.line_h)

        d.rounded_rectangle([1, h - self.status_h, w - 2, h - 2], radius=14, fill=VSC_STATUS)
        d.rectangle([1, h - self.status_h, w - 2, h - 14], fill=VSC_STATUS)
        d.text((16, h - self.status_h + (self.status_h - 12) // 2 - 2), "main*   0  0", font=self.ui_sm, fill=(245, 248, 255))

    def render(self, t: float, typing_end: float) -> Image.Image:
        img = self.base.copy()
        d = ImageDraw.Draw(img)

        prog = min(1.0, max(0.0, t / max(typing_end, 0.1)))
        chars_to_show = int(round(prog * self.total_chars))

        typed_lines = 0
        rem = chars_to_show
        cur_line = 0
        cur_col = 0
        for i, ln in enumerate(self.lines):
            if rem <= len(ln):
                cur_line, cur_col, typed_lines = i, rem, i + 1
                break
            rem -= len(ln) + 1
            cur_line, cur_col, typed_lines = i, len(ln), i + 1

        start_line = max(0, typed_lines - self.vis_lines + 1)
        end_line = min(len(self.lines), start_line + self.vis_lines)

        code_x = self.ed_x + self.gutter_w + 8
        y0 = self.ed_y + 10

        for i in range(start_line, end_line):
            ry = y0 + (i - start_line) * self.line_h
            if i == cur_line:
                d.rectangle([self.ed_x, ry - 1, self.w - 4, ry + self.line_h - 2], fill=(40, 42, 48))

            num_str = str(i + 1)
            nw = d.textlength(num_str, font=self.mono)
            d.text(
                (self.ed_x + self.gutter_w - nw - 6, ry),
                num_str,
                font=self.mono,
                fill=(200, 204, 212) if i == cur_line else VSC_GUTTER,
            )

            if i > cur_line:
                continue
            limit = cur_col if i == cur_line else len(self.lines[i])
            cx = code_x
            written = 0
            for seg, col in self.tokenized[i]:
                if written >= limit:
                    break
                take = min(len(seg), limit - written)
                part = seg[:take]
                d.text((cx, ry), part, font=self.mono, fill=col)
                cx += d.textlength(part, font=self.mono)
                written += take

            if i == cur_line and (prog < 1.0 or int(t * 2.0) % 2 == 0):
                d.rectangle([cx + 1, ry + 1, cx + 3, ry + self.line_h - 5], fill=(240, 240, 245))

        if len(self.lines) > self.vis_lines:
            track_h = self.ed_h - 16
            thumb_h = max(24, int(track_h * (self.vis_lines / len(self.lines))))
            ratio = start_line / max(1, len(self.lines) - self.vis_lines)
            ty = self.ed_y + 8 + int((track_h - thumb_h) * ratio)
            d.rounded_rectangle([self.w - 11, ty, self.w - 5, ty + thumb_h], radius=3, fill=(85, 85, 92))

        status_right = f"Ln {cur_line + 1}, Col {cur_col + 1}    UTF-8    Python"
        sw = d.textlength(status_right, font=self.ui_sm)
        d.text(
            (self.w - sw - 18, self.h - self.status_h + (self.status_h - 12) // 2 - 2),
            status_right,
            font=self.ui_sm,
            fill=(245, 248, 255),
        )
        return img


# ---------------------------------------------------------------------------
# ffmpeg video writer
# ---------------------------------------------------------------------------
def open_ffmpeg_writer(
    out_path: Path, width: int, height: int, fps: int,
    audio_path: Optional[Path] = None, duration: float = DURATION,
) -> subprocess.Popen:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{width}x{height}", "-pix_fmt", "rgb24",
        "-r", str(fps), "-i", "-",
    ]
    if audio_path and audio_path.exists():
        cmd += ["-i", str(audio_path)]
    cmd += [
        "-c:v", "libx264", "-preset", "medium", "-crf", "20",
        "-pix_fmt", "yuv420p",
    ]
    if audio_path and audio_path.exists():
        cmd += [
            "-c:a", "aac", "-b:a", "192k", "-ar", "44100",
            "-shortest",
        ]
    cmd += ["-movflags", "+faststart", str(out_path)]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def render_layout_video(
    layout: str,
    eye_open: Image.Image,
    eye_closed: Optional[Image.Image],
    out_path: Path,
    preview_open: Optional[Path] = None,
    preview_closed: Optional[Path] = None,
    cols: int = COLS_DEFAULT,
    duration: float = DURATION,
    fps: int = FPS,
    intro: float = INTRO_SEC,
    title: str = TITLE_DEFAULT,
    caption: str = CAPTION_DEFAULT,
    audio_path: Optional[Path] = None,
) -> None:
    if layout == "mobile":
        W, H = 1080, 1920
        pad = 22
        top_box = (pad, pad, W - 2 * pad, int(H * 0.49) - pad)
        bot_box = (pad, top_box[1] + top_box[3] + 16, W - 2 * pad, H - (top_box[1] + top_box[3] + 16) - pad)
        ascii_font_size = 10
        code_font_size = 16
        cap_size = 19
    elif layout == "desktop":
        W, H = 1920, 1080
        pad = 28
        left_w = int((W - 3 * pad) * 0.55)
        right_w = W - 3 * pad - left_w
        top_box = (pad, pad, left_w, H - 2 * pad)
        bot_box = (pad + left_w + pad, pad, right_w, H - 2 * pad)
        ascii_font_size = 10
        code_font_size = 15
        cap_size = 18
    else:
        raise ValueError(f"Unknown layout: {layout}")

    ui_font = load_font(UI_CANDIDATES, 17 if layout == "mobile" else 16)
    cap_font = load_font(MONO_CANDIDATES, cap_size)

    shell = Image.new("RGB", (W, H), BG_FRAME)
    sd = ImageDraw.Draw(shell)
    ix, iy, iw, ih = draw_macos_chrome(sd, *top_box, title=title, ui_font=ui_font)

    font = load_font(MONO_CANDIDATES, ascii_font_size)
    atlas, cell_w, cell_h = build_glyph_atlas(font, ascii_font_size)
    target_w = iw - 20
    while cell_w * cols > target_w and ascii_font_size > 6:
        ascii_font_size -= 1
        font = load_font(MONO_CANDIDATES, ascii_font_size)
        atlas, cell_w, cell_h = build_glyph_atlas(font, ascii_font_size)
    while cell_w * cols < target_w * 0.88 and ascii_font_size < 20:
        nxt_font = load_font(MONO_CANDIDATES, ascii_font_size + 1)
        nxt_atlas, ncw, nch = build_glyph_atlas(nxt_font, ascii_font_size + 1)
        if ncw * cols > target_w:
            break
        ascii_font_size += 1
        font, atlas, cell_w, cell_h = nxt_font, nxt_atlas, ncw, nch

    char_aspect = cell_w / float(cell_h)
    grid = build_dual_grids(eye_open, eye_closed, cols=cols, char_aspect=char_aspect)

    max_rows = max(14, (ih - 86) // cell_h)
    if grid["rows"] > max_rows:
        eff_cols = int(cols * (max_rows / grid["rows"]))
        grid = build_dual_grids(eye_open, eye_closed, cols=eff_cols, char_aspect=char_aspect)

    vsc = VSCodePanelRenderer(*bot_box, code=SHOWCASE_CODE, code_font_size=code_font_size)
    total_frames = int(round(duration * fps))
    typing_end = max(intro + 2.0, duration - 1.2)
    proc = open_ffmpeg_writer(out_path, W, H, fps, audio_path=audio_path, duration=duration)
    print(f"[{layout}] Rendering {W}x{H} | grid={grid['cols']}x{grid['rows']} | font={ascii_font_size}px | {total_frames} frames...")

    closed_snap_f = int(round(intro * fps)) - 1      # Fully revealed closed eyes
    open_snap_f = int(round(min(duration - 2.0, 9.2) * fps))  # Open + caption visible

    try:
        for f in range(total_frames):
            t = f / fps
            frame = shell.copy()

            panel_arr = render_ascii_panel(
                atlas, grid, t, duration, intro, iw, ih, cell_w, cell_h, caption, cap_font
            )
            frame.paste(Image.fromarray(panel_arr), (ix, iy))
            frame.paste(vsc.render(t, typing_end=typing_end), (bot_box[0], bot_box[1]))

            if preview_closed and f == closed_snap_f:
                preview_closed.parent.mkdir(parents=True, exist_ok=True)
                frame.save(preview_closed)
            if preview_open and f == open_snap_f:
                preview_open.parent.mkdir(parents=True, exist_ok=True)
                frame.save(preview_open)

            assert proc.stdin is not None
            proc.stdin.write(frame.tobytes())

            if (f + 1) % 75 == 0 or f == total_frames - 1:
                print(f"  progress: {f + 1}/{total_frames}")
    finally:
        if proc.stdin:
            proc.stdin.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"ffmpeg failed with exit code {ret}")

    print(f"[{layout}] Done -> {out_path} ({out_path.stat().st_size / (1024 * 1024):.2f} MB)")


def export_ascii_json(
    eye_open: Image.Image,
    eye_closed: Optional[Image.Image],
    out_json: Path,
    cols: int = 160,
) -> dict:
    """Exports compact dual-frame color ASCII data for the standalone web viewer."""
    g = build_dual_grids(eye_open, eye_closed, cols=cols, char_aspect=0.56)
    data = {
        "cols": int(g["cols"]),
        "rows": int(g["rows"]),
        "ramp": RAMP,
        "seed": SEED,
        "title": TITLE_DEFAULT,
        "caption": CAPTION_DEFAULT,
        "hasClosed": eye_closed is not None,
        "idxOpen": g["idx_open"].flatten().tolist(),
        "rgbOpen": np.clip(np.round(g["rgb_open"]), 0, 255).astype(np.uint8).flatten().tolist(),
        "lumOpen": np.round(g["lum_open"] * 255).astype(np.uint8).flatten().tolist(),
        "idxClosed": g["idx_closed"].flatten().tolist(),
        "rgbClosed": np.clip(np.round(g["rgb_closed"]), 0, 255).astype(np.uint8).flatten().tolist(),
        "vig": np.round(g["vignette"] * 255).astype(np.uint8).flatten().tolist(),
        "eyeBand": np.round(np.clip(g["eye_band"], 0, 1) * 255).astype(np.uint8).flatten().tolist(),
    }
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(data, separators=(",", ":")))
    print(f"[web-data] Exported dual-frame {g['cols']}x{g['rows']} ASCII grid -> {out_json} ({out_json.stat().st_size / 1024:.1f} KB)")
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Eyes of the Luck colored ASCII videos & web data.")
    parser.add_argument("--image", type=Path, default=Path("assets/eyes.png"))
    parser.add_argument("--closed", type=Path, default=Path("assets/eyes_closed.png"))
    parser.add_argument("--outdir", type=Path, default=Path("output"))
    parser.add_argument("--mode", choices=["both", "mobile", "desktop"], default="both")
    parser.add_argument("--cols", type=int, default=COLS_DEFAULT)
    parser.add_argument("--web-cols", type=int, default=164)
    parser.add_argument("--duration", type=float, default=DURATION)
    parser.add_argument("--intro", type=float, default=INTRO_SEC)
    parser.add_argument("--title", type=str, default=TITLE_DEFAULT)
    parser.add_argument("--caption", type=str, default=CAPTION_DEFAULT)
    parser.add_argument("--audio", type=Path, default=Path("assets/ruposh.mp3"), help="Optional audio file to mux")
    parser.add_argument("--export-json", type=Path, default=None)
    args = parser.parse_args()

    audio_path = args.audio if (args.audio and args.audio.exists()) else None
    if audio_path:
        print(f"[info] Muxing synced audio: {audio_path}")

    if not args.image.exists():
        print(f"Error: Image not found at {args.image}", file=sys.stderr)
        sys.exit(1)
    if shutil.which("ffmpeg") is None:
        print("Error: ffmpeg not found on PATH.", file=sys.stderr)
        sys.exit(1)

    eye_open = auto_crop(Image.open(args.image).convert("RGB"))
    eye_closed = Image.open(args.closed).convert("RGB") if args.closed.exists() else None
    if eye_closed is None:
        print(f"[info] No closed-eyes image at {args.closed}; using single open frame.")
    else:
        print(f"[info] Loaded aligned closed-eyes frame: {args.closed} {eye_closed.size}")

    args.outdir.mkdir(parents=True, exist_ok=True)
    if args.export_json:
        export_ascii_json(eye_open, eye_closed, args.export_json, cols=args.web_cols)

    if args.mode in ("both", "mobile"):
        render_layout_video(
            "mobile", eye_open, eye_closed,
            args.outdir / "ascii_eyes_mobile_9x16.mp4",
            preview_open=args.outdir / "preview_mobile.png",
            preview_closed=args.outdir / "preview_mobile_closed.png",
            cols=args.cols, duration=args.duration, intro=args.intro,
            title=args.title, caption=args.caption, audio_path=audio_path,
        )
    if args.mode in ("both", "desktop"):
        render_layout_video(
            "desktop", eye_open, eye_closed,
            args.outdir / "ascii_eyes_desktop_16x9.mp4",
            preview_open=args.outdir / "preview_desktop.png",
            cols=args.cols, duration=args.duration, intro=args.intro,
            title=args.title, caption=args.caption, audio_path=audio_path,
        )


if __name__ == "__main__":
    main()
