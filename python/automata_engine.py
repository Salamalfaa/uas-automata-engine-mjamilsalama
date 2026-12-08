#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
automata_engine.py
==================
Automata Engine - simulator umum DFA / NFA (termasuk ε-NFA) yang membaca
definisi mesin dari berkas konfigurasi JSON eksternal.

Mesin didefinisikan sebagai 5-tupel  M = (Q, Σ, δ, q0, F):
    Q  : himpunan state            -> "states"
    Σ  : alfabet input             -> "alphabet"
    δ  : fungsi transisi           -> "transitions"
    q0 : state awal                -> "start"
    F  : himpunan state akhir      -> "accept"

Fitur utama
-----------
* Validasi konfigurasi (state/simbol tak dikenal, DFA yang ambigu, dll.).
* Simulasi dengan penelusuran (tracing) setiap karakter masukan.
* Penanganan dead state: transisi tak terdefinisi dianggap menuju state
  jebakan ∅ sehingga string langsung ditolak.
* Penanganan simbol ilegal (karakter di luar Σ) lengkap dengan posisinya.
* ε-closure sehingga NFA dengan ε-move dapat disimulasikan.
* Konversi NFA -> DFA (subset construction) dan minimisasi DFA
  (tabel distinguishable, sesuai materi kuliah).
* Ekspor diagram transisi ke format Graphviz DOT.

Program selalu berhenti: untuk masukan berukuran n, perulangan utama
dijalankan paling banyak n kali (lihat Bab 4 laporan).
"""

import json
from itertools import combinations

EPSILON = "ε"
EPS_ALIASES = {"ε", "eps", "epsilon", "lambda", "λ"}
DEAD = "∅"

# Kode alasan hasil simulasi
ACCEPTED = "ACCEPTED"
REJ_NON_FINAL = "REJECTED_NON_FINAL"
REJ_DEAD = "REJECTED_DEAD_STATE"
REJ_ILLEGAL = "REJECTED_ILLEGAL_SYMBOL"


class AutomatonError(ValueError):
    """Dilempar bila konfigurasi mesin tidak valid."""


# --------------------------------------------------------------------------
# Fungsi bantu untuk kelas simbol (mis. "@L" = A-Z, "@D" = 0-9)
# --------------------------------------------------------------------------
def _expand_class_items(name, items):
    """Memperluas daftar item kelas ("A-Z", "0-9", "x") menjadi tuple karakter."""
    chars = []
    if not isinstance(items, list) or not items:
        raise AutomatonError(f"Kelas '{name}' harus berupa daftar tidak kosong.")
    for it in items:
        if not isinstance(it, str) or not it:
            raise AutomatonError(f"Item kelas '{name}' tidak valid: {it!r}")
        if len(it) == 1:
            chars.append(it)
        elif len(it) == 3 and it[1] == "-":
            lo, hi = it[0], it[2]
            if ord(lo) > ord(hi):
                raise AutomatonError(f"Rentang '{it}' pada kelas '{name}' terbalik.")
            chars.extend(chr(c) for c in range(ord(lo), ord(hi) + 1))
        else:
            raise AutomatonError(
                f"Item '{it}' pada kelas '{name}' harus 1 karakter atau rentang 'a-z'.")
    return tuple(dict.fromkeys(chars))


class Automaton:
    """Representasi DFA/NFA berdasarkan konfigurasi (dict) JSON."""

    # ------------------------------------------------------------------
    # Konstruksi & validasi
    # ------------------------------------------------------------------
    def __init__(self, cfg):
        if not isinstance(cfg, dict):
            raise AutomatonError("Konfigurasi harus berupa objek JSON.")
        self.cfg = cfg
        self.name = str(cfg.get("name", "Mesin tanpa nama"))
        self.description = str(cfg.get("description", ""))
        self.type = str(cfg.get("type", "DFA")).upper()
        if self.type not in ("DFA", "NFA"):
            raise AutomatonError("Field 'type' harus 'DFA' atau 'NFA'.")

        # --- kelas simbol -------------------------------------------------
        raw_classes = cfg.get("classes", {})
        if not isinstance(raw_classes, dict):
            raise AutomatonError("Field 'classes' harus berupa objek.")
        self.classes = {k: _expand_class_items(k, v) for k, v in raw_classes.items()}

        # --- alfabet Σ ----------------------------------------------------
        raw_alphabet = cfg.get("alphabet", [])
        if not isinstance(raw_alphabet, list):
            raise AutomatonError("Field 'alphabet' harus berupa daftar.")
        self.alphabet_entries = list(raw_alphabet)
        if not self.alphabet_entries:
            raise AutomatonError("Alfabet 'alphabet' tidak boleh kosong.")
        self.alphabet = []
        for entry in self.alphabet_entries:
            for sym in self._expand_key(entry, allow_eps=False):
                if sym not in self.alphabet:
                    self.alphabet.append(sym)
        self._alpha_set = set(self.alphabet)

        # --- state Q, q0, F -------------------------------------------
        raw_states = cfg.get("states", [])
        if not isinstance(raw_states, list) or any(
                not isinstance(state, str) or not state for state in raw_states):
            raise AutomatonError("Field 'states' harus berupa daftar nama state yang valid.")
        self.states = list(raw_states)
        if not self.states:
            raise AutomatonError("Himpunan state 'states' tidak boleh kosong.")
        if len(set(self.states)) != len(self.states):
            raise AutomatonError("Terdapat state ganda pada 'states'.")
        self.start = cfg.get("start")
        if self.start not in self.states:
            raise AutomatonError(f"State awal '{self.start}' tidak ada di Q.")
        raw_accept = cfg.get("accept", [])
        if not isinstance(raw_accept, list) or any(
                not isinstance(state, str) for state in raw_accept):
            raise AutomatonError("Field 'accept' harus berupa daftar nama state.")
        self.accept = list(raw_accept)
        for f in self.accept:
            if f not in self.states:
                raise AutomatonError(f"State akhir '{f}' tidak ada di Q (F ⊄ Q).")
        self._accept_set = set(self.accept)

        # --- fungsi transisi δ --------------------------------------------
        self.delta = {}       # (state, simbol) -> frozenset(state tujuan)
        self.edges = {}       # (src, dst) -> [label tampilan]  (untuk diagram)
        transitions = cfg.get("transitions", {})
        if not isinstance(transitions, dict):
            raise AutomatonError("Field 'transitions' harus berupa objek.")
        self._parse_transitions(transitions)

    def _expand_key(self, key, allow_eps=True):
        """Mengubah kunci transisi/alfabet menjadi daftar simbol tunggal."""
        if not isinstance(key, str) or key == "":
            raise AutomatonError(f"Simbol tidak valid: {key!r}")
        if key.startswith("@"):
            cname = key[1:]
            if cname not in self.classes:
                raise AutomatonError(f"Kelas simbol '{key}' belum didefinisikan.")
            return list(self.classes[cname])
        if key in EPS_ALIASES:
            if not allow_eps:
                raise AutomatonError("ε tidak boleh menjadi anggota alfabet Σ.")
            return [EPSILON]
        if len(key) != 1:
            raise AutomatonError(
                f"Simbol '{key}' harus tepat 1 karakter (atau '@Kelas').")
        return [key]

    def _label(self, key):
        """Label singkat untuk diagram, mis. '@L' -> 'A-Z'."""
        if key.startswith("@"):
            return ",".join(self.cfg["classes"][key[1:]])
        return EPSILON if key in EPS_ALIASES else key

    def _parse_transitions(self, trans):
        for src, row in trans.items():
            if src not in self.states:
                raise AutomatonError(f"Transisi dari state tak dikenal '{src}'.")
            if not isinstance(row, dict):
                raise AutomatonError(f"Transisi state '{src}' harus berupa objek.")
            for key, target in row.items():
                symbols = self._expand_key(key)
                if isinstance(target, str):
                    targets = [target]
                elif isinstance(target, list) and all(
                        isinstance(state, str) for state in target):
                    targets = list(target)
                else:
                    raise AutomatonError(
                        f"Tujuan δ({src},{key}) harus berupa nama state atau daftar nama state.")
                if not targets:
                    continue
                for t in targets:
                    if t not in self.states:
                        raise AutomatonError(
                            f"δ({src},{key}) menuju state tak dikenal '{t}'.")
                if self.type == "DFA":
                    if len(targets) != 1:
                        raise AutomatonError(
                            f"DFA: δ({src},{key}) harus tepat satu tujuan.")
                    if EPSILON in symbols:
                        raise AutomatonError("DFA tidak boleh memiliki ε-move.")
                for sym in symbols:
                    if sym != EPSILON and sym not in self._alpha_set:
                        raise AutomatonError(
                            f"Simbol '{sym}' pada δ({src},·) tidak ada di Σ.")
                    old = self.delta.get((src, sym), frozenset())
                    new = old | frozenset(targets)
                    if self.type == "DFA" and old and old != new:
                        raise AutomatonError(
                            f"DFA ambigu: δ({src},{sym}) didefinisikan ganda.")
                    self.delta[(src, sym)] = new
                for t in targets:
                    lab = self._label(key)
                    self.edges.setdefault((src, t), [])
                    if lab not in self.edges[(src, t)]:
                        self.edges[(src, t)].append(lab)

    # ------------------------------------------------------------------
    # Pemuatan dari berkas / teks
    # ------------------------------------------------------------------
    @classmethod
    def from_file(cls, path):
        try:
            with open(path, "r", encoding="utf-8") as fh:
                return cls(json.load(fh))
        except json.JSONDecodeError as exc:
            raise AutomatonError(f"Berkas JSON rusak ({path}): {exc}") from exc

    @classmethod
    def from_text(cls, text):
        try:
            return cls(json.loads(text))
        except json.JSONDecodeError as exc:
            raise AutomatonError(f"JSON tidak valid: {exc}") from exc

    # ------------------------------------------------------------------
    # Simulasi
    # ------------------------------------------------------------------
    def _order(self, states):
        """Mengurutkan himpunan state sesuai urutan di Q (agar keluaran stabil)."""
        idx = {s: i for i, s in enumerate(self.states)}
        return sorted(states, key=lambda s: idx[s])

    def closure(self, states):
        """ε-closure: semua state yang terjangkau dari 'states' lewat ε-move."""
        result = set(states)
        stack = list(states)
        while stack:
            s = stack.pop()
            for t in self.delta.get((s, EPSILON), ()):
                if t not in result:
                    result.add(t)
                    stack.append(t)
        return result

    def step(self, current, symbol):
        """Satu langkah δ̂ pada himpunan state 'current' dengan 'symbol'."""
        nxt = set()
        for s in current:
            nxt |= self.delta.get((s, symbol), frozenset())
        return self.closure(nxt)

    def run(self, word):
        """
        Mensimulasikan mesin pada string 'word' dan mengembalikan dict hasil:
            accepted, verdict, code, reason, position, trace, initial, final
        Setiap elemen trace: {step, symbol, source, target, note}.
        """
        if not isinstance(word, str):
            raise AutomatonError("Masukan simulasi harus berupa string.")
        current = self.closure({self.start})
        initial = self._order(current)
        trace = []

        def result(accepted, code, reason, position=None):
            return {
                "input": word, "length": len(word), "machine": self.name,
                "type": self.type, "accepted": accepted,
                "verdict": "DITERIMA" if accepted else "DITOLAK",
                "code": code, "reason": reason, "position": position,
                "initial": initial, "final": self._order(current),
                "trace": trace,
            }

        for i, ch in enumerate(word, start=1):
            if ch not in self._alpha_set:
                trace.append({"step": i, "symbol": ch, "source": self._order(current),
                              "target": None, "note": "simbol ilegal (∉ Σ)"})
                return result(False, REJ_ILLEGAL,
                              f"Simbol ilegal {ch!r} pada posisi {i} (bukan anggota Σ).", i)
            source = self._order(current)
            current = self.step(current, ch)
            if not current:
                trace.append({"step": i, "symbol": ch, "source": source,
                              "target": [], "note": "transisi tak terdefinisi → dead state ∅"})
                return result(False, REJ_DEAD,
                              f"Transisi tak terdefinisi pada posisi {i} (simbol {ch!r}); "
                              f"mesin masuk dead state ∅.", i)
            trace.append({"step": i, "symbol": ch, "source": source,
                          "target": self._order(current), "note": ""})

        if current & self._accept_set:
            return result(True, ACCEPTED,
                          "Seluruh string terbaca dan berhenti di state akhir.")
        return result(False, REJ_NON_FINAL,
                      "Seluruh string terbaca tetapi berhenti di state non-akhir.")

    def accepts(self, word):
        return self.run(word)["accepted"]

    @staticmethod
    def fmt_states(states, nfa=False):
        """Format himpunan state untuk ditampilkan."""
        if states is None:
            return "—"
        if not states:
            return DEAD
        if nfa:
            return "{" + ",".join(states) + "}"
        return states[0] if len(states) == 1 else "{" + ",".join(states) + "}"

    # ------------------------------------------------------------------
    # Tampilan formal: 5-tupel dan tabel transisi
    # ------------------------------------------------------------------
    def formal_definition(self):
        return {
            "Q": list(self.states), "Sigma": list(self.alphabet_entries),
            "q0": self.start, "F": list(self.accept),
        }

    def table_columns(self):
        """Kolom tabel transisi: satu kolom per entri alfabet (+ ε bila ada)."""
        cols = []
        for entry in self.alphabet_entries:
            cols.append((self._label(entry), self._expand_key(entry, allow_eps=False)))
        if any(sym == EPSILON for (_, sym) in self.delta):
            cols.append((EPSILON, [EPSILON]))
        return cols

    def transition_table(self):
        """Mengembalikan (header, baris) tabel transisi δ."""
        cols = self.table_columns()
        header = ["δ"] + [c[0] for c in cols]
        rows = []
        for s in self.states:
            marker = ("→" if s == self.start else "") + ("*" if s in self._accept_set else "")
            row = [(marker + " " if marker else "") + s]
            for _, syms in cols:
                tgt = set()
                for sym in syms[:1]:
                    tgt |= self.delta.get((s, sym), frozenset())
                if not tgt:
                    row.append(DEAD)
                else:
                    ordered = self._order(tgt)
                    row.append(ordered[0] if self.type == "DFA" else "{" + ",".join(ordered) + "}")
            rows.append(row)
        return header, rows

    # ------------------------------------------------------------------
    # Konversi NFA -> DFA (subset construction)
    # ------------------------------------------------------------------
    def to_dfa(self):
        """Konstruksi himpunan bagian (termasuk ε-closure). Mengembalikan Automaton DFA."""
        name_of = lambda S: "{" + ",".join(self._order(S)) + "}"
        start_set = frozenset(self.closure({self.start}))
        queue, seen = [start_set], {start_set}
        trans, order = {}, [start_set]
        while queue:
            S = queue.pop(0)
            for a in self.alphabet:
                T = frozenset(self.step(S, a))
                if not T:
                    continue            # dead state tidak digambar eksplisit
                trans.setdefault(name_of(S), {})[a] = name_of(T)
                if T not in seen:
                    seen.add(T)
                    queue.append(T)
                    order.append(T)
        cfg = {
            "name": self.name + " → DFA (subset construction)",
            "description": "DFA ekuivalen hasil konstruksi himpunan bagian.",
            "type": "DFA",
            "alphabet": list(self.alphabet),
            "states": [name_of(S) for S in order],
            "start": name_of(start_set),
            "accept": [name_of(S) for S in order if S & self._accept_set],
            "transitions": trans,
        }
        return Automaton(cfg)

    # ------------------------------------------------------------------
    # Minimisasi DFA (tabel distinguishable, sesuai materi)
    # ------------------------------------------------------------------
    def reachable_states(self):
        seen, stack = {self.start}, [self.start]
        while stack:
            s = stack.pop()
            for a in self.alphabet:
                for t in self.delta.get((s, a), ()):
                    if t not in seen:
                        seen.add(t)
                        stack.append(t)
        return seen

    def minimize(self):
        """
        Mengembalikan (Automaton_minimal, laporan). Langkah:
        1) buang state tak terjangkau, 2) tandai pasangan distinguishable
        (satu final, satu bukan), 3) propagasi: (p,q) distinguishable bila
        (δ(p,a), δ(q,a)) distinguishable, 4) gabungkan yang indistinguishable.
        """
        if self.type != "DFA":
            raise AutomatonError("Minimisasi hanya untuk DFA (konversi NFA→DFA dahulu).")
        reach = self.reachable_states()
        removed = [s for s in self.states if s not in reach]
        states = [s for s in self.states if s in reach]
        # lengkapi DFA dengan dead state ∅ agar fungsi δ total
        full = list(states) + [DEAD]

        def d(s, a):
            if s == DEAD:
                return DEAD
            t = self.delta.get((s, a))
            return next(iter(t)) if t else DEAD

        is_f = lambda s: s in self._accept_set
        marked = {}   # frozenset({p,q}) -> alasan
        for p, q in combinations(full, 2):
            if is_f(p) != is_f(q):
                marked[frozenset((p, q))] = "salah satu state akhir"
        changed = True
        while changed:
            changed = False
            for p, q in combinations(full, 2):
                key = frozenset((p, q))
                if key in marked:
                    continue
                for a in self.alphabet:
                    pa, qa = d(p, a), d(q, a)
                    if pa != qa and frozenset((pa, qa)) in marked:
                        marked[key] = f"δ({p},{a})={pa}, δ({q},{a})={qa} sudah distinguishable"
                        changed = True
                        break
        # kelas ekuivalensi (union-find sederhana)
        parent = {s: s for s in full}
        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x
        indist = []
        for p, q in combinations(full, 2):
            if frozenset((p, q)) not in marked:
                indist.append((p, q))
                parent[find(q)] = find(p)
        groups = {}
        for s in full:
            groups.setdefault(find(s), []).append(s)
        classes = [g for g in groups.values()]
        dead_class = next(g for g in classes if DEAD in g)
        name = lambda g: g[0] if len(g) == 1 else "{" + ",".join(g) + "}"
        rep = {s: g for g in classes for s in g}
        keep = [g for g in classes if g is not dead_class or self.start in g]
        new_states = [name([s for s in g if s != DEAD] or [DEAD]) for g in keep]
        trans = {}
        for g in keep:
            gname = name([s for s in g if s != DEAD] or [DEAD])
            s0 = [s for s in g if s != DEAD][0] if any(s != DEAD for s in g) else DEAD
            for a in self.alphabet:
                tg = rep[d(s0, a)]
                if tg is dead_class and self.start not in tg:
                    continue
                trans.setdefault(gname, {})[a] = name([s for s in tg if s != DEAD] or [DEAD])
        start_class = rep[self.start]
        cfg = {
            "name": self.name + " → minimal",
            "description": "DFA hasil reduksi state (state ekuivalen digabung).",
            "type": "DFA", "alphabet": list(self.alphabet),
            "states": new_states,
            "start": name([s for s in start_class if s != DEAD] or [DEAD]),
            "accept": [name([s for s in g if s != DEAD]) for g in keep
                       if any(is_f(s) for s in g)],
            "transitions": trans,
        }
        report = {
            "unreachable_removed": removed,
            "distinguishable": [(tuple(sorted(k)), v) for k, v in marked.items()
                                if DEAD not in k],
            "indistinguishable": [pq for pq in indist if DEAD not in pq],
            "classes": [[s for s in g if s != DEAD] for g in keep],
            "states_before": len(self.states), "states_after": len(new_states),
        }
        return Automaton(cfg), report

    # ------------------------------------------------------------------
    # Ekspor diagram (Graphviz DOT)
    # ------------------------------------------------------------------
    def to_dot(self, include_dead=False, wrap=None):
        q = lambda s: '"' + s.replace('"', '\\"') + '"'
        rank = "TB" if wrap else "LR"
        out = ["digraph M {", f'  rankdir={rank}; bgcolor="white"; pad=0.2; nodesep=0.45; ranksep=0.55;',
               '  node [fontname="Helvetica", fontsize=13, shape=circle, style=filled, '
               'fillcolor="#EFF6FF", color="#1E3A8A", penwidth=1.6, fixedsize=false];',
               '  edge [fontname="Helvetica", fontsize=12, color="#334155", arrowsize=0.8];',
               '  __start [shape=point, width=0.12, color="#1E3A8A", label=""];']
        for s in self.states:
            if s in self._accept_set:
                out.append(f'  {q(s)} [shape=doublecircle, fillcolor="#DCFCE7"];')
            else:
                out.append(f"  {q(s)};")
        out.append(f"  __start -> {q(self.start)};")
        if wrap:   # susun state menjadi beberapa baris agar diagram tidak terlalu lebar
            for i in range(0, len(self.states), wrap):
                names = "; ".join(q(s) for s in self.states[i:i + wrap])
                if i == 0:
                    names = "__start; " + names
                out.append(f"  {{ rank=same; {names}; }}")
        for (src, dst), labels in self.edges.items():
            out.append(f'  {q(src)} -> {q(dst)} [label="{", ".join(labels)}"];')
        if include_dead and self.type == "DFA":
            need = False
            for s in self.states:
                defined = {a for a in self.alphabet if (s, a) in self.delta}
                missing = len(defined) < len(self.alphabet)
                if missing:
                    need = True
                    miss = [a for a in self.alphabet if a not in defined]
                    lab = "Σ" if not defined else (",".join(miss) if len(miss) <= 4 else "lainnya")
                    out.append(f'  {q(s)} -> "{DEAD}" [label="{lab}", style=dashed, '
                               f'color="#94A3B8", fontcolor="#64748B"];')
            if need:
                out.append(f'  "{DEAD}" [shape=circle, style="filled,dashed", '
                           f'fillcolor="#F1F5F9", color="#94A3B8", fontcolor="#64748B"];')
        out.append("}")
        return "\n".join(out)

    # ------------------------------------------------------------------
    def enumerate_language(self, max_len):
        """Seluruh string (panjang ≤ max_len) yang diterima; untuk uji ekuivalensi."""
        from itertools import product
        acc = []
        for n in range(max_len + 1):
            for tup in product(self.alphabet, repeat=n):
                w = "".join(tup)
                if self.accepts(w):
                    acc.append(w)
        return acc
