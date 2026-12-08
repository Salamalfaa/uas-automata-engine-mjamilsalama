#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
make_screenshots.py - Menghasilkan tangkapan layar nyata (CLI -> gambar terminal, Web UI -> Chromium).
Dipakai untuk bahan Bab 3.2 laporan.  Membutuhkan: Pillow, Playwright (Chromium).
Jalankan dari folder docs/:  python make_screenshots.py
"""
import os, re, subprocess, sys, time
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
PY = os.path.join(HERE, "..", "python")
OUT = os.path.join(HERE, "screenshots")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
FONTB = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"

# ---------------------------------------------------------------- terminal
PAL = {"91": (251, 113, 133), "92": (74, 222, 128), "93": (250, 204, 21), "94": (96, 165, 250),
       "95": (232, 121, 249), "96": (34, 211, 238)}
FG, BG = (226, 232, 240), (15, 23, 42)

def run_cmd(cmd, cwd=PY):
    env = dict(os.environ, PYTHONIOENCODING="utf-8")
    r = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, env=env, encoding="utf-8")
    return r.stdout + r.stderr

def term_image(shown_cmd, text, path, size=15, width_cols=None):
    f, fb = ImageFont.truetype(FONT, size), ImageFont.truetype(FONTB, size)
    lines = text.rstrip("\n").split("\n")
    cw = f.getlength("M"); lh = int(size * 1.2)
    plain = [re.sub(r"\033\[[0-9;]*m", "", l) for l in lines]
    cols = max([len(p) for p in plain] + [len(shown_cmd) + 2, 60])
    W = int(cw * cols + 56); H = int(lh * (len(lines) + 1) + 84)
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, W, 36), 0, fill=(30, 41, 59))
    for i, c in enumerate([(248, 113, 113), (250, 204, 21), (74, 222, 128)]):
        d.ellipse((16 + i * 22, 12, 28 + i * 22, 24), fill=c)
    d.text((W // 2 - 90, 9), "Terminal — Automata Engine", font=ImageFont.truetype(FONT, 13), fill=(148, 163, 184))
    y = 52
    def put(line, y):
        x, col, bold, dim = 28, FG, False, False
        for tok in re.split(r"(\033\[[0-9;]*m)", line):
            if tok.startswith("\033["):
                code = tok[2:-1]
                if code == "0": col, bold, dim = FG, False, False
                elif code == "1": bold = True
                elif code == "2": dim = True
                elif code in PAL: col = PAL[code]
                continue
            c = tuple(int(v * .55) for v in col) if dim else col
            d.text((x, y), tok, font=fb if bold else f, fill=c); x += cw * len(tok)
    put("\033[92m$\033[0m " + shown_cmd, y); y += lh
    for l in lines:
        put(l, y); y += lh
    im.save(path)

CLI_SHOTS = [
    ("cli_info_serial", 'python cli.py info ../config/serial_number.json', "python cli.py --color info ../config/serial_number.json"),
    ("cli_run_serial_ok", 'python cli.py run ../config/serial_number.json "UH-2026-A"', 'python cli.py --color run ../config/serial_number.json "UH-2026-A"'),
    ("cli_run_ticket_dead", 'python cli.py run ../config/ticket_code.json "TKT12345"', 'python cli.py --color run ../config/ticket_code.json "TKT12345"'),
    ("cli_run_ticket_illegal", 'python cli.py run ../config/ticket_code.json "TKT 123"', 'python cli.py --color run ../config/ticket_code.json "TKT 123"'),
    ("cli_run_nfa_eps", 'python cli.py run ../config/nfa_epsilon.json "aaab"', 'python cli.py --color run ../config/nfa_epsilon.json "aaab"'),
    ("cli_run_vending_dead", 'python cli.py run ../config/vending_machine.json "11P"', 'python cli.py --color run ../config/vending_machine.json "11P"'),
    ("cli_tests", 'python run_tests.py', "python run_tests.py --color"),
    ("cli_convert", 'python cli.py convert ../config/nfa_ends_01.json', "python cli.py --color convert ../config/nfa_ends_01.json"),
    ("cli_minimize", 'python cli.py minimize ../config/redundant_dfa.json', "python cli.py --color minimize ../config/redundant_dfa.json"),
]

def cli_all():
    for name, shown, real in CLI_SHOTS:
        out = run_cmd(real)
        term_image(shown, out, os.path.join(OUT, name + ".png"), size=13 if name == "cli_tests" else 15)
        print("OK", name)

# ---------------------------------------------------------------- web
def web_all():
    from playwright.sync_api import sync_playwright
    srv = subprocess.Popen([sys.executable, "server.py", "8765"], cwd=PY, stderr=subprocess.DEVNULL)
    time.sleep(1.0)
    try:
        with sync_playwright() as p:
            b = p.chromium.launch()
            pg = b.new_page(viewport={"width": 1360, "height": 900}, device_scale_factor=1.5)
            pg.goto("http://127.0.0.1:8765/"); pg.wait_for_timeout(500)
            def pick(i): pg.select_option("#machineSel", index=i); pg.wait_for_timeout(200)
            def sim(word, step=None):
                pg.fill("#wordInput", word); pg.click("#runBtn"); pg.wait_for_timeout(250)
                pg.click("#firstBtn")
                if step is None: pg.click("#lastBtn")
                else:
                    for _ in range(step + 1): pg.click("#nextBtn")
                pg.wait_for_timeout(350)
            S = lambda name, loc: pg.locator(loc).screenshot(path=os.path.join(OUT, name + ".png"))
            # 1. DFA diterima
            pick(0); sim("UH-2026-A"); S("web_dfa_accept", ".col-right")
            # 2. dead state
            pick(1); sim("TKT12345"); S("web_dfa_dead", ".col-right")
            # 3. NFA / ε-closure (langkah 2)
            pick(5); sim("aaab", step=1); S("web_nfa_eps", ".col-right")
            # 4. simbol ilegal
            pick(0); sim("uh-2026-A"); S("web_illegal", ".col-right")
            # 5. batch + tabel delta
            pick(2)
            pg.fill("#batchInput", "12P\n1112P\n11P\n12\n12PP\nP\n\n3P"); pg.click("#batchBtn"); pg.wait_for_timeout(300)
            S("web_batch", ".col-wide")
            # 6. alat minimisasi
            pick(6); pg.click("#minBtn"); pg.wait_for_timeout(300); S("web_tools", ".col-left")
            # 7. keseluruhan tema terang
            pick(3); pg.click("#themeBtn"); sim("1101"); pg.screenshot(path=os.path.join(OUT, "web_light_full.png"), full_page=True)
            # 8. mesin Python via API
            pg.click("#themeBtn"); pick(4); pg.click('[data-engine=py]'); pg.fill("#wordInput", "00101"); pg.click("#runBtn")
            pg.wait_for_timeout(1800); pg.click("#lastBtn"); pg.wait_for_timeout(300)
            S("web_python_engine", ".topbar"); S("web_nfa_python", ".col-right")
            b.close()
    finally:
        srv.terminate()
    print("OK web")

if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    if which in ("all", "cli"): cli_all()
    if which in ("all", "web"): web_all()
