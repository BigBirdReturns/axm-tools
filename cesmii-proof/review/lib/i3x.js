/* i3x.js - read a bottling line from an i3X 1.0 server, in the visitor's browser.
 * No dependencies. One <script> tag works from file://; also loads in Node (require).
 * Usage: AXM.i3x.readLine(baseUrl, { signal, onProgress, windowMinutes }) -> Promise<Tape>
 * See I3X.md for what it asks the server, in what order, and its limits.
 */
(function (root, factory) {
  var api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api;
  if (root) { root.AXM = root.AXM || {}; root.AXM.i3x = api; }
}(typeof window !== 'undefined' ? window : null, function () {
  'use strict';

  var LIMITS = { maxRequests: 14, concurrency: 2, requestMs: 12000, totalMs: 20000, maxMachines: 12, slices: 7, sliceSeconds: 20 };
  var DEFAULT_WINDOW = 60;

  // ---- names that mean something to a shift report (matched on structure + name, never on ids) ----
  var NAMES = {
    produced:   ['prodprocessedcount', 'processedcount', 'prodgoodcount', 'goodcount', 'producedcount', 'goodparts'],
    rejected:   ['proddefectivecount', 'defectivecount', 'rejectcount', 'rejectedcount', 'prodrejectedcount', 'scrapcount'],
    consumed:   ['prodconsumedcount', 'consumedcount', 'inputcount'],
    blocked:    ['equipmentblocked', 'blocked'],
    starved:    ['equipmentstarved', 'starved'],
    stopReason: ['stopreason'],
    speed:      ['curmachspeed', 'currentspeed', 'speed']
  };
  var COUNT_ROLES = { produced: 1, rejected: 1, consumed: 1 };
  
  function norm(s) { return String(s == null ? '' : s).toLowerCase().replace(/[^a-z0-9]/g, ''); }

  function roleOf(node, parent) {
    var n = norm(node.displayName), p = parent ? norm(parent.displayName) : '';
    for (var r in NAMES) { var i = NAMES[r].indexOf(n); if (i >= 0) return { role: r, rank: i }; }
    if (n === 'currentstate' && p === 'executestate') return { role: 'state', rank: 0 };
    if (n === 'state') return { role: 'state', rank: 1, leafOnly: true };
    if (n === 'currentstate' && p === 'machinestate') return { role: 'state', rank: 2 };
    return null;
  }

  // ---- plain-sentence errors ----
  function fail(message, code, extra) {
    var e = new Error(message); e.code = code || 'error';
    if (extra) for (var k in extra) e[k] = extra[k];
    return e;
  }

  function cleanBase(baseUrl) {
    var b = String(baseUrl || '').trim().replace(/\/+$/, '');
    if (!/^https?:\/\/[^\s/]+/i.test(b)) throw fail('That is not a web address. It should start with http:// or https://.', 'bad-address');
    return b;
  }

  function isoSec(ms) { return new Date(ms).toISOString().replace(/\.\d+Z$/, 'Z'); }
  function num(x) { return typeof x === 'number' && isFinite(x) ? x : null; }

  // ---- value shapes: servers differ in how deep a value sits ----
  function unwrap(result) {
    if (!result || typeof result !== 'object') return { value: null, quality: null, timestamp: null };
    var v = result.value, q = result.quality, t = result.timestamp;
    if (v && typeof v === 'object' && !Array.isArray(v) && 'value' in v && 'quality' in v) { q = v.quality; t = v.timestamp || t; v = v.value; }
    return { value: v === undefined ? null : v, quality: q == null ? null : q, timestamp: t == null ? null : t };
  }
  function countOf(v) {
    if (Array.isArray(v)) v = v.length ? v[0] : null;
    if (v && typeof v === 'object') {
      var u = v.Name || (v.Unit && (v.Unit.Description || v.Unit.DisplayName)) || null;
      return { n: num(v.Count != null ? v.Count : v.count), unit: u ? String(u) : null };
    }
    return { n: num(v), unit: null };
  }
  function textOf(v) {
    if (v == null) return null;
    if (typeof v === 'object') {
      var s = v.Message || v.Text || v.text || v.Name || v.DisplayName || v.value;
      return s == null ? JSON.stringify(v).slice(0, 80) : String(s);
    }
    return String(v);
  }
  function normValue(role, raw) {
    if (COUNT_ROLES[role]) return countOf(raw).n;
    if (role === 'blocked' || role === 'starved') return typeof raw === 'boolean' ? raw : (raw == null ? null : (raw === 1 || raw === 'true'));
    if (role === 'speed') return num(raw);
    return textOf(raw);
  }

  // Keep a count series small: one point per bucket, plus the edges where it starts or stops moving.
  function thinCounts(points, bucketMs) {
    if (points.length <= 2) return points;
    var out = [points[0]], lastBucket = Math.floor(Date.parse(points[0][0]) / bucketMs);
    var prevMoving = null;
    for (var i = 1; i < points.length; i++) {
      var p = points[i], b = Math.floor(Date.parse(p[0]) / bucketMs);
      var moving = p[1] !== points[i - 1][1];
      var edge = prevMoving !== null && moving !== prevMoving;
      if (edge && out[out.length - 1] !== points[i - 1]) out.push(points[i - 1]);
      if (b !== lastBucket || edge || i === points.length - 1) { if (out[out.length - 1] !== p) out.push(p); lastBucket = b; }
      prevMoving = moving;
    }
    return out;
  }

  // ---- finding the line by structure ----
  function findLine(objects) {
    var byId = {}, kids = {}, i;
    for (i = 0; i < objects.length; i++) { byId[objects[i].elementId] = objects[i]; }
    for (i = 0; i < objects.length; i++) { var pid = objects[i].parentId; if (pid != null) (kids[pid] = kids[pid] || []).push(objects[i]); }
    var subtree = {}; // ancestor id -> role -> candidates
    for (i = 0; i < objects.length; i++) {
      var node = objects[i], r = roleOf(node, byId[node.parentId]);
      if (!r || (r.leafOnly && kids[node.elementId])) continue;
      var depth = 0, a = byId[node.parentId], cand = { node: node, rank: r.rank, order: i };
      while (a && depth < 12) {
        depth++;
        var bag = subtree[a.elementId] || (subtree[a.elementId] = {});
        (bag[r.role] = bag[r.role] || []).push({ node: node, rank: r.rank, depth: depth, order: i });
        a = byId[a.parentId];
      }
    }
    function has(id) { var b = subtree[id]; return !!(b && b.produced && b.state); }
    var machines = [];
    for (i = 0; i < objects.length; i++) {
      var o = objects[i];
      if (!has(o.elementId)) continue;
      var childHas = (kids[o.elementId] || []).some(function (c) { return has(c.elementId); });
      if (!childHas) machines.push(o);
    }
    var groups = {};
    machines.forEach(function (m) { var k = m.parentId == null ? '' : m.parentId; (groups[k] = groups[k] || []).push(m); });
    var best = null, bestScore = -1;
    Object.keys(groups).forEach(function (k) {
      var g = groups[k], line = byId[k];
      var score = Math.min(g.length, 50) * 10 + (line && /line|bottl|fill|pack/i.test(line.displayName) ? 5 : 0);
      if (score > bestScore) { bestScore = score; best = { line: line || null, machines: g }; }
    });
    if (!best) return null;
    best.byId = byId;
    best.machines = best.machines.slice(0, 400);
    best.machines.forEach(function (m, idx) {
      var bag = subtree[m.elementId], sig = {};
      for (var role in bag) {
        sig[role] = bag[role].slice().sort(function (x, y) { return x.rank - y.rank || x.depth - y.depth || x.order - y.order; })[0].node;
      }
      m._signals = sig; m._listOrder = idx;
    });
    return best;
  }

  function equipmentNumber(name) { var m = /(?:^|[^A-Za-z0-9])[A-Za-z]{1,4}-?(\d{2,5})(?:[^0-9]|$)/.exec(name || ''); return m ? +m[1] : null; }

  function orderMachines(machines, flowEdges) {
    var ids = machines.map(function (m) { return m.elementId; });
    var inSet = {}; ids.forEach(function (i) { inSet[i] = 1; });
    var edges = flowEdges.filter(function (e) { return inSet[e[0]] && inSet[e[1]] && e[0] !== e[1]; });
    if (edges.length >= machines.length - 1 && machines.length > 1) {
      var next = {}, hasIn = {};
      edges.forEach(function (e) { next[e[0]] = e[1]; hasIn[e[1]] = 1; });
      var heads = ids.filter(function (i) { return !hasIn[i]; });
      if (heads.length === 1) {
        var chain = [], cur = heads[0], seen = {};
        while (cur && !seen[cur]) { seen[cur] = 1; chain.push(cur); cur = next[cur]; }
        if (chain.length === machines.length) {
          var map = {}; machines.forEach(function (m) { map[m.elementId] = m; });
          return { list: chain.map(function (i) { return map[i]; }), basis: 'the server\'s own FlowsTo links' };
        }
      }
    }
    var nums = machines.map(function (m) { return equipmentNumber(m.displayName); });
    if (machines.length > 1 && nums.every(function (n) { return n != null; }) && new Set(nums).size === nums.length) {
      var idx = machines.map(function (m, i) { return i; }).sort(function (a, b) { return nums[a] - nums[b]; });
      return { list: idx.map(function (i) { return machines[i]; }), basis: 'the equipment numbers in the machine names' };
    }
    return { list: machines.slice(), basis: 'the order the server listed them' };
  }

  // ---- the reader ----
  function readLine(baseUrl, opts) {
    opts = opts || {};
    var base;
    try { base = cleanBase(baseUrl); } catch (e) { return Promise.reject(e); }
    var windowMinutes = Math.max(1, Math.min(1440, +opts.windowMinutes || DEFAULT_WINDOW));
    var doFetch = opts.fetch || (typeof fetch === 'function' ? fetch.bind(typeof window !== 'undefined' ? window : globalThis) : null);
    if (!doFetch) return Promise.reject(fail('This browser cannot read from a server.', 'no-fetch'));

    var requests = [], notes = [], started = Date.now();
    var master = new AbortController(), cancelled = false, overall = false, active = 0, queue = [];
    function onUserAbort() { cancelled = true; master.abort(); }
    if (opts.signal) { if (opts.signal.aborted) onUserAbort(); else opts.signal.addEventListener('abort', onUserAbort, { once: true }); }
    var totalTimer = setTimeout(function () { overall = true; master.abort(); }, LIMITS.totalMs);
    function progress(step, message, done) { if (typeof opts.onProgress === 'function') { try { opts.onProgress({ step: step, message: message, done: done, total: 5, requests: requests.length }); } catch (e) { /* a broken callback must not stop the read */ } } }

    function release() { active--; var n = queue.shift(); if (n) n(); }
    function call(method, path, body) {
      return new Promise(function (resolve, reject) {
        function go() {
          active++;
          if (cancelled) { release(); return reject(fail('Reading was cancelled.', 'cancelled')); }
          if (overall) { release(); return reject(fail('Reading took longer than ' + LIMITS.totalMs / 1000 + ' seconds, so it was stopped.', 'timeout')); }
          if (requests.length >= LIMITS.maxRequests) { release(); return reject(fail('This read would need more than ' + LIMITS.maxRequests + ' requests, so it was stopped.', 'too-many')); }
          var rec = { method: method, path: path, status: 0, ms: 0, bytes: 0 };
          requests.push(rec);
          var t0 = Date.now(), ctl = new AbortController(), timedOut = false;
          var timer = setTimeout(function () { timedOut = true; ctl.abort(); }, LIMITS.requestMs);
          function relay() { ctl.abort(); }
          master.signal.addEventListener('abort', relay, { once: true });
          var init = { method: method, signal: ctl.signal, headers: { 'Accept': 'application/json' }, cache: 'no-store' };
          if (body !== undefined) { init.headers['Content-Type'] = 'application/json'; init.body = JSON.stringify(body); }
          function done() { clearTimeout(timer); master.signal.removeEventListener('abort', relay); rec.ms = Date.now() - t0; release(); }
          doFetch(base + path, init).then(function (res) {
            rec.status = res.status;
            return res.text().then(function (text) { rec.bytes = typeof TextEncoder !== 'undefined' ? new TextEncoder().encode(text).length : text.length; return { res: res, text: text }; });
          }).then(function (r) {
            done();
            if (r.res.status === 401 || r.res.status === 403) return reject(fail('The server refused the request (it answered ' + r.res.status + '). It may need a sign-in that this page cannot give.', 'refused'));
            if (r.res.status === 404 && path === '/info') return reject(fail('That address does not look like an i3X server: it has no /info page.', 'not-i3x'));
            if (r.res.status >= 400) return reject(fail('The server could not answer that request (it answered ' + r.res.status + ').', 'http-' + r.res.status, { status: r.res.status }));
            var data; try { data = JSON.parse(r.text); } catch (e) { return reject(fail('The server answered, but not with readable i3X data.', 'not-json')); }
            resolve(data);
          }, function (err) {
            done();
            if (cancelled) return reject(fail('Reading was cancelled.', 'cancelled'));
            if (overall) return reject(fail('Reading took longer than ' + LIMITS.totalMs / 1000 + ' seconds, so it was stopped.', 'timeout'));
            if (timedOut) return reject(fail('The server took longer than ' + LIMITS.requestMs / 1000 + ' seconds to answer.', 'timeout'));
            reject(fail('The server did not answer. Check the address; the server may also be down or may not allow reading from a web page.', 'unreachable'));
          });
        }
        if (active < LIMITS.concurrency) go(); else queue.push(go);
      });
    }

    function finish() { clearTimeout(totalTimer); if (opts.signal) opts.signal.removeEventListener('abort', onUserAbort); }

    var info, line, machines, order, valueById = {}, windowStart, windowEnd, historyOK;

    var p = Promise.resolve().then(function () {
      progress('info', 'Asking the server what it is', 0);
      return call('GET', '/info');
    }).then(function (d) {
      info = d && (d.result || d) || {};
      var caps = info.capabilities || {};
      historyOK = !!(caps.query && caps.query.history);
      if (!historyOK && opts.currentOnly) notes.push('This server keeps no history, so only the present values are shown.');
      else if (!historyOK) throw fail('This server keeps no history, so it cannot say what the machines did over the last ' + windowMinutes + ' minutes.', 'no-history', { info: info });
      progress('objects', 'Reading the list of equipment', 1);
      return call('GET', '/objects');
    }).then(function (d) {
      var list = d && (d.result || d.results);
      if (!Array.isArray(list)) throw fail('The server answered, but not with a list of equipment.', 'not-i3x');
      line = findLine(list);
      if (!line) throw fail('No packaging line was found on this server: it has no machine with both a production count and a machine state.', 'no-line');
      machines = line.machines;
      if (machines.length > LIMITS.maxMachines) { notes.push('The line has ' + machines.length + ' machines; the first ' + LIMITS.maxMachines + ' were read.'); machines = machines.slice(0, LIMITS.maxMachines); }
      progress('values', 'Reading each machine\'s present values', 2);
      var ids = [];
      machines.forEach(function (m) { for (var r in m._signals) ids.push(m._signals[r].elementId); });
      var relP = call('POST', '/objects/related', { elementIds: machines.map(function (m) { return m.elementId; }), relationshipType: 'FlowsTo' })
        .then(function (rd) {
          var edges = [];
          ((rd && rd.results) || []).forEach(function (r) {
            ((r && r.result) || []).forEach(function (x) {
              var tgt = x && x.object && x.object.elementId; if (tgt) edges.push([r.elementId, tgt]);
            });
          });
          return edges;
        }, function (e) { if (e.code === 'cancelled' || e.code === 'timeout') throw e; return []; });
      var valP = call('POST', '/objects/value', { elementIds: ids, maxDepth: 1 });
      return Promise.all([relP, valP]);
    }).then(function (rv) {
      var edges = rv[0], vd = rv[1];
      ((vd && vd.results) || []).forEach(function (r) { if (r && r.success !== false && r.elementId) valueById[r.elementId] = unwrap(r.result); });
      order = orderMachines(machines, edges);
      machines = order.list;
      // The window ends at the server's own latest timestamp when its clock differs from ours.
      var latest = 0;
      for (var id in valueById) { var t = Date.parse(valueById[id].timestamp); if (t > latest) latest = t; }
      var now = Date.now();
      windowEnd = (latest && Math.abs(latest - now) > 120000) ? latest + 5000 : now;
      windowStart = windowEnd - windowMinutes * 60000;
      progress('history', 'Reading what the machines did over the last ' + windowMinutes + ' minutes', 3);
      function idsFor(roles) { var out = []; machines.forEach(function (m) { roles.forEach(function (r) { if (m._signals[r]) out.push(m._signals[r].elementId); }); }); return out; }
      function hist(ids, from, to) {
        if (!ids.length) return Promise.resolve({});
        return call('POST', '/objects/history', { elementIds: ids, startTime: isoSec(from), endTime: isoSec(to) }).then(function (hd) {
          var m = {};
          ((hd && hd.results) || []).forEach(function (r) {
            var vals = r && r.success !== false && r.result && r.result.values;
            if (r && r.elementId && Array.isArray(vals)) m[r.elementId] = vals;
          });
          return m;
        });
      }
      if (!historyOK) return [{}, edges];
      // Stops come from the quiet signals (state, starved, blocked, rejects). A server keeps those only where they
      // change, so the whole window is one small request. Counters tick every second on a busy line: the whole window
      // would be megabytes. They are read as short slices spread across the window instead, which is enough to say
      // what each machine made, at what rate, and which machine feeds which.
      var quiet = idsFor(['state', 'blocked', 'starved', 'rejected']), counters = idsFor(['produced', 'consumed']);
      var room = LIMITS.maxRequests - requests.length - 2; // one for the quiet signals, one kept back
      var slices = Math.max(2, Math.min(LIMITS.slices, room, (Date.now() - started) > 9000 ? 3 : LIMITS.slices));
      var span = windowEnd - windowStart, sliceMs = Math.min(LIMITS.sliceSeconds * 1000, Math.floor(span / slices));
      var lost = 0, jobs = [hist(quiet, windowStart, windowEnd)];
      for (var s = 0; s < slices && counters.length; s++) {
        var from = windowStart + Math.round((span - sliceMs) * s / (slices - 1));
        jobs.push(hist(counters, from, from + sliceMs).then(null, function (e) { if (cancelled || overall) throw e; lost++; return {}; }));
      }
      return Promise.all(jobs).then(function (parts) {
        var all = {};
        function add(part) { for (var id in part) all[id] = (all[id] || []).concat(part[id]); }
        parts.forEach(add);
        if (counters.length) notes.push('Counts were read at ' + (slices - lost) + ' moments across the window, not every second, to keep the read light on the server. Stops were read in full.');
        // A server that answers a slice with only the changes inside it says nothing for a counter that did not move
        // just then: ask for the whole window for any counter still short of three readings.
        var thin = counters.filter(function (id) { return (all[id] || []).length < 3; });
        if (!thin.length) return [all, edges];
        var tooFew = 'Some counts came back with too few readings, so what those machines made may not be shown.';
        if (requests.length >= LIMITS.maxRequests || LIMITS.totalMs - (Date.now() - started) < 6000) { notes.push(tooFew); return [all, edges]; }
        return hist(thin, windowStart, windowEnd).then(function (more) { add(more); return [all, edges]; },
          function (e) { if (cancelled || overall) throw e; notes.push(tooFew); return [all, edges]; });
      });
    }).then(function (h) {
      progress('tape', 'Putting the tape together', 4);
      var counts = h[0], events = counts, edges = h[1];
      var bucketMs = Math.max(10000, Math.round(windowMinutes * 60000 / 180));
      var elements = [], relationships = [];
      var lineId = line.line ? line.line.elementId : null;
      var seenHistory = 0;
      // the line's own ancestors (plant, enterprise), so names and roles can be shown
      var anc = [], up = line.line ? line.byId[line.line.parentId] : null;
      while (up && anc.length < 6) { anc.push(up); up = line.byId[up.parentId]; }
      anc.reverse().forEach(function (a) {
        elements.push({ elementId: a.elementId, displayName: a.displayName, typeId: a.typeElementId || null, parentId: a.parentId || null, unit: null, role: 'ancestor',
          current: { value: null, quality: null, timestamp: null }, history: [] });
      });
      if (line.line) elements.push({ elementId: lineId, displayName: line.line.displayName, typeId: line.line.typeElementId || null, parentId: line.line.parentId || null, unit: null, role: 'line',
        current: { value: null, quality: null, timestamp: null }, history: [] });
      machines.forEach(function (m, idx) {
        elements.push({ elementId: m.elementId, displayName: m.displayName, typeId: m.typeElementId || null, parentId: m.parentId || null, unit: null, role: 'machine', order: idx,
          current: { value: null, quality: null, timestamp: null }, history: [] });
        relationships.push({ subject: m.elementId, predicate: 'HasParent', object: lineId });
        // the nodes between the machine and its signals (Admin, Status, the state machine...), so the tree is unbroken
        var between = [], seenB = {};
        for (var r0 in m._signals) {
          var chain = [], up2 = line.byId[m._signals[r0].parentId];
          while (up2 && up2.elementId !== m.elementId && chain.length < 12) { chain.push(up2); up2 = line.byId[up2.parentId]; }
          chain.reverse().forEach(function (c) { if (!seenB[c.elementId]) { seenB[c.elementId] = 1; between.push(c); } });
        }
        between.forEach(function (c) {
          elements.push({ elementId: c.elementId, displayName: c.displayName, typeId: c.typeElementId || null, parentId: c.parentId || null, unit: null, role: 'node',
            current: { value: null, quality: null, timestamp: null }, history: [] });
        });
        for (var role in m._signals) {
          var n = m._signals[role], cur = valueById[n.elementId] || { value: null, quality: null, timestamp: null };
          var unit = null, curVal;
          if (COUNT_ROLES[role]) { var c = countOf(cur.value); curVal = c.n; unit = c.unit; } else curVal = normValue(role, cur.value);
          var raw = (counts[n.elementId] || events[n.elementId] || []);
          var hist = [];
          for (var i = 0; i < raw.length; i++) {
            var hv = unwrap(raw[i]);
            if (COUNT_ROLES[role]) { var hc = countOf(hv.value); if (hc.n == null) continue; if (!unit && hc.unit) unit = hc.unit; hist.push([hv.timestamp, hc.n, hv.quality]); }
            else hist.push([hv.timestamp, normValue(role, hv.value), hv.quality]);
          }
          hist.sort(function (x, y) { return Date.parse(x[0]) - Date.parse(y[0]); });
          var synth = false;
          if (!hist.some(function (pt) { return pt[1] != null; }) &&
              cur.value != null && cur.timestamp && Date.parse(cur.timestamp) <= windowStart) {
            // the server said "no change in this slice": the value it holds now was set before the window and held throughout
            hist = [[cur.timestamp, curVal, cur.quality || 'Good']]; synth = true;
          }
          else if (COUNT_ROLES[role]) { if (hist.length > 600) hist = thinCounts(hist, bucketMs); }
          else {
            // state, flags and stop reason are sampled every second on some servers: keep only where the value changes
            hist = hist.filter(function (pt, k) { return k === 0 || pt[1] !== hist[k - 1][1]; });
            if (hist.length > 2000) hist = hist.slice(hist.length - 2000);
          }
          if (!synth) seenHistory += hist.length;
          elements.push({ elementId: n.elementId, displayName: n.displayName, typeId: n.typeElementId || null, parentId: n.parentId || null, unit: unit, signal: role, machineId: m.elementId,
            current: { value: curVal, quality: cur.quality, timestamp: cur.timestamp }, history: hist });
        }
        var missing = ['produced', 'state', 'blocked', 'starved', 'stopReason', 'rejected', 'consumed'].filter(function (r) { return !m._signals[r]; });
        if (missing.length) notes.push(m.displayName + ' has no ' + missing.join(', ') + ' on this server.');
      });
      edges.forEach(function (e) { relationships.push({ subject: e[0], predicate: 'FlowsTo', object: e[1] }); });
      if (historyOK && !seenHistory) throw fail('The server kept no records for the last ' + windowMinutes + ' minutes, so there is nothing to report on.', 'no-history', { info: info });
      var plant = line.line && line.line.displayName;
      var when = new Date().toISOString().replace(/\.\d+Z$/, 'Z');
      var tape = {
        schema: 'axm.i3x.tape/1',
        source: {
          baseUrl: base, serverName: info.serverName || null, specVersion: info.specVersion || null, serverVersion: info.serverVersion || null,
          readAt: new Date().toISOString(), windowStart: isoSec(windowStart), windowEnd: isoSec(windowEnd),
          windowMinutes: windowMinutes, orderedBy: order.basis, coverage: [[isoSec(windowStart), isoSec(windowEnd)]],
          label: 'Live read of ' + (plant || 'the line') + ' from ' + (info.serverName || base) + ': the last ' + windowMinutes + ' minutes, read ' + when.replace('T', ' ').replace('Z', ' UTC') + '.'
        },
        elements: elements, relationships: relationships, requests: requests, notes: notes
      };
      progress('done', 'Done', 5);
      finish();
      return tape;
    });
    return p.catch(function (e) { finish(); e.requests = requests; throw e; });
  }

  return { readLine: readLine, limits: LIMITS, version: '1.1.0', _internals: { findLine: findLine, thinCounts: thinCounts, orderMachines: orderMachines } };
}));
