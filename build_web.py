#!/usr/bin/env python3
"""
Embeds assets/eyes_ascii.json into a standalone, zero-dependency,
fully responsive index.html that works identically on:
  - Mobile phones (9:16 top/bottom Reel split-screen, no crop)
  - Laptops & desktops (16:9 side-by-side widescreen, crisp HiDPI)
  - Local file:// double-click, WhatsApp/Telegram share, and GitHub Pages.
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "assets" / "eyes_ascii.json"
OUT_HTML = ROOT / "index.html"

HTML_TEMPLATE = r'''<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <title>Her Eyes (Color) — ASCII</title>
  <style>
    :root {
      --bg-outer: #0b0b10;
      --win-bg: #050510;
      --win-bar: #1c1c24;
      --win-border: #2c2c38;
      --vsc-bg: #1e1e1e;
      --vsc-title: #2e2e32;
      --vsc-tab: #252526;
      --vsc-status: #007acc;
      --text-muted: #9ca3b8;
      --gap: clamp(10px, 1.4vw, 20px);
      --pad: clamp(10px, 1.6vw, 24px);
      --radius: 14px;
      --mono: "Menlo", "Consolas", "SFMono-Regular", "DejaVu Sans Mono", "Courier New", monospace;
      --ui: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }

    * {
      box-sizing: border-box;
      margin: 0;
      padding: 0;
    }

    html, body {
      width: 100%;
      height: 100%;
      background: var(--bg-outer);
      color: #e6e8f0;
      font-family: var(--ui);
      overflow: hidden;
      -webkit-font-smoothing: antialiased;
    }

    body {
      padding:
        max(var(--pad), env(safe-area-inset-top))
        max(var(--pad), env(safe-area-inset-right))
        max(var(--pad), env(safe-area-inset-bottom))
        max(var(--pad), env(safe-area-inset-left));
      display: flex;
      flex-direction: column;
    }

    /* Responsive container:
       - Mobile / portrait -> stacked top/bottom (exact Instagram Reel split-screen)
       - Laptop / landscape -> side-by-side widescreen */
    .stage {
      flex: 1;
      min-height: 0;
      width: 100%;
      display: grid;
      grid-template-columns: 1fr;
      grid-template-rows: minmax(0, 1.08fr) minmax(0, 0.92fr);
      gap: var(--gap);
    }

    @media (min-width: 860px) and (min-aspect-ratio: 11/10) {
      .stage {
        grid-template-columns: minmax(0, 1.32fr) minmax(0, 0.95fr);
        grid-template-rows: 1fr;
      }
    }

    .stage.eyes-only {
      grid-template-columns: 1fr;
      grid-template-rows: 1fr;
    }

    .stage.eyes-only .vscode-win {
      display: none;
    }

    /* macOS ASCII Window */
    .mac-win {
      min-height: 0;
      min-width: 0;
      display: flex;
      flex-direction: column;
      background: var(--win-bg);
      border: 1px solid var(--win-border);
      border-radius: var(--radius);
      overflow: hidden;
      box-shadow: 0 20px 60px rgba(0, 0, 0, 0.55);
    }

    .mac-bar {
      height: 36px;
      flex-shrink: 0;
      background: var(--win-bar);
      border-bottom: 1px solid var(--win-border);
      display: grid;
      grid-template-columns: auto 1fr auto;
      align-items: center;
      padding: 0 12px;
      gap: 8px;
    }

    .dots {
      display: flex;
      gap: 7px;
      align-items: center;
    }

    .dot {
      width: 11px;
      height: 11px;
      border-radius: 50%;
    }
    .dot.red { background: #ff5f57; }
    .dot.yellow { background: #febc2e; }
    .dot.green { background: #28c840; }

    .mac-title {
      text-align: center;
      font-size: clamp(11px, 1.1vw, 13px);
      color: var(--text-muted);
      white-space: nowrap;
      overflow: hidden;
      text-overflow: ellipsis;
      user-select: none;
    }

    .controls {
      display: flex;
      align-items: center;
      gap: 4px;
    }

    .btn {
      appearance: none;
      border: 1px solid rgba(255, 255, 255, 0.12);
      background: rgba(255, 255, 255, 0.05);
      color: #d6dae6;
      font-family: var(--ui);
      font-size: 11px;
      padding: 3px 8px;
      border-radius: 6px;
      cursor: pointer;
      transition: background 0.15s ease, border-color 0.15s ease;
      white-space: nowrap;
    }

    .btn:hover {
      background: rgba(255, 255, 255, 0.13);
      border-color: rgba(255, 255, 255, 0.25);
    }

    @media (max-width: 520px) {
      .btn .lbl-full { display: none; }
      .btn { padding: 3px 6px; font-size: 11px; }
    }

    .canvas-wrap {
      flex: 1;
      min-height: 0;
      min-width: 0;
      position: relative;
      background: var(--win-bg);
      display: flex;
      align-items: center;
      justify-content: center;
      overflow: hidden;
    }

    canvas#asciiCanvas {
      width: 100%;
      height: 100%;
      display: block;
    }

    /* VS Code Panel */
    .vscode-win {
      min-height: 0;
      min-width: 0;
      display: flex;
      flex-direction: column;
      background: var(--vsc-bg);
      border: 1px solid #34343c;
      border-radius: var(--radius);
      overflow: hidden;
      box-shadow: 0 20px 60px rgba(0, 0, 0, 0.5);
    }

    .vsc-titlebar {
      height: 28px;
      flex-shrink: 0;
      background: var(--vsc-title);
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 11px;
      color: #c6c6cc;
      user-select: none;
    }

    .vsc-body {
      flex: 1;
      min-height: 0;
      display: flex;
    }

    .vsc-activity {
      width: 34px;
      flex-shrink: 0;
      background: #252529;
      border-right: 1px solid #2e2e34;
      display: flex;
      flex-direction: column;
      align-items: center;
      padding-top: 10px;
      gap: 16px;
    }

    @media (max-width: 520px) {
      .vsc-activity { width: 26px; gap: 12px; }
    }

    .act-icon {
      width: 14px;
      height: 14px;
      border: 1.5px solid #6f7380;
      border-radius: 2px;
      position: relative;
    }
    .act-icon.active {
      border-color: #e6e6eb;
    }
    .act-icon.active::before {
      content: "";
      position: absolute;
      left: -10px;
      top: -4px;
      bottom: -4px;
      width: 2px;
      background: #007acc;
    }

    .vsc-main {
      flex: 1;
      min-width: 0;
      min-height: 0;
      display: flex;
      flex-direction: column;
    }

    .vsc-tabs {
      height: 30px;
      flex-shrink: 0;
      background: var(--vsc-tab);
      display: flex;
      align-items: stretch;
      border-bottom: 1px solid #1b1b1d;
    }

    .vsc-tab {
      background: var(--vsc-bg);
      border-top: 2px solid #007acc;
      padding: 0 14px;
      display: flex;
      align-items: center;
      gap: 8px;
      font-size: 12px;
      color: #e6e6ec;
      user-select: none;
    }

    .vsc-dot {
      width: 6px;
      height: 6px;
      border-radius: 50%;
      background: #c8c8cf;
    }

    .vsc-editor {
      flex: 1;
      min-height: 0;
      overflow-y: auto;
      padding: 8px 10px 16px 0;
      font-family: var(--mono);
      font-size: clamp(10.5px, 1.05vw, 13.5px);
      line-height: 1.5;
      color: #d4d4d4;
      scrollbar-width: thin;
      scrollbar-color: #4f4f56 transparent;
    }

    @media (max-width: 520px) {
      .vsc-editor {
        font-size: 10.2px;
        line-height: 1.42;
      }
    }

    .code-line {
      display: flex;
      min-height: 1.45em;
      white-space: pre;
      padding-right: 10px;
    }

    .code-line.active {
      background: rgba(255, 255, 255, 0.045);
    }

    .ln {
      width: 34px;
      flex-shrink: 0;
      text-align: right;
      padding-right: 10px;
      color: #6e7681;
      user-select: none;
    }

    .code-line.active .ln {
      color: #c8cdd6;
    }

    .caret {
      display: inline-block;
      width: 1.5px;
      height: 1.15em;
      background: #f0f0f5;
      vertical-align: -2px;
      margin-left: 1px;
    }

    .caret.off { opacity: 0; }

    /* Syntax highlight tokens */
    .tk-kw { color: #c586c0; }
    .tk-def { color: #569cd6; }
    .tk-fn { color: #dcdcaa; }
    .tk-cls { color: #4ec9b0; }
    .tk-const { color: #4fc1ff; }
    .tk-str { color: #ce9178; }
    .tk-num { color: #b5cea8; }
    .tk-com { color: #6a9955; }
    .tk-var { color: #9cdcfe; }

    .vsc-status {
      height: 22px;
      flex-shrink: 0;
      background: var(--vsc-status);
      color: #f4f7ff;
      font-size: 11px;
      padding: 0 12px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      user-select: none;
    }

    #fileInput { display: none; }
  </style>
</head>
<body>
  <main class="stage" id="stage">
    <section class="mac-win" aria-label="Color ASCII Eyes Viewer">
      <header class="mac-bar">
        <div class="dots" aria-hidden="true">
          <span class="dot red"></span>
          <span class="dot yellow"></span>
          <span class="dot green"></span>
        </div>
        <div class="mac-title" id="winTitle">her eyes (color) — ascii</div>
        <div class="controls">
          <button class="btn" id="replayBtn" title="Replay animation">↻<span class="lbl-full"> Replay</span></button>
          <button class="btn" id="layoutBtn" title="Toggle split screen / full eyes">▣<span class="lbl-full"> Split</span></button>
          <button class="btn" id="pauseBtn" title="Play / Pause">⏸</button>
          <button class="btn" id="uploadBtn" title="Try another eye photo">＋<span class="lbl-full"> Photo</span></button>
          <button class="btn" id="fsBtn" title="Fullscreen">⛶</button>
          <input type="file" id="fileInput" accept="image/*" />
        </div>
      </header>
      <div class="canvas-wrap" id="canvasWrap">
        <canvas id="asciiCanvas"></canvas>
      </div>
    </section>

    <section class="vscode-win" aria-label="VS Code live typing panel">
      <div class="vsc-titlebar">ascii_eyes.py — Visual Studio Code</div>
      <div class="vsc-body">
        <div class="vsc-activity" aria-hidden="true">
          <div class="act-icon active"></div>
          <div class="act-icon"></div>
          <div class="act-icon"></div>
          <div class="act-icon"></div>
        </div>
        <div class="vsc-main">
          <div class="vsc-tabs">
            <div class="vsc-tab">
              <span>ascii_eyes.py</span>
              <span class="vsc-dot"></span>
            </div>
          </div>
          <div class="vsc-editor" id="codeEditor"></div>
        </div>
      </div>
      <footer class="vsc-status">
        <span>main* &nbsp; 0 &nbsp; 0</span>
        <span id="statusPos">Ln 1, Col 1 &nbsp;&nbsp; UTF-8 &nbsp;&nbsp; Python</span>
      </footer>
    </section>
  </main>

  <script>
    // Embedded pre-computed color ASCII data (works offline, on file://, mobile, & GitHub Pages)
    let DATA = __ASCII_DATA_JSON__;

    const SHOWCASE_LINES = [
      'import numpy as np',
      'from PIL import Image, ImageFont',
      '',
      '# Color ASCII Eyes Configuration',
      'IMAGE_PATH = "assets/eyes.png"',
      'RAMP = " .\':,;i!t+?*%#@"',
      'COLS = 152',
      'INTRO = 5.0',
      'SEED = 7',
      'BG = (5, 5, 16)',
      '',
      'def auto_crop(img, threshold=12):',
      '    """Trim dark letterbox bars around eyes."""',
      '    gray = np.array(img.convert("L"))',
      '    ys, xs = np.where(gray > threshold)',
      '    if len(ys) == 0:',
      '        return img',
      '    return img.crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))',
      '',
      'def build_ascii_grid(img, cols=COLS, char_ratio=0.58):',
      '    """Downsample eye crop into color RGB + ASCII ramp."""',
      '    w, h = img.size',
      '    rows = max(14, int(cols * (h / w) * char_ratio))',
      '    small = img.resize((cols, rows), Image.Resampling.LANCZOS)',
      '    rgb = np.array(small, dtype=np.float32)',
      '    lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]',
      '    lo, hi = np.percentile(lum, 1.5), np.percentile(lum, 98.5)',
      '    norm = np.clip((lum - lo) / max(hi - lo, 1.0), 0.0, 1.0)',
      '    idx = np.clip((norm * (len(RAMP) - 1)).astype(np.int32), 0, len(RAMP) - 1)',
      '    return rgb, idx, norm',
      '',
      'def make_reveal_order(rows, cols, seed=SEED):',
      '    """Seeded random cell-by-cell pop-in schedule."""',
      '    rng = np.random.default_rng(seed)',
      '    return rng.random((rows, cols))',
      '',
      'def render_frame(rgb, idx, order, t, intro=INTRO):',
      '    """Full-color RGB ASCII frame with reveal + blink pulse."""',
      '    prog = min(1.0, t / intro)',
      '    alpha = np.clip((prog * 1.18 - order) / 0.16, 0.0, 1.0)',
      '    pulse = 1.0 + 0.04 * np.sin(t * 1.7)',
      '    blink = 1.0 - 0.78 * np.exp(-((t - 8.4) / 0.17) ** 2)',
      '    return np.clip(rgb * pulse * blink, 0, 255), idx, alpha',
      '',
      'if __name__ == "__main__":',
      '    eyes = auto_crop(Image.open(IMAGE_PATH).convert("RGB"))',
      '    rgb, idx, norm = build_ascii_grid(eyes)',
      '    order = make_reveal_order(*idx.shape)',
      '    print("ASCII grid ready:", idx.shape)',
      '    # Playing: her eyes in color...'
    ];

    // Seeded PRNG (matches np.random.default_rng(7) spirit)
    function mulberry32(a) {
      return function () {
        let t = (a += 0x6d2b79f5);
        t = Math.imul(t ^ (t >>> 15), t | 1);
        t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
        return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
      };
    }

    let order = [];
    function initOrder() {
      const rng = mulberry32(DATA.seed || 7);
      const total = DATA.cols * DATA.rows;
      order = new Float32Array(total);
      for (let i = 0; i < total; i++) order[i] = rng();
    }
    initOrder();

    // Syntax highlighter for live typing panel
    const KEYWORDS = new Set(['import', 'from', 'return', 'if', 'else', 'elif', 'for', 'in', 'as']);
    const DEFS = new Set(['def', 'class', 'True', 'False', 'None', 'and', 'or', 'not']);
    const BUILTINS = new Set(['np', 'Image', 'ImageFont', 'max', 'min', 'len', 'int', 'float', 'print']);
    const TOKEN_RE = /(#.*$)|("""[\s\S]*?"""|"[^"]*"|'[^']*')|(\b\d+(?:\.\d+)?\b)|(\b[A-Za-z_][A-Za-z0-9_]*\b)/g;

    function esc(s) {
      return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    }

    function highlightSlice(line, limit) {
      const text = line.slice(0, limit);
      let out = '';
      let pos = 0;
      TOKEN_RE.lastIndex = 0;
      let m;
      while ((m = TOKEN_RE.exec(text)) !== null) {
        if (m.index > pos) out += esc(text.slice(pos, m.index));
        const tok = m[0];
        if (m[1]) out += `<span class="tk-com">${esc(tok)}</span>`;
        else if (m[2]) out += `<span class="tk-str">${esc(tok)}</span>`;
        else if (m[3]) out += `<span class="tk-num">${esc(tok)}</span>`;
        else if (KEYWORDS.has(tok)) out += `<span class="tk-kw">${esc(tok)}</span>`;
        else if (DEFS.has(tok)) out += `<span class="tk-def">${esc(tok)}</span>`;
        else if (BUILTINS.has(tok)) out += `<span class="tk-cls">${esc(tok)}</span>`;
        else if (/^[A-Z_]{2,}$/.test(tok)) out += `<span class="tk-const">${esc(tok)}</span>`;
        else if (line[m.index + tok.length] === '(') out += `<span class="tk-fn">${esc(tok)}</span>`;
        else out += `<span class="tk-var">${esc(tok)}</span>`;
        pos = m.index + tok.length;
      }
      if (pos < text.length) out += esc(text.slice(pos));
      return out;
    }

    const totalCodeChars = SHOWCASE_LINES.reduce((s, l) => s + l.length + 1, 0);
    const codeEditor = document.getElementById('codeEditor');
    const statusPos = document.getElementById('statusPos');
    let lastCharsShown = -1;
    let lastCaretBlink = -1;

    function updateCodeTyping(t, typingEnd) {
      const prog = Math.min(1, Math.max(0, t / typingEnd));
      const chars = Math.round(prog * totalCodeChars);
      const blink = prog < 1 || Math.floor(t * 2) % 2 === 0 ? 1 : 0;
      if (chars === lastCharsShown && blink === lastCaretBlink) return;
      lastCharsShown = chars;
      lastCaretBlink = blink;

      let rem = chars;
      let curLine = 0;
      let curCol = 0;
      const htmlParts = [];
      for (let i = 0; i < SHOWCASE_LINES.length; i++) {
        const ln = SHOWCASE_LINES[i];
        if (rem <= ln.length) {
          curLine = i;
          curCol = rem;
          const caret = `<span class="caret${blink ? '' : ' off'}"></span>`;
          htmlParts.push(`<div class="code-line active"><span class="ln">${i + 1}</span><span>${highlightSlice(ln, curCol)}${caret}</span></div>`);
          break;
        }
        rem -= ln.length + 1;
        curLine = i;
        curCol = ln.length;
        htmlParts.push(`<div class="code-line"><span class="ln">${i + 1}</span><span>${highlightSlice(ln, ln.length)}</span></div>`);
      }
      codeEditor.innerHTML = htmlParts.join('');
      codeEditor.scrollTop = codeEditor.scrollHeight;
      statusPos.innerHTML = `Ln ${curLine + 1}, Col ${curCol + 1} &nbsp;&nbsp; UTF-8 &nbsp;&nbsp; Python`;
    }

    // Canvas rendering (DPR-aware, auto-fits mobile portrait & laptop landscape cleanly)
    const canvas = document.getElementById('asciiCanvas');
    const wrap = document.getElementById('canvasWrap');
    const ctx = canvas.getContext('2d');
    let cssW = 1, cssH = 1, dpr = 1;

    function resize() {
      const rect = wrap.getBoundingClientRect();
      cssW = Math.max(100, rect.width);
      cssH = Math.max(100, rect.height);
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.round(cssW * dpr);
      canvas.height = Math.round(cssH * dpr);
    }
    new ResizeObserver(resize).observe(wrap);
    resize();

    const INTRO = 5.0;
    const DURATION = 12.0;
    const TYPING_END = 10.6;
    let startTime = performance.now();
    let elapsed = 0;
    let paused = false;

    function render(now) {
      if (!paused) {
        elapsed = (now - startTime) / 1000;
        if (elapsed >= DURATION + 1.5) {
          // Seamless auto-loop after holding completed frame briefly
          startTime = now;
          elapsed = 0;
        }
      }
      const t = elapsed;

      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.fillStyle = '#050510';
      ctx.fillRect(0, 0, cssW, cssH);

      const cols = DATA.cols;
      const rows = DATA.rows;
      const ramp = DATA.ramp;

      // Measure monospace ratio and compute optimal font size so ENTIRE grid fits with zero crop
      const padX = Math.max(10, cssW * 0.03);
      const padY = Math.max(10, cssH * 0.05);
      const availW = cssW - padX * 2;
      const availH = cssH - padY * 2;

      const charAspect = 0.60; // monospace width / height ratio
      const lineRatio = 1.05;
      const maxFontByW = availW / (cols * charAspect);
      const maxFontByH = availH / (rows * lineRatio);
      const fontSize = Math.max(4, Math.min(maxFontByW, maxFontByH));
      const cellW = fontSize * charAspect;
      const cellH = fontSize * lineRatio;

      const gridW = cols * cellW;
      const gridH = rows * cellH;
      const ox = (cssW - gridW) / 2;
      const oy = (cssH - gridH) / 2;

      ctx.font = `600 ${fontSize.toFixed(2)}px "Menlo","Consolas","DejaVu Sans Mono",monospace`;
      ctx.textBaseline = 'top';
      ctx.textAlign = 'left';

      const prog = Math.min(1, t / INTRO);
      const progEased = 1 - Math.pow(1 - prog, 1.35);
      const blinkCenter = 8.4;
      const blink = t > INTRO + 0.5 ? 1 - 0.78 * Math.exp(-Math.pow((t - blinkCenter) / 0.17, 2)) : 1;

      const rgb = DATA.rgb;
      const idx = DATA.idx;
      const lum = DATA.lum;

      for (let r = 0; r < rows; r++) {
        const py = oy + r * cellH;
        const dist = Math.abs(r - rows * 0.58) / Math.max(rows * 0.5, 1);
        const blinkMap = blink < 0.99 ? Math.max(0.12, Math.min(1, blink + (1 - blink) * (dist * 0.35))) : 1;

        for (let c = 0; c < cols; c++) {
          const i = r * cols + c;
          const rawA = (progEased * 1.18 - order[i]) / 0.16;
          if (rawA <= 0) continue;
          const a = rawA >= 1 ? 1 : rawA * rawA * (3 - 2 * rawA);

          const spark = prog < 1 ? Math.exp(-Math.pow((progEased * 1.18 - order[i] - 0.06) / 0.045, 2)) : 0;
          const wave = 1 + 0.04 * Math.sin(t * 1.7 + c * 0.09 - r * 0.14);
          const twinkle = lum[i] > 224 ? 1 + 0.08 * Math.sin(t * 4.5 + c * 0.7) : 1;
          const gain = wave * twinkle * blinkMap;

          const base = i * 3;
          const rr = Math.min(232, rgb[base] * gain + spark * 55) | 0;
          const gg = Math.min(232, rgb[base + 1] * gain + spark * 45) | 0;
          const bb = Math.min(232, rgb[base + 2] * gain + spark * 38) | 0;

          // Subtle per-cell background halo bridges character gaps smoothly
          const cellX = ox + c * cellW;
          const bgAlpha = 0.28 * a;
          ctx.globalAlpha = bgAlpha;
          ctx.fillStyle = `rgb(${rr},${gg},${bb})`;
          ctx.fillRect(cellX, py, cellW + 0.6, cellH + 0.6);

          const ch = ramp[idx[i]];
          if (ch === ' ') continue;

          ctx.globalAlpha = Math.min(1, a + spark * 0.12);
          ctx.fillStyle = `rgb(${rr},${gg},${bb})`;
          ctx.fillText(ch, cellX, py);
        }
      }
      ctx.globalAlpha = 1;

      updateCodeTyping(t, TYPING_END);
      requestAnimationFrame(render);
    }
    requestAnimationFrame(render);

    // Controls
    const stage = document.getElementById('stage');
    document.getElementById('replayBtn').addEventListener('click', () => {
      startTime = performance.now();
      elapsed = 0;
      paused = false;
      document.getElementById('pauseBtn').textContent = '⏸';
      lastCharsShown = -1;
    });

    document.getElementById('pauseBtn').addEventListener('click', (e) => {
      paused = !paused;
      if (!paused) startTime = performance.now() - elapsed * 1000;
      e.currentTarget.textContent = paused ? '▶' : '⏸';
    });

    document.getElementById('layoutBtn').addEventListener('click', (e) => {
      const eyesOnly = stage.classList.toggle('eyes-only');
      e.currentTarget.innerHTML = eyesOnly ? '▣<span class="lbl-full"> Eyes</span>' : '▣<span class="lbl-full"> Split</span>';
      setTimeout(resize, 20);
    });

    document.getElementById('fsBtn').addEventListener('click', () => {
      if (!document.fullscreenElement) document.documentElement.requestFullscreen?.();
      else document.exitFullscreen?.();
    });

    // Live upload any eye photo right in the browser
    const fileInput = document.getElementById('fileInput');
    document.getElementById('uploadBtn').addEventListener('click', () => fileInput.click());
    fileInput.addEventListener('change', (e) => {
      const file = e.target.files?.[0];
      if (!file) return;
      const img = new Image();
      img.onload = () => {
        const cols = 152;
        const rows = Math.max(14, Math.round(cols * (img.height / img.width) * 0.56));
        const off = document.createElement('canvas');
        off.width = cols;
        off.height = rows;
        const octx = off.getContext('2d');
        octx.drawImage(img, 0, 0, cols, rows);
        const px = octx.getImageData(0, 0, cols, rows).data;

        const lums = new Float32Array(cols * rows);
        const bal = new Float32Array(cols * rows * 3);
        for (let i = 0; i < cols * rows; i++) {
          const r0 = px[i * 4], g0 = px[i * 4 + 1], b0 = px[i * 4 + 2];
          const lr = 0.299 * r0 + 0.587 * g0 + 0.114 * b0;
          const hiM = Math.max(0, Math.min(1, (lr - 135) / 65));
          const k = 1 - 0.16 * hiM;
          const br = r0 * k * 1.04, bg = g0 * k * 0.96, bb = b0 * k * 0.88;
          bal[i * 3] = br; bal[i * 3 + 1] = bg; bal[i * 3 + 2] = bb;
          lums[i] = 0.299 * br + 0.587 * bg + 0.114 * bb;
        }
        const sorted = Array.from(lums).sort((a, b) => a - b);
        const lo = sorted[Math.floor(sorted.length * 0.015)];
        const hi = sorted[Math.floor(sorted.length * 0.995)];
        const span = Math.max(hi - lo, 1);

        const idx = [], rgb = [], lumOut = [];
        const rampLen = DATA.ramp.length;
        for (let i = 0; i < cols * rows; i++) {
          const ln = Math.max(0, Math.min(1, (lums[i] - lo) / span));
          const dens = Math.max(0, Math.min(1, 0.08 + 0.80 * Math.pow(ln, 1.05)));
          idx.push(Math.min(rampLen - 1, Math.round(dens * (rampLen - 1))));
          rgb.push(
            Math.min(215, Math.round(bal[i * 3] * 1.08 + 3)),
            Math.min(215, Math.round(bal[i * 3 + 1] * 1.08 + 3)),
            Math.min(215, Math.round(bal[i * 3 + 2] * 1.08 + 3))
          );
          lumOut.push(Math.round(ln * 255));
        }

        DATA = { cols, rows, ramp: DATA.ramp, seed: 7, idx, rgb, lum: lumOut };
        initOrder();
        document.getElementById('winTitle').textContent = file.name.replace(/\.[^.]+$/, '') + ' — color ascii';
        startTime = performance.now();
        elapsed = 0;
        lastCharsShown = -1;
        URL.revokeObjectURL(img.src);
      };
      img.src = URL.createObjectURL(file);
    });
  </script>
</body>
</html>
'''


def main() -> None:
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"{DATA_PATH} not found. Run: python3 ascii_eyes.py --export-json assets/eyes_ascii.json"
        )
    data = json.loads(DATA_PATH.read_text())
    compact = json.dumps(data, separators=(",", ":"))
    html = HTML_TEMPLATE.replace("__ASCII_DATA_JSON__", compact)
    OUT_HTML.write_text(html, encoding="utf-8")
    print(f"Built standalone responsive viewer -> {OUT_HTML} ({OUT_HTML.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
