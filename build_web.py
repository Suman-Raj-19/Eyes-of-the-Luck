#!/usr/bin/env python3
"""
Bundles assets/eyes_ascii.json (dual-frame open + closed eyes) into a
standalone, zero-dependency, responsive index.html with:
  - Mobile 9:16 top/bottom split-screen & Laptop 16:9 side-by-side layout
  - Real closed -> open -> double-blink animation + "Eyes of the Luck" caption
  - Live Theme Switcher (Golden / Mono / Rose / Cyan)
  - Blink Now, Download PNG, Replay, Split Toggle, Play/Pause, Upload, Fullscreen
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
  <title>Eyes of the Luck — Color ASCII</title>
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
      --gap: clamp(10px, 1.4vw, 18px);
      --pad: clamp(8px, 1.4vw, 22px);
      --radius: 14px;
      --mono: "Menlo", "Consolas", "SFMono-Regular", "DejaVu Sans Mono", "Courier New", monospace;
      --ui: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    }

    * { box-sizing: border-box; margin: 0; padding: 0; }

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

    .stage {
      flex: 1;
      min-height: 0;
      width: 100%;
      display: grid;
      grid-template-columns: 1fr;
      grid-template-rows: minmax(0, 1.12fr) minmax(0, 0.88fr);
      gap: var(--gap);
    }

    @media (min-width: 860px) and (min-aspect-ratio: 11/10) {
      .stage {
        grid-template-columns: minmax(0, 1.32fr) minmax(0, 0.96fr);
        grid-template-rows: 1fr;
      }
    }

    .stage.eyes-only { grid-template-columns: 1fr; grid-template-rows: 1fr; }
    .stage.eyes-only .vscode-win { display: none; }

    .mac-win {
      min-height: 0; min-width: 0;
      display: flex; flex-direction: column;
      background: var(--win-bg);
      border: 1px solid var(--win-border);
      border-radius: var(--radius);
      overflow: hidden;
      box-shadow: 0 20px 60px rgba(0, 0, 0, 0.55);
    }

    .mac-bar {
      height: 36px; flex-shrink: 0;
      background: var(--win-bar);
      border-bottom: 1px solid var(--win-border);
      display: grid;
      grid-template-columns: auto 1fr auto;
      align-items: center;
      padding: 0 12px;
      gap: 8px;
    }

    .dots { display: flex; gap: 7px; align-items: center; }
    .dot { width: 11px; height: 11px; border-radius: 50%; }
    .dot.red { background: #ff5f57; }
    .dot.yellow { background: #febc2e; }
    .dot.green { background: #28c840; }

    .mac-title {
      text-align: center;
      font-size: clamp(11px, 1.05vw, 13px);
      color: var(--text-muted);
      white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
      user-select: none;
    }

    .controls { display: flex; align-items: center; gap: 4px; }

    .btn {
      appearance: none;
      border: 1px solid rgba(255, 255, 255, 0.12);
      background: rgba(255, 255, 255, 0.05);
      color: #d6dae6;
      font-family: var(--ui);
      font-size: 11px;
      padding: 3px 7px;
      border-radius: 6px;
      cursor: pointer;
      transition: background 0.15s ease, border-color 0.15s ease;
      white-space: nowrap;
    }
    .btn:hover { background: rgba(255, 255, 255, 0.14); border-color: rgba(255, 255, 255, 0.28); }
    .btn.active { background: rgba(214, 174, 146, 0.22); border-color: rgba(214, 174, 146, 0.55); color: #ffe7d6; }

    @media (max-width: 600px) {
      .btn .lbl-full { display: none; }
      .btn { padding: 3px 6px; }
      .mac-title { font-size: 10.5px; }
    }

    .canvas-wrap {
      flex: 1; min-height: 0; min-width: 0;
      position: relative;
      background: var(--win-bg);
      display: flex; align-items: center; justify-content: center;
      overflow: hidden;
    }

    canvas#asciiCanvas { width: 100%; height: 100%; display: block; }

    /* Subtle floating theme pills inside bottom edge of ASCII window */
    .theme-bar {
      position: absolute;
      bottom: 10px;
      left: 50%;
      transform: translateX(-50%);
      display: flex;
      gap: 4px;
      padding: 4px 6px;
      border-radius: 999px;
      background: rgba(14, 14, 22, 0.72);
      border: 1px solid rgba(255, 255, 255, 0.09);
      backdrop-filter: blur(8px);
      -webkit-backdrop-filter: blur(8px);
      opacity: 0.72;
      transition: opacity 0.2s ease;
      z-index: 3;
    }
    .theme-bar:hover { opacity: 1; }

    .sound-prompt {
      position: absolute;
      top: 12px;
      left: 50%;
      transform: translateX(-50%);
      padding: 6px 14px;
      border-radius: 999px;
      background: rgba(20, 18, 28, 0.85);
      border: 1px solid rgba(235, 200, 172, 0.42);
      color: #f6e0cf;
      font-size: 11.5px;
      font-family: var(--ui);
      cursor: pointer;
      backdrop-filter: blur(8px);
      -webkit-backdrop-filter: blur(8px);
      z-index: 4;
      transition: opacity 0.25s ease, transform 0.2s ease;
    }
    .sound-prompt:hover { transform: translateX(-50%) scale(1.04); }
    .sound-prompt.hidden { opacity: 0; pointer-events: none; }

    .t-pill {
      border: none;
      background: transparent;
      color: #a9b0c2;
      font-size: 10.5px;
      font-family: var(--ui);
      padding: 3px 9px;
      border-radius: 999px;
      cursor: pointer;
      transition: all 0.15s ease;
      white-space: nowrap;
    }
    .t-pill.active {
      background: rgba(255, 255, 255, 0.14);
      color: #ffffff;
    }

    @media (max-width: 520px) {
      .theme-bar { bottom: 6px; padding: 3px 4px; }
      .t-pill { font-size: 9.8px; padding: 2px 7px; }
    }

    /* VS Code Panel */
    .vscode-win {
      min-height: 0; min-width: 0;
      display: flex; flex-direction: column;
      background: var(--vsc-bg);
      border: 1px solid #34343c;
      border-radius: var(--radius);
      overflow: hidden;
      box-shadow: 0 20px 60px rgba(0, 0, 0, 0.5);
    }

    .vsc-titlebar {
      height: 28px; flex-shrink: 0;
      background: var(--vsc-title);
      display: flex; align-items: center; justify-content: center;
      font-size: 11px; color: #c6c6cc; user-select: none;
    }

    .vsc-body { flex: 1; min-height: 0; display: flex; }

    .vsc-activity {
      width: 34px; flex-shrink: 0;
      background: #252529;
      border-right: 1px solid #2e2e34;
      display: flex; flex-direction: column; align-items: center;
      padding-top: 10px; gap: 16px;
    }
    @media (max-width: 520px) { .vsc-activity { width: 26px; gap: 12px; } }

    .act-icon {
      width: 14px; height: 14px;
      border: 1.5px solid #6f7380;
      border-radius: 2px; position: relative;
    }
    .act-icon.active { border-color: #e6e6eb; }
    .act-icon.active::before {
      content: ""; position: absolute; left: -10px; top: -4px; bottom: -4px;
      width: 2px; background: #007acc;
    }

    .vsc-main { flex: 1; min-width: 0; min-height: 0; display: flex; flex-direction: column; }

    .vsc-tabs {
      height: 30px; flex-shrink: 0;
      background: var(--vsc-tab);
      display: flex; align-items: stretch;
      border-bottom: 1px solid #1b1b1d;
    }

    .vsc-tab {
      background: var(--vsc-bg);
      border-top: 2px solid #007acc;
      padding: 0 14px;
      display: flex; align-items: center; gap: 8px;
      font-size: 12px; color: #e6e6ec; user-select: none;
    }

    .vsc-dot { width: 6px; height: 6px; border-radius: 50%; background: #c8c8cf; }

    .vsc-editor {
      flex: 1; min-height: 0;
      overflow-y: auto;
      padding: 8px 10px 16px 0;
      font-family: var(--mono);
      font-size: clamp(10.5px, 1.02vw, 13px);
      line-height: 1.5; color: #d4d4d4;
      scrollbar-width: thin; scrollbar-color: #4f4f56 transparent;
    }
    @media (max-width: 520px) { .vsc-editor { font-size: 10px; line-height: 1.42; } }

    .code-line { display: flex; min-height: 1.45em; white-space: pre; padding-right: 10px; }
    .code-line.active { background: rgba(255, 255, 255, 0.045); }
    .ln { width: 32px; flex-shrink: 0; text-align: right; padding-right: 10px; color: #6e7681; user-select: none; }
    .code-line.active .ln { color: #c8cdd6; }
    .caret { display: inline-block; width: 1.5px; height: 1.15em; background: #f0f0f5; vertical-align: -2px; margin-left: 1px; }
    .caret.off { opacity: 0; }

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
      height: 22px; flex-shrink: 0;
      background: var(--vsc-status);
      color: #f4f7ff; font-size: 11px;
      padding: 0 12px;
      display: flex; align-items: center; justify-content: space-between;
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
        <div class="mac-title" id="winTitle">Eyes of the Luck — color ascii</div>
        <div class="controls">
          <button class="btn" id="audioBtn" title="Toggle Ruposh audio">♪<span class="lbl-full"> Audio</span></button>
          <button class="btn" id="blinkBtn" title="Blink eyes now">◉<span class="lbl-full"> Blink</span></button>
          <button class="btn" id="replayBtn" title="Replay animation">↻</button>
          <button class="btn" id="saveBtn" title="Download PNG wallpaper">↓<span class="lbl-full"> PNG</span></button>
          <button class="btn" id="layoutBtn" title="Toggle split screen / full eyes">▣</button>
          <button class="btn" id="pauseBtn" title="Play / Pause">⏸</button>
          <button class="btn" id="uploadBtn" title="Try another eye photo">＋</button>
          <button class="btn" id="fsBtn" title="Fullscreen">⛶</button>
          <input type="file" id="fileInput" accept="image/*" />
        </div>
      </header>
      <div class="canvas-wrap" id="canvasWrap">
        <canvas id="asciiCanvas"></canvas>
        <button class="sound-prompt" id="soundPrompt" type="button">♪ Tap to play with Ruposh</button>
        <div class="theme-bar" role="group" aria-label="Color themes">
          <button class="t-pill active" data-theme="golden">Golden</button>
          <button class="t-pill" data-theme="mono">Mono</button>
          <button class="t-pill" data-theme="rose">Rose</button>
          <button class="t-pill" data-theme="cyan">Cyan</button>
        </div>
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

  <audio id="bgAudio" src="assets/ruposh.mp3" preload="auto" loop></audio>

  <script>
    let DATA = __ASCII_DATA_JSON__;

    const SHOWCASE_LINES = [
      'import numpy as np',
      'from PIL import Image',
      '',
      '# Eyes of the Luck — Color ASCII Config',
      'OPEN_PATH = "assets/eyes.png"',
      'CLOSED_PATH = "assets/eyes_closed.png"',
      'RAMP = " .\':,;i!t+?*%#@"',
      'COLS = 188',
      'INTRO = 4.2',
      'SEED = 7',
      'BG_TINT = 0.28',
      '',
      'def balance_skin(rgb):',
      '    # Soft highlight rolloff keeps warm tones silky',
      '    lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]',
      '    hi = np.clip((lum - 135.0) / 65.0, 0.0, 1.0)',
      '    bal = rgb * (1.0 - 0.16 * hi[..., None])',
      '    bal[..., 0] *= 1.04',
      '    bal[..., 1] *= 0.96',
      '    bal[..., 2] *= 0.88',
      '    return bal',
      '',
      'def eye_openness(t):',
      '    # Smooth closed -> open -> double-blink curve',
      '    if t < 4.3:',
      '        return 0.0  # Softly closed during reveal',
      '    if t < 5.4:',
      '        p = (t - 4.3) / 1.1',
      '        return p * p * (3.0 - 2.0 * p)',
      '    b1 = np.exp(-((t - 8.0) / 0.14) ** 2)',
      '    b2 = np.exp(-((t - 12.6) / 0.14) ** 2)',
      '    b3 = np.exp(-((t - 17.2) / 0.14) ** 2)',
      '    return float(np.clip(1.0 - max(b1, b2, b3), 0.0, 1.0))',
      '',
      'def blend_eyes(open_rgb, closed_rgb, openness):',
      '    return closed_rgb + (open_rgb - closed_rgb) * openness',
      '',
      'def render_ascii(img_open, img_closed, t):',
      '    op = eye_openness(t)',
      '    frame = blend_eyes(img_open, img_closed, op)',
      '    prog = min(1.0, t / INTRO)',
      '    alpha = np.clip((prog * 1.18 - order) / 0.16, 0, 1)',
      '    return frame, alpha  # -> Eyes of the Luck',
      '',
      'if __name__ == "__main__":',
      '    print("Rendering Eyes of the Luck...")',
      '    # Mobile 9:16 + Laptop 16:9 + Ruposh audio'
    ];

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

    // Theme transforms
    let activeTheme = 'golden';
    function applyTheme(r, g, b) {
      if (activeTheme === 'golden') return [r, g, b];
      const l = 0.299 * r + 0.587 * g + 0.114 * b;
      if (activeTheme === 'mono') return [l * 1.06, l * 1.01, l * 0.96];
      if (activeTheme === 'rose') return [l * 1.24 + 8, l * 0.80, l * 0.88 + 6];
      if (activeTheme === 'cyan') return [l * 0.58, l * 1.06 + 4, l * 1.24 + 10];
      return [r, g, b];
    }

    // Syntax highlighter
    const KEYWORDS = new Set(['import', 'from', 'return', 'if', 'else', 'elif', 'for', 'in', 'as']);
    const DEFS = new Set(['def', 'class', 'True', 'False', 'None', 'and', 'or', 'not']);
    const BUILTINS = new Set(['np', 'Image', 'max', 'min', 'float', 'print']);
    const TOKEN_RE = /(#.*$)|("[^"]*"|'[^']*')|(\b\d+(?:\.\d+)?\b)|(\b[A-Za-z_][A-Za-z0-9_]*\b)/g;

    function esc(s) { return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;'); }

    function highlightSlice(line, limit) {
      const text = line.slice(0, limit);
      let out = '', pos = 0, m;
      TOKEN_RE.lastIndex = 0;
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
    let lastCharsShown = -1, lastCaretBlink = -1;

    function updateCodeTyping(t, typingEnd) {
      const prog = Math.min(1, Math.max(0, t / typingEnd));
      const chars = Math.round(prog * totalCodeChars);
      const blink = prog < 1 || Math.floor(t * 2) % 2 === 0 ? 1 : 0;
      if (chars === lastCharsShown && blink === lastCaretBlink) return;
      lastCharsShown = chars;
      lastCaretBlink = blink;

      let rem = chars, curLine = 0, curCol = 0;
      const htmlParts = [];
      for (let i = 0; i < SHOWCASE_LINES.length; i++) {
        const ln = SHOWCASE_LINES[i];
        if (rem <= ln.length) {
          curLine = i; curCol = rem;
          const caret = `<span class="caret${blink ? '' : ' off'}"></span>`;
          htmlParts.push(`<div class="code-line active"><span class="ln">${i + 1}</span><span>${highlightSlice(ln, curCol)}${caret}</span></div>`);
          break;
        }
        rem -= ln.length + 1; curLine = i; curCol = ln.length;
        htmlParts.push(`<div class="code-line"><span class="ln">${i + 1}</span><span>${highlightSlice(ln, ln.length)}</span></div>`);
      }
      codeEditor.innerHTML = htmlParts.join('');
      codeEditor.scrollTop = codeEditor.scrollHeight;
      statusPos.innerHTML = `Ln ${curLine + 1}, Col ${curCol + 1} &nbsp;&nbsp; UTF-8 &nbsp;&nbsp; Python`;
    }

    // Canvas setup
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

    const INTRO = 4.2;
    const DURATION = 21.6;
    const TYPING_END = 18.5;
    let startTime = performance.now();
    let elapsed = 0;
    let paused = false;
    let manualBlinkAt = -10;

    // Synced Ruposh audio controller
    const bgAudio = document.getElementById('bgAudio');
    const audioBtn = document.getElementById('audioBtn');
    const soundPrompt = document.getElementById('soundPrompt');
    let audioEnabled = false;

    function syncAudioTo(t) {
      if (!bgAudio || !audioEnabled) return;
      try {
        if (Math.abs((bgAudio.currentTime || 0) - t) > 0.35) {
          bgAudio.currentTime = Math.min(t, Math.max(0, (bgAudio.duration || DURATION) - 0.1));
        }
      } catch (_) {}
    }

    function enableAudio(reset = false) {
      if (!bgAudio) return;
      audioEnabled = true;
      bgAudio.muted = false;
      if (reset) {
        try { bgAudio.currentTime = 0; } catch (_) {}
        startTime = performance.now();
        elapsed = 0;
        lastCharsShown = -1;
      } else {
        syncAudioTo(elapsed);
      }
      bgAudio.play().then(() => {
        soundPrompt.classList.add('hidden');
        audioBtn.classList.add('active');
        audioBtn.innerHTML = '♪<span class="lbl-full"> On</span>';
      }).catch(() => {
        // Autoplay blocked until direct gesture
      });
    }

    // Attempt gentle autoplay; fall back gracefully to the tap prompt
    bgAudio.play().then(() => {
      audioEnabled = true;
      soundPrompt.classList.add('hidden');
      audioBtn.classList.add('active');
      audioBtn.innerHTML = '♪<span class="lbl-full"> On</span>';
    }).catch(() => {});

    soundPrompt.addEventListener('click', () => enableAudio(true));
    audioBtn.addEventListener('click', () => {
      if (!audioEnabled || bgAudio.paused) {
        enableAudio(false);
      } else {
        audioEnabled = false;
        bgAudio.pause();
        audioBtn.classList.remove('active');
        audioBtn.innerHTML = '♪<span class="lbl-full"> Off</span>';
      }
    });

    function eyeOpennessAt(t) {
      if (!DATA.hasClosed) return 1;
      const openStart = INTRO + 0.1;
      const openEnd = openStart + 1.15;
      let op = 1;
      if (t <= openStart) {
        op = 0;
      } else if (t < openEnd) {
        const p = (t - openStart) / (openEnd - openStart);
        op = p * p * (3 - 2 * p);
      } else {
        const b1 = Math.exp(-Math.pow((t - 8.0) / 0.14, 2));
        const b2 = Math.exp(-Math.pow((t - 12.6) / 0.14, 2));
        const b3 = Math.exp(-Math.pow((t - 17.2) / 0.14, 2));
        op = Math.max(0, Math.min(1, 1 - Math.max(b1, b2, b3)));
      }
      // Manual blink trigger button
      const mb = Math.exp(-Math.pow((t - manualBlinkAt) / 0.14, 2));
      return Math.max(0, Math.min(1, op * (1 - mb)));
    }

    function render(now) {
      if (!paused) {
        if (audioEnabled && bgAudio && !bgAudio.paused && !bgAudio.ended) {
          elapsed = bgAudio.currentTime;
          if (elapsed >= DURATION - 0.04) {
            manualBlinkAt = -10;
          }
        } else {
          elapsed = (now - startTime) / 1000;
          if (elapsed >= DURATION) {
            startTime = now;
            elapsed = 0;
            manualBlinkAt = -10;
          }
        }
      }
      const t = elapsed;

      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      ctx.fillStyle = '#050510';
      ctx.fillRect(0, 0, cssW, cssH);

      const cols = DATA.cols, rows = DATA.rows, ramp = DATA.ramp;
      const padX = Math.max(10, cssW * 0.03);
      const padYTop = Math.max(12, cssH * 0.05);
      const padYBot = Math.max(52, cssH * 0.16);
      const availW = cssW - padX * 2;
      const availH = Math.max(60, cssH - padYTop - padYBot);

      const charAspect = 0.60;
      const lineRatio = 1.05;
      const fontSize = Math.max(3.6, Math.min(availW / (cols * charAspect), availH / (rows * lineRatio)));
      const cellW = fontSize * charAspect;
      const cellH = fontSize * lineRatio;

      const gridW = cols * cellW;
      const gridH = rows * cellH;
      const ox = (cssW - gridW) / 2;
      const oy = padYTop + (availH - gridH) / 2;

      ctx.font = `600 ${fontSize.toFixed(2)}px "Menlo","Consolas","DejaVu Sans Mono",monospace`;
      ctx.textBaseline = 'top';
      ctx.textAlign = 'left';

      const prog = Math.min(1, t / INTRO);
      const progEased = 1 - Math.pow(1 - prog, 1.35);
      const globalOp = eyeOpennessAt(t);

      const rgbO = DATA.rgbOpen, idxO = DATA.idxOpen, lumO = DATA.lumOpen;
      const rgbC = DATA.rgbClosed, idxC = DATA.idxClosed;
      const vig = DATA.vig, eyeBand = DATA.eyeBand;
      const rampMax = ramp.length - 1;

      for (let r = 0; r < rows; r++) {
        const py = oy + r * cellH;
        const rrNorm = r / Math.max(rows - 1, 1);
        const localOp = Math.max(0, Math.min(1, globalOp * 1.25 - (1 - rrNorm) * 0.25));

        for (let c = 0; c < cols; c++) {
          const i = r * cols + c;
          const rawA = (progEased * 1.18 - order[i]) / 0.16;
          if (rawA <= 0) continue;
          const a = rawA >= 1 ? 1 : rawA * rawA * (3 - 2 * rawA);

          const spark = prog < 1 ? Math.exp(-Math.pow((progEased * 1.18 - order[i] - 0.06) / 0.045, 2)) : 0;
          const wave = 1 + 0.035 * Math.sin(t * 1.6 + c * 0.08 - r * 0.12);
          const irisLift = 1 + 0.08 * localOp * (eyeBand[i] / 255);
          const twinkle = lumO[i] > 198 && localOp > 0.5 ? 1 + 0.09 * Math.sin(t * 4.2 + c * 0.6) : 1;
          const vigK = vig[i] / 255;
          const gain = wave * irisLift * twinkle * vigK;

          const base = i * 3;
          let cr = rgbC[base] + (rgbO[base] - rgbC[base]) * localOp;
          let cg = rgbC[base + 1] + (rgbO[base + 1] - rgbC[base + 1]) * localOp;
          let cb = rgbC[base + 2] + (rgbO[base + 2] - rgbC[base + 2]) * localOp;
          [cr, cg, cb] = applyTheme(cr, cg, cb);

          const rr = Math.min(232, cr * gain + spark * 55) | 0;
          const gg = Math.min(232, cg * gain + spark * 45) | 0;
          const bb = Math.min(232, cb * gain + spark * 38) | 0;

          const cellX = ox + c * cellW;
          ctx.globalAlpha = 0.28 * a;
          ctx.fillStyle = `rgb(${rr},${gg},${bb})`;
          ctx.fillRect(cellX, py, cellW + 0.6, cellH + 0.6);

          const ci = Math.min(rampMax, Math.max(0, Math.round(idxC[i] + (idxO[i] - idxC[i]) * localOp)));
          const ch = ramp[ci];
          if (ch === ' ') continue;

          ctx.globalAlpha = Math.min(1, a + spark * 0.12);
          ctx.fillText(ch, cellX, py);
        }
      }

      // Subtle fade-in caption below eyes once opened
      const capText = DATA.caption || 'Eyes of the Luck';
      if (t > INTRO + 1.0) {
        const rawCap = Math.min(1, (t - (INTRO + 1.0)) / 1.4);
        const capA = rawCap * rawCap * (3 - 2 * rawCap) * 0.80;
        const capSize = Math.max(10, Math.min(16, cssW * 0.024));
        const spaced = capText.split('').join('  ');
        ctx.globalAlpha = capA;
        ctx.font = `500 ${capSize.toFixed(1)}px "Menlo","Consolas",monospace`;
        ctx.textAlign = 'center';
        ctx.fillStyle = activeTheme === 'cyan' ? '#b8f0ff' : activeTheme === 'rose' ? '#ffd0dc' : activeTheme === 'mono' ? '#e4e6ec' : '#ebd0be';
        ctx.fillText(spaced, cssW / 2, Math.min(cssH - 44, oy + gridH + Math.max(14, cssH * 0.04)));
      }
      ctx.globalAlpha = 1;

      updateCodeTyping(t, TYPING_END);
      requestAnimationFrame(render);
    }
    requestAnimationFrame(render);

    // Controls
    const stage = document.getElementById('stage');
    document.getElementById('blinkBtn').addEventListener('click', () => {
      manualBlinkAt = elapsed;
    });

    document.getElementById('replayBtn').addEventListener('click', () => {
      startTime = performance.now();
      elapsed = 0;
      manualBlinkAt = -10;
      paused = false;
      document.getElementById('pauseBtn').textContent = '⏸';
      lastCharsShown = -1;
      if (audioEnabled && bgAudio) {
        try { bgAudio.currentTime = 0; bgAudio.play().catch(() => {}); } catch (_) {}
      }
    });

    document.getElementById('pauseBtn').addEventListener('click', (e) => {
      paused = !paused;
      if (!paused) {
        startTime = performance.now() - elapsed * 1000;
        if (audioEnabled && bgAudio) bgAudio.play().catch(() => {});
      } else {
        if (bgAudio) bgAudio.pause();
      }
      e.currentTarget.textContent = paused ? '▶' : '⏸';
    });

    document.getElementById('layoutBtn').addEventListener('click', () => {
      stage.classList.toggle('eyes-only');
      setTimeout(resize, 20);
    });

    document.getElementById('saveBtn').addEventListener('click', () => {
      const link = document.createElement('a');
      link.download = 'eyes-of-the-luck-ascii.png';
      link.href = canvas.toDataURL('image/png');
      link.click();
    });

    document.getElementById('fsBtn').addEventListener('click', () => {
      if (!document.fullscreenElement) document.documentElement.requestFullscreen?.();
      else document.exitFullscreen?.();
    });

    document.querySelectorAll('.t-pill').forEach((btn) => {
      btn.addEventListener('click', () => {
        document.querySelectorAll('.t-pill').forEach((b) => b.classList.remove('active'));
        btn.classList.add('active');
        activeTheme = btn.dataset.theme;
      });
    });

    // Live upload any eye photo directly in the browser
    const fileInput = document.getElementById('fileInput');
    document.getElementById('uploadBtn').addEventListener('click', () => fileInput.click());
    fileInput.addEventListener('change', (e) => {
      const file = e.target.files?.[0];
      if (!file) return;
      const img = new Image();
      img.onload = () => {
        const cols = 160;
        const rows = Math.max(16, Math.round(cols * (img.height / img.width) * 0.56));
        const off = document.createElement('canvas');
        off.width = cols; off.height = rows;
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

        const idx = [], rgb = [], lumOut = [], vig = [], eyeBand = [];
        const rampLen = DATA.ramp.length;
        for (let r = 0; r < rows; r++) {
          const ny = (r - rows * 0.54) / Math.max(rows * 0.62, 1);
          for (let c = 0; c < cols; c++) {
            const i = r * cols + c;
            const nx = (c - cols * 0.49) / Math.max(cols * 0.62, 1);
            const v = Math.max(0.62, Math.min(1, 1 - 0.28 * Math.max(nx * nx + ny * ny - 0.35, 0)));
            vig.push(Math.round(v * 255));
            eyeBand.push(0);
            const ln = Math.max(0, Math.min(1, (lums[i] - lo) / span));
            const dens = Math.max(0, Math.min(1, 0.08 + 0.80 * Math.pow(ln, 1.05)));
            idx.push(Math.min(rampLen - 1, Math.round(dens * (rampLen - 1))));
            rgb.push(
              Math.min(216, Math.round(bal[i * 3] * 1.09 + 3)),
              Math.min(216, Math.round(bal[i * 3 + 1] * 1.09 + 3)),
              Math.min(216, Math.round(bal[i * 3 + 2] * 1.09 + 3))
            );
            lumOut.push(Math.round(ln * 255));
          }
        }

        const label = file.name.replace(/\.[^.]+$/, '');
        DATA = {
          cols, rows, ramp: DATA.ramp, seed: 7, title: label + ' — color ascii', caption: label,
          hasClosed: false, idxOpen: idx, rgbOpen: rgb, lumOpen: lumOut,
          idxClosed: idx, rgbClosed: rgb, vig, eyeBand
        };
        initOrder();
        document.getElementById('winTitle').textContent = DATA.title;
        startTime = performance.now(); elapsed = 0; lastCharsShown = -1;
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
