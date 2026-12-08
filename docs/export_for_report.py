#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Mengekspor data nyata (hasil uji, tabel transisi, jejak) ke report_data.json untuk pembuatan laporan."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "python"))
from automata_engine import Automaton
CFG = os.path.join(HERE, "..", "config")
ld = lambda n: Automaton.from_file(os.path.join(CFG, n + ".json"))
data = {"machines": {}, "traces": {}}
for n in ["serial_number", "ticket_code", "vending_machine", "parity_odd", "nfa_ends_01", "nfa_epsilon", "redundant_dfa"]:
    m = ld(n); h, rows = m.transition_table()
    data["machines"][n] = {"name": m.name, "type": m.type, "Q": m.states, "Sigma": m.alphabet_entries,
        "q0": m.start, "F": m.accept, "header": h, "rows": rows, "nsym": len(m.alphabet), "desc": m.description}
for key, (n, w) in {"nfa01": ("nfa_ends_01", "00101"), "vend": ("vending_machine", "11P"), "eps": ("nfa_epsilon", "aaab"),
                    "serial_ok": ("serial_number", "UH-2026-A"), "parity": ("parity_odd", "1101")}.items():
    m = ld(n); r = m.run(w)
    data["traces"][key] = {"machine": n, "input": w, "type": m.type, "result": r,
        "steps": [[t["step"], t["symbol"], Automaton.fmt_states(t["source"], m.type == "NFA"),
                   Automaton.fmt_states(t["target"], m.type == "NFA") if t["target"] is not None else "ILEGAL"] for t in r["trace"]]}
d = ld("nfa_ends_01").to_dfa(); h, rows = d.transition_table()
data["dfa_from_nfa01"] = {"Q": d.states, "q0": d.start, "F": d.accept, "header": h, "rows": rows}
d2 = ld("nfa_epsilon").to_dfa(); h2, rows2 = d2.transition_table()
data["dfa_from_eps"] = {"Q": d2.states, "q0": d2.start, "F": d2.accept, "header": h2, "rows": rows2}
mm, rep = ld("redundant_dfa").minimize(); h3, rows3 = mm.transition_table()
rep["distinguishable"] = [[list(k), v] for k, v in rep["distinguishable"]]
rep["indistinguishable"] = [list(p) for p in rep["indistinguishable"]]
data["minimize"] = {"report": rep, "Q": mm.states, "q0": mm.start, "F": mm.accept, "header": h3, "rows": rows3}
json.dump(data, open(os.path.join(HERE, "report_data.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("report_data.json ditulis")
