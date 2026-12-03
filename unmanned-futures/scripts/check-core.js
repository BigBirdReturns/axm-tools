"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const crypto = require("node:crypto");
const vm = require("node:vm");
const Core = require("../lab-core.js");
const Model = require("../investigation-model.js");
const now = "2026-12-03T18:00:00.000Z";
let state = Core.createState({ id: "anon-core-verification", seed: 741, now });
let cases = 0;
const act = action => { state = Core.dispatch(state, action, now); return Core.select(state, action.level); };
const check = (title, test) => { test(); cases++; process.stdout.write("PASS " + title + "\n"); };
const failImport = mutate => {
  const raw = JSON.parse(Core.exportJSON(state)); mutate(raw);
  assert.throws(() => Core.importJSON(JSON.stringify(raw)), Core.LabError);
};
function memory() {
  const data = new Map();
  return { data, getItem: k => data.has(k) ? data.get(k) : null,
    setItem: (k, v) => data.set(k, String(v)), removeItem: k => data.delete(k) };
}

check("exact original Fieldwork model retained", () => {
  assert.equal(crypto.createHash("sha256").update(fs.readFileSync(path.join(__dirname, "../investigation-model.js"))).digest("hex"),
    "9dcd935cf7823297c863e153c619b836e097ada120d029100202e27a5ccd9edc");
});

check("case A exhibits slow motion with healthy loaded voltage and high current", () => {
  const start = JSON.stringify(state);
  const preview = Core.preview(state, "technical");
  assert.equal(preview.summary.peakMeasuredCmS, 4.8);
  assert.equal(preview.summary.minLoadVolts, 6);
  assert.equal(preview.summary.maxCurrentAmps, .9);
  assert.equal(JSON.stringify(state), start, "preview does not create learner evidence");
  assert.equal(Core.select(state).counts.events, 0);
  act({ type: "write", level: "technical", field: "prediction", text: "A low voltage or a resisting wheel could cause the same slow motion." });
  act({ type: "run", level: "technical" });
  let s = act({ type: "measure", level: "technical", test: "supply" });
  assert.equal(s.latestByTest.supply.measurement.values.loadedVolts, 6);
  s = act({ type: "measure", level: "technical", test: "current" });
  assert.equal(s.latestByTest.current.measurement.values.currentAmps, .9);
  assert.equal(s.lastRun.summary.stopPositionCm, 95.52);
});

check("wrong and correct repairs retain matched rule and causal comparisons", () => {
  const previous = state, previousJSON = JSON.stringify(previous);
  let s = act({ type: "repair", level: "technical", repair: "replace-supply" });
  assert.equal(JSON.stringify(previous), previousJSON, "dispatch does not mutate earlier state");
  assert.equal(s.latestTrial.before.summary.peakMeasuredCmS, 4.8);
  assert.equal(s.latestTrial.after.summary.peakMeasuredCmS, 4.8);
  assert.deepEqual(s.latestTrial.before.settings.ruleProgram, s.latestTrial.after.settings.ruleProgram);
  act({ type: "diagnose", level: "technical", diagnosis: "drag", reason: "The supply stays at 6 V; current is three times the free-running reference." });
  s = act({ type: "repair", level: "technical", repair: "release-drag" });
  assert.equal(s.lastRun.summary.peakMeasuredCmS, 12);
  assert.equal(s.lastRun.summary.stopPositionCm, 120.72);
  assert.equal(s.lastRun.summary.maxCurrentAmps, .3);
  assert.equal(s.lastRun.summary.outcome, "parked");
  assert.equal(s.currentMeasurements.length, 0, "old readings are not presented as measurements of the repaired configuration");
  s = act({ type: "measure", level: "technical", test: "current" });
  assert.equal(s.latestByTest.current.measurement.values.currentAmps, .3);
  assert.equal(s.measurements.length, 3);
  act({ type: "write", level: "technical", field: "conclusion", text: "Freeing the wheel changed speed and current while the rule stayed fixed." });
});

check("case B shares the symptom but needs the other repair", () => {
  let s = act({ type: "set-case", level: "technical", caseId: "B" });
  assert.deepEqual(s.interventions, []);
  assert.equal(s.writing.conclusion, "");
  s = act({ type: "run", level: "technical" });
  assert.equal(s.lastRun.summary.peakMeasuredCmS, 4.8);
  assert.equal(s.lastRun.summary.minLoadVolts, 2.4);
  assert.equal(s.lastRun.summary.maxCurrentAmps, .3);
  s = act({ type: "measure", level: "technical", test: "supply" });
  assert.equal(s.latestByTest.supply.measurement.values.loadedVolts, 2.4);
  s = act({ type: "repair", level: "technical", repair: "release-drag" });
  assert.equal(s.lastRun.summary.peakMeasuredCmS, 4.8);
  s = act({ type: "repair", level: "technical", repair: "replace-supply" });
  assert.equal(s.lastRun.summary.peakMeasuredCmS, 12);
  assert.equal(s.lastRun.summary.minLoadVolts, 6);
  assert.equal(s.lastRun.summary.outcome, "parked");
  act({ type: "write", level: "technical", field: "notes", text: "Same symptom as A; loaded supply measurement identified another subsystem." });
  s = act({ type: "set-case", level: "technical", caseId: "A" });
  assert.equal(s.lastRun.summary.peakMeasuredCmS, 12);
  assert.match(s.writing.conclusion, /Freeing the wheel/);
  assert.equal(s.diagnosis.choice, "drag");
});

check("three independent paths retain rules, writing, and evidence", () => {
  let s = act({ type: "run", level: "elementary" });
  assert.equal(s.lastRun.summary.stopPositionCm, 51.12);
  act({ type: "write", level: "elementary", field: "notes", text: "One quick dark reading stopped it at the small strip." });
  s = act({ type: "set-rule", level: "elementary", patch: { consecutiveReadings: 3 } });
  assert.equal(s.needsRun, true);
  s = act({ type: "run", level: "elementary" });
  assert.equal(s.lastRun.summary.stopPositionCm, 120.72);
  assert.equal(s.needsRun, false);
  assert.equal(s.runEvents[0].run.settings.ruleProgram.consecutiveReadings, 1);
  assert.equal(s.runEvents[1].run.settings.ruleProgram.consecutiveReadings, 3);
  act({ type: "write", level: "school", field: "prediction", text: "Three adjacent readings should reject a narrow patch." });
  act({ type: "set-rule", level: "school", patch: { thresholdPct: 45, consecutiveReadings: 3, latchStop: true, speedCmS: 12, name: "Debounced school rule" } });
  assert.equal(Core.select(state, "technical").rule.thresholdPct, 50);
  assert.match(Core.select(state, "elementary").writing.notes, /small strip/);
  assert.equal(Core.select(state, "school").rule.thresholdPct, 45);
});

check("a new course preserves the rule and begins an unrepaired context", () => {
  const before = Core.select(state, "technical"), originalFingerprint = before.ruleFingerprint;
  let s = act({ type: "new-course", level: "technical" });
  assert.equal(s.phase, "challenge");
  assert.equal(s.ruleFingerprint, originalFingerprint);
  assert.deepEqual(s.interventions, []);
  assert.equal(s.lastRun, null);
  const firstCourse = s.course;
  s = act({ type: "run", level: "technical" });
  assert.equal(s.lastRun.summary.peakMeasuredCmS, 4.8);
  assert.deepEqual(s.lastRun, Model.simulate(firstCourse, { level: "technical", ruleProgram: s.rule, scenario: "drag", interventions: [] }));
  act({ type: "write", level: "technical", field: "notes", text: "New floor: repeat the distinguishing test before applying the repair." });
  s = act({ type: "set-phase", level: "technical", phase: "practice" });
  assert.match(s.writing.conclusion, /Freeing the wheel/);
  s = act({ type: "set-phase", level: "technical", phase: "challenge" });
  assert.match(s.writing.notes, /New floor/);
  s = act({ type: "new-course", level: "technical" });
  assert.notDeepEqual(s.course, firstCourse);
  assert.equal(s.writing.notes, "");
});

check("restore and restart preserve earlier evidence", () => {
  act({ type: "set-phase", level: "technical", phase: "practice" });
  const s = act({ type: "restore-condition", level: "technical" });
  assert.deepEqual(s.interventions, []);
  assert.equal(s.needsRun, true);
  assert.equal(Core.preview(state, "technical").summary.peakMeasuredCmS, 4.8);
  const count = Core.select(state, "elementary").counts.events;
  const restarted = act({ type: "restart-path", level: "elementary" });
  assert.equal(restarted.path.attempt, 2);
  assert.equal(restarted.rule.consecutiveReadings, 1);
  assert.equal(restarted.writing.notes, "");
  assert.equal(restarted.counts.events, count + 1);
  assert.ok(restarted.path.ledger.some(e => e.action.text?.includes("small strip")));
});

check("export/import recomputes observations and preserves all paths", () => {
  act({ type: "set-level", level: "school" });
  const exported = Core.exportJSON(state), restored = Core.importJSON(exported);
  assert.deepEqual(restored, state);
  assert.equal(Core.exportJSON(restored), exported);
  const continued = Core.dispatch(restored, { type: "run", level: "school" }, now);
  assert.equal(continued.revision, state.revision + 1);
  assert.equal(Core.select(continued, "school").lastRun.summary.outcome, "parked");
  const fresh = Core.createState({ id: "anon-next-learner", now });
  assert.equal(fresh.revision, 0);
  assert.equal(Core.select(fresh, "technical").writing.conclusion, "");
  assert.notEqual(fresh.learnerId, state.learnerId);
});

check("corrupt or injected imports fail before changing the open notebook", () => {
  const original = JSON.stringify(state);
  assert.throws(() => Core.importJSON('{"__proto__":{"polluted":true}}'), Core.LabError);
  assert.throws(() => Core.importJSON('{"constructor":{}}'), Core.LabError);
  assert.throws(() => Core.importJSON('{"n":1e400}'), Core.LabError);
  assert.throws(() => Core.importJSON("not JSON"), Core.LabError);
  failImport(raw => raw.modelVersion = "invented");
  failImport(raw => raw.paths.technical.ledger[0].order = 2);
  failImport(raw => raw.paths.technical.ledger.find(e => e.run).run.summary.peakMeasuredCmS = 999);
  failImport(raw => raw.paths.technical.ledger.find(e => e.measurement).measurement.values.loadedVolts = 99);
  failImport(raw => raw.paths.school.rule.thresholdPct = 2);
  failImport(raw => raw.paths.school.rule.script = "alert(1)");
  failImport(raw => raw.paths.technical.ledger.push(raw.paths.technical.ledger[0]));
  assert.equal(JSON.stringify(state), original);
  assert.equal({}.polluted, undefined);
  assert.throws(() => Core.dispatch(state, { type: "set-rule", level: "school", patch: { consecutiveReadings: 6 } }, now), Core.LabError);
  assert.throws(() => Core.dispatch(state, { type: "set-rule", level: "school", patch: { speedCmS: "12" } }, now), Core.LabError);
  assert.throws(() => Core.dispatch(state, { type: "write", level: "school", field: "notes", text: "x".repeat(3001) }, now), Core.LabError);
  const quoted = Core.dispatch(state, { type: "write", level: "school", field: "notes", text: '<script>alert("quoted as text")</script> 6 V > 2.4 V' }, now);
  assert.equal(Core.select(Core.importJSON(Core.exportJSON(quoted)), "school").writing.notes, '<script>alert("quoted as text")</script> 6 V > 2.4 V');
});

check("persistence restores exact state and reports blocked, corrupt, full, and silent storage", () => {
  const storage = memory(), p = Core.createPersistence(storage);
  assert.deepEqual(p.load(), { ok: true, status: "empty", state: null, error: null });
  assert.equal(p.save(state).status, "saved");
  assert.deepEqual(p.load().state, state);
  storage.setItem(p.key, "bad JSON");
  assert.equal(p.load().status, "invalid");
  assert.equal(storage.getItem(p.key), "bad JSON", "invalid data is not automatically discarded");
  const full = Core.createPersistence({ getItem: () => null, setItem: () => { const e = Error(); e.name = "QuotaExceededError"; throw e; }, removeItem: () => {} });
  assert.equal(full.save(state).status, "quota");
  assert.equal(Core.createPersistence(null).load().status, "unavailable");
  assert.equal(Core.createPersistence({ getItem: () => null, setItem: () => {}, removeItem: () => {} }).save(state).ok, false);
  assert.equal(p.clear().status, "cleared");
});

check("the browser namespace runs with no CommonJS or network service", () => {
  const sandbox = { console, Date, Math, TextEncoder };
  vm.createContext(sandbox);
  vm.runInContext(fs.readFileSync(path.join(__dirname, "../investigation-model.js"), "utf8"), sandbox);
  vm.runInContext(fs.readFileSync(path.join(__dirname, "../lab-core.js"), "utf8"), sandbox);
  const result = vm.runInContext(`(() => {
    let s = UFILabCore.createState({id:"anon-browser-test",seed:7,now:"${now}"});
    s = UFILabCore.dispatch(s,{type:"repair",level:"technical",repair:"release-drag"},"${now}");
    return JSON.stringify(UFILabCore.select(UFILabCore.importJSON(UFILabCore.exportJSON(s))).lastRun.summary);
  })()`, sandbox);
  assert.equal(JSON.parse(result).peakMeasuredCmS, 12);
});

process.stdout.write(JSON.stringify({ status: "passed", testGroups: cases,
  retainedEvents: state.revision, exportBytes: Buffer.byteLength(Core.exportJSON(state)),
  scopes: ["same symptom different causes", "matched repair trials", "path/context isolation", "rule and new-course transfer",
    "append-only evidence", "strict reproducible import", "refresh recovery", "storage failure visibility", "browser namespace"] }, null, 2) + "\n");
