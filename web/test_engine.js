// Menjalankan kasus uji yang sama dengan Python:  node test_engine.js
const fs = require("fs"), path = require("path");
const { Automaton } = require("./engine.js");
const ROOT = path.join(__dirname, "..");
const cases = JSON.parse(fs.readFileSync(path.join(ROOT, "tests", "test_cases.json"), "utf8"));
const cache = {}; let ok = 0;
for (const c of cases) {
  const m = (cache[c.machine] ||= new Automaton(JSON.parse(fs.readFileSync(path.join(ROOT, "config", c.machine), "utf8"))));
  const r = m.run(c.input), pass = r.code === c.expected; ok += pass;
  console.log(`${pass ? "LULUS" : "GAGAL"}  ${c.id}  ${c.machine.padEnd(22)} ${JSON.stringify(c.input).padEnd(14)} ${r.code}`);
}
console.log(`\n${ok}/${cases.length} kasus uji lulus (JavaScript)`);
let eqOk = 0, eqN = 0;
for (const f of fs.readdirSync(path.join(ROOT, "config")).sort()) {
  const m = new Automaton(JSON.parse(fs.readFileSync(path.join(ROOT, "config", f), "utf8")));
  let other = null, kind = "";
  if (m.type === "NFA") { other = m.toDFA(); kind = "NFA→DFA"; }
  else if (f === "redundant_dfa.json") { other = m.minimize().automaton; kind = "Minimisasi"; }
  else continue;
  const same = JSON.stringify(m.enumerateLanguage(8)) === JSON.stringify(other.enumerateLanguage(8));
  eqN++; eqOk += same;
  console.log(`${same ? "EKUIVALEN" : "BEDA"}  ${f} ${kind}  ${m.states.length} → ${other.states.length} state`);
}
console.log(`${eqOk}/${eqN} uji ekuivalensi lulus (JavaScript)`);
const sample = JSON.parse(fs.readFileSync(path.join(ROOT, "config", "serial_number.json"), "utf8"));
const invalidConfigs = [];
for (const [field, value] of [
  ["classes", []], ["alphabet", "ABC"], ["states", "q0"], ["transitions", []],
]) {
  const cfg = JSON.parse(JSON.stringify(sample)); cfg[field] = value; invalidConfigs.push(cfg);
}
let cfg = JSON.parse(JSON.stringify(sample)); cfg.transitions.q0["@L"] = null; invalidConfigs.push(cfg);
cfg = JSON.parse(JSON.stringify(sample)); cfg.transitions.q0 = []; invalidConfigs.push(cfg);
let validationOk = 0;
for (const invalid of invalidConfigs) {
  try { new Automaton(invalid); console.log("GAGAL validasi: konfigurasi rusak diterima"); }
  catch (e) { if (e.name === "AutomatonError") validationOk++; }
}
try { new Automaton(sample).run(null); console.log("GAGAL validasi: masukan non-string diterima"); }
catch (e) { if (e.name === "AutomatonError") validationOk++; }
const validationTotal = invalidConfigs.length + 1;
console.log(`${validationOk}/${validationTotal} uji validasi masukan lulus (JavaScript)`);
process.exit(ok === cases.length && eqOk === eqN && validationOk === validationTotal ? 0 : 1);
