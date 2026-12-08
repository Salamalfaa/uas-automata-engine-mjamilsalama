/* app.js — antarmuka Automata Engine (memakai engine.js; opsional backend Python lewat server.py) */
(function () {
  "use strict";
  const { Automaton, AutomatonError, DEAD } = window.AutomataEngine;
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

  const QUICK = {
    "serial_number.json": ["UH-2026-A", "UH-202-A", "uh-2026-A", "UH-2026-", ""],
    "ticket_code.json": ["TKT12", "TKT1234", "TKT12345", "TKT 123", "TKT1"],
    "vending_machine.json": ["12P", "1112P", "11P", "12PP", "12"],
    "parity_odd.json": ["1101", "101", "0", ""],
    "nfa_ends_01.json": ["00101", "01", "0110", "012"],
    "nfa_epsilon.json": ["ab", "aaab", "abbb", "aabb", "a"],
    "redundant_dfa.json": ["1", "11", "101", "0110"],
  };

  const S = {
    machines: (window.SAMPLES || []).map((s) => ({ file: s.file, config: s.config })),
    idx: 0, m: null, result: null, step: -1, timer: null, engine: "js", pyOK: false, layout: null,
  };

  // ------------------------------------------------------------ util UI
  function toast(msg) {
    const t = $("toast"); t.textContent = msg; t.hidden = false;
    clearTimeout(toast.h); toast.h = setTimeout(() => (t.hidden = true), 2600);
  }
  function showError(msg) { const e = $("configError"); e.hidden = !msg; e.textContent = msg || ""; }

  // ------------------------------------------------------------ mesin aktif
  function setMachine(cfg, file) {
    try {
      S.m = new Automaton(cfg);
    } catch (e) {
      showError(e instanceof AutomatonError ? e.message : "Konfigurasi tidak valid: " + e.message);
      return false;
    }
    showError("");
    S.file = file || "";
    S.result = null; S.step = -1; stopPlay();
    $("editor").value = JSON.stringify(cfg, null, 2);
    $("machineDesc").textContent = S.m.description;
    $("typeChip").textContent = S.m.type; $("typeChip").className = "chip " + S.m.type.toLowerCase();
    $("fQ").textContent = "{" + S.m.states.join(", ") + "}";
    $("fS").textContent = "{" + S.m.alphabetEntries.join(", ") + "}" + (S.m.alphabet.length !== S.m.alphabetEntries.length ? `  (${S.m.alphabet.length} simbol)` : "");
    $("fQ0").textContent = S.m.start; $("fF").textContent = "{" + S.m.accept.join(", ") + "}";
    $("toDfaBtn").disabled = S.m.type !== "NFA"; $("minBtn").disabled = S.m.type !== "DFA";
    $("toolOut").hidden = true;
    renderDelta(); drawDiagram(); renderQuick(); renderTape(); renderTrace(); $("verdict").hidden = true; $("stepInfo").textContent = "";
    return true;
  }

  function fillSelect() {
    const sel = $("machineSel"); sel.innerHTML = "";
    S.machines.forEach((x, i) => {
      const o = document.createElement("option"); o.value = i;
      o.textContent = (x.config.name || x.file) + "  [" + String(x.config.type || "DFA").toUpperCase() + "]"; sel.appendChild(o);
    });
    sel.value = S.idx;
  }

  function renderQuick() {
    const q = $("quick"); q.innerHTML = "";
    (QUICK[S.file] || []).forEach((w) => {
      const b = document.createElement("button"); b.textContent = w === "" ? "ε (kosong)" : w;
      b.onclick = () => { $("wordInput").value = w; run(); }; q.appendChild(b);
    });
  }

  function renderDelta() {
    const { header, rows } = S.m.transitionTable();
    $("deltaTable").innerHTML = "<thead><tr>" + header.map((h) => `<th>${esc(h)}</th>`).join("") + "</tr></thead><tbody>" +
      rows.map((r) => "<tr>" + r.map((c) => `<td>${c === DEAD ? `<span class="nt">${DEAD}</span>` : esc(c)}</td>`).join("") + "</tr>").join("") + "</tbody>";
  }

  // ------------------------------------------------------------ diagram SVG
  function computeLayout(m) {
    const adj = new Map(m.states.map((s) => [s, []]));
    for (const k of m.edges.keys()) { const [a, b] = k.split("\u0000"); adj.get(a).push(b); }
    const layer = new Map([[m.start, 0]]), q = [m.start];
    while (q.length) { const s = q.shift(); for (const t of adj.get(s)) if (!layer.has(t)) { layer.set(t, layer.get(s) + 1); q.push(t); } }
    let max = Math.max(...layer.values());
    for (const s of m.states) if (!layer.has(s)) layer.set(s, ++max);
    const layers = []; for (const s of m.states) (layers[layer.get(s)] ||= []).push(s);
    const PER = 6, CG = 150, VG = 84, PADX = 70, PADY = 60;
    const rowsCount = Math.ceil(layers.length / PER), rowH = [];
    for (let r = 0; r < rowsCount; r++) rowH.push(Math.max(...layers.slice(r * PER, r * PER + PER).map((l) => l.length)) * VG + 40);
    const rowTop = []; let acc = PADY; for (let r = 0; r < rowsCount; r++) { rowTop.push(acc); acc += rowH[r]; }
    const pos = new Map();
    layers.forEach((l, li) => {
      const r = Math.floor(li / PER), c = li % PER;
      l.forEach((s, k) => pos.set(s, { x: PADX + c * CG, y: rowTop[r] + rowH[r] / 2 + (k - (l.length - 1) / 2) * VG, layer: li, row: r }));
    });
    return { pos, width: PADX * 2 + (Math.min(PER, layers.length) - 1) * CG, height: acc + PADY - 20 };
  }

  function drawDiagram() {
    const m = S.m, L = (S.layout = computeLayout(m)), R = 24, ns = "http://www.w3.org/2000/svg";
    const parts = [`<svg viewBox="0 0 ${L.width} ${L.height}" xmlns="${ns}" role="img" aria-label="Diagram transisi">`,
      `<defs><marker id="ah" viewBox="0 0 10 10" refX="8" refY="5" markerUnits="userSpaceOnUse" markerWidth="11" markerHeight="11" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="var(--edge)"/></marker>` +
      `<marker id="aha" viewBox="0 0 10 10" refX="8" refY="5" markerUnits="userSpaceOnUse" markerWidth="11" markerHeight="11" orient="auto-start-reverse"><path d="M0 0 L10 5 L0 10 z" fill="var(--act)"/></marker></defs>`];
    const eid = (a, b) => "e-" + m.states.indexOf(a) + "-" + m.states.indexOf(b);
    for (const [k, labels] of m.edges) {
      const [a, b] = k.split("\u0000"), A = L.pos.get(a), B = L.pos.get(b), label = esc(labels.join(", "));
      let d, lx, ly;
      if (a === b) {
        d = `M ${A.x - 13} ${A.y - R + 3} C ${A.x - 34} ${A.y - R - 40}, ${A.x + 34} ${A.y - R - 40}, ${A.x + 13} ${A.y - R + 3}`; lx = A.x; ly = A.y - R - 34;
      } else {
        const dx = B.x - A.x, dy = B.y - A.y, dist = Math.hypot(dx, dy) || 1, nx = -dy / dist, ny = dx / dist;
        const rev = m.edges.has(b + "\u0000" + a), adjacent = A.row === B.row && Math.abs(A.layer - B.layer) === 1;
        let bend = 0;
        if (rev) bend = 0.22 * dist; else if (!adjacent) bend = (A.row !== B.row ? 0.35 : 0.3) * dist * (dx >= 0 ? 1 : -1);
        if (!rev && !adjacent && A.x === B.x) bend = 0.4 * dist;
        const cx = (A.x + B.x) / 2 + nx * bend, cy = (A.y + B.y) / 2 + ny * bend;
        const u1 = Math.hypot(cx - A.x, cy - A.y) || 1, u2 = Math.hypot(cx - B.x, cy - B.y) || 1;
        const sx = A.x + ((cx - A.x) / u1) * R, sy = A.y + ((cy - A.y) / u1) * R;
        const ex = B.x + ((cx - B.x) / u2) * (R + 5), ey = B.y + ((cy - B.y) / u2) * (R + 5);
        d = `M ${sx} ${sy} Q ${cx} ${cy} ${ex} ${ey}`;
        lx = 0.25 * sx + 0.5 * cx + 0.25 * ex; ly = 0.25 * sy + 0.5 * cy + 0.25 * ey;
      }
      parts.push(`<g class="edge" id="${eid(a, b)}"><path class="e-path" d="${d}" marker-end="url(#ah)"/><text class="e-label" x="${lx}" y="${ly - 4}">${label}</text></g>`);
    }
    const sp = L.pos.get(m.start);
    parts.push(`<path class="start-arrow" d="M ${sp.x - R - 38} ${sp.y} L ${sp.x - R - 4} ${sp.y}" marker-end="url(#ah)"/>`);
    m.states.forEach((s, i) => {
      const p = L.pos.get(s), fin = m.acceptSet.has(s), fs = s.length > 7 ? 9 : s.length > 4 ? 11 : 13;
      parts.push(`<g class="node ${fin ? "final" : ""}" id="n-${i}"><circle class="n-circle" cx="${p.x}" cy="${p.y}" r="${R}"/>` +
        (fin ? `<circle class="n-ring" cx="${p.x}" cy="${p.y}" r="${R - 5}"/>` : "") +
        `<text class="n-text" x="${p.x}" y="${p.y}" style="font-size:${fs}px">${esc(s)}</text></g>`);
    });
    parts.push("</svg>");
    $("diagram").innerHTML = parts.join("");
  }

  function highlight(res, stepIdx) {
    const m = S.m;
    document.querySelectorAll(".node").forEach((n) => n.classList.remove("active", "dead"));
    document.querySelectorAll(".edge").forEach((e) => { e.classList.remove("active"); e.querySelector(".e-path").setAttribute("marker-end", "url(#ah)"); });
    if (!res) return;
    let states, srcStates = null, sym = null, dead = false;
    if (stepIdx < 0) states = res.initial;
    else {
      const t = res.trace[stepIdx]; srcStates = t.source; sym = t.symbol;
      if (t.target === null) { states = t.source; dead = true; } else if (t.target.length === 0) { states = t.source; dead = true; } else states = t.target;
    }
    for (const s of states) { const n = $("n-" + m.states.indexOf(s)); if (n) n.classList.add(dead ? "dead" : "active"); }
    if (srcStates && !dead) {
      for (const a of srcStates) for (const b of states) {
        if ((m.delta.get(Automaton.key(a, sym)) || new Set()).has(b) || (m.type === "NFA" && m.closure(m.delta.get(Automaton.key(a, sym)) || new Set()).has(b))) {
          const e = $("e-" + m.states.indexOf(a) + "-" + m.states.indexOf(b));
          if (e) { e.classList.add("active"); e.querySelector(".e-path").setAttribute("marker-end", "url(#aha)"); }
        }
      }
    }
  }

  // ------------------------------------------------------------ simulasi
  async function callApi(path, body) {
    const r = await fetch(path, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
    const j = await r.json(); if (!r.ok) throw new Error(j.error || "Kesalahan server"); return j;
  }
  async function simulate(word) {
    if (S.engine === "py") return callApi("/api/run", { config: S.m.cfg, input: word });
    return S.m.run(word);
  }

  async function run() {
    stopPlay();
    const word = $("wordInput").value;
    try { S.result = await simulate(word); } catch (e) { toast(e.message); return; }
    S.step = -1; renderTape(); renderTrace(); showVerdict(); goto(-1);
    if (S.result.trace.length) play();
  }

  function renderTape() {
    const t = $("tape"); t.innerHTML = "";
    const word = S.result ? S.result.input : $("wordInput").value;
    if (S.result && word === "") { t.innerHTML = '<span class="muted small">String kosong (ε) — tidak ada karakter untuk dibaca.</span>'; return; }
    Array.from(word).forEach((ch, i) => {
      const c = document.createElement("div"); c.className = "cell"; c.textContent = ch === " " ? "␣" : ch; c.dataset.i = i; t.appendChild(c);
    });
  }

  function renderTrace() {
    const tb = $("traceTable");
    if (!S.result) { tb.innerHTML = ""; return; }
    const r = S.result, m = S.m, fmt = (x) => m.fmt(x);
    let html = "<thead><tr><th>#</th><th>Simbol</th><th>Dari</th><th></th><th>Ke</th><th>Catatan</th></tr></thead><tbody>";
    html += `<tr class="clickable" data-i="-1"><td>0</td><td class="nt">awal</td><td>${esc(fmt(r.initial))}</td><td></td><td></td><td class="nt">${m.type === "NFA" ? "ε-closure(q0)" : "state awal q0"}</td></tr>`;
    r.trace.forEach((t, i) => {
      const to = t.target === null ? '<span class="no">ILEGAL</span>' : t.target.length === 0 ? `<span class="no">${DEAD}</span>` : esc(fmt(t.target));
      html += `<tr class="clickable" data-i="${i}"><td>${t.step}</td><td>${esc(t.symbol)}</td><td>${esc(fmt(t.source))}</td><td>→</td><td>${to}</td><td class="nt">${esc(t.note)}</td></tr>`;
    });
    tb.innerHTML = html + "</tbody>";
    tb.querySelectorAll("tr.clickable").forEach((tr) => (tr.onclick = () => { stopPlay(); goto(+tr.dataset.i); }));
  }

  function showVerdict() {
    const v = $("verdict"), r = S.result; v.hidden = !r; if (!r) return;
    v.className = "verdict " + (r.accepted ? "ok" : "no");
    v.innerHTML = `<span class="big">${r.accepted ? "✔ DITERIMA (Accepted)" : "✘ DITOLAK (Rejected)"}</span><span>${esc(r.reason)} <code>${r.code}</code></span>`;
  }

  function goto(i) {
    const r = S.result; if (!r) return;
    S.step = Math.max(-1, Math.min(i, r.trace.length - 1));
    document.querySelectorAll("#tape .cell").forEach((c) => {
      const k = +c.dataset.i; c.className = "cell" + (k < S.step ? " done" : k === S.step ? " cur" : "");
      if (k === S.step && r.trace[k] && r.trace[k].target === null) c.className = "cell bad";
    });
    document.querySelectorAll("#traceTable tr.clickable").forEach((tr) => tr.classList.toggle("cur", +tr.dataset.i === S.step));
    highlight(r, S.step);
    $("stepInfo").textContent = S.step < 0 ? "langkah 0 / " + r.trace.length : `langkah ${S.step + 1} / ${r.trace.length}`;
  }
  function play() {
    stopPlay(); $("playBtn").textContent = "❚❚ Jeda";
    S.timer = setInterval(() => {
      if (!S.result || S.step >= S.result.trace.length - 1) return stopPlay();
      goto(S.step + 1);
    }, 650);
  }
  function stopPlay() { clearInterval(S.timer); S.timer = null; $("playBtn").textContent = "▶ Putar"; }

  // ------------------------------------------------------------ batch
  async function runBatch() {
    const lines = $("batchInput").value.split("\n"), tb = $("batchTable");
    let acc = 0, html = "<thead><tr><th>#</th><th>Masukan</th><th>Hasil</th><th>Kode</th></tr></thead><tbody>";
    try {
      const results = await Promise.all(lines.map((w) => simulate(w)));
      results.forEach((r, i) => {
        acc += r.accepted;
        html += `<tr><td>${i + 1}</td><td>${lines[i] === "" ? '<span class="nt">(kosong)</span>' : esc(lines[i])}</td><td class="${r.accepted ? "ok" : "no"}">${r.verdict}</td><td class="nt">${r.code}</td></tr>`;
      });
    } catch (e) { toast(e.message); return; }
    tb.innerHTML = html + "</tbody>";
    $("batchSum").textContent = `${acc} diterima · ${lines.length - acc} ditolak · total ${lines.length}`;
  }

  // ------------------------------------------------------------ alat
  function useMachine(cfg, label) {
    S.machines.push({ file: label, config: cfg }); S.idx = S.machines.length - 1; fillSelect(); setMachine(cfg, label);
  }
  async function doConvert() {
    try {
      const cfg = S.engine === "py" ? await callApi("/api/convert", { config: S.m.cfg }) : S.m.toDFA().cfg;
      const d = new Automaton(cfg), out = $("toolOut"); out.hidden = false;
      out.innerHTML = `<b>Subset construction:</b> NFA ${S.m.states.length} state → DFA ${d.states.length} state.<ul>` +
        d.states.map((s) => `<li><code>${esc(s)}</code>${d.acceptSet.has(s) ? " (akhir)" : ""}</li>`).join("") + `</ul><button class="btn primary sm" id="useBtn">Pakai DFA ini</button>`;
      $("useBtn").onclick = () => useMachine(cfg, "hasil_dfa.json");
    } catch (e) { toast(e.message); }
  }
  async function doMinimize() {
    try {
      let cfg, rep;
      if (S.engine === "py") { const r = await callApi("/api/minimize", { config: S.m.cfg }); cfg = r.config; rep = r.report; }
      else { const r = S.m.minimize(); cfg = r.automaton.cfg; rep = r.report; }
      const out = $("toolOut"); out.hidden = false;
      out.innerHTML = `<b>Reduksi state:</b> ${rep.states_before} → ${rep.states_after} state.<ul>` +
        `<li>Tak terjangkau dibuang: <code>${esc(rep.unreachable_removed.join(", ") || "—")}</code></li>` +
        `<li>Distinguishable: ${rep.distinguishable.length} pasangan</li>` +
        `<li>Indistinguishable: ${esc(rep.indistinguishable.map((p) => "(" + p.join(",") + ")").join(" ") || "—")}</li>` +
        `<li>Kelas gabungan: ${esc(rep.classes.map((c) => "{" + c.join(",") + "}").join(" "))}</li></ul><button class="btn primary sm" id="useBtn">Pakai DFA minimal</button>`;
      $("useBtn").onclick = () => useMachine(cfg, "hasil_minimal.json");
    } catch (e) { toast(e.message); }
  }

  // ------------------------------------------------------------ berkas
  function loadFile(f) {
    const rd = new FileReader();
    rd.onerror = () => showError(`Gagal membaca ${f.name}: ${rd.error?.message || "kesalahan berkas."}`);
    rd.onload = () => {
      try {
        const cfg = JSON.parse(rd.result); const probe = new Automaton(cfg);
        S.machines.push({ file: f.name, config: cfg }); S.idx = S.machines.length - 1; fillSelect(); setMachine(cfg, f.name);
        toast("Berkas dimuat: " + probe.name);
      } catch (e) { showError("Gagal memuat " + f.name + ": " + e.message); }
    };
    rd.readAsText(f, "utf-8");
  }

  // ------------------------------------------------------------ init
  function init() {
    fillSelect();
    $("machineSel").onchange = (e) => { S.idx = +e.target.value; setMachine(S.machines[S.idx].config, S.machines[S.idx].file); };
    $("runBtn").onclick = run;
    $("wordInput").addEventListener("keydown", (e) => { if (e.key === "Enter") run(); });
    $("wordInput").addEventListener("input", () => { if (!S.result) renderTape(); });
    $("firstBtn").onclick = () => { stopPlay(); goto(-1); };
    $("prevBtn").onclick = () => { stopPlay(); goto(S.step - 1); };
    $("nextBtn").onclick = () => { stopPlay(); goto(S.step + 1); };
    $("lastBtn").onclick = () => { stopPlay(); if (S.result) goto(S.result.trace.length - 1); };
    $("playBtn").onclick = () => { if (S.timer) return stopPlay(); if (!S.result) return run(); if (S.step >= S.result.trace.length - 1) goto(-1); play(); };
    $("batchBtn").onclick = runBatch;
    $("toDfaBtn").onclick = doConvert; $("minBtn").onclick = doMinimize;
    $("editToggle").onclick = () => { const w = $("editorWrap"); w.hidden = !w.hidden; };
    $("applyBtn").onclick = () => {
      try { const cfg = JSON.parse($("editor").value); if (setMachine(cfg, "editor.json")) { S.machines[S.idx] = { file: S.machines[S.idx].file, config: cfg }; toast("Konfigurasi diterapkan"); } }
      catch (e) { showError("JSON tidak valid: " + e.message); }
    };
    $("fileInput").onchange = (e) => { if (e.target.files[0]) loadFile(e.target.files[0]); e.target.value = ""; };
    $("downloadBtn").onclick = () => {
      const url = URL.createObjectURL(new Blob([JSON.stringify(S.m.cfg, null, 2)], { type: "application/json" }));
      const a = document.createElement("a"); a.href = url;
      a.download = S.file || "mesin.json"; a.click(); setTimeout(() => URL.revokeObjectURL(url), 1000);
    };
    const dz = $("dropZone");
    ["dragenter", "dragover"].forEach((ev) => dz.addEventListener(ev, (e) => { e.preventDefault(); dz.classList.add("over"); }));
    ["dragleave", "drop"].forEach((ev) => dz.addEventListener(ev, (e) => { e.preventDefault(); dz.classList.remove("over"); }));
    dz.addEventListener("drop", (e) => { if (e.dataTransfer.files[0]) loadFile(e.dataTransfer.files[0]); });
    $("themeBtn").onclick = () => { const h = document.documentElement; h.dataset.theme = h.dataset.theme === "dark" ? "light" : "dark"; };
    // deteksi backend Python
    fetch("/api/ping").then((r) => r.json()).then((j) => {
      if (!j.ok) return; S.pyOK = true; $("engineSeg").hidden = false;
      $("engineSeg").querySelectorAll("button").forEach((b) => (b.onclick = () => {
        S.engine = b.dataset.engine; $("engineSeg").querySelectorAll("button").forEach((x) => x.classList.toggle("on", x === b));
        toast("Mesin eksekusi: " + (S.engine === "py" ? "Python (API)" : "JavaScript (browser)"));
      }));
    }).catch(() => {});
    if (S.machines.length) setMachine(S.machines[0].config, S.machines[0].file);
  }
  document.addEventListener("DOMContentLoaded", init);
})();
