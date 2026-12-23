# Eyes of the Luck — Color ASCII Eyes

A responsive **Color ASCII Eyes** generator and live split-screen viewer featuring real **closed → open → blink** eye animation, warm highlight-balanced ASCII shading (zero blown-out white center patch), subtle edge vignette, and authentic VS Code live code typing.

> No audio/music is bundled yet — ready for you to layer any track later via `ffmpeg` or Instagram Reels.

## Features
- **Real Open/Close Eye Animation:** Pixel-aligned `assets/eyes_closed.png` + `assets/eyes.png` blend smoothly with a subtle eyelid sweep:
  - `0.0s – 4.2s` — Seeded random cell-by-cell reveal intro on softly **closed eyes**
  - `4.3s – 5.4s` — Smooth awakening as eyes **open**
  - `~8.0s & ~10.8s` — Two natural **blinks** with subtle breathing glow & iris catchlight sparkle
  - Fade-in caption: **`Eyes of the Luck`**
- **Ultra-Fine Highlight-Balanced ASCII:** Default `COLS = 188`, 15-character ramp (`" .':,;i!t+?*%#@"`), warm highlight rolloff, soft 28% per-cell background halo, and subtle radial edge vignette.
- **Responsive Web App (`index.html`):**
  - **Mobile** → 9:16 top/bottom split-screen (zero cropping)
  - **Laptop / Desktop** → 16:9 side-by-side widescreen layout
  - Live **Theme Switcher** (`Golden` · `Mono` · `Rose` · `Cyan`), **Blink Now**, **Download PNG**, **Replay**, **Split/Eyes-Only**, **Play/Pause**, **Upload Photo**, and **Fullscreen**.
  - Works offline via `file://`, direct sharing, or **GitHub Pages**.
- **MP4 Video Exports (`ascii_eyes.py`):**
  - `output/ascii_eyes_mobile_9x16.mp4` (`1080×1920`, H.264, `yuv420p`, `30 fps`, `12.6s`)
  - `output/ascii_eyes_desktop_16x9.mp4` (`1920×1080`, H.264, `yuv420p`, `30 fps`, `12.6s`)

## Quick Start
Requires **Python 3.9+** and **ffmpeg**.

```bash
pip install -r requirements.txt
python3 ascii_eyes.py --image assets/eyes.png --closed assets/eyes_closed.png --outdir output --export-json assets/eyes_ascii.json
python3 build_web.py
```

## Live Link (GitHub Pages)
In GitHub → **Settings → Pages** → set **Source** to `Deploy from a branch` → `main` / `/ (root)`.  
Live URL: `https://suman-raj-19.github.io/Eyes-of-the-Luck/`
