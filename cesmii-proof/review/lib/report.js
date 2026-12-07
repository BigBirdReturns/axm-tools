/* AXM shift report engine: reads an i3X Tape (axm.i3x.tape/1) and writes a line report (axm.line.report/1).
   Plain browser JavaScript, no dependencies. One <script> tag gives window.AXM.report.build(tape);
   in Node, require() returns the same object. Shapes: lib/SHAPES.md. */
(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (typeof window !== 'undefined') { window.AXM = window.AXM || {}; window.AXM.report = api; }
})(this, function () {
  'use strict';

  var RUNNING = ['Execute', 'Executing', 'Running'];
  var STOPPED = ['Held', 'Holding', 'Unholding', 'Suspended', 'Suspending', 'Unsuspending', 'Stopped', 'Stopping',
    'Aborted', 'Aborting', 'Idle', 'NotExecuting', 'Starting', 'Resetting', 'Clearing', 'Complete', 'Completing'];
  var HOLDS = ['Holding', 'Held', 'Unholding'];
  var ROLE_ORDER = { 'filler': 0, 'capper': 1, 'labeler': 2, 'case-packer': 3, 'palletizer': 4, 'machine': 5 };
  var ROLE_NAME = { 'filler': 'Filler', 'capper': 'Capper', 'labeler': 'Labeler', 'case-packer': 'Case packer',
    'palletizer': 'Palletizer', 'machine': 'Machine' };
  var ROLE_WORDS = [[['case pack', 'casepack', 'case-pack', 'case packing', 'casepacking'], 'case-packer'],
    [['pallet'], 'palletizer'], [['filler', 'filling'], 'filler'], [['capper', 'capping'], 'capper'],
    [['labeler', 'labeller', 'labeling', 'labelling'], 'labeler']];
  var SIGNALS = [
    ['processed', /^(prod)?(processed|good|output|produced)count$/],
    ['consumed', /^(prod)?(consumed|input|infeed)count$/],
    ['defective', /^(prod)?(defective|reject|rejected|scrap)count$/],
    ['state', /^(currentstate|statecurrent)$/],
    ['starved', /^(equipment)?starved$/],
    ['blocked', /^(equipment)?blocked$/],
    ['stopReason', /stopreason/],
    ['speed', /^(curmachspeed|currentspeed|machspeed)$/]
  ];
  var FOLDERISH = /admin|status|folder|statemachine|buildingblocks|operationmode|machineryitemstate/i;

  // ---------- small helpers ----------
  function ms(s) {
    if (typeof s === 'number') return s;
    if (typeof s !== 'string') return NaN;
    var m = /^(\d{4}-\d\d-\d\dT\d\d:\d\d(?::\d\d)?)(?:\.(\d+))?(Z|z|[+-]\d\d:?\d\d)?$/.exec(s.trim());
    if (!m) return Date.parse(s);
    var frac = (m[2] || '').slice(0, 3); while (frac.length < 3) frac += '0';
    var tz = m[3] || 'Z'; if (tz === 'z') tz = 'Z';
    if (tz !== 'Z' && tz.length === 5) tz = tz.slice(0, 3) + ':' + tz.slice(3);
    var base = m[1].length === 16 ? m[1] + ':00' : m[1];
    return Date.parse(base + '.' + frac + tz);
  }
  function iso(t) { return new Date(t).toISOString(); }
  function sec(msValue) { return Math.round(msValue) / 1000; }
  function round(v, d) { var f = Math.pow(10, d); return Math.round(v * f) / f; }
  function minutes(msValue) { return round(msValue / 60000, 1); }
  function mins(msValue) { return minutes(msValue).toFixed(1); }
  function good(q) { return q === undefined || q === null || /^good/i.test(String(q)); }
  function lastName(e) {
    var n = String(e.displayName || e.elementId || '');
    var cut = Math.max(n.lastIndexOf('/'), n.lastIndexOf(':'), n.lastIndexOf('.'));
    return n.slice(cut + 1).replace(/[\s_-]/g, '').toLowerCase();
  }
  function scalar(v) {
    if (v && typeof v === 'object' && !Array.isArray(v)) {
      var keys = ['Text', 'text', 'Value', 'value', 'Message', 'message'];
      for (var i = 0; i < keys.length; i++) if (keys[i] in v) return scalar(v[keys[i]]);
    }
    return v;
  }
  function countValue(v) {
    if (Array.isArray(v)) v = v[0];
    if (v && typeof v === 'object') {
      if ('AccCount' in v) return v.AccCount;
      if ('Count' in v) return v.Count;
      return scalar(v);
    }
    return v;
  }
  function countUnit(v) {
    if (Array.isArray(v)) v = v[0];
    if (v && typeof v === 'object' && typeof v.Name === 'string' && v.Name) return v.Name;
    return null;
  }
  function fmt(n) { return typeof n === 'number' ? n.toLocaleString('en-US') : String(n); }
  function plural(n, one, many) { return n === 1 ? one : many; }
  function classifyRole(text) {
    var label = String(text || '').toLowerCase();
    for (var i = 0; i < ROLE_WORDS.length; i++) {
      for (var j = 0; j < ROLE_WORDS[i][0].length; j++) if (label.indexOf(ROLE_WORDS[i][0][j]) >= 0) return ROLE_WORDS[i][1];
    }
    return 'machine';
  }
  function slug(name, used) {
    var first = String(name || 'machine').trim().split(/\s+/)[0].toLowerCase().replace(/[^a-z0-9-]/g, '') || 'machine';
    var key = first, n = 2;
    while (used[key]) key = first + '-' + (n++);
    used[key] = true;
    return key;
  }
  function atIndex(points, t) { // last index with points[i].t <= t, or -1
    var lo = 0, hi = points.length - 1, found = -1;
    while (lo <= hi) {
      var mid = (lo + hi) >> 1;
      if (points[mid].t <= t) { found = mid; lo = mid + 1; } else hi = mid - 1;
    }
    return found;
  }
  function at(points, t) { var i = atIndex(points, t); return i < 0 ? null : points[i]; }

  // ---------- reading the tape ----------
  function entries(el) {
    var rows = [];
    var hist = Array.isArray(el.history) ? el.history : [];
    for (var i = 0; i < hist.length; i++) {
      var h = hist[i];
      if (Array.isArray(h)) rows.push({ ts: h[0], v: h[1], q: h[2] });
      else if (h && typeof h === 'object') rows.push({ ts: h.timestamp, v: h.value, q: h.quality });
    }
    if (!rows.length && el.current && el.current.timestamp) rows.push({ ts: el.current.timestamp, v: el.current.value, q: el.current.quality });
    return rows;
  }
  // State-like points: good values, plus "unknown" markers for non-good quality. GoodNoData/null is skipped.
  function statePoints(el, extract) {
    var rows = entries(el), byT = {}, out = [];
    for (var i = 0; i < rows.length; i++) {
      var t = ms(rows[i].ts); if (!isFinite(t)) continue;
      var bad = !good(rows[i].q);
      var v = bad ? null : extract(rows[i].v);
      if (!bad && (v === null || v === undefined)) continue;
      var key = bad ? '\u0000bad' : JSON.stringify(v);
      (byT[t] = byT[t] || {})[key] = { t: t, ts: rows[i].ts, v: v, bad: bad };
    }
    Object.keys(byT).forEach(function (k) {
      var vals = Object.keys(byT[k]);
      if (vals.length === 1) out.push(byT[k][vals[0]]);
      else out.push({ t: +k, ts: iso(+k), v: null, bad: true, conflict: true });
    });
    out.sort(function (a, b) { return a.t - b.t; });
    return out;
  }
  function counterPoints(el) {
    var rows = entries(el), byT = {}, out = [], conflicts = [];
    for (var i = 0; i < rows.length; i++) {
      if (!good(rows[i].q)) continue;
      var t = ms(rows[i].ts); if (!isFinite(t)) continue;
      var v = countValue(rows[i].v);
      if (typeof v !== 'number' || !isFinite(v)) continue;
      (byT[t] = byT[t] || {})[v] = { t: t, ts: rows[i].ts, v: v };
    }
    Object.keys(byT).forEach(function (k) {
      var vals = Object.keys(byT[k]);
      if (vals.length === 1) out.push(byT[k][vals[0]]); else conflicts.push(+k);
    });
    out.sort(function (a, b) { return a.t - b.t; });
    return { points: out, conflicts: conflicts };
  }

  function discover(tape, notes) {
    var els = Array.isArray(tape.elements) ? tape.elements : [];
    var byId = {};
    els.forEach(function (e) { if (e && e.elementId) byId[e.elementId] = e; });
    (tape.relationships || []).forEach(function (r) { // fill missing parents from relationships
      if (!r || !byId[r.subject]) return;
      var p = String(r.predicate || '').toLowerCase();
      if ((p === 'hasparent' || p === 'parent') && !byId[r.subject].parentId) byId[r.subject].parentId = r.object;
      if ((p === 'haschild' || p === 'hascomponent' || p === 'organizes') && byId[r.object] && !byId[r.object].parentId) byId[r.object].parentId = r.subject;
    });
    function chain(e) {
      var out = [], seen = {}, id = e.parentId;
      while (id && byId[id] && !seen[id]) { seen[id] = 1; out.push(byId[id]); id = byId[id].parentId; }
      return out;
    }
    function machineRoot(e) {
      var up = chain(e);
      for (var i = 0; i < up.length; i++) {
        var u = up[i];
        if (!FOLDERISH.test(String(u.typeId || '')) && !FOLDERISH.test(String(u.displayName || '').replace(/\s/g, ''))) return u.elementId;
      }
      if (up.length) return up[up.length - 1].elementId;
      var id = String(e.elementId); var cut = id.lastIndexOf('/');
      return cut > 0 ? id.slice(0, cut) : id;
    }
    var machines = {}, order = [];
    els.forEach(function (e) {
      if (!e || !e.elementId) return;
      var name = lastName(e), kind = null;
      for (var i = 0; i < SIGNALS.length; i++) if (SIGNALS[i][1].test(name)) { kind = SIGNALS[i][0]; break; }
      if (!kind) return;
      var rootId = machineRoot(e);
      if (!machines[rootId]) { machines[rootId] = { id: rootId, el: byId[rootId] || { elementId: rootId }, signals: {} }; order.push(rootId); }
      var list = machines[rootId].signals[kind] = machines[rootId].signals[kind] || [];
      var rank = 3;
      if (kind === 'state') {
        var up = chain(e), r = 3;
        for (var j = 0; j < up.length && up[j].elementId !== rootId; j++) {
          var n = String(up[j].displayName || '') + ' ' + String(up[j].typeId || '');
          if (/executestate/i.test(n)) { r = 0; break; }
          if (/machineryitemstate/i.test(n)) r = Math.min(r, 1);
          else if (/statemachine/i.test(n)) r = Math.min(r, 2);
        }
        rank = r;
      }
      list.push({ el: e, rank: rank, entries: entries(e).length });
    });
    var result = [];
    order.forEach(function (id) {
      var m = machines[id], pick = {};
      Object.keys(m.signals).forEach(function (kind) {
        var list = m.signals[kind].slice().sort(function (a, b) {
          return (a.rank - b.rank) || ((b.entries > 0) - (a.entries > 0)) || (b.entries - a.entries);
        });
        pick[kind] = list[0].el;
        if (kind === 'state' && list.length > 1 && list[1].rank === list[0].rank && list[1].entries > 0 && list[0].entries > 0) {
          notes.push((m.el.displayName || id) + ' publishes more than one execution state at the same level; the one with the most readings was used.');
        }
      });
      if (pick.processed || pick.state) result.push({ id: id, el: m.el, sig: pick });
    });
    return { machines: result, byId: byId };
  }

  // ---------- counting ----------
  function measureCounter(el, W0, W1, covered) {
    if (!el) return null;
    var cp = counterPoints(el);
    var pts = cp.points.filter(function (p) { return p.t >= W0 && p.t <= W1; });
    var unit = el.unit || null;
    if (!unit) { var rows = entries(el); for (var i = rows.length - 1; i >= 0 && !unit; i--) unit = countUnit(rows[i].v); }
    var out = { value: null, unit: unit, elementId: el.elementId, points: pts, conflicts: cp.conflicts,
      startValue: pts.length ? pts[0].v : null, endValue: pts.length ? pts[pts.length - 1].v : null,
      start: pts.length ? iso(pts[0].t) : null, end: pts.length ? iso(pts[pts.length - 1].t) : null,
      epochs: [], breaks: 0, hasHistory: Array.isArray(el.history) && el.history.length > 0 };
    if (pts.length < 2) return out;
    var groups = [[pts[0]]];
    for (var k = 1; k < pts.length; k++) {
      var prev = groups[groups.length - 1], a = prev[prev.length - 1], b = pts[k];
      var conflict = cp.conflicts.some(function (t) { return a.t < t && t < b.t; });
      var gap = !covered(a.t, b.t);
      if (b.v < a.v || conflict || gap) { groups.push([b]); out.breaks++; } else prev.push(b);
    }
    var total = null;
    groups.forEach(function (g) {
      var e = { start: iso(g[0].t), end: iso(g[g.length - 1].t), from: g[0].v, to: g[g.length - 1].v, readings: g.length };
      out.epochs.push(e);
      if (g.length >= 2) total = (total || 0) + (e.to - e.from);
    });
    out.value = total;
    return out;
  }

  // ---------- execution timeline ----------
  function timeline(m, W0, W1, coverage) {
    var sp = m.sig.state ? statePoints(m.sig.state, function (v) { var s = scalar(v); return s === null || s === undefined ? null : String(s); }) : [];
    var fl = {};
    ['blocked', 'starved'].forEach(function (k) {
      fl[k] = m.sig[k] ? statePoints(m.sig[k], function (v) { var s = scalar(v); return typeof s === 'boolean' ? s : s === 'true' ? true : s === 'false' ? false : s === null || s === undefined ? null : !!s; }) : [];
    });
    var cutSet = {}; cutSet[W0] = 1; cutSet[W1] = 1;
    coverage.forEach(function (c) { if (c[0] > W0 && c[0] < W1) cutSet[c[0]] = 1; if (c[1] > W0 && c[1] < W1) cutSet[c[1]] = 1; });
    [sp, fl.blocked, fl.starved].forEach(function (list) { list.forEach(function (p) { if (p.t > W0 && p.t < W1) cutSet[p.t] = 1; }); });
    var cuts = Object.keys(cutSet).map(Number).sort(function (a, b) { return a - b; });
    var out = [];
    for (var i = 0; i + 1 < cuts.length; i++) {
      var a = cuts[i], b = cuts[i + 1];
      var isCovered = coverage.some(function (c) { return c[0] <= a && c[1] >= b; });
      var p = isCovered ? at(sp, a) : null;
      var raw = p && !p.bad ? p.v : null;
      var state = !isCovered ? 'unknown' : RUNNING.indexOf(raw) >= 0 ? 'running' : STOPPED.indexOf(raw) >= 0 ? 'stopped' : 'unknown';
      var bl = null, st = null;
      if (state !== 'unknown') {
        var bp = at(fl.blocked, a), vp = at(fl.starved, a);
        bl = bp && !bp.bad ? bp.v : null; st = vp && !vp.bad ? vp.v : null;
      }
      var why = !isCovered ? 'outside-read' : p && p.bad ? (p.conflict ? 'conflicting' : 'bad-quality') : state === 'unknown' ? (raw === null ? 'no-state' : 'unrecognised-state') : null;
      var item = { a: a, b: b, state: state, recordedState: state === 'unknown' ? (raw || null) : raw, blocked: bl, starved: st,
        stateTs: p && !p.bad ? p.t : null, why: why };
      var last = out[out.length - 1];
      if (last && last.state === item.state && last.recordedState === item.recordedState && last.blocked === item.blocked && last.starved === item.starved && last.why === item.why) last.b = b;
      else out.push(item);
    }
    for (var n = 0; n < out.length; n++) {
      var it = out[n], prev = out[n - 1], next = out[n + 1];
      it.openAtStart = it.state === 'stopped' && (!prev || prev.state === 'unknown') && !(it.stateTs === it.a);
      it.openAtEnd = it.state === 'stopped' && (!next || next.state === 'unknown');
    }
    return { intervals: out, hasState: sp.length > 0, hasFlags: fl.blocked.length > 0 || fl.starved.length > 0 };
  }

  function episodes(intervals) {
    var eps = [];
    intervals.forEach(function (i) {
      if (i.state !== 'stopped') return;
      var ep = eps[eps.length - 1];
      if (!ep || ep.b !== i.a) {
        ep = { a: i.a, b: i.b, states: [], starvedMs: 0, blockedMs: 0, ownMs: 0, openAtStart: i.openAtStart, openAtEnd: false };
        eps.push(ep);
      }
      ep.b = i.b;
      if (i.recordedState && ep.states.indexOf(i.recordedState) < 0) ep.states.push(i.recordedState);
      var d = i.b - i.a;
      if (i.starved === true) ep.starvedMs += d;
      if (i.blocked === true) ep.blockedMs += d;
      if (i.starved !== true && i.blocked !== true) ep.ownMs += d;
      ep.openAtEnd = i.openAtEnd;
    });
    return eps;
  }

  // ---------- material flow (which machine feeds which) ----------
  function flowCandidates(rows) {
    var edges = [];
    rows.forEach(function (down) {
      var inc = down.tookIn;
      if (!inc || inc.points.length < 3 || !inc.unit || inc.value === null) return;
      var cp = inc.points, options = [];
      rows.forEach(function (up) {
        var out = up.made;
        if (up === down || !out || out.unit !== inc.unit || out.value === null || out.points.length < 3) return;
        var pp = out.points;
        var start = Math.max(pp[0].t, cp[0].t), end = Math.min(pp[pp.length - 1].t, cp[cp.length - 1].t);
        // Compare at instants both counters were read; a reading held over from earlier is not a fair comparison.
        var inUp = {}, timesSet = {}, both = [];
        pp.forEach(function (p) { if (p.t >= start && p.t <= end) { inUp[p.t] = 1; timesSet[p.t] = 1; } });
        cp.forEach(function (p) { if (p.t >= start && p.t <= end) { if (inUp[p.t]) both.push(p.t); timesSet[p.t] = 1; } });
        var times = both.length >= 3 ? both.sort(function (a, b) { return a - b; }) : Object.keys(timesSet).map(Number).sort(function (a, b) { return a - b; });
        var gaps = [], i = 0, j = 0;
        for (var k = 0; k < times.length; k++) {
          var t = times[k];
          while (i + 1 < pp.length && pp[i + 1].t <= t) i++;
          while (j + 1 < cp.length && cp[j + 1].t <= t) j++;
          var p = pp[i].v, c = cp[j].v;
          if (p < 3 || !(p - c >= 0 && p - c <= 0.10 * p + 1)) { gaps = []; break; }
          gaps.push(p - c);
        }
        if (gaps.length >= 3) {
          var sum = 0, hi = -Infinity, lo = Infinity;
          gaps.forEach(function (g) { sum += g; if (g > hi) hi = g; if (g < lo) lo = g; });
          options.push({ hi: hi, mean: sum / gaps.length, lo: lo, n: gaps.length, up: up, start: start, end: end });
        }
      });
      options.sort(function (a, b) { return (a.hi - b.hi) || (a.mean - b.mean); });
      if (!options.length || (options.length > 1 && options[0].hi === options[1].hi && options[0].mean === options[1].mean)) return;
      var o = options[0];
      edges.push({ up: o.up, down: down, unit: inc.unit, minGap: o.lo, maxGap: o.hi, aligned: o.n,
        elementIds: [o.up.made.elementId, inc.elementId] });
    });
    return edges;
  }

  // ---------- ranking (same rule as the Python engine fixed on 2026-12-06) ----------
  function prioritize(rows, edges) {
    var caused = {}, linked = {}, waitedOn = {}, correlations = [];
    rows.forEach(function (r) { caused[r.id] = 0; });
    edges.forEach(function (edge) {
      var up = edge.up, down = edge.down;
      up.episodes.forEach(function (u) {
        if (u.starvedMs || u.blockedMs || u.openAtStart || u.openAtEnd) return;
        down.episodes.forEach(function (d) {
          if (!d.starvedMs || d.openAtStart || d.openAtEnd) return;
          if (!(u.a <= d.a && d.a < u.b && u.b <= d.b)) return;
          var overlap = Math.min(u.b, d.b) - Math.max(u.a, d.a);
          if (overlap < 0.5 * d.starvedMs) return;
          var ev = { up: up, down: down, u: u, d: d, overlap: overlap, unit: edge.unit };
          correlations.push(ev);
          var kind = u.states.some(function (s) { return HOLDS.indexOf(s) >= 0; }) ? 'hold' : 'stop';
          caused[up.id] += overlap;
          (linked[up.id] = linked[up.id] || []).push({ ev: ev, kind: kind });
          var w = waitedOn[down.id] = waitedOn[down.id] || { order: [], ms: {}, unit: edge.unit };
          if (!(up.id in w.ms)) { w.order.push(up.id); w.ms[up.id] = 0; }
          w.ms[up.id] += overlap;
          d.causeMachineId = d.causeMachineId || up.id;
        });
      });
    });
    var byId = {}; rows.forEach(function (r) { byId[r.id] = r; });
    rows.forEach(function (r) {
      r.ownMs = 0; r.intervals.forEach(function (i) { if (i.state === 'stopped' && i.starved !== true && i.blocked !== true) r.ownMs += i.b - i.a; });
      r.causedMs = caused[r.id];
      r.waitedMs = 0;
      if (waitedOn[r.id]) Object.keys(waitedOn[r.id].ms).forEach(function (k) { r.waitedMs += waitedOn[r.id].ms[k]; });
      r.linked = linked[r.id] || [];
      r.waitedOn = waitedOn[r.id] || null;
    });
    rows.forEach(function (r) {
      var unitWord = function (u) { return u || 'material'; };
      var text;
      if (r.stoppedMs <= 0) {
        text = r.unknownMs > 0 ? 'No stop was recorded while readings were available; part of the time has no readings.' : 'Ran without a recorded stop. Nothing to check.';
      } else {
        var kinds = r.linked.length ? r.linked : null;
        var stopWord = kinds ? (kinds.some(function (k) { return k.kind === 'hold'; }) ? 'holds' : 'stops') : null;
        if (r.linked.length) {
          var downs = [], n = r.linked.length;
          r.linked.forEach(function (l) { if (downs.indexOf(l.ev.down.name) < 0) downs.push(l.ev.down.name); });
          text = 'Check ' + r.name + ' first. Its own ' + stopWord + ' came to ' + mins(r.ownMs) + ' minutes, and ' +
            (n > 1 ? n + ' of them' : 'one of them') + ' left ' + downs.join(' and ') + ' waiting for ' +
            unitWord(r.linked[0].ev.unit) + ', ' + mins(r.causedMs) + ' minutes in all.';
        } else if (r.waitedOn) {
          text = null;
        } else if (r.intervals.some(function (i) { return i.state === 'stopped' && i.starved === true; })) {
          text = 'Check what feeds ' + r.name + '; it recorded waiting for material, but no stop upstream lines up with it.';
        } else if (r.intervals.some(function (i) { return i.state === 'stopped' && i.blocked === true; })) {
          text = 'Check what takes material away from ' + r.name + '; it recorded being blocked at its discharge.';
        } else {
          text = 'Check the stop log and operator notes for ' + r.name + '; it stopped on its own and the source records no more specific cause.';
        }
        if (r.waitedOn) {
          var w = r.waitedOn, main = w.order[0];
          w.order.forEach(function (k) { if (w.ms[k] > w.ms[main]) main = k; });
          var mainName = byId[main].name, wm = mins(r.waitedMs), wu = unitWord(w.unit);
          if (text) text += ' It also waited ' + wm + ' minutes for ' + wu + ' after ' + mainName + ' stopped.';
          else text = 'Check ' + r.name + '\'s infeed after ' + mainName + ': ' + wm + ' minutes of its waiting for ' + wu + ' followed that machine\'s stops.';
        }
      }
      r.advice = text;
    });
    var ordering = rows.slice().sort(function (a, b) {
      return ((b.ownMs + b.causedMs) - (a.ownMs + a.causedMs)) || (b.stoppedMs - a.stoppedMs);
    });
    var priorities = [];
    ordering.forEach(function (r) {
      if (r.stoppedMs <= 0) return;
      priorities.push({ rank: priorities.length + 1, machineId: r.id, text: r.advice, ownStoppedSeconds: sec(r.ownMs),
        causedWaitingSeconds: sec(r.causedMs), stoppedSeconds: sec(r.stoppedMs) });
    });
    return { priorities: priorities, correlations: correlations };
  }

  function rateFrom(points, intervals) {
    var count = 0, span = 0;
    for (var k = 0; k + 1 < points.length; k++) {
      var a = points[k], b = points[k + 1];
      if (b.v < a.v) continue;
      var cover = intervals.filter(function (i) { return i.state === 'running' && i.a <= a.t && i.b >= b.t; });
      if (cover.length === 1) { count += b.v - a.v; span += b.t - a.t; }
    }
    if (count <= 0 || span < 10000) return null;
    return round(count / (span / 1000) * 60, 4);
  }

  // ---------- roles ----------
  function roleFor(r, edges) {
    var ev = [], el = r.el || {};
    var typeRole = classifyRole(el.typeId);
    var labelRole = classifyRole(r.name);
    if (el.typeId) {
      ev.push({ kind: 'declared-type', elementIds: [r.id], text: typeRole !== 'machine'
        ? 'The source declares it as ' + el.typeId + ', a ' + ROLE_NAME[typeRole].toLowerCase() + ' type.'
        : 'The source declares it as ' + el.typeId + ', a general machine type that does not say which job it does.' });
    }
    if (labelRole !== 'machine') ev.push({ kind: 'label', elementIds: [r.id], text: 'Its name, "' + r.name + '", says ' + ROLE_NAME[labelRole].toLowerCase() + '.' });
    var behaviour = null;
    if (r.tookIn && r.made && r.tookIn.unit && r.made.unit) {
      if (r.tookIn.unit !== r.made.unit) {
        var u = r.made.unit.toLowerCase();
        behaviour = /pallet/.test(u) ? 'palletizer' : /case|carton|box|tray|pack/.test(u) ? 'case-packer' : null;
        ev.push({ kind: 'unit-change', elementIds: [r.tookIn.elementId, r.made.elementId],
          text: 'It takes in ' + r.tookIn.unit + ' and counts what it makes in ' + r.made.unit + ', so it groups material into a bigger unit.' });
      } else {
        ev.push({ kind: 'unit-change', elementIds: [r.tookIn.elementId, r.made.elementId],
          text: 'It takes in and makes ' + r.made.unit + ': it works on each item without changing the unit.' });
      }
    }
    var ins = edges.filter(function (e) { return e.down === r; }), outs = edges.filter(function (e) { return e.up === r; });
    if (ins.length || outs.length) {
      var parts = [];
      if (ins.length) parts.push('fed by ' + ins.map(function (e) { return e.up.name; }).join(' and '));
      if (outs.length) parts.push('feeds ' + outs.map(function (e) { return e.down.name; }).join(' and '));
      if (!ins.length) parts.push('first on the line');
      if (!outs.length) parts.push('last on the line');
      var ids = []; ins.concat(outs).forEach(function (e) { e.elementIds.forEach(function (x) { if (ids.indexOf(x) < 0) ids.push(x); }); });
      ev.push({ kind: 'flow-position', elementIds: ids,
        text: 'Its counts show it is ' + parts.join(', ') + ' (one machine\'s output count stays just ahead of the next one\'s input count).' });
    }
    var role = typeRole !== 'machine' ? typeRole : labelRole !== 'machine' ? labelRole : behaviour || 'machine';
    var conflict = behaviour && role !== behaviour ? behaviour : null;
    if (!behaviour && r.tookIn && r.made && r.tookIn.unit && r.made.unit && r.tookIn.unit !== r.made.unit && (role === 'filler' || role === 'capper' || role === 'labeler')) conflict = 'a packing step';
    return { role: role, evidence: ev, conflict: conflict };
  }

  // ---------- build ----------
  function build(tape) {
    var t0 = Date.now();
    if (!tape || typeof tape !== 'object') throw new Error('The recording is empty or unreadable.');
    var notes = [];
    var source = Object.assign({}, tape.source || {});
    var disc = discover(tape, notes);
    var allT = [];
    (tape.elements || []).forEach(function (e) { entries(e).forEach(function (r) { var t = ms(r.ts); if (isFinite(t)) allT.push(t); }); });
    var W0 = ms(source.windowStart), W1 = ms(source.windowEnd);
    if (!isFinite(W0)) W0 = allT.length ? Math.min.apply(null, allT) : Date.now();
    if (!isFinite(W1)) W1 = allT.length ? Math.max.apply(null, allT) : W0;
    if (W1 < W0) { var sw = W0; W0 = W1; W1 = sw; }
    var readAt = ms(source.readAt);
    var coverage = [];
    if (Array.isArray(source.coverage) && source.coverage.length) {
      source.coverage.forEach(function (c) {
        var a = ms(Array.isArray(c) ? c[0] : c && c.start), b = ms(Array.isArray(c) ? c[1] : c && c.end);
        if (isFinite(a) && isFinite(b)) coverage.push([Math.max(W0, a), Math.min(W1, b)]);
      });
    } else coverage.push([W0, isFinite(readAt) ? Math.min(W1, Math.max(W0, readAt)) : W1]);
    coverage = coverage.filter(function (c) { return c[1] > c[0]; }).sort(function (a, b) { return a[0] - b[0]; });
    var merged = [];
    coverage.forEach(function (c) { var l = merged[merged.length - 1]; if (l && c[0] <= l[1]) l[1] = Math.max(l[1], c[1]); else merged.push(c.slice()); });
    coverage = merged;
    var coveredMs = coverage.reduce(function (s, c) { return s + c[1] - c[0]; }, 0);
    function covered(a, b) { return coverage.some(function (c) { return c[0] <= a && c[1] >= b; }); }

    var anyHistory = (tape.elements || []).some(function (e) { return Array.isArray(e.history) && e.history.length; });
    if (!anyHistory) notes.push('This source keeps no history, so the report covers only the moment it was read: it shows what each machine is doing now, not what it made or when it stopped.');
    if (!disc.machines.length) notes.push('No machine with a production count or an execution state was found in this source.');

    var used = {};
    var rows = disc.machines.map(function (m) {
      var name = m.el.displayName || m.id;
      var r = { id: m.id, name: String(name), el: m.el, sig: m.sig, key: slug(name, used) };
      r.made = measureCounter(m.sig.processed, W0, W1, covered);
      r.tookIn = measureCounter(m.sig.consumed, W0, W1, covered);
      r.rejected = measureCounter(m.sig.defective, W0, W1, covered);
      var tl = timeline(m, W0, W1, anyHistory ? coverage : []);
      r.hasState = tl.hasState;
      r.intervals = tl.intervals;
      r.episodes = episodes(tl.intervals);
      r.runningMs = 0; r.stoppedMs = 0; r.unknownMs = 0;
      tl.intervals.forEach(function (i) { r[i.state + 'Ms'] += i.b - i.a; });
      if (!m.sig.state) notes.push(r.name + ' publishes no execution state, so when it stopped cannot be worked out.');
      else if (!tl.hasState) notes.push(r.name + ' has no readings of its execution state in this window, so when it stopped cannot be worked out.');
      if (m.sig.state && !tl.hasFlags && tl.hasState) notes.push(r.name + ' does not say when it is waiting for material or blocked, so all of its stops count as its own.');
      if (!m.sig.processed) notes.push(r.name + ' publishes no production count, so what it made is not shown.');
      else if (r.made.value === null && anyHistory) notes.push(r.name + ' has fewer than two count readings in this window, so what it made cannot be measured.');
      else if (r.made.breaks) notes.push(r.name + '\'s count restarted or had a gap ' + r.made.breaks + ' ' + plural(r.made.breaks, 'time', 'times') + '; only the counting between those points is added up.');
      [['made', 'production'], ['tookIn', 'input'], ['rejected', 'reject']].forEach(function (pair) {
        var q = r[pair[0]];
        if (q && !q.unit && q.points.length) notes.push(r.name + '\'s ' + pair[1] + ' count carries no unit, so it is shown as a plain number.');
        if (q && !q.hasHistory && anyHistory) notes.push(r.name + '\'s ' + pair[1] + ' count has no history in this source; only its current value was read.');
      });
      var odd = tl.intervals.filter(function (i) { return i.state === 'unknown' && i.why !== 'outside-read'; });
      if (odd.length) {
        var oddMs = odd.reduce(function (s, i) { return s + i.b - i.a; }, 0);
        var reasons = [];
        odd.forEach(function (i) {
          var w = i.why === 'conflicting' ? 'readings disagreed' : i.why === 'bad-quality' ? 'readings were marked bad or uncertain' : i.why === 'unrecognised-state' ? 'the state "' + i.recordedState + '" is not one the engine knows' : 'there was no state reading';
          if (reasons.indexOf(w) < 0) reasons.push(w);
        });
        notes.push(r.name + ' has ' + round(oddMs / 1000, 1) + ' seconds where ' + reasons.join(' or ') + '; that time is left out, not counted as running or stopped.');
      }
      r.rate = r.made && r.made.value !== null ? rateFrom(r.made.points, r.intervals) : null;
      var sp = m.sig.state ? statePoints(m.sig.state, function (v) { var s = scalar(v); return s === null || s === undefined ? null : String(s); }) : [];
      var lastEnd = coverage.length ? coverage[coverage.length - 1][1] : W1;
      var lp = anyHistory ? at(sp, lastEnd) : sp[sp.length - 1];
      r.state = lp && !lp.bad ? { now: lp.v, since: iso(lp.t), running: RUNNING.indexOf(lp.v) >= 0 ? true : STOPPED.indexOf(lp.v) >= 0 ? false : null }
        : { now: null, since: null, running: null };
      return r;
    });

    var edges = flowCandidates(rows);
    if (rows.length > 1 && !edges.length) notes.push('Which machine feeds which could not be worked out from the counts (too few readings, or no matching units), so waiting for material is not traced back to a machine.');

    // line order: follow the material flow; otherwise by role, then name
    var roles = {};
    rows.forEach(function (r) { roles[r.id] = roleFor(r, edges); r.role = roles[r.id].role; });
    var fallback = function (a, b) { return (ROLE_ORDER[a.role] - ROLE_ORDER[b.role]) || (a.name < b.name ? -1 : a.name > b.name ? 1 : 0); };
    var placed = [], seen = {};
    var starts = rows.filter(function (r) { return edges.some(function (e) { return e.up === r; }) && !edges.some(function (e) { return e.down === r; }); }).sort(fallback);
    starts.forEach(function (s) {
      var cur = s;
      while (cur && !seen[cur.id]) {
        seen[cur.id] = 1; placed.push(cur);
        var nxt = edges.filter(function (e) { return e.up === cur; }).map(function (e) { return e.down; }).sort(fallback)[0];
        cur = nxt;
      }
    });
    rows.filter(function (r) { return !seen[r.id]; }).sort(fallback).forEach(function (r) { placed.push(r); });
    rows = placed;
    rows.forEach(function (r, i) { r.order = i + 1; });

    var pr = prioritize(rows, edges);
    rows.forEach(function (r) {
      var c = roles[r.id].conflict;
      if (c) notes.push(r.name + '\'s name says ' + ROLE_NAME[r.role].toLowerCase() + ', but its counts behave like ' + (c === 'a packing step' ? c : 'a ' + ROLE_NAME[c].toLowerCase()) + '. The name was used; check the machine\'s setup.');
    });

    var figures = {};
    function fig(key, value, unit, elementIds, formula) { figures[key] = { value: value, unit: unit || null, elementIds: elementIds.filter(Boolean), formula: formula }; }
    var stateIds = function (r) { return [r.sig.state && r.sig.state.elementId, r.sig.starved && r.sig.starved.elementId, r.sig.blocked && r.sig.blocked.elementId]; };
    var machinesOut = rows.map(function (r) {
      var qty = function (q) { return q ? { value: q.value, unit: q.unit, elementId: q.elementId } : null; };
      ['made', 'tookIn', 'rejected'].forEach(function (k) {
        var q = r[k]; if (!q) return;
        var formula = q.value === null ? 'Not measurable: fewer than two readings in the window.'
          : q.epochs.length > 1 ? 'Sum over ' + q.epochs.length + ' unbroken runs of the counter of (last reading minus first reading): ' + q.epochs.filter(function (e) { return e.readings > 1; }).map(function (e) { return e.to + ' - ' + e.from; }).join(' + ')
          : 'Last counter reading minus first in the window: ' + q.endValue + ' - ' + q.startValue + ' (' + q.start + ' to ' + q.end + ').';
        fig(r.key + '.' + k, q.value, q.unit, [q.elementId], formula);
      });
      fig(r.key + '.runningSeconds', sec(r.runningMs), 'seconds', stateIds(r), 'Time the execution state was a running state (Execute).');
      fig(r.key + '.stoppedSeconds', sec(r.stoppedMs), 'seconds', stateIds(r), 'Time the execution state was a non-running state (held, suspended, stopped and their transitions).');
      fig(r.key + '.unknownSeconds', sec(r.unknownMs), 'seconds', stateIds(r), 'Time with no usable state reading, or outside the read.');
      fig(r.key + '.ownStoppedSeconds', sec(r.ownMs), 'seconds', stateIds(r), 'Stopped time while neither waiting for material (starved) nor blocked at discharge.');
      fig(r.key + '.causedWaitingSeconds', sec(r.causedMs), 'seconds', stateIds(r).concat(r.linked.map(function (l) { return l.ev.down.sig.starved && l.ev.down.sig.starved.elementId; })),
        'Overlap between this machine\'s own stops and the waiting-for-material stops they caused on the next machine: ' + r.linked.length + ' linked ' + plural(r.linked.length, 'stop', 'stops') + '.');
      fig(r.key + '.waitedSeconds', sec(r.waitedMs), 'seconds', stateIds(r), 'Waiting for material that followed a stop on the machine feeding it.');
      var unitRate = r.made && r.made.unit ? r.made.unit + ' per minute' : 'per minute';
      fig(r.key + '.ratePerMinute', r.rate, unitRate, [r.made && r.made.elementId, r.sig.state && r.sig.state.elementId], 'Count increase between readings that both fall inside one running stretch, divided by that time.');
      var recoverable = null;
      if (r.rate && r.stoppedMs > 0 && r.made && r.made.unit) {
        var expected = sec(r.stoppedMs) * r.rate / 60;
        recoverable = { value: expected >= 1 ? Math.floor(expected) : round(expected, 2), unit: r.made.unit };
      }
      fig(r.key + '.recoverable', recoverable ? recoverable.value : null, recoverable ? recoverable.unit : null, [r.made && r.made.elementId, r.sig.state && r.sig.state.elementId],
        'Scenario, not a forecast: stopped time multiplied by this machine\'s own running rate.');
      var stops = r.episodes.map(function (e) {
        var kindMs = [['stop', e.ownMs], ['waiting', e.starvedMs], ['blocked', e.blockedMs]].sort(function (a, b) { return b[1] - a[1]; })[0][0];
        var kind = kindMs === 'stop' && e.states.some(function (s) { return HOLDS.indexOf(s) >= 0; }) ? 'hold' : kindMs;
        var reason = null;
        if (r.sig.stopReason) { var rp = at(statePoints(r.sig.stopReason, function (v) { var s = scalar(v); return s === undefined ? null : s; }), e.a); reason = rp && !rp.bad ? rp.v : null; }
        var s = { start: iso(e.a), end: iso(e.b), seconds: sec(e.b - e.a), kind: kind, states: e.states,
          causeMachineId: e.causeMachineId || null, openAtStart: !!e.openAtStart, openAtEnd: !!e.openAtEnd,
          ownSeconds: sec(e.ownMs), waitingSeconds: sec(e.starvedMs), blockedSeconds: sec(e.blockedMs) };
        if (reason !== null) s.reason = reason;
        return s;
      });
      return {
        id: r.id, key: r.key, name: r.name, order: r.order, role: r.role, roleName: ROLE_NAME[r.role],
        roleEvidence: roles[r.id].evidence, typeId: r.el.typeId || null,
        made: qty(r.made) || { value: null, unit: null, elementId: null }, tookIn: qty(r.tookIn), rejected: qty(r.rejected),
        state: r.state, runningSeconds: sec(r.runningMs), stoppedSeconds: sec(r.stoppedMs), unknownSeconds: sec(r.unknownMs),
        stops: stops, ownStoppedSeconds: sec(r.ownMs), causedWaitingSeconds: sec(r.causedMs), waitedSeconds: sec(r.waitedMs),
        ratePerMinute: r.rate, recoverable: recoverable, advice: r.advice,
        signals: Object.keys(r.sig).reduce(function (o, k) { o[k] = r.sig[k].elementId; return o; }, {})
      };
    });
    var byId = {}; rows.forEach(function (r) { byId[r.id] = r; });
    var first = pr.priorities[0] ? byId[pr.priorities[0].machineId] : null;
    var firstCheck = null, headline;
    var winMin = minutes(W1 - W0), colMin = minutes(coveredMs);
    if (first) {
      firstCheck = { machineId: first.id, reason: first.advice, ownStoppedSeconds: sec(first.ownMs), causedWaitingSeconds: sec(first.causedMs),
        events: first.linked.map(function (l) {
          return { upstreamStop: { start: iso(l.ev.u.a), end: iso(l.ev.u.b), seconds: sec(l.ev.u.b - l.ev.u.a), states: l.ev.u.states },
            downstreamMachineId: l.ev.down.id, downstreamStop: { start: iso(l.ev.d.a), end: iso(l.ev.d.b), seconds: sec(l.ev.d.b - l.ev.d.a) },
            overlapSeconds: sec(l.ev.overlap) };
        }) };
      fig('firstCheck.score', sec(first.ownMs + first.causedMs), 'seconds', stateIds(first),
        'Own stopped time plus the waiting it caused downstream: ' + sec(first.ownMs) + ' + ' + sec(first.causedMs) + '.');
      fig('firstCheck.causedWaitingMinutes', minutes(first.causedMs), 'minutes', stateIds(first), 'Caused waiting in seconds divided by 60.');
      headline = first.advice;
    } else if (rows.length) {
      headline = !rows.some(function (r) { return r.runningMs + r.stoppedMs > 0; })
        ? 'The machines were found, but the source gave no usable state readings for this window.'
        : 'No machine recorded a stop in this window.';
    } else headline = 'No machines were found in this source.';
    fig('window.minutes', winMin, 'minutes', [], 'Window end minus window start.');
    fig('window.collectedMinutes', colMin, 'minutes', [], 'Time inside the window that the read actually covers.');
    if (coveredMs < (W1 - W0) - 1000) {
      notes.push('The read covers ' + colMin + ' of the ' + winMin + ' minutes in this window; the rest has no readings and is left out, not counted as running or stopped.');
    }
    var report = {
      schema: 'axm.line.report/1',
      source: source,
      headline: headline,
      window: { start: iso(W0), end: iso(W1), minutes: winMin, collectedMinutes: colMin },
      machines: machinesOut,
      flow: edges.map(function (e) { return { from: e.up.id, to: e.down.id, unit: e.unit, elementIds: e.elementIds, smallestGap: e.minGap, largestGap: e.maxGap, alignedReadings: e.aligned }; }),
      firstCheck: firstCheck,
      ranking: pr.priorities.map(function (p) { return p.machineId; }),
      priorities: pr.priorities,
      figures: figures,
      notes: notes,
      engine: { name: 'AXM shift report (JavaScript)', ms: 0 }
    };
    report.engine.ms = Date.now() - t0;
    return report;
  }

  return { build: build, version: '1.0.0' };
});
