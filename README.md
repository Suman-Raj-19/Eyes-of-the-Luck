# Color ASCII Eyes

A responsive **Color ASCII Eyes** generator and live split-screen viewer inspired by the macOS + VS Code Instagram Reel aesthetic:

- **Top / Left:** macOS-style window rendering tightly cropped **full-color RGB ASCII eyes** (` .:-=+*#%@`) with a seeded 5-second random cell-by-cell reveal intro, gentle breathing glow, catchlight twinkle, and soft blink transition.
- **Bottom / Right:** Dark-theme **VS Code** panel live-typing `ascii_eyes.py` with syntax highlighting, active-line cursor, and auto-scroll.
- **Responsive Web App (`index.html`):** Automatically adapts with **zero cropping** on both:
  - **Mobile phones** (9:16 top/bottom split-screen Reel layout)
  - **Laptops & desktops** (16:9 side-by-side widescreen layout)
  - Works offline via double-click (`file://`), shared directly, or hosted on **GitHub Pages**.
- **Video Exports (`ascii_eyes.py`):** Generates crisp H.264 MP4 videos for both **Mobile (`1080×1920`, 9:16)** and **Desktop (`1920×1080`, 16:9)**.

---

## Project Structure

```text
ascii-eyes/
├── assets/
│   ├── eyes.png             # Straightened, tightly cropped eye photo
│   └── eyes_ascii.json      # Compact pre-computed color ASCII matrix
├── output/
│   ├── ascii_eyes_mobile_9x16.mp4   # Generated mobile Reel video
│   ├── ascii_eyes_desktop_16x9.mp4  # Generated laptop/desktop video
│   ├── preview_mobile.png
│   └── preview_desktop.png
├── ascii_eyes.py            # Fast vectorized Python video & JSON generator
├── build_web.py             # Bundles ASCII matrix into standalone index.html
├── index.html               # Responsive single-file web viewer (mobile + laptop)
├── requirements.txt
└── .gitignore
```

---

## Quick Start

### 1. Install dependencies
Requires **Python 3.9+** and **ffmpeg** (`brew install ffmpeg` on macOS, `sudo apt install ffmpeg` on Ubuntu/Debian).

```bash
pip install -r requirements.txt
```

### 2. Generate Videos & ASCII Data
```bash
python3 ascii_eyes.py --image assets/eyes.png --outdir output --export-json assets/eyes_ascii.json --cols 118 --duration 12 --intro 5
```

Options:
- `--mode both | mobile | desktop` — choose which MP4(s) to render
- `--cols 118` — ASCII character grid width
- `--duration 12` — video length in seconds
- `--intro 5` — random reveal intro duration in seconds
- `--title "her eyes (color) — ascii"` — custom macOS window title

### 3. Rebuild Responsive Web Viewer (`index.html`)
```bash
python3 build_web.py
```
Open `index.html` directly on any phone or laptop — or click **＋ Photo** inside the viewer to swap in any other eye photo live in the browser.

---

## Upload to GitHub & Share via GitHub Pages

```bash
git init
git add .
git commit -m "Add Color ASCII Eyes generator, videos, and responsive viewer"
git branch -M main
git remote add origin https://github.com/Suman-Raj-19/Eyes-of-the-Luck.git
git push -u origin main
```

To get a **shareable link** that fits both mobile and laptop automatically:
1. Go to your GitHub repo **Settings → Pages**.
2. Set **Source** to `Deploy from a branch` → `main` / `/ (root)`.
3. Save — your live responsive URL will be ready at `https://suman-raj-19.github.io/Eyes-of-the-Luck/`!

> **Privacy note:** Before pushing a personal photo to a public GitHub repo, make sure the repo is **Private** or replace `assets/eyes.png` and rebuild `assets/eyes_ascii.json` + `index.html`.
