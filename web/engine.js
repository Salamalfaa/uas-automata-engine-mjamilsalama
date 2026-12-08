/*
 * engine.js — Inti Automata Engine versi JavaScript.
 * Logika identik dengan python/automata_engine.py (dapat dipakai di browser maupun Node.js).
 *
 * M = (Q, Σ, δ, q0, F):  states, alphabet, transitions, start, accept
 */
(function (root, factory) {
  if (typeof module === "object" && module.exports) module.exports = factory();
  else root.AutomataEngine = factory();
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const EPSILON = "ε";
  const EPS_ALIASES = new Set(["ε", "eps", "epsilon", "lambda", "λ"]);
  const DEAD = "∅";
  const CODE = {
    ACCEPTED: "ACCEPTED",
    NON_FINAL: "REJECTED_NON_FINAL",
    DEAD: "REJECTED_DEAD_STATE",
    ILLEGAL: "REJECTED_ILLEGAL_SYMBOL",
  };

  class AutomatonError extends Error {
    constructor(message) {
      super(message);
      this.name = "AutomatonError";
    }
  }

  function expandClass(name, items) {
    if (!Array.isArray(items) || !items.length)
      throw new AutomatonError(`Kelas '${name}' harus berupa daftar tidak kosong.`);
    const out = [];
    for (const it of items) {
      if (typeof it !== "string" || !it) throw new AutomatonError(`Item kelas '${name}' tidak valid.`);
      const chars = Array.from(it);
      if (chars.length === 1) out.push(it);
      else if (chars.length === 3 && chars[1] === "-") {
        const lo = chars[0].codePointAt(0), hi = chars[2].codePointAt(0);
        if (lo > hi) throw new AutomatonError(`Rentang '${it}' pada kelas '${name}' terbalik.`);
        for (let c = lo; c <= hi; c++) out.push(String.fromCodePoint(c));
      } else throw new AutomatonError(`Item '${it}' pada kelas '${name}' harus 1 karakter atau rentang 'a-z'.`);
    }
    return [...new Set(out)];
  }

  class Automaton {
    constructor(cfg) {
      if (!cfg || typeof cfg !== "object" || Array.isArray(cfg))
        throw new AutomatonError("Konfigurasi harus berupa objek JSON.");
      this.cfg = cfg;
      this.name = String(cfg.name ?? "Mesin tanpa nama");
      this.description = String(cfg.description ?? "");
      this.type = String(cfg.type ?? "DFA").toUpperCase();
      if (!["DFA", "NFA"].includes(this.type)) throw new AutomatonError("Field 'type' harus 'DFA' atau 'NFA'.");

      const rawClasses = cfg.classes === undefined ? {} : cfg.classes;
      if (!rawClasses || typeof rawClasses !== "object" || Array.isArray(rawClasses))
        throw new AutomatonError("Field 'classes' harus berupa objek.");
      this.classes = {};
      for (const [k, v] of Object.entries(rawClasses)) this.classes[k] = expandClass(k, v);

      if (!Array.isArray(cfg.alphabet))
        throw new AutomatonError("Field 'alphabet' harus berupa daftar.");
      this.alphabetEntries = [...cfg.alphabet];
      if (!this.alphabetEntries.length) throw new AutomatonError("Alfabet 'alphabet' tidak boleh kosong.");
      this.alphabet = [];
      for (const e of this.alphabetEntries)
        for (const s of this.expandKey(e, false)) if (!this.alphabet.includes(s)) this.alphabet.push(s);
      this.alphaSet = new Set(this.alphabet);

      if (!Array.isArray(cfg.states) || cfg.states.some((s) => typeof s !== "string" || !s))
        throw new AutomatonError("Field 'states' harus berupa daftar nama state yang valid.");
      this.states = [...cfg.states];
      if (!this.states.length) throw new AutomatonError("Himpunan state 'states' tidak boleh kosong.");
      if (new Set(this.states).size !== this.states.length) throw new AutomatonError("Terdapat state ganda pada 'states'.");
      this.start = cfg.start;
      if (!this.states.includes(this.start)) throw new AutomatonError(`State awal '${this.start}' tidak ada di Q.`);
      if (cfg.accept !== undefined &&
          (!Array.isArray(cfg.accept) || cfg.accept.some((s) => typeof s !== "string")))
        throw new AutomatonError("Field 'accept' harus berupa daftar nama state.");
      this.accept = [...(cfg.accept || [])];
      for (const f of this.accept)
        if (!this.states.includes(f)) throw new AutomatonError(`State akhir '${f}' tidak ada di Q (F ⊄ Q).`);
      this.acceptSet = new Set(this.accept);

      this.delta = new Map();   // "state\u0000simbol" -> Set(tujuan)
      this.edges = new Map();   // "src\u0000dst" -> [label]
      const transitions = cfg.transitions === undefined ? {} : cfg.transitions;
      if (!transitions || typeof transitions !== "object" || Array.isArray(transitions))
        throw new AutomatonError("Field 'transitions' harus berupa objek.");
      this.parseTransitions(transitions);
    }

    static key(s, a) { return s + "\u0000" + a; }

    expandKey(key, allowEps = true) {
      if (typeof key !== "string" || key === "") throw new AutomatonError(`Simbol tidak valid: ${JSON.stringify(key)}`);
      if (key.startsWith("@")) {
        const n = key.slice(1);
        if (!(n in this.classes)) throw new AutomatonError(`Kelas simbol '${key}' belum didefinisikan.`);
        return [...this.classes[n]];
      }
      if (EPS_ALIASES.has(key)) {
        if (!allowEps) throw new AutomatonError("ε tidak boleh menjadi anggota alfabet Σ.");
        return [EPSILON];
      }
      if (Array.from(key).length !== 1) throw new AutomatonError(`Simbol '${key}' harus tepat 1 karakter (atau '@Kelas').`);
      return [key];
    }

    label(key) {
      if (key.startsWith("@")) return this.cfg.classes[key.slice(1)].join(",");
      return EPS_ALIASES.has(key) ? EPSILON : key;
    }

    parseTransitions(trans) {
      for (const [src, row] of Object.entries(trans)) {
        if (!this.states.includes(src)) throw new AutomatonError(`Transisi dari state tak dikenal '${src}'.`);
        if (!row || typeof row !== "object" || Array.isArray(row))
          throw new AutomatonError(`Transisi state '${src}' harus berupa objek.`);
        for (const [key, target] of Object.entries(row)) {
          const symbols = this.expandKey(key);
          let targets;
          if (typeof target === "string") targets = [target];
          else if (Array.isArray(target) && target.every((state) => typeof state === "string"))
            targets = [...target];
          else throw new AutomatonError(`Tujuan δ(${src},${key}) harus berupa nama state atau daftar nama state.`);
          if (!targets.length) continue;
          for (const t of targets)
            if (!this.states.includes(t)) throw new AutomatonError(`δ(${src},${key}) menuju state tak dikenal '${t}'.`);
          if (this.type === "DFA") {
            if (targets.length !== 1) throw new AutomatonError(`DFA: δ(${src},${key}) harus tepat satu tujuan.`);
            if (symbols.includes(EPSILON)) throw new AutomatonError("DFA tidak boleh memiliki ε-move.");
          }
          for (const sym of symbols) {
            if (sym !== EPSILON && !this.alphaSet.has(sym))
              throw new AutomatonError(`Simbol '${sym}' pada δ(${src},·) tidak ada di Σ.`);
            const k = Automaton.key(src, sym);
            const old = this.delta.get(k) || new Set();
            const nw = new Set([...old, ...targets]);
            if (this.type === "DFA" && old.size && [...old].join() !== [...nw].join())
              throw new AutomatonError(`DFA ambigu: δ(${src},${sym}) didefinisikan ganda.`);
            this.delta.set(k, nw);
          }
          for (const t of targets) {
            const ek = src + "\u0000" + t, lab = this.label(key);
            if (!this.edges.has(ek)) this.edges.set(ek, []);
            if (!this.edges.get(ek).includes(lab)) this.edges.get(ek).push(lab);
          }
        }
      }
    }

    order(set) {
      const idx = new Map(this.states.map((s, i) => [s, i]));
      return [...set].sort((a, b) => idx.get(a) - idx.get(b));
    }

    closure(states) {
      const res = new Set(states), stack = [...states];
      while (stack.length) {
        const s = stack.pop();
        for (const t of this.delta.get(Automaton.key(s, EPSILON)) || [])
          if (!res.has(t)) { res.add(t); stack.push(t); }
      }
      return res;
    }

    step(cur, sym) {
      const nxt = new Set();
      for (const s of cur) for (const t of this.delta.get(Automaton.key(s, sym)) || []) nxt.add(t);
      return this.closure(nxt);
    }

    run(word) {
      if (typeof word !== "string") throw new AutomatonError("Masukan simulasi harus berupa string.");
      let cur = this.closure(new Set([this.start]));
      const initial = this.order(cur), trace = [];
      const result = (accepted, code, reason, position = null) => ({
        input: word, length: Array.from(word).length, machine: this.name, type: this.type,
        accepted, verdict: accepted ? "DITERIMA" : "DITOLAK", code, reason, position,
        initial, final: this.order(cur), trace,
      });
      let i = 0;
      for (const ch of Array.from(word)) {
        i++;
        if (!this.alphaSet.has(ch)) {
          trace.push({ step: i, symbol: ch, source: this.order(cur), target: null, note: "simbol ilegal (∉ Σ)" });
          return result(false, CODE.ILLEGAL, `Simbol ilegal '${ch}' pada posisi ${i} (bukan anggota Σ).`, i);
        }
        const source = this.order(cur);
        cur = this.step(cur, ch);
        if (!cur.size) {
          trace.push({ step: i, symbol: ch, source, target: [], note: "transisi tak terdefinisi → dead state ∅" });
          return result(false, CODE.DEAD,
            `Transisi tak terdefinisi pada posisi ${i} (simbol '${ch}'); mesin masuk dead state ∅.`, i);
        }
        trace.push({ step: i, symbol: ch, source, target: this.order(cur), note: "" });
      }
      if ([...cur].some((s) => this.acceptSet.has(s)))
        return result(true, CODE.ACCEPTED, "Seluruh string terbaca dan berhenti di state akhir.");
      return result(false, CODE.NON_FINAL, "Seluruh string terbaca tetapi berhenti di state non-akhir.");
    }

    accepts(w) { return this.run(w).accepted; }

    fmt(states) {
      if (states == null) return "—";
      if (!states.length) return DEAD;
      if (this.type === "DFA") return states.length === 1 ? states[0] : "{" + states.join(",") + "}";
      return "{" + states.join(",") + "}";
    }

    tableColumns() {
      const cols = this.alphabetEntries.map((e) => ({ label: this.label(e), syms: this.expandKey(e, false) }));
      for (const k of this.delta.keys()) if (k.endsWith("\u0000" + EPSILON)) { cols.push({ label: EPSILON, syms: [EPSILON] }); break; }
      return cols;
    }

    transitionTable() {
      const cols = this.tableColumns();
      const header = ["δ", ...cols.map((c) => c.label)];
      const rows = this.states.map((s) => {
        const mark = (s === this.start ? "→" : "") + (this.acceptSet.has(s) ? "*" : "");
        const row = [(mark ? mark + " " : "") + s];
        for (const c of cols) {
          const tg = this.delta.get(Automaton.key(s, c.syms[0]));
          if (!tg || !tg.size) row.push(DEAD);
          else { const o = this.order(tg); row.push(this.type === "DFA" ? o[0] : "{" + o.join(",") + "}"); }
        }
        return row;
      });
      return { header, rows };
    }

    toDFA() {
      const nameOf = (S) => "{" + this.order(S).join(",") + "}";
      const startSet = this.closure(new Set([this.start]));
      const queue = [startSet], seen = new Set([nameOf(startSet)]), order = [startSet], trans = {};
      while (queue.length) {
        const S = queue.shift();
        for (const a of this.alphabet) {
          const T = this.step(S, a);
          if (!T.size) continue;
          (trans[nameOf(S)] ||= {})[a] = nameOf(T);
          if (!seen.has(nameOf(T))) { seen.add(nameOf(T)); queue.push(T); order.push(T); }
        }
      }
      return new Automaton({
        name: this.name + " → DFA (subset construction)",
        description: "DFA ekuivalen hasil konstruksi himpunan bagian.",
        type: "DFA", alphabet: [...this.alphabet],
        states: order.map(nameOf), start: nameOf(startSet),
        accept: order.filter((S) => [...S].some((s) => this.acceptSet.has(s))).map(nameOf),
        transitions: trans,
      });
    }

    reachable() {
      const seen = new Set([this.start]), stack = [this.start];
      while (stack.length) {
        const s = stack.pop();
        for (const a of this.alphabet)
          for (const t of this.delta.get(Automaton.key(s, a)) || []) if (!seen.has(t)) { seen.add(t); stack.push(t); }
      }
      return seen;
    }

    minimize() {
      if (this.type !== "DFA") throw new AutomatonError("Minimisasi hanya untuk DFA (konversi NFA→DFA dahulu).");
      const reach = this.reachable();
      const removed = this.states.filter((s) => !reach.has(s));
      const full = [...this.states.filter((s) => reach.has(s)), DEAD];
      const d = (s, a) => {
        if (s === DEAD) return DEAD;
        const t = this.delta.get(Automaton.key(s, a));
        return t && t.size ? [...t][0] : DEAD;
      };
      const isF = (s) => this.acceptSet.has(s);
      const pk = (p, q) => [p, q].sort().join("\u0001");
      const marked = new Map();
      const pairs = [];
      for (let i = 0; i < full.length; i++) for (let j = i + 1; j < full.length; j++) pairs.push([full[i], full[j]]);
      for (const [p, q] of pairs) if (isF(p) !== isF(q)) marked.set(pk(p, q), "salah satu state akhir");
      let changed = true;
      while (changed) {
        changed = false;
        for (const [p, q] of pairs) {
          if (marked.has(pk(p, q))) continue;
          for (const a of this.alphabet) {
            const pa = d(p, a), qa = d(q, a);
            if (pa !== qa && marked.has(pk(pa, qa))) {
              marked.set(pk(p, q), `δ(${p},${a})=${pa}, δ(${q},${a})=${qa} sudah distinguishable`);
              changed = true; break;
            }
          }
        }
      }
      const parent = Object.fromEntries(full.map((s) => [s, s]));
      const find = (x) => { while (parent[x] !== x) { parent[x] = parent[parent[x]]; x = parent[x]; } return x; };
      const indist = [];
      for (const [p, q] of pairs) if (!marked.has(pk(p, q))) { indist.push([p, q]); parent[find(q)] = find(p); }
      const groups = new Map();
      for (const s of full) { const r = find(s); if (!groups.has(r)) groups.set(r, []); groups.get(r).push(s); }
      const classes = [...groups.values()];
      const deadClass = classes.find((g) => g.includes(DEAD));
      const nm = (g) => { const x = g.filter((s) => s !== DEAD); const y = x.length ? x : [DEAD]; return y.length === 1 ? y[0] : "{" + y.join(",") + "}"; };
      const rep = {}; for (const g of classes) for (const s of g) rep[s] = g;
      const keep = classes.filter((g) => g !== deadClass || g.includes(this.start));
      const trans = {};
      for (const g of keep) {
        const s0 = g.find((s) => s !== DEAD) ?? DEAD;
        for (const a of this.alphabet) {
          const tg = rep[d(s0, a)];
          if (tg === deadClass && !tg.includes(this.start)) continue;
          (trans[nm(g)] ||= {})[a] = nm(tg);
        }
      }
      const cfg = {
        name: this.name + " → minimal", description: "DFA hasil reduksi state (state ekuivalen digabung).",
        type: "DFA", alphabet: [...this.alphabet], states: keep.map(nm), start: nm(rep[this.start]),
        accept: keep.filter((g) => g.some(isF)).map(nm), transitions: trans,
      };
      const report = {
        unreachable_removed: removed,
        distinguishable: [...marked].filter(([k]) => !k.includes(DEAD)).map(([k, v]) => [k.split("\u0001"), v]),
        indistinguishable: indist.filter((p) => !p.includes(DEAD)),
        classes: keep.map((g) => g.filter((s) => s !== DEAD)),
        states_before: this.states.length, states_after: keep.length,
      };
      return { automaton: new Automaton(cfg), report };
    }

    enumerateLanguage(maxLen) {
      const acc = [];
      const rec = (w, n) => { if (this.accepts(w)) acc.push(w); if (n < maxLen) for (const a of this.alphabet) rec(w + a, n + 1); };
      // urutan sama dengan Python (panjang dahulu): gunakan BFS sederhana
      const out = [];
      let level = [""];
      for (let n = 0; n <= maxLen; n++) {
        for (const w of level) if (this.accepts(w)) out.push(w);
        if (n < maxLen) level = level.flatMap((w) => this.alphabet.map((a) => w + a));
      }
      return out;
    }
  }

  return { Automaton, AutomatonError, EPSILON, DEAD, CODE };
});
