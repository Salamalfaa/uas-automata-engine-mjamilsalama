#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
run_tests.py - Menjalankan seluruh kasus uji (tests/test_cases.json) dan uji
ekuivalensi (NFA->DFA, minimisasi). Hasil juga disimpan ke JSON (opsional).

    python run_tests.py [--json hasil.json] [--color]
"""
import argparse, copy, json, os, sys
from automata_engine import Automaton, AutomatonError
import cli
from cli import table, green, red, bold, dim, banner, Style

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json"); ap.add_argument("--color", action="store_true")
    a = ap.parse_args()
    Style.enabled = a.color or sys.stdout.isatty()
    cases = json.load(open(os.path.join(ROOT, "tests", "test_cases.json"), encoding="utf-8"))
    cache, rows, results, ok = {}, [], [], 0
    for c in cases:
        m = cache.setdefault(c["machine"], Automaton.from_file(os.path.join(ROOT, "config", c["machine"])))
        r = m.run(c["input"])
        passed = r["code"] == c["expected"]
        ok += passed
        results.append({**c, "actual": r["code"], "accepted": r["accepted"],
                        "position": r["position"], "final": r["final"], "passed": passed})
        shown = c["input"] if c["input"] else "(kosong)"
        rows.append([c["id"], c["machine"].replace(".json", ""), shown,
                     "DITERIMA" if r["accepted"] else "DITOLAK", r["code"],
                     green("LULUS") if passed else red("GAGAL")])
    print(banner("Hasil kasus uji"))
    print(table(["ID", "Mesin", "Masukan", "Hasil", "Kode alasan", "Status"], rows))
    print(bold(f"{ok}/{len(cases)} kasus uji lulus\n"))

    # ---- uji ekuivalensi ------------------------------------------------
    eq_rows, eq_results, eq_ok = [], [], 0
    LIM = 8
    for fname in sorted(os.listdir(os.path.join(ROOT, "config"))):
        m = Automaton.from_file(os.path.join(ROOT, "config", fname))
        if m.type == "NFA":
            other, kind = m.to_dfa(), "NFA→DFA"
        elif fname == "redundant_dfa.json":
            other, kind = m.minimize()[0], "Minimisasi"
        else:
            continue
        la, lb = m.enumerate_language(LIM), other.enumerate_language(LIM)
        same = la == lb
        eq_ok += same
        total = sum(len(m.alphabet) ** n for n in range(LIM + 1))
        eq_rows.append([fname.replace(".json", ""), kind, f"{len(m.states)} → {len(other.states)}",
                        f"{total}", len(la), green("EKUIVALEN") if same else red("BEDA")])
        eq_results.append({"machine": fname, "kind": kind, "states_before": len(m.states),
                           "states_after": len(other.states), "strings_checked": total,
                           "accepted_count": len(la), "equivalent": same})
    print(banner(f"Uji ekuivalensi bahasa (semua string panjang ≤ {LIM})"))
    print(table(["Mesin", "Operasi", "State", "String diuji", "Diterima", "Status"], eq_rows))
    print(bold(f"{eq_ok}/{len(eq_rows)} uji ekuivalensi lulus"))
    sample = json.load(open(os.path.join(ROOT, "config", "serial_number.json"), encoding="utf-8"))
    invalid_configs = []
    for field, value in (
            ("classes", []), ("alphabet", "ABC"), ("states", "q0"),
            ("transitions", [])):
        cfg = copy.deepcopy(sample)
        cfg[field] = value
        invalid_configs.append(cfg)
    cfg = copy.deepcopy(sample)
    cfg["transitions"]["q0"]["@L"] = None
    invalid_configs.append(cfg)
    cfg = copy.deepcopy(sample)
    cfg["transitions"]["q0"] = []
    invalid_configs.append(cfg)
    validation_ok = 0
    for cfg in invalid_configs:
        try:
            Automaton(cfg)
        except AutomatonError:
            validation_ok += 1
        else:
            print(red("GAGAL validasi: konfigurasi rusak diterima"))
    try:
        Automaton(sample).run(None)
    except AutomatonError:
        validation_ok += 1
    else:
        print(red("GAGAL validasi: masukan non-string diterima"))
    validation_total = len(invalid_configs) + 1
    print(bold(f"{validation_ok}/{validation_total} uji validasi masukan lulus"))
    if a.json:
        json.dump({"cases": results, "equivalence": eq_results, "passed": ok, "total": len(cases)},
                  open(a.json, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return 0 if ok == len(cases) and eq_ok == len(eq_rows) and validation_ok == validation_total else 1


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
