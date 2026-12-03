/* UFI classroom learning record. All observations originate in the declared
 * Fieldwork 2.2 teaching model. No account, network request, or physical device.
 * Load investigation-model.js before this file in a browser. Node: require().
 */
(function (root, factory) {
  "use strict";
  const model = typeof module === "object" && module.exports
    ? require("./investigation-model.js") : root.RoverInvestigationModel;
  const api = factory(model);
  if (typeof module === "object" && module.exports) module.exports = api;
  root.UFILabCore = api;
})(typeof globalThis !== "undefined" ? globalThis : this, function (M) {
  "use strict";
  if (!M || M.VERSION !== "fieldwork.rover-investigation.v1") {
    throw new Error("Load the supplied Fieldwork investigation model before the learning record.");
  }

  const SCHEMA = "ufi.learning-record.v1";
  const LEVELS = Object.freeze(["elementary", "school", "technical"]);
  const MODEL_LEVEL = Object.freeze({ elementary: "elementary", school: "high-school", technical: "technical" });
  const TESTS = Object.freeze(["supply", "current", "reference", "freewheel"]);
  const REPAIRS = Object.freeze(["replace-supply", "release-drag", "zero-sensor"]);
  const WRITING = Object.freeze(["prediction", "notes", "conclusion"]);
  const CASES = Object.freeze(["A", "B"]);
  const LIMITS = Object.freeze({ bytes: 12 * 1024 * 1024, eventsPerPath: 512, contextsPerPath: 256,
    writing: 3000, reason: 2000, courseIndex: 100, attempts: 100, nodes: 1800000, depth: 32 });
  const own = (o, k) => Object.prototype.hasOwnProperty.call(o, k);
  const copy = value => JSON.parse(JSON.stringify(value));
  const record = x => x !== null && typeof x === "object" && !Array.isArray(x) &&
    (Object.getPrototypeOf(x) === Object.prototype || Object.getPrototypeOf(x) === null);
  const identical = (a, b) => {
    if (a === b) return true;
    if (a === null || b === null || typeof a !== "object" || typeof b !== "object") return false;
    if (Array.isArray(a) !== Array.isArray(b)) return false;
    const ak = Object.keys(a).sort(), bk = Object.keys(b).sort();
    return ak.length === bk.length && ak.every((k, i) => k === bk[i] && identical(a[k], b[k]));
  };

  class LabError extends Error {
    constructor(message, code = "INVALID_RECORD") { super(message); this.name = "LabError"; this.code = code; }
  }
  const fail = (message, code) => { throw new LabError(message, code); };
  const exactKeys = (o, keys, label) => {
    if (!record(o) || Object.keys(o).some(k => !keys.includes(k))) fail("Unsupported fields in " + label + ".");
  };
  function timestamp(value) {
    const text = value === undefined ? new Date().toISOString() : value;
    if (typeof text !== "string" || !/^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}Z$/.test(text) ||
      !Number.isFinite(Date.parse(text)) || new Date(text).toISOString() !== text) fail("Use a complete UTC timestamp.");
    return text;
  }
  function string(value, limit, label) {
    if (typeof value !== "string" || value.length > limit || /[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/.test(value)) {
      fail(label + " must be text of at most " + limit + " characters.", "INVALID_ACTION");
    }
    return value;
  }
  function safeLevel(level) {
    if (!LEVELS.includes(level)) fail("Choose elementary, school, or technical.", "INVALID_ACTION");
    return level;
  }
  function hash(text) {
    let n = 2166136261;
    for (const c of String(text)) n = Math.imul(n ^ c.charCodeAt(0), 16777619);
    return n >>> 0;
  }
  function newIdentity() {
    if (typeof globalThis.crypto?.randomUUID === "function") return "anon-" + globalThis.crypto.randomUUID();
    return "anon-" + Date.now().toString(36) + "-" + Math.random().toString(36).slice(2, 14);
  }
  function defaultRule(level) {
    return { ...M.DEFAULT_RULE, name: level === "technical" ? "Three-reading stop" : "My stopping rule",
      consecutiveReadings: level === "technical" ? 3 : 1 };
  }
  function contextId(path) {
    return [path.attempt, path.phase, path.phase === "practice" ? 0 : path.courseIndex, path.caseId].join(":");
  }
  function blankContext() {
    return { interventions: [], measurementIds: [], runIds: [], writing: { prediction: "", notes: "", conclusion: "" },
      diagnosis: null, lastTrialId: null };
  }
  function ensureContext(path) {
    const key = contextId(path);
    if (!own(path.contexts, key)) {
      if (Object.keys(path.contexts).length >= LIMITS.contextsPerPath) fail("This notebook has reached its course limit. Export it and start a new learner.", "LIMIT");
      path.contexts[key] = blankContext();
    }
    return path.contexts[key];
  }
  function blankPath(level) {
    const p = { level, attempt: 1, phase: "practice", courseIndex: 0, caseId: level === "technical" ? "A" : "none",
      rule: defaultRule(level), contexts: {}, ledger: [] };
    ensureContext(p); return p;
  }
  function createState(options = {}) {
    exactKeys(options, ["id", "seed", "now"], "new learner options");
    const id = options.id === undefined ? newIdentity() : options.id;
    if (typeof id !== "string" || !/^anon-[a-zA-Z0-9-]{4,80}$/.test(id)) fail("Use an anonymous notebook identifier.");
    const seed = options.seed === undefined ? hash(id) : options.seed;
    if (!Number.isInteger(seed) || seed < 0 || seed > 4294967295) fail("Use a 32-bit nonnegative course seed.");
    const now = timestamp(options.now);
    return { schema: SCHEMA, version: 1, modelVersion: M.VERSION, learnerId: id, seed,
      createdAt: now, updatedAt: now, activeLevel: "technical", revision: 0,
      paths: Object.fromEntries(LEVELS.map(level => [level, blankPath(level)])) };
  }
  function checkHeader(state) {
    if (!record(state) || state.schema !== SCHEMA || state.version !== 1 || state.modelVersion !== M.VERSION ||
      !record(state.paths) || !LEVELS.every(level => record(state.paths[level]))) {
      fail("This notebook uses an unsupported learning record or model edition.", "MODEL_MISMATCH");
    }
  }
  function course(state, path) {
    const seed = hash([state.seed, path.level, path.attempt, path.courseIndex].join(":"));
    return M.courseFor(path.phase, seed);
  }
  function family(path) { return path.level === "technical" ? (path.caseId === "A" ? "drag" : "supply") : "none"; }
  function compute(state, path, interventions) {
    return M.simulate(course(state, path), { level: MODEL_LEVEL[path.level], ruleProgram: path.rule,
      scenario: family(path), interventions: interventions || ensureContext(path).interventions });
  }
  function actionRecord(raw, defaultLevel) {
    if (!record(raw) || typeof raw.type !== "string") fail("Choose a supported learning action.", "INVALID_ACTION");
    const level = safeLevel(raw.level === undefined ? defaultLevel : raw.level);
    const allowed = {
      "set-level": [], run: [], measure: ["test"], repair: ["repair"], "restore-condition": [],
      "set-rule": ["patch"], "set-phase": ["phase"], "set-case": ["caseId"], "new-course": [],
      write: ["field", "text"], diagnose: ["diagnosis", "reason"], "restart-path": []
    };
    if (!own(allowed, raw.type)) fail("Choose a supported learning action.", "INVALID_ACTION");
    exactKeys(raw, ["type", "level", ...allowed[raw.type]], "learning action");
    const a = { type: raw.type, level };
    for (const key of allowed[raw.type]) {
      if (!own(raw, key)) fail("The action needs " + key + ".", "INVALID_ACTION");
      a[key] = raw[key];
    }
    if (a.type === "measure" && !TESTS.includes(a.test)) fail("Choose an installed measurement.", "INVALID_ACTION");
    if (a.type === "repair" && (!REPAIRS.includes(a.repair) || level !== "technical")) fail("Choose a technical-path subsystem repair.", "INVALID_ACTION");
    if (a.type === "set-rule") {
      exactKeys(a.patch, ["name", "thresholdPct", "consecutiveReadings", "latchStop", "speedCmS"], "rule changes");
      if (!Object.keys(a.patch).length) fail("Choose a rule setting to change.", "INVALID_ACTION");
      a.patch = copy(a.patch);
    }
    if (a.type === "set-phase" && !["practice", "challenge"].includes(a.phase)) fail("Choose practice or challenge.", "INVALID_ACTION");
    if (a.type === "set-case" && (level !== "technical" || !CASES.includes(a.caseId))) fail("Choose technical rover A or B.", "INVALID_ACTION");
    if (a.type === "write") {
      if (!WRITING.includes(a.field)) fail("Choose prediction, notes, or conclusion.", "INVALID_ACTION");
      string(a.text, LIMITS.writing, "Learner writing");
    }
    if (a.type === "diagnose") {
      if (level !== "technical" || !["supply", "drag", "sensor", "unsure"].includes(a.diagnosis)) fail("Choose a technical diagnosis.", "INVALID_ACTION");
      string(a.reason, LIMITS.reason, "Diagnostic reasoning");
    }
    return a;
  }

  function apply(state, a, at) {
    if (a.type === "set-level") { state.activeLevel = a.level; state.updatedAt = at; return; }
    const p = state.paths[a.level];
    if (p.ledger.length >= LIMITS.eventsPerPath) fail("This path has reached its notebook limit. Export the evidence and start a new learner.", "LIMIT");
    let c = ensureContext(p), detail = {};
    if (a.type === "set-rule") {
      try { p.rule = M.normalizeRule({ ...p.rule, ...a.patch }); }
      catch (error) { fail(error.message, "INVALID_ACTION"); }
      detail.rule = copy(p.rule); detail.ruleFingerprint = M.ruleFingerprint(p.rule);
    } else if (a.type === "set-phase") {
      p.phase = a.phase; if (p.phase === "challenge" && p.courseIndex === 0) p.courseIndex = 1;
      c = ensureContext(p);
    } else if (a.type === "set-case") {
      p.caseId = a.caseId; c = ensureContext(p);
    } else if (a.type === "new-course") {
      if (p.courseIndex >= LIMITS.courseIndex) fail("Export this notebook and start a new learner for more courses.", "LIMIT");
      p.phase = "challenge"; p.courseIndex++; c = ensureContext(p);
    } else if (a.type === "restart-path") {
      if (p.attempt >= LIMITS.attempts) fail("Export this notebook and start a new learner for another attempt.", "LIMIT");
      p.attempt++; p.phase = "practice"; p.courseIndex = 0; p.caseId = a.level === "technical" ? "A" : "none";
      p.rule = defaultRule(a.level); c = ensureContext(p);
    } else if (a.type === "run") {
      detail.run = compute(state, p, c.interventions);
    } else if (a.type === "measure") {
      detail.measurement = M.testMeasurement(a.test, family(p), c.interventions);
    } else if (a.type === "repair") {
      // The user requests a controlled comparison. Both sides execute now with
      // one frozen rule; no unperformed earlier learner action is implied.
      const before = compute(state, p, c.interventions);
      const beforeInterventions = [...c.interventions];
      c.interventions = [...new Set([...c.interventions, a.repair])].sort();
      const after = compute(state, p, c.interventions);
      detail.trial = { kind: "matched-repair-comparison", ruleFingerprint: M.ruleFingerprint(p.rule),
        beforeInterventions, afterInterventions: [...c.interventions], before, after };
    } else if (a.type === "restore-condition") {
      detail.previousInterventions = [...c.interventions]; c.interventions = [];
    } else if (a.type === "write") {
      c.writing[a.field] = a.text;
    } else if (a.type === "diagnose") {
      c.diagnosis = { choice: a.diagnosis, reason: a.reason, at };
    }
    const event = { id: a.level + "-" + String(p.ledger.length + 1).padStart(4, "0"),
      sequence: p.ledger.length + 1, order: state.revision + 1, at, contextId: contextId(p), action: copy(a), ...detail };
    p.ledger.push(event);
    if (a.type === "measure") c.measurementIds.push(event.id);
    if (a.type === "run" || a.type === "repair") c.runIds.push(event.id);
    if (a.type === "repair") c.lastTrialId = event.id;
    state.revision++; state.updatedAt = at;
  }
  function dispatch(state, action, now) {
    checkHeader(state);
    const a = actionRecord(action, state.activeLevel), next = copy(state);
    const at = timestamp(now);
    if (at < state.updatedAt) fail("A new observation cannot precede the notebook's last update.", "INVALID_ACTION");
    apply(next, a, at); return next;
  }

  function select(state, requestedLevel) {
    checkHeader(state);
    const level = safeLevel(requestedLevel || state.activeLevel), p = state.paths[level];
    const key = contextId(p), c = p.contexts[key], events = p.ledger.filter(e => e.contextId === key);
    const byId = new Map(events.map(e => [e.id, e]));
    const runEvents = c.runIds.map(id => byId.get(id));
    const lastEvent = runEvents.length ? runEvents[runEvents.length - 1] : null;
    const lastRun = lastEvent ? (lastEvent.run || lastEvent.trial.after) : null;
    const measurements = c.measurementIds.map(id => byId.get(id));
    const currentMeasurements = measurements.filter(e => identical(e.measurement.configuration.interventions, c.interventions));
    const latestByTest = {};
    for (const e of currentMeasurements) latestByTest[e.action.test] = e;
    const out = { level, path: p, contextId: key, context: c, phase: p.phase, caseId: p.caseId,
      course: course(state, p), rule: p.rule, ruleFingerprint: M.ruleFingerprint(p.rule), ruleSummary: M.ruleSummary(p.rule),
      interventions: c.interventions, writing: c.writing, diagnosis: c.diagnosis, events,
      measurements, currentMeasurements, latestByTest, runEvents, lastRun, lastRunEvent: lastEvent,
      latestTrial: c.lastTrialId ? byId.get(c.lastTrialId).trial : null,
      needsRun: !lastRun || lastRun.ruleFingerprint !== M.ruleFingerprint(p.rule) ||
        !identical(lastRun.settings.interventions, c.interventions),
      counts: { events: p.ledger.length, currentEvents: events.length, runs: runEvents.reduce((n, e) => n + (e.trial ? 2 : 1), 0),
        measurements: measurements.length, contexts: Object.keys(p.contexts).length } };
    return copy(out);
  }
  function preview(state, requestedLevel) {
    checkHeader(state);
    const level = safeLevel(requestedLevel || state.activeLevel), p = state.paths[level];
    return compute(state, p, p.contexts[contextId(p)].interventions);
  }

  function boundedJSON(text) {
    if (typeof text !== "string" || text.length > LIMITS.bytes || byteSize(text) > LIMITS.bytes) fail("Choose a learning record smaller than 12 MB.");
    let parsed;
    try {
      parsed = JSON.parse(text, (key, value) => {
        if (["__proto__", "prototype", "constructor"].includes(key)) fail("Unsupported object fields in this learning record.");
        return value;
      });
    } catch (error) {
      if (error instanceof LabError) throw error;
      fail("This file is not a readable learning-record JSON file.");
    }
    let nodes = 0;
    const walk = (x, depth) => {
      nodes++;
      if (nodes > LIMITS.nodes || depth > LIMITS.depth) fail("This learning record is too complex to import.");
      if (typeof x === "number" && !Number.isFinite(x)) fail("The learning record contains a non-finite measurement.");
      if (typeof x === "string" && x.length > 8192) fail("A learning-record text field exceeds its limit.");
      if (x && typeof x === "object") {
        const keys = Object.keys(x);
        if (keys.length > 2048) fail("A learning-record collection exceeds its limit.");
        for (const key of keys) walk(x[key], depth + 1);
      }
    };
    walk(parsed, 0); return parsed;
  }
  function byteSize(text) {
    if (typeof TextEncoder !== "undefined") return new TextEncoder().encode(text).length;
    return typeof Buffer !== "undefined" ? Buffer.byteLength(text, "utf8") : unescape(encodeURIComponent(text)).length;
  }
  function importJSON(text) {
    const raw = boundedJSON(text);
    exactKeys(raw, ["schema", "version", "modelVersion", "learnerId", "seed", "createdAt", "updatedAt", "activeLevel", "revision", "paths"], "learning record");
    checkHeader(raw); safeLevel(raw.activeLevel);
    exactKeys(raw.paths, LEVELS, "learning paths");
    const recovered = createState({ id: raw.learnerId, seed: raw.seed, now: raw.createdAt });
    timestamp(raw.updatedAt);
    const events = [];
    for (const level of LEVELS) {
      const p = raw.paths[level];
      if (!Array.isArray(p.ledger) || p.ledger.length > LIMITS.eventsPerPath) fail("The learning path exceeds its evidence limit.");
      for (const e of p.ledger) {
        if (!record(e) || !record(e.action) || e.action.level !== level || e.action.type === "set-level") fail("The notebook contains an invalid evidence action.");
        events.push(e);
      }
    }
    events.sort((a, b) => a.order - b.order);
    for (const [index, e] of events.entries()) {
      if (!Number.isInteger(e.order) || e.order !== index + 1) fail("The notebook evidence order is incomplete or duplicated.");
      const at = timestamp(e.at);
      if (at < recovered.updatedAt) fail("The notebook evidence chronology is inconsistent.");
      const a = actionRecord(e.action, e.action.level);
      apply(recovered, a, at);
      const expected = recovered.paths[a.level].ledger.at(-1);
      if (!identical(e, expected)) fail("A recorded result does not reproduce from its rule, course, and interventions.");
    }
    if (raw.updatedAt < recovered.updatedAt || raw.updatedAt < raw.createdAt) fail("The notebook update time precedes its evidence.");
    recovered.activeLevel = raw.activeLevel; recovered.updatedAt = raw.updatedAt;
    if (!identical(raw, recovered)) fail("The notebook's current state does not match its retained evidence.");
    return recovered;
  }
  function exportJSON(state) {
    checkHeader(state);
    // Reconstruct before exporting so an accidental application mutation cannot
    // silently turn an old observation into a new one.
    const canonical = importJSON(JSON.stringify(state));
    const readable = JSON.stringify(canonical, null, 2);
    // A record accepted near the byte limit must still produce an importable
    // export. Whitespace is dispensable; the complete evidence is retained.
    return byteSize(readable) <= LIMITS.bytes ? readable : JSON.stringify(canonical);
  }
  function persistenceMessage(error, operation) {
    if (error?.name === "QuotaExceededError" || error?.code === 22 || error?.code === 1014) {
      return { ok: false, status: "quota", error: "Browser storage is full. Your work remains open here; export the notebook to keep it." };
    }
    if (error instanceof LabError) return { ok: false, status: "invalid", error: error.message };
    return { ok: false, status: "unavailable", error: operation === "load"
      ? "Saved browser work is unavailable. You can start a new notebook or import an exported record."
      : "Browser saving is unavailable. Your work remains open here; export the notebook to keep it." };
  }
  function createPersistence(storage, options = {}) {
    exactKeys(options, ["key"], "storage options");
    const key = options.key === undefined ? "ufi-ground-lab-v1" : options.key;
    if (typeof key !== "string" || !/^[a-zA-Z0-9._:-]{1,96}$/.test(key)) fail("Use a bounded browser-storage key.");
    const available = () => {
      if (!storage || !["getItem", "setItem", "removeItem"].every(k => typeof storage[k] === "function")) throw Error("No browser storage");
    };
    return Object.freeze({ key,
      load() {
        try {
          available(); const text = storage.getItem(key);
          if (text === null) return { ok: true, status: "empty", state: null, error: null };
          return { ok: true, status: "restored", state: importJSON(text), error: null };
        } catch (error) { return { ...persistenceMessage(error, "load"), state: null }; }
      },
      save(state) {
        try {
          available(); checkHeader(state); const text = JSON.stringify(state);
          if (byteSize(text) > LIMITS.bytes) fail("This notebook exceeds the browser-saving limit. Export its current evidence before starting a new learner.", "LIMIT");
          storage.setItem(key, text);
          // Read-back detects a no-op storage provider before the UI promises a save.
          if (storage.getItem(key) !== text) throw Error("Browser storage did not retain the record");
          return { ok: true, status: "saved", error: null };
        } catch (error) { return persistenceMessage(error, "save"); }
      },
      clear() {
        try { available(); storage.removeItem(key); if (storage.getItem(key) !== null) throw Error("Browser storage did not clear");
          return { ok: true, status: "cleared", error: null }; }
        catch (error) { return persistenceMessage(error, "clear"); }
      }
    });
  }

  return Object.freeze({ SCHEMA, MODEL_VERSION: M.VERSION, LEVELS, TESTS, REPAIRS, CASES, WRITING, LIMITS,
    LabError, createState, dispatch, select, preview, importJSON, exportJSON, createPersistence,
    ruleSummary: M.ruleSummary, ruleFingerprint: M.ruleFingerprint });
});
