#!/usr/bin/env python3
"""Gambar hierarki Chomsky (ellips bersarang) -> diagrams/hierarki_chomsky.png"""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Ellipse
import os
fig, ax = plt.subplots(figsize=(8.2, 5.2), dpi=200)
cols = ["#E0E7FF", "#BFDBFE", "#93C5FD", "#60A5FA"]
specs = [(7.6, 4.9, "Tipe 0 — Unrestricted / rekursif enumerable", "Mesin Turing", 2.05),
         (6.1, 3.9, "Tipe 1 — Context Sensitive", "Linear Bounded Automata", 1.05),
         (4.5, 2.9, "Tipe 2 — Context Free", "Pushdown Automata", 0.15),
         (2.8, 1.8, "Tipe 3 — Regular", "Finite State Automata\n(DFA / NFA / ε-NFA)", -0.85)]
for (w, h, t, m, ty), c in zip(specs, cols):
    ax.add_patch(Ellipse((0, -0.1 + (specs[0][1]-h)*0.0), w, h, fc=c, ec="#1E3A8A", lw=1.4))
for (w, h, t, m, ty) in specs[:3]:
    ax.text(0, h/2 - 0.38 - 0.1, t, ha="center", va="center", fontsize=9.5, fontweight="bold", color="#0F172A")
    ax.text(0, h/2 - 0.72 - 0.1, "mesin pengenal: " + m, ha="center", va="center", fontsize=8.5, color="#1E3A8A")
ax.text(0, 0.1, "Tipe 3 — Regular", ha="center", fontsize=9.5, fontweight="bold", color="#0F172A")
ax.text(0, -0.25, "mesin pengenal: Finite State Automata", ha="center", fontsize=8.2, color="#1E3A8A")
ax.text(0, -0.58, "(program ini: DFA / NFA / ε-NFA)", ha="center", fontsize=8.2, color="#15803D", fontweight="bold")
ax.set_xlim(-4, 4); ax.set_ylim(-2.7, 2.6); ax.set_aspect("equal"); ax.axis("off")
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "diagrams", "hierarki_chomsky.png")
plt.savefig(out, bbox_inches="tight", facecolor="white"); print(out)
