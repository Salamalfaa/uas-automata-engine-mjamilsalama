#!/usr/bin/env python3
"""Membuat seluruh diagram PNG (membutuhkan Graphviz `dot`). Jalankan dari folder docs/."""
import os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "python"))
from automata_engine import Automaton
OUT = os.path.join(HERE, "diagrams")
CFG = os.path.join(HERE, "..", "config")

def render(dot_path, png, dpi=170):
    subprocess.run(["dot", "-Tpng", f"-Gdpi={dpi}", dot_path, "-o", png], check=True)

# diagram statis (arsitektur, flowchart)
for n in ("arsitektur", "flowchart"):
    render(os.path.join(OUT, n + ".dot"), os.path.join(OUT, n + ".png"))

# diagram mesin dari berkas konfigurasi
# (nama, gambar dead state?, jumlah state per baris)
jobs = {"serial_number": (False, 5), "ticket_code": (False, 4), "vending_machine": (True, None),
        "parity_odd": (False, None), "nfa_ends_01": (False, None), "nfa_epsilon": (False, None),
        "redundant_dfa": (False, None)}
for name, (dead, wrap) in jobs.items():
    m = Automaton.from_file(os.path.join(CFG, name + ".json"))
    dot = os.path.join(OUT, name + ".dot")
    open(dot, "w", encoding="utf-8").write(m.to_dot(include_dead=dead, wrap=wrap))
    render(dot, os.path.join(OUT, name + ".png"))

# hasil konversi dan minimisasi
d = Automaton.from_file(os.path.join(CFG, "nfa_ends_01.json")).to_dfa()
open(os.path.join(OUT, "nfa_ends_01_dfa.dot"), "w", encoding="utf-8").write(d.to_dot())
render(os.path.join(OUT, "nfa_ends_01_dfa.dot"), os.path.join(OUT, "nfa_ends_01_dfa.png"))
d2 = Automaton.from_file(os.path.join(CFG, "nfa_epsilon.json")).to_dfa()
open(os.path.join(OUT, "nfa_epsilon_dfa.dot"), "w", encoding="utf-8").write(d2.to_dot())
render(os.path.join(OUT, "nfa_epsilon_dfa.dot"), os.path.join(OUT, "nfa_epsilon_dfa.png"))
mm, _ = Automaton.from_file(os.path.join(CFG, "redundant_dfa.json")).minimize()
open(os.path.join(OUT, "redundant_dfa_min.dot"), "w", encoding="utf-8").write(mm.to_dot())
render(os.path.join(OUT, "redundant_dfa_min.dot"), os.path.join(OUT, "redundant_dfa_min.png"))
print("Diagram selesai di", OUT)
