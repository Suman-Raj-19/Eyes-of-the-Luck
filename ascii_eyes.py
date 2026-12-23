#!/usr/bin/env python3
"""
Color ASCII Eyes — Reel & Desktop Animation Generator
-----------------------------------------------------
Inspired by the split-screen colored ASCII eye animation style:
  - Top / Left  : macOS-framed window displaying full-color RGB ASCII eyes
                  with seeded random cell-by-cell reveal + subtle living glow
                  and smooth blink/shimmer pulse.
  - Bottom / Right: Dark-theme VS Code window live-typing the Python script
                  with real syntax highlighting and auto-scroll.

Outputs:
  1. Mobile vertical Reel video (1080x1920, 9:16) — zero crop on phones
  2. Desktop landscape video    (1920x1080, 16:9) — fits laptop screens
  3. High-res still preview PNG
  4. Optional embedded ASCII JSON for the responsive web viewer (index.html)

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
from typing import List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
RAMP = " .':,;i!t+?*%#@"
BG_CANVAS = np.array([5, 5, 16], dtype=np.float32)       # Deep navy-black
BG_TINT = 0.28                                          # Soft cell halo (eliminates harsh gaps)
BG_FRAME = (13, 13, 18)                                 # Outer shell bg
WIN_BG = (10, 10, 16)                                   # macOS window interior
WIN_BAR = (28, 28, 36)                                  # macOS title bar
WIN_BORDER = (46, 46, 58)

VSC_TITLE = (46, 46, 50)
VSC_ACTIVITY = (37, 37, 41)
VSC_TAB = (37, 37, 38)
VSC_TAB_ACTIVE = (30, 30, 30)
VSC_EDITOR = (30, 30, 30)
VSC_STATUS = (0, 122, 204)
VSC_GUTTER = (110, 118, 129)

FPS = 30
DURATION = 12.0
INTRO_SEC = 5.0
COLS_DEFAULT = 152
SEED = 7

# Fonts searched across macOS, Linux, and Windows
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

# Concise showcase code shown inside the live VS Code typing pane
SHOWCASE_CODE = '''import numpy as np
from PIL import Image, ImageFont

# Color ASCII Eyes Configuration
IMAGE_PATH = "assets/eyes.png"
RAMP = " .':,;i!t+?*%#@"
COLS = 152
INTRO = 5.0
SEED = 7
BG = (5, 5, 16)

def auto_crop(img, threshold=12):
    """Trim dark letterbox bars around eyes."""
    gray = np.array(img.convert("L"))
    ys, xs = np.where(gray > threshold)
    if len(ys) == 0:
        return img
    return img.crop(
        (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    )

def build_ascii_grid(img, cols=COLS, char_ratio=0.58):
    """Downsample eye crop into color RGB + ASCII ramp indices."""
    w, h = img.size
    rows = max(12, int(cols * (h / w) * char_ratio))
    small = img.resize((cols, rows), Image.Resampling.LANCZOS)
    rgb = np.array(small, dtype=np.float32)

    lum = (
        0.299 * rgb[..., 0]
        + 0.587 * rgb[..., 1]
        + 0.114 * rgb[..., 2]
    )
    lo, hi = np.percentile(lum, 2), np.percentile(lum, 98.5)
    norm = np.clip((lum - lo) / max(hi - lo, 1.0), 0.0, 1.0)
    idx = (norm * (len(RAMP) - 1)).astype(np.int32)
    return rgb, idx, norm

def make_reveal_order(rows, cols, seed=SEED):
    """Seeded random cell-by-cell pop-in schedule."""
    rng = np.random.default_rng(seed)
    return rng.random((rows, cols))

def render_frame(rgb, idx, order, t, intro=INTRO):
    """Full-color RGB ASCII frame with reveal + blink pulse."""
    progress = min(1.0, t / intro)
    alpha = np.clip((progress * 1.18 - order) / 0.18, 0.0, 1.0)
    pulse = 1.0 + 0.045 * np.sin(t * 1.8)
    blink = 1.0 - 0.85 * np.exp(-((t - 8.4) / 0.19) ** 2)
    return np.clip(rgb * pulse * blink, 0, 255), idx, alpha

def export_video(frames, out_path, fps=30):
    """Pipe RGB frames straight to ffmpeg (H.264, yuv420p)."""
    # Mobile 9:16 (1080x1920) & Laptop 16:9 (1920x1080)
    print(f"Exported -> {out_path} @ {fps}fps")

if __name__ == "__main__":
    eyes = auto_crop(Image.open(IMAGE_PATH).convert("RGB"))
    rgb, idx, norm = build_ascii_grid(eyes)
    order = make_reveal_order(*idx.shape)
    print("ASCII grid ready:", idx.shape)
    # Playing: her eyes in color...
'''


# ---------------------------------------------------------------------------
# Font helpers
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
    """
    Pre-render grayscale alpha masks (0..1) for every character in RAMP.
    Uses a tight vertical line pitch matching crisp high-density ASCII video art.
    """
    probe_img = Image.new("L", (64, 64), 0)
    probe_draw = ImageDraw.Draw(probe_img)
    cell_w = max(4, int(round(probe_draw.textlength("M", font=font))))
    cell_h = max(5, int(round(font_size * 1.08)))

    atlas = np.zeros((len(RAMP), cell_h, cell_w), dtype=np.float32)
    y_off = -max(0, int(round(font_size * 0.10)))
    for i, ch in enumerate(RAMP):
        tile = Image.new("L", (cell_w, cell_h), 0)
        d = ImageDraw.Draw(tile)
        d.text((0, y_off), ch, font=font, fill=255)
        atlas[i] = np.array(tile, dtype=np.float32) / 255.0

    # Balanced glyph stroke opacity (silky, never chunky white blocks)
    atlas = np.power(np.clip(atlas * 1.18, 0.0, 1.0), 0.86)
    return atlas, cell_w, cell_h


# ---------------------------------------------------------------------------
# ASCII grid & animation math
# ---------------------------------------------------------------------------
def auto_crop(img: Image.Image, threshold: int = 12) -> Image.Image:
    gray = np.array(img.convert("L"))
    ys, xs = np.where(gray > threshold)
    if len(ys) == 0:
        return img
    return img.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))


def build_ascii_grid(
    img: Image.Image, cols: int, char_aspect: float
) -> Tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """
    Convert an RGB image into:
      - rgb   : (rows, cols, 3) float32 colors tuned for dark ASCII canvas
      - idx   : (rows, cols) int32 indices into RAMP
      - lum_n : (rows, cols) float32 normalized luminance [0..1]
      - order : (rows, cols) float32 seeded random reveal thresholds [0..1]
    """
    w, h = img.size
    rows = max(14, int(round(cols * (h / w) * char_aspect)))
    small = img.resize((cols, rows), Image.Resampling.LANCZOS)
    rgb = np.array(small, dtype=np.float32)

    # Gentle highlight rolloff so forehead / nose bridge stay warm golden-peach
    # instead of clipping into a harsh flat white patch of solid glyphs
    lum_raw = (
        0.299 * rgb[..., 0]
        + 0.587 * rgb[..., 1]
        + 0.114 * rgb[..., 2]
    )
    hi_mask = np.clip((lum_raw - 135.0) / 65.0, 0.0, 1.0)
    balanced = rgb * (1.0 - 0.16 * hi_mask[..., None])

    # Slight warm color balance matching the Reel aesthetic
    balanced[..., 0] *= 1.04
    balanced[..., 1] *= 0.96
    balanced[..., 2] *= 0.88

    lum = 0.299 * balanced[..., 0] + 0.587 * balanced[..., 1] + 0.114 * balanced[..., 2]
    lo = float(np.percentile(lum, 1.5))
    hi = float(np.percentile(lum, 99.5))
    lum_n = np.clip((lum - lo) / max(hi - lo, 1.0), 0.0, 1.0)

    # Smooth tonal density across skin (varied airy glyphs instead of flat white block)
    density = np.clip(0.08 + 0.80 * np.power(lum_n, 1.05), 0.0, 1.0)
    idx = np.clip(np.round(density * (len(RAMP) - 1)).astype(np.int32), 0, len(RAMP) - 1)

    rgb_boost = np.clip(balanced * 1.08 + 3.0, 0.0, 215.0)

    rng = np.random.default_rng(SEED)
    order = rng.random((rows, cols)).astype(np.float32)
    return rgb_boost, idx, lum_n.astype(np.float32), order


def render_ascii_panel(
    atlas: np.ndarray,
    rgb: np.ndarray,
    idx: np.ndarray,
    lum_n: np.ndarray,
    order: np.ndarray,
    t: float,
    duration: float,
    intro: float,
    panel_w: int,
    panel_h: int,
    cell_w: int,
    cell_h: int,
) -> np.ndarray:
    """Fast vectorized render of the colored ASCII eye canvas."""
    rows, cols = idx.shape
    grid_h = rows * cell_h
    grid_w = cols * cell_w

    # 1. Seeded random reveal alpha (0..1) during intro
    prog = min(1.0, t / max(intro, 0.001))
    # Smooth ease-out curve for the reveal
    prog_eased = 1.0 - (1.0 - prog) ** 1.35
    alpha = np.clip((prog_eased * 1.18 - order) / 0.16, 0.0, 1.0)
    # Smoothstep
    alpha = alpha * alpha * (3.0 - 2.0 * alpha)

    # 2. Subtle shimmer flash when each cell pops in
    spark = np.exp(-((prog_eased * 1.18 - order - 0.06) / 0.045) ** 2) * (1.0 if prog < 1.0 else 0.0)

    # 3. Gentle breathing luminosity + catchlight twinkle once revealed
    rr, cc = np.ogrid[:rows, :cols]
    wave = 1.0 + 0.04 * np.sin(t * 1.7 + cc * 0.09 - rr * 0.14)
    # Catchlight sparkle in pupils/bright highlights
    twinkle = np.where(lum_n > 0.86, 1.0 + 0.10 * np.sin(t * 4.5 + cc * 0.7), 1.0)

    # 4. Soft eyelid-blink dark pulse around t = 8.4s (nod to the Reel's dark transition)
    blink_center = min(duration - 2.2, 8.4)
    blink = 1.0 - 0.78 * math.exp(-((t - blink_center) / 0.17) ** 2) if t > intro + 0.5 else 1.0

    # Slight vertical darken during blink peak for organic eyelid feel
    if blink < 0.99:
        center_r = rows * 0.58
        dist = np.abs(rr - center_r) / max(rows * 0.5, 1.0)
        blink_map = np.clip(blink + (1.0 - blink) * (dist * 0.35), 0.12, 1.0)
    else:
        blink_map = 1.0

    # Combine color & alpha
    # Soft warm shimmer on arriving characters (never harsh white flash)
    spark_rgb = np.array([230.0, 190.0, 160.0], dtype=np.float32)
    cell_rgb = rgb * (wave * twinkle * blink_map)[..., None]
    cell_rgb = cell_rgb + spark[..., None] * spark_rgb * 0.24
    cell_rgb = np.clip(cell_rgb, 0.0, 232.0)
    cell_alpha = np.clip(alpha + spark * 0.12, 0.0, 1.0)

    # Vectorized glyph lookup: (rows, cols, cell_h, cell_w)
    glyphs = atlas[idx] * cell_alpha[:, :, None, None]
    # Transpose to (rows, cell_h, cols, cell_w) -> (grid_h, grid_w)
    mask = glyphs.transpose(0, 2, 1, 3).reshape(grid_h, grid_w, 1)
    color_grid = np.repeat(np.repeat(cell_rgb, cell_h, axis=0), cell_w, axis=1)
    alpha_grid = np.repeat(np.repeat(cell_alpha, cell_h, axis=0), cell_w, axis=1)[..., None]

    # Subtle per-cell background tint bridges gaps smoothly without white clipping
    cell_bg = BG_CANVAS * (1.0 - BG_TINT * alpha_grid) + color_grid * (BG_TINT * alpha_grid)
    rendered = cell_bg * (1.0 - mask) + color_grid * mask
    rendered_u8 = np.clip(rendered, 0, 255).astype(np.uint8)

    # Letterbox into panel (preserves exact aspect ratio, zero distortion/crop)
    canvas = np.empty((panel_h, panel_w, 3), dtype=np.uint8)
    canvas[:] = (5, 5, 14)

    ox = (panel_w - grid_w) // 2
    oy = (panel_h - grid_h) // 2
    # Safely clip if grid slightly exceeds panel
    src_x0 = max(0, -ox)
    src_y0 = max(0, -oy)
    dst_x0 = max(0, ox)
    dst_y0 = max(0, oy)
    copy_w = min(grid_w - src_x0, panel_w - dst_x0)
    copy_h = min(grid_h - src_y0, panel_h - dst_y0)
    canvas[dst_y0 : dst_y0 + copy_h, dst_x0 : dst_x0 + copy_w] = rendered_u8[
        src_y0 : src_y0 + copy_h, src_x0 : src_x0 + copy_w
    ]

    # Very subtle vignette around the ASCII window for cinematic depth
    return canvas


# ---------------------------------------------------------------------------
# Minimal Python syntax highlighter for VS Code pane
# ---------------------------------------------------------------------------
PY_KEYWORDS = {
    "import", "from", "def", "return", "if", "else", "elif", "for", "in",
    "as", "with", "not", "and", "or", "True", "False", "None", "pass",
}
PY_BUILTINS = {
    "np", "Image", "ImageFont", "len", "max", "min", "int", "float",
    "print", "array", "where", "clip", "percentile", "round", "exp", "sin",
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
            col = (106, 153, 85)      # comment green
        elif m.group(2):
            col = (206, 145, 120)     # string peach
        elif m.group(3):
            col = (181, 206, 168)     # number light green
        else:
            if txt in PY_KEYWORDS:
                col = (197, 134, 192) if txt in {"import", "from", "return", "if", "else", "elif", "for", "in"} else (86, 156, 214)
            elif txt in PY_BUILTINS:
                col = (78, 201, 176)  # class/module teal
            elif txt.isupper() and len(txt) > 1:
                col = (79, 193, 255)  # constant cyan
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
    """Draws macOS-framed window and returns inner content box (ix, iy, iw, ih)."""
    bar_h = max(34, int(round(h * 0.052)))
    radius = 16
    draw.rounded_rectangle([x, y, x + w, y + h], radius=radius, fill=WIN_BG, outline=WIN_BORDER, width=2)
    draw.rounded_rectangle([x + 1, y + 1, x + w - 1, y + bar_h], radius=radius, fill=WIN_BAR)
    draw.rectangle([x + 1, y + bar_h - radius, x + w - 1, y + bar_h], fill=WIN_BAR)
    draw.line([(x + 1, y + bar_h), (x + w - 1, y + bar_h)], fill=WIN_BORDER, width=1)

    # Traffic-light dots
    dot_r = max(6, bar_h // 6)
    cy = y + bar_h // 2
    for idx, color in enumerate([(255, 95, 87), (254, 188, 46), (40, 200, 64)]):
        cx = x + 22 + idx * (dot_r * 3)
        draw.ellipse([cx - dot_r, cy - dot_r, cx + dot_r, cy + dot_r], fill=color)

    # Centered title
    tw = draw.textlength(title, font=ui_font)
    th = int(bar_h * 0.42)
    draw.text((x + (w - tw) / 2, y + (bar_h - th) / 2 - 2), title, font=ui_font, fill=(165, 168, 184))

    return x + 4, y + bar_h + 2, w - 8, h - bar_h - 6


class VSCodePanelRenderer:
    """Renders an authentic dark-theme VS Code window typing SHOWCASE_CODE."""

    def __init__(self, x: int, y: int, w: int, h: int, code: str, code_font_size: int):
        self.x, self.y, self.w, self.h = x, y, w, h
        self.lines = code.strip("\n").splitlines()
        self.total_chars = sum(len(ln) + 1 for ln in self.lines)
        self.tokenized = [tokenize_line(ln) for ln in self.lines]

        self.mono = load_font(MONO_CANDIDATES, code_font_size)
        self.ui = load_font(UI_CANDIDATES, max(13, code_font_size - 2))
        self.ui_sm = load_font(UI_CANDIDATES, max(12, code_font_size - 4))
        self.line_h = int(round(code_font_size * 1.48))
        self.char_w = float(self.mono.getlength("M")) if hasattr(self.mono, "getlength") else code_font_size * 0.6

        # Layout chrome sizes
        self.title_h = max(28, int(round(h * 0.044)))
        self.tab_h = max(32, int(round(h * 0.048)))
        self.status_h = max(24, int(round(h * 0.036)))
        self.act_w = max(36, int(round(w * 0.046)))
        self.gutter_w = max(42, int(round(code_font_size * 3.1)))

        # Pre-render static background frame for speed
        self.base = Image.new("RGB", (w, h), VSC_EDITOR)
        d = ImageDraw.Draw(self.base)
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=14, fill=VSC_EDITOR, outline=(52, 52, 60), width=2)
        # Title bar
        d.rounded_rectangle([1, 1, w - 2, self.title_h], radius=14, fill=VSC_TITLE)
        d.rectangle([1, self.title_h - 12, w - 2, self.title_h], fill=VSC_TITLE)
        title = "ascii_eyes.py — Visual Studio Code"
        tw = d.textlength(title, font=self.ui_sm)
        d.text(((w - tw) / 2, (self.title_h - (code_font_size - 3)) / 2 - 1), title, font=self.ui_sm, fill=(195, 195, 200))

        # Activity bar icons (minimal geometric icons)
        d.rectangle([1, self.title_h, self.act_w, h - self.status_h], fill=VSC_ACTIVITY)
        ix0 = (self.act_w - 16) // 2
        for i in range(4):
            iy0 = self.title_h + 22 + i * 42
            col = (225, 225, 230) if i == 0 else (115, 118, 128)
            d.rectangle([ix0, iy0, ix0 + 16, iy0 + 16], outline=col, width=2)
            if i == 0:
                d.line([(2, iy0 - 4), (2, iy0 + 20)], fill=(0, 122, 204), width=3)

        # Tab bar
        d.rectangle([self.act_w, self.title_h, w - 2, self.title_h + self.tab_h], fill=VSC_TAB)
        tab_w = max(145, int(round(w * 0.22)))
        d.rectangle([self.act_w, self.title_h, self.act_w + tab_w, self.title_h + self.tab_h], fill=VSC_TAB_ACTIVE)
        d.line([(self.act_w, self.title_h), (self.act_w + tab_w, self.title_h)], fill=(0, 122, 204), width=2)
        d.text((self.act_w + 18, self.title_h + (self.tab_h - (code_font_size - 1)) // 2 - 1), "ascii_eyes.py", font=self.ui, fill=(230, 230, 235))
        d.ellipse([self.act_w + tab_w - 22, self.title_h + self.tab_h // 2 - 4, self.act_w + tab_w - 14, self.title_h + self.tab_h // 2 + 4], fill=(205, 205, 210))

        # Editor top/bottom lines
        self.ed_x = self.act_w
        self.ed_y = self.title_h + self.tab_h
        self.ed_h = h - self.ed_y - self.status_h
        self.vis_lines = max(5, (self.ed_h - 18) // self.line_h)

        # Status bar
        d.rounded_rectangle([1, h - self.status_h, w - 2, h - 2], radius=14, fill=VSC_STATUS)
        d.rectangle([1, h - self.status_h, w - 2, h - 14], fill=VSC_STATUS)
        d.text((16, h - self.status_h + (self.status_h - (code_font_size - 4)) // 2 - 2), "main*   0  0", font=self.ui_sm, fill=(245, 248, 255))

    def render(self, t: float, typing_end: float) -> Image.Image:
        img = self.base.copy()
        d = ImageDraw.Draw(img)

        prog = min(1.0, max(0.0, t / max(typing_end, 0.1)))
        chars_to_show = int(round(prog * self.total_chars))

        # Walk lines to determine visible slice
        typed_lines = 0
        rem = chars_to_show
        cur_line = 0
        cur_col = 0
        for i, ln in enumerate(self.lines):
            if rem <= len(ln):
                cur_line = i
                cur_col = rem
                typed_lines = i + 1
                break
            rem -= len(ln) + 1
            cur_line = i
            cur_col = len(ln)
            typed_lines = i + 1

        start_line = max(0, typed_lines - self.vis_lines + 1)
        end_line = min(len(self.lines), start_line + self.vis_lines)

        code_x = self.ed_x + self.gutter_w + 8
        y0 = self.ed_y + 10

        for i in range(start_line, end_line):
            ry = y0 + (i - start_line) * self.line_h
            # Active line highlight
            if i == cur_line:
                d.rectangle([self.ed_x, ry - 1, self.w - 4, ry + self.line_h - 2], fill=(40, 42, 48))

            # Line number
            num_str = str(i + 1)
            nw = d.textlength(num_str, font=self.mono)
            d.text(
                (self.ed_x + self.gutter_w - nw - 6, ry),
                num_str,
                font=self.mono,
                fill=(200, 204, 212) if i == cur_line else VSC_GUTTER,
            )

            # Syntax-highlighted line clipped to cur_col on active line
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

            # Blinking caret
            if i == cur_line and (prog < 1.0 or int(t * 2.0) % 2 == 0):
                d.rectangle([cx + 1, ry + 1, cx + 3, ry + self.line_h - 5], fill=(240, 240, 245))

        # Subtle right-side scrollbar indicator
        if len(self.lines) > self.vis_lines:
            track_h = self.ed_h - 16
            thumb_h = max(24, int(track_h * (self.vis_lines / len(self.lines))))
            ratio = start_line / max(1, len(self.lines) - self.vis_lines)
            ty = self.ed_y + 8 + int((track_h - thumb_h) * ratio)
            d.rounded_rectangle([self.w - 11, ty, self.w - 5, ty + thumb_h], radius=3, fill=(85, 85, 92))

        # Right status info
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
# Video export via ffmpeg pipe
# ---------------------------------------------------------------------------
def open_ffmpeg_writer(out_path: Path, width: int, height: int, fps: int) -> subprocess.Popen:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{width}x{height}", "-pix_fmt", "rgb24",
        "-r", str(fps), "-i", "-",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(out_path),
    ]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def render_layout_video(
    layout: str,
    eye_img: Image.Image,
    out_path: Path,
    preview_path: Optional[Path] = None,
    cols: int = COLS_DEFAULT,
    duration: float = DURATION,
    fps: int = FPS,
    intro: float = INTRO_SEC,
    title: str = "her eyes (color) — ascii",
) -> None:
    if layout == "mobile":
        W, H = 1080, 1920
        pad = 22
        top_box = (pad, pad, W - 2 * pad, int(H * 0.49) - pad)
        bot_box = (pad, top_box[1] + top_box[3] + 16, W - 2 * pad, H - (top_box[1] + top_box[3] + 16) - pad)
        ascii_font_size = 12
        code_font_size = 16
    elif layout == "desktop":
        W, H = 1920, 1080
        pad = 28
        left_w = int((W - 3 * pad) * 0.54)
        right_w = W - 3 * pad - left_w
        top_box = (pad, pad, left_w, H - 2 * pad)
        bot_box = (pad + left_w + pad, pad, right_w, H - 2 * pad)
        ascii_font_size = 12
        code_font_size = 14
    else:
        raise ValueError(f"Unknown layout: {layout}")

    ui_font = load_font(UI_CANDIDATES, 17 if layout == "mobile" else 16)

    # Pre-draw static outer shell & macOS chrome
    shell = Image.new("RGB", (W, H), BG_FRAME)
    sd = ImageDraw.Draw(shell)
    ix, iy, iw, ih = draw_macos_chrome(sd, *top_box, title=title, ui_font=ui_font)

    # Pick exact ASCII font size so `cols` fits cleanly inside inner window with breathing room
    font = load_font(MONO_CANDIDATES, ascii_font_size)
    atlas, cell_w, cell_h = build_glyph_atlas(font, ascii_font_size)
    target_w = iw - 20
    # Adjust font size dynamically to maximize sharpness without clipping
    while cell_w * cols > target_w and ascii_font_size > 6:
        ascii_font_size -= 1
        font = load_font(MONO_CANDIDATES, ascii_font_size)
        atlas, cell_w, cell_h = build_glyph_atlas(font, ascii_font_size)
    while cell_w * cols < target_w * 0.88 and ascii_font_size < 22:
        nxt_font = load_font(MONO_CANDIDATES, ascii_font_size + 1)
        nxt_atlas, ncw, nch = build_glyph_atlas(nxt_font, ascii_font_size + 1)
        if ncw * cols > target_w:
            break
        ascii_font_size += 1
        font, atlas, cell_w, cell_h = nxt_font, nxt_atlas, ncw, nch

    # Slightly taller soft letterbox bars by ensuring balanced aspect ratio
    char_aspect = cell_w / float(cell_h)
    rgb, idx, lum_n, order = build_ascii_grid(eye_img, cols=cols, char_aspect=char_aspect)

    # Ensure rows fit vertically inside the window too
    max_rows = max(12, (ih - 24) // cell_h)
    if idx.shape[0] > max_rows:
        eff_cols = int(cols * (max_rows / idx.shape[0]))
        rgb, idx, lum_n, order = build_ascii_grid(eye_img, cols=eff_cols, char_aspect=char_aspect)

    vsc = VSCodePanelRenderer(*bot_box, code=SHOWCASE_CODE, code_font_size=code_font_size)

    total_frames = int(round(duration * fps))
    typing_end = max(intro + 2.0, duration - 1.2)
    proc = open_ffmpeg_writer(out_path, W, H, fps)
    print(f"[{layout}] Rendering {W}x{H} | grid={idx.shape[1]}x{idx.shape[0]} | font={ascii_font_size}px | {total_frames} frames...")

    try:
        for f in range(total_frames):
            t = f / fps
            frame = shell.copy()

            # Paste vectorized ASCII panel
            panel_arr = render_ascii_panel(
                atlas, rgb, idx, lum_n, order, t, duration, intro, iw, ih, cell_w, cell_h
            )
            frame.paste(Image.fromarray(panel_arr), (ix, iy))

            # Paste VS Code live typing panel
            vsc_img = vsc.render(t, typing_end=typing_end)
            frame.paste(vsc_img, (bot_box[0], bot_box[1]))

            if preview_path and f == int(total_frames * 0.62):
                preview_path.parent.mkdir(parents=True, exist_ok=True)
                frame.save(preview_path)

            assert proc.stdin is not None
            proc.stdin.write(frame.tobytes())

            if (f + 1) % 60 == 0 or f == total_frames - 1:
                print(f"  progress: {f + 1}/{total_frames}")
    finally:
        if proc.stdin:
            proc.stdin.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"ffmpeg failed with exit code {ret}")

    size_mb = out_path.stat().st_size / (1024 * 1024)
    print(f"[{layout}] Done -> {out_path} ({size_mb:.2f} MB)")


def export_ascii_json(eye_img: Image.Image, out_json: Path, cols: int = 152) -> dict:
    """Exports compact pre-computed color ASCII data for the responsive web app."""
    rgb, idx, lum_n, order = build_ascii_grid(eye_img, cols=cols, char_aspect=0.56)
    rows, c_num = idx.shape
    data = {
        "cols": c_num,
        "rows": rows,
        "ramp": RAMP,
        "seed": SEED,
        "idx": idx.flatten().tolist(),
        "rgb": np.clip(np.round(rgb), 0, 255).astype(np.uint8).flatten().tolist(),
        "lum": np.round(lum_n * 255).astype(np.uint8).flatten().tolist(),
    }
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(data, separators=(",", ":")))
    print(f"[web-data] Exported {c_num}x{rows} ASCII grid -> {out_json} ({out_json.stat().st_size / 1024:.1f} KB)")
    return data


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate colored ASCII Eyes videos & web data.")
    parser.add_argument("--image", type=Path, default=Path("assets/eyes.png"), help="Input eye photo path")
    parser.add_argument("--outdir", type=Path, default=Path("output"), help="Output directory")
    parser.add_argument("--mode", choices=["both", "mobile", "desktop"], default="both")
    parser.add_argument("--cols", type=int, default=COLS_DEFAULT)
    parser.add_argument("--duration", type=float, default=DURATION)
    parser.add_argument("--intro", type=float, default=INTRO_SEC)
    parser.add_argument("--title", type=str, default="her eyes (color) — ascii")
    parser.add_argument("--export-json", type=Path, default=None, help="Optional JSON path for web viewer")
    args = parser.parse_args()

    if not args.image.exists():
        print(f"Error: Image not found at {args.image}", file=sys.stderr)
        sys.exit(1)
    if shutil.which("ffmpeg") is None:
        print("Error: ffmpeg not found on PATH. Install ffmpeg first.", file=sys.stderr)
        sys.exit(1)

    eye_img = auto_crop(Image.open(args.image).convert("RGB"))
    args.outdir.mkdir(parents=True, exist_ok=True)

    if args.export_json:
        export_ascii_json(eye_img, args.export_json, cols=args.cols)

    if args.mode in ("both", "mobile"):
        render_layout_video(
            "mobile",
            eye_img,
            args.outdir / "ascii_eyes_mobile_9x16.mp4",
            preview_path=args.outdir / "preview_mobile.png",
            cols=args.cols,
            duration=args.duration,
            intro=args.intro,
            title=args.title,
        )
    if args.mode in ("both", "desktop"):
        render_layout_video(
            "desktop",
            eye_img,
            args.outdir / "ascii_eyes_desktop_16x9.mp4",
            preview_path=args.outdir / "preview_desktop.png",
            cols=args.cols,
            duration=args.duration,
            intro=args.intro,
            title=args.title,
        )


if __name__ == "__main__":
    main()
