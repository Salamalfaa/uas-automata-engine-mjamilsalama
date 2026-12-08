#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
cli.py - Antarmuka baris perintah Automata Engine.

Contoh:
    python cli.py info   ../config/serial_number.json
    python cli.py run    ../config/serial_number.json "UH-2026-A"
    python cli.py batch  ../config/vending_machine.json inputs.txt
    python cli.py convert ../config/nfa_ends_01.json -o dfa_hasil.json
    python cli.py minimize ../config/redundant_dfa.json
    python cli.py dot    ../config/ticket_code.json --dead -o ticket.dot
    python cli.py interactive            # mode interaktif (menu mesin)
"""

import argparse
import glob
import json
import os
import sys

from automata_engine import (Automaton, AutomatonError, DEAD, EPSILON,
                             ACCEPTED, REJ_DEAD, REJ_ILLEGAL, REJ_NON_FINAL)

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG_DIR = os.path.join(HERE, "..", "config")


# ---------------------------------------------------------------- warna ANSI
class Style:
    enabled = False

    @classmethod
    def c(cls, text, code):
        return f"\033[{code}m{text}\033[0m" if cls.enabled else text

bold = lambda t: Style.c(t, "1")
dim = lambda t: Style.c(t, "2")
red = lambda t: Style.c(t, "91")
green = lambda t: Style.c(t, "92")
yellow = lambda t: Style.c(t, "93")
blue = lambda t: Style.c(t, "94")
cyan = lambda t: Style.c(t, "96")
magenta = lambda t: Style.c(t, "95")

import re
_ANSI = re.compile(r"\033\[[0-9;]*m")
vlen = lambda s: len(_ANSI.sub("", s))


def pad(s, w):
    return s + " " * (w - vlen(s))


def table(header, rows, colors=None):
    """Mencetak tabel kotak (box-drawing) dengan lebar kolom otomatis."""
    widths = [max(vlen(str(x)) for x in col) for col in zip(header, *rows)] if rows else [vlen(h) for h in header]
    line = lambda l, m, r: l + m.join("─" * (w + 2) for w in widths) + r
    out = [dim(line("┌", "┬", "┐"))]
    out.append(dim("│") + dim("│").join(" " + bold(pad(str(h), w)) + " " for h, w in zip(header, widths)) + dim("│"))
    out.append(dim(line("├", "┼", "┤")))
    for r in rows:
        out.append(dim("│") + dim("│").join(" " + pad(str(x), w) + " " for x, w in zip(r, widths)) + dim("│"))
    out.append(dim(line("└", "┴", "┘")))
    return "\n".join(out)


def banner(text):
    return bold(cyan("━━ " + text + " " + "━" * max(3, 60 - len(text))))


# ------------------------------------------------------------------ output
def show_info(m):
    print(banner(f"{m.name}  [{m.type}]"))
    if m.description:
        print(dim(m.description))
    print()
    print(bold("Definisi formal  M = (Q, Σ, δ, q0, F)"))
    print(f"  Q  = {{{', '.join(m.states)}}}")
    print(f"  Σ  = {{{', '.join(m.alphabet_entries)}}}   ({len(m.alphabet)} simbol)")
    print(f"  q0 = {m.start}")
    print(f"  F  = {{{', '.join(m.accept)}}}")
    print()
    print(bold("Tabel transisi δ") + dim("   (→ awal, * akhir, ∅ = tak terdefinisi/dead state)"))
    h, rows = m.transition_table()
    print(table(h, rows))


def fmt(m, states):
    return Automaton.fmt_states(states, nfa=(m.type == "NFA"))


def show_run(m, word, trace=True, quiet=False):
    r = m.run(word)
    if quiet:
        return r
    print(banner(f"{m.name}  [{m.type}]"))
    print(f"Masukan : {bold(repr(word) if word == '' else '“' + word + '”')}   "
          + dim(f"(panjang {len(word)})"))
    print(f"Awal    : {fmt(m, r['initial'])}" + (dim("  (ε-closure q0)") if m.type == "NFA" else ""))
    if trace and r["trace"]:
        rows = []
        for t in r["trace"]:
            tgt = "—" if t["target"] is None else fmt(m, t["target"])
            if t["target"] == []:
                tgt = red(DEAD)
            elif t["target"] is None:
                tgt = red("ILEGAL")
            rows.append([t["step"], repr(t["symbol"]) if t["symbol"] == " " else t["symbol"],
                         fmt(m, t["source"]), "→", tgt, dim(t["note"])])
        print(table(["#", "Simbol", "Dari", "", "Ke", "Catatan"], rows))
    elif trace:
        print(dim("(string kosong: tidak ada transisi yang ditelusuri)"))
    if r["accepted"]:
        print(green(bold(f"✔ DITERIMA (Accepted)")) + f"  berhenti di {fmt(m, r['final'])} ∈ F")
    else:
        print(red(bold("✘ DITOLAK (Rejected)")) + f"  [{r['code']}]")
    print(dim("  " + r["reason"]))
    print()
    return r


def load(path):
    if not os.path.exists(path) and os.path.exists(os.path.join(CONFIG_DIR, path)):
        path = os.path.join(CONFIG_DIR, path)
    return Automaton.from_file(path)


# --------------------------------------------------------------- subperintah
def cmd_info(a):
    show_info(load(a.config))


def cmd_run(a):
    m = load(a.config)
    r = show_run(m, a.string, trace=not a.no_trace, quiet=a.json)
    if a.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0 if r["accepted"] else 2


def cmd_batch(a):
    m = load(a.config)
    src = sys.stdin if a.file == "-" else open(a.file, encoding="utf-8")
    words = [ln.rstrip("\n") for ln in src]
    rows, acc = [], 0
    for i, w in enumerate(words, 1):
        r = m.run(w)
        acc += r["accepted"]
        status = green("DITERIMA") if r["accepted"] else red("DITOLAK")
        rows.append([i, repr(w) if w == "" else w, status, dim(r["code"])])
    print(banner(f"Batch: {m.name}"))
    print(table(["#", "Masukan", "Hasil", "Kode"], rows))
    print(f"{acc} diterima, {len(words) - acc} ditolak dari {len(words)} string.")


def _save_or_show(m, out):
    if out:
        with open(out, "w", encoding="utf-8") as fh:
            json.dump(m.cfg, fh, ensure_ascii=False, indent=2)
        print(green(f"Disimpan ke {out}"))


def cmd_convert(a):
    m = load(a.config)
    d = m.to_dfa()
    print(banner("Konversi NFA → DFA (subset construction)"))
    show_info(d)
    print(dim(f"\nNFA: {len(m.states)} state  →  DFA: {len(d.states)} state"))
    _save_or_show(d, a.output)


def cmd_minimize(a):
    m = load(a.config)
    mm, rep = m.minimize()
    print(banner("Reduksi state DFA"))
    print(f"State tak terjangkau dibuang : {rep['unreachable_removed'] or '—'}")
    print(f"Pasangan distinguishable     : {len(rep['distinguishable'])}")
    for (p, q), why in rep["distinguishable"]:
        print(dim(f"   ({p},{q})  ← {why}"))
    print(f"Pasangan indistinguishable   : {rep['indistinguishable'] or '—'}")
    print(f"Kelas hasil penggabungan     : {rep['classes']}")
    print(bold(f"\n{rep['states_before']} state → {rep['states_after']} state\n"))
    show_info(mm)
    _save_or_show(mm, a.output)


def cmd_dot(a):
    m = load(a.config)
    dot = m.to_dot(include_dead=a.dead)
    if a.output:
        with open(a.output, "w", encoding="utf-8") as fh:
            fh.write(dot)
        print(green(f"DOT ditulis ke {a.output}  (render: dot -Tpng {a.output} -o diagram.png)"))
    else:
        print(dot)


def list_configs():
    return sorted(glob.glob(os.path.join(CONFIG_DIR, "*.json")))


def cmd_interactive(a):
    files = list_configs()
    if not files:
        print("Tidak ada berkas konfigurasi di", CONFIG_DIR)
        return 1
    print(banner("Automata Engine — mode interaktif"))
    for i, f in enumerate(files, 1):
        try:
            mm = Automaton.from_file(f)
            print(f"  {cyan(str(i))}. {mm.name} {dim('[' + mm.type + ']')}")
        except AutomatonError as e:
            print(f"  {i}. {os.path.basename(f)} {red('(rusak: ' + str(e) + ')')}")
    print(dim("Perintah: nomor/path = pilih mesin, :load N|path (ganti mesin), :info, :trace on|off, :quit"))
    m, trace = None, True
    while True:
        try:
            line = input(bold(blue((m.name if m else "pilih") + " ❯ ")))
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if line.strip() == ":quit":
            return 0
        if line.strip() == ":info" and m:
            show_info(m)
        elif line.startswith(":trace"):
            trace = line.split()[-1] == "on"
            print(dim(f"trace {'aktif' if trace else 'nonaktif'}"))
        elif m is None or line.startswith(":load"):
            arg = line[5:].strip() if line.startswith(":load") else line.strip()
            try:
                path = files[int(arg) - 1] if arg.isdigit() else arg
                m = load(path)
                show_info(m)
            except (ValueError, IndexError, OSError, AutomatonError) as e:
                print(red(f"Gagal memuat: {e}"))
        else:
            show_run(m, line, trace=trace)


def main(argv=None):
    p = argparse.ArgumentParser(description="Automata Engine — simulator DFA/NFA berbasis konfigurasi JSON")
    p.add_argument("--color", action="store_true", help="paksa warna ANSI")
    p.add_argument("--no-color", action="store_true", help="matikan warna ANSI")
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("info", help="tampilkan definisi formal & tabel transisi")
    s.add_argument("config"); s.set_defaults(fn=cmd_info)

    s = sub.add_parser("run", help="simulasikan satu string")
    s.add_argument("config"); s.add_argument("string")
    s.add_argument("--no-trace", action="store_true"); s.add_argument("--json", action="store_true")
    s.set_defaults(fn=cmd_run)

    s = sub.add_parser("batch", help="uji banyak string (satu per baris, '-' = stdin)")
    s.add_argument("config"); s.add_argument("file"); s.set_defaults(fn=cmd_batch)

    s = sub.add_parser("convert", help="konversi NFA → DFA")
    s.add_argument("config"); s.add_argument("-o", "--output"); s.set_defaults(fn=cmd_convert)

    s = sub.add_parser("minimize", help="reduksi state DFA")
    s.add_argument("config"); s.add_argument("-o", "--output"); s.set_defaults(fn=cmd_minimize)

    s = sub.add_parser("dot", help="ekspor diagram transisi ke Graphviz DOT")
    s.add_argument("config"); s.add_argument("-o", "--output")
    s.add_argument("--dead", action="store_true", help="gambar dead state ∅"); s.set_defaults(fn=cmd_dot)

    s = sub.add_parser("interactive", help="mode interaktif"); s.set_defaults(fn=cmd_interactive)

    a = p.parse_args(argv)
    Style.enabled = (a.color or (sys.stdout.isatty() and not os.environ.get("NO_COLOR"))) and not a.no_color
    try:
        return a.fn(a) or 0
    except (AutomatonError, OSError) as e:
        print(red(f"Kesalahan: {e}"), file=sys.stderr)
        return 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
