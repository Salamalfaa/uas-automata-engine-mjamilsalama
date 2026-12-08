#!/usr/bin/env python3
"""Menyalin seluruh config/*.json ke web/samples.js agar UI dapat dibuka langsung (file://)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
CFG = os.path.join(HERE, "..", "config")
items = []
ORDER = ["serial_number", "ticket_code", "vending_machine", "parity_odd", "nfa_ends_01", "nfa_epsilon", "redundant_dfa"]
files = sorted(os.listdir(CFG), key=lambda f: ORDER.index(f[:-5]) if f[:-5] in ORDER else 99)
for f in files:
    if f.endswith(".json"):
        items.append({"file": f, "config": json.load(open(os.path.join(CFG, f), encoding="utf-8"))})
with open(os.path.join(HERE, "..", "web", "samples.js"), "w", encoding="utf-8") as fh:
    fh.write("// Dihasilkan otomatis oleh python/build_web_samples.py - jangan diedit manual.\n")
    fh.write("window.SAMPLES = " + json.dumps(items, ensure_ascii=False, indent=1) + ";\n")
print(f"{len(items)} mesin ditulis ke web/samples.js")
