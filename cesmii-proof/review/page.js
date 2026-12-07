/* The page: shows a kept run at once, rebuilds the same report from a live i3X read on request. */
(function () {
  'use strict';
  var AXM = window.AXM = window.AXM || {};
  var READ_LIMIT_MS = 20000;
  var state = { tape: null, report: null, busy: false, kept: null };

  function $(id) { return document.getElementById(id); }
  function el(tag, cls, text) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (text !== undefined && text !== null) n.textContent = String(text);
    return n;
  }
  function clear(n) { while (n.firstChild) n.removeChild(n.firstChild); return n; }
  function num(v) {
    if (v === null || v === undefined || v === '' || isNaN(Number(v))) return '–';
    var x = Number(v);
    return (Math.abs(x) >= 1000 || x % 1 === 0) ? Math.round(x).toLocaleString('en-US') : x.toLocaleString('en-US', { maximumFractionDigits: 1 });
  }
  function dur(seconds) {
    var s = Number(seconds);
    if (!isFinite(s) || s <= 0) return '0 min';
    if (s < 90) return Math.round(s) + ' s';
    var m = s / 60;
    if (m < 100) return (Math.round(m * 10) / 10) + ' min';
    return Math.floor(m / 60) + ' h ' + Math.round(m % 60) + ' min';
  }
  function clock(iso, zone) {
    var d = new Date(iso);
    if (isNaN(d)) return '';
    var o = { hour: 'numeric', minute: '2-digit' };
    if (zone) o.timeZone = zone;
    try { return d.toLocaleTimeString('en-US', o); } catch (e) { return d.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' }); }
  }
  function day(iso, zone) {
    var d = new Date(iso);
    if (isNaN(d)) return '';
    var o = { month: 'long', day: 'numeric' };
    if (zone) o.timeZone = zone;
    try { return d.toLocaleDateString('en-US', o); } catch (e) { return d.toLocaleDateString('en-US', { month: 'long', day: 'numeric' }); }
  }
  function isWaiting(kind) { return /starv|block|wait/i.test(String(kind || '')); }
  function byId(report, id) {
    var ms = report.machines || [];
    for (var i = 0; i < ms.length; i++) if (ms[i].id === id) return ms[i];
    return null;
  }
  function label(m) { return m ? (m.name || m.id || '') : ''; }
  function job(m) {
    var r = m && (m.roleName || m.role);
    return (r && !/^(unknown|machine)$/i.test(r)) ? String(r).replace(/-/g, ' ') : '';
  }
  var FIELD = { made: 'made', tookIn: 'took in', rejected: 'rejected', runningSeconds: 'running', stoppedSeconds: 'stopped',
    unknownSeconds: 'not known', ownStoppedSeconds: 'stopped on its own', causedWaitingSeconds: 'kept others waiting',
    waitedSeconds: 'waited on others', ratePerMinute: 'rate per minute', recoverable: 'could have made', score: 'own stops plus waiting caused',
    causedWaitingMinutes: 'waiting caused', minutes: 'minutes', collectedMinutes: 'minutes collected' };
  function figureName(report, key) {
    var i = key.lastIndexOf('.'), head = i < 0 ? '' : key.slice(0, i), tail = i < 0 ? key : key.slice(i + 1);
    var who = head === 'firstCheck' ? 'First check' : (head === 'window' ? 'Window' : head);
    (report.machines || []).forEach(function (m) { if (m.key === head) who = label(m); });
    return (who ? who + ', ' : '') + (FIELD[tail] || tail);
  }
  function status(text, kind) {
    var s = $('status');
    s.className = 'status' + (kind ? ' ' + kind : '');
    s.textContent = text || ' ';
  }

  /* ---- drawing ---- */

  function drawSource(report, tape, live) {
    var src = report.source || (tape && tape.source) || {};
    var w = report.window || {};
    var zone = src.timeZone;
    var text = src.label || src.serverName || src.baseUrl || 'a kept run';
    if (live) {
      text = (src.serverName || src.baseUrl || 'your server') + ', read just now';
    }
    $('source-label').textContent = text;
    var span = '';
    if (w.start && w.end) span = day(w.start, zone) + ', ' + clock(w.start, zone) + ' to ' + clock(w.end, zone);
    var reqs = (tape && tape.requests) || [];
    var ms = 0;
    for (var i = 0; i < reqs.length; i++) ms += Number(reqs[i].ms) || 0;
    var parts = [];
    if (span) parts.push('Covers ' + span + '.');
    if (reqs.length) parts.push(reqs.length + ' i3X request' + (reqs.length === 1 ? '' : 's') + (live && ms ? ', ' + (Math.round(ms / 100) / 10) + ' s' : '') + '.');
    $('trace-summary').textContent = parts.join(' ') || 'Every figure on this page is kept with the i3X elements it was read from.';
  }

  function drawFirst(report) {
    var f = report.firstCheck || {};
    var m = byId(report, f.machineId);
    var name = $('first-name'), why = $('first-why'), nums = clear($('first-nums'));
    if (!m) {
      name.textContent = 'Nothing to check';
      why.textContent = f.reason || report.headline || 'No machine stopped in this window.';
      return;
    }
    name.textContent = label(m);
    why.textContent = f.reason || report.headline || '';
    var rows = [
      ['Stopped on its own', dur(f.ownStoppedSeconds !== undefined ? f.ownStoppedSeconds : m.ownStoppedSeconds)],
      ['Kept others waiting', dur(f.causedWaitingSeconds !== undefined ? f.causedWaitingSeconds : m.causedWaitingSeconds)]
    ];
    var times = Array.isArray(f.events) ? f.events.length : f.events;
    if (times !== undefined && times !== null) rows.push(['Times it held others up', num(times)]);
    rows.forEach(function (r) {
      var d = el('div');
      d.appendChild(el('dt', null, r[0]));
      d.appendChild(el('dd', null, r[1]));
      nums.appendChild(d);
    });
  }

  function ordered(report) {
    return (report.machines || []).slice().sort(function (a, b) { return (a.order || 0) - (b.order || 0); });
  }

  function drawMachines(report) {
    var box = clear($('machines'));
    var first = (report.firstCheck || {}).machineId;
    ordered(report).forEach(function (m) {
      var c = el('div', 'm' + (m.id === first ? ' is-first' : ''));
      c.appendChild(el('div', 'id', label(m)));
      c.appendChild(el('div', 'job', job(m) || 'job not worked out'));
      var made = el('div', 'made', m.made ? num(m.made.value) : '–');
      if (m.made && m.made.unit) made.appendChild(el('span', 'unit', m.made.unit));
      c.appendChild(made);
      var ul = el('ul');
      var own = el('li', 'own'); own.appendChild(el('span', null, 'Own stops')); own.appendChild(el('b', null, dur(m.ownStoppedSeconds)));
      var wt = el('li', 'wait'); wt.appendChild(el('span', null, 'Made others wait')); wt.appendChild(el('b', null, dur(m.causedWaitingSeconds)));
      ul.appendChild(own); ul.appendChild(wt);
      if (m.state && m.state.now !== undefined && m.state.now !== null) {
        var st = el('li'); st.appendChild(el('span', null, 'At the end')); st.appendChild(el('b', null, String(m.state.now)));
        ul.appendChild(st);
      }
      c.appendChild(ul);
      box.appendChild(c);
    });
  }

  function drawTimeline(report) {
    var box = clear($('timeline'));
    var ms = ordered(report);
    var w = report.window || {};
    var t0 = Date.parse(w.start), t1 = Date.parse(w.end);
    var NS = 'http://www.w3.org/2000/svg';
    var W = 1000, left = 150, right = 12, rowH = 30, top = 8, axis = 26;
    var H = top + ms.length * rowH + axis;
    var svg = document.createElementNS(NS, 'svg');
    svg.setAttribute('viewBox', '0 0 ' + W + ' ' + H);
    svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', 'Stops per machine across the window');
    function node(name, attrs, text) {
      var n = document.createElementNS(NS, name);
      for (var k in attrs) n.setAttribute(k, attrs[k]);
      if (text !== undefined) n.textContent = text;
      svg.appendChild(n);
      return n;
    }
    var span = (isFinite(t0) && isFinite(t1) && t1 > t0) ? (t1 - t0) : 0;
    function x(t) { return left + (W - left - right) * Math.min(1, Math.max(0, (t - t0) / span)); }
    ms.forEach(function (m, i) {
      var y = top + i * rowH;
      node('text', { x: 0, y: y + 19, 'font-size': 13, fill: '#16233f', 'font-weight': 600 }, label(m));
      node('rect', { x: left, y: y + 6, width: W - left - right, height: 16, rx: 3, fill: '#e3efe7' });
      if (!span) return;
      (m.stops || []).forEach(function (s) {
        var a = Date.parse(s.start), b = Date.parse(s.end);
        if (!isFinite(a)) return;
        if (!isFinite(b)) b = a + (Number(s.seconds) || 0) * 1000;
        var x0 = x(a), x1 = Math.max(x(b), x0 + 1.5);
        var r = node('rect', { x: x0, y: y + 6, width: x1 - x0, height: 16, fill: isWaiting(s.kind) ? '#c58a12' : '#b93a2b' });
        var cause = s.causeMachineId ? byId(report, s.causeMachineId) : null;
        var tip = document.createElementNS(NS, 'title');
        tip.textContent = label(m) + ': ' + (isWaiting(s.kind) ? 'waiting' + (cause ? ' on ' + label(cause) : '') : 'stopped') + ', ' + dur(s.seconds !== undefined ? s.seconds : (b - a) / 1000) + ' from ' + clock(s.start, (report.source || {}).timeZone);
        r.appendChild(tip);
      });
    });
    if (span) {
      var ticks = 6, zone = (report.source || {}).timeZone;
      for (var i = 0; i <= ticks; i++) {
        var t = t0 + span * i / ticks, xx = x(t);
        node('line', { x1: xx, y1: top, x2: xx, y2: H - axis + 4, stroke: '#cfc8b6', 'stroke-width': 1, 'stroke-dasharray': '2 4' });
        node('text', { x: xx, y: H - 6, 'font-size': 12, fill: '#55607a', 'text-anchor': i === 0 ? 'start' : (i === ticks ? 'end' : 'middle') }, clock(new Date(t).toISOString(), zone));
      }
    } else {
      node('text', { x: left, y: H - 6, 'font-size': 12, fill: '#55607a' }, 'This source gave no history, so stops cannot be drawn.');
    }
    box.appendChild(svg);
  }

  function drawRoles(report) {
    var body = clear($('roles').tBodies[0]);
    ordered(report).forEach(function (m) {
      var tr = el('tr');
      tr.appendChild(el('td', null, label(m)));
      tr.appendChild(el('td', null, job(m) || 'not worked out'));
      var ev = (m.roleEvidence || []).map(function (e) { return e.text; }).filter(Boolean);
      tr.appendChild(el('td', 'small', ev.slice(0, 2).join(' ') || '–'));
      body.appendChild(tr);
    });
  }

  function drawFigures(report) {
    var list = clear($('figure-list'));
    var figs = report.figures || {};
    Object.keys(figs).forEach(function (key) {
      var f = figs[key] || {};
      var d = el('div');
      var isTime = /Seconds$/.test(key);
      d.appendChild(el('b', null, (f.label || figureName(report, key)) + ': ' + (isTime ? dur(f.value) : num(f.value) + (f.unit ? ' ' + f.unit : ''))));
      if (f.formula) { d.appendChild(document.createElement('br')); d.appendChild(el('span', 'small', f.formula)); }
      var ids = f.elementIds || [];
      if (ids.length) { d.appendChild(document.createElement('br')); d.appendChild(el('code', null, ids.join('  '))); }
      list.appendChild(d);
    });
    var notes = clear($('notes'));
    var said = {};
    (report.notes || []).concat((state.tape && state.tape.notes) || []).forEach(function (n) {
      if (!n || said[n]) return; said[n] = 1;
      notes.appendChild(el('li', null, n));
    });
  }

  function show(tape, live) {
    var report = AXM.report.build(tape);
    state.tape = tape; state.report = report;
    drawSource(report, tape, live);
    drawFirst(report);
    drawMachines(report);
    drawTimeline(report);
    drawRoles(report);
    drawFigures(report);
    $('read-kept').hidden = !live;
  }

  /* ---- actions ---- */

  function chosenUrl() {
    var preset = $('source-preset').value;
    return (preset || $('source-url').value || '').trim().replace(/\/+$/, '');
  }

  /* From the kit, the page is served by a small helper on this computer, which passes each request on to the address typed.
     That is how a server inside a plant (http, or one that does not allow web pages) can be read. */
  function helper() { var h = window.AXM_HELPER; return (h && h.token) ? h : null; }
  function viaHelper(url) {
    var h = helper(), m = /^(https?):\/\/([^\/]+)(\/.*)?$/i.exec(url);
    return (h && m) ? location.origin + '/to/' + h.token + '/' + m[1].toLowerCase() + '/' + m[2] + (m[3] || '') : url;
  }
  function isLocal(url) { return /^https?:\/\/(localhost|127\.0\.0\.1|\[::1\])(:|\/|$)/i.test(url); }

  function readNow() {
    if (state.busy) return;
    var url = chosenUrl();
    if (!/^https?:\/\//i.test(url)) { status('Put in an i3X address that starts with http:// or https://', 'warn'); return; }
    if (!helper() && location.protocol === 'https:' && /^http:\/\//i.test(url) && !isLocal(url)) {
      status('A browser will not let this page read an http:// address. Take the kit under "On your own line": it runs this same page on your own computer and can read that server.', 'warn');
      return;
    }
    var ctl = new AbortController();
    var began = Date.now();
    var timer = setTimeout(function () { ctl.abort(); }, READ_LIMIT_MS);
    state.busy = true; $('read-now').disabled = true;
    status('Reading the line through i3X…');
    AXM.i3x.readLine(viaHelper(url), {
      signal: ctl.signal,
      windowMinutes: 60,
      onProgress: function (p) {
        var t = p && (p.message || (p.done !== undefined && p.total ? 'request ' + p.done + ' of ' + p.total : ''));
        status('Reading the line through i3X… ' + (t || ''));
      }
    }).then(function (tape) {
      if (tape.source) tape.source.baseUrl = url;
      show(tape, true);
      var n = (tape.requests || []).length;
      status('Done. ' + n + ' request' + (n === 1 ? '' : 's') + ' in ' + (Math.round((Date.now() - began) / 100) / 10) + ' seconds. The report below is from the live server.', 'ok');
    }).catch(function (err) {
      var why = ctl.signal.aborted ? 'The server did not finish answering in 20 seconds.' : ((err && err.message) || 'The server could not be read.');
      if (!helper() && err && err.code === 'unreachable' && !/opcua\.i3x\.dev/i.test(url)) why += ' If the server is inside your plant, take the kit under "On your own line".';
      status(why + ' The kept run is still shown below.', 'warn');
    }).then(function () {
      clearTimeout(timer);
      state.busy = false; $('read-now').disabled = false;
    });
  }

  function downloadProfile() {
    if (!state.report) return;
    var xml = AXM.profile.nodeset(state.report);
    var blob = new Blob([xml], { type: 'application/xml' });
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = 'bottling-line-roles.NodeSet2.xml';
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 2000);
  }

  /* The application is laid out 1280 wide and scaled to the column. Its height follows its own content where the
     browser lets the page look inside (http, https); from a file on disk it gets a fixed height tall enough for every step. */
  var frameH = 1240, FRAME_MAX = 1650;
  function fitFrame() {
    var frame = $('app-frame'), app = $('app');
    if (!frame || !app) return;
    var scale = frame.clientWidth / 1280;
    app.style.transform = 'scale(' + scale + ')';
    app.style.height = frameH + 'px';
    frame.style.height = Math.ceil(frameH * scale + 2) + 'px';
  }
  function followApp() {
    var app = $('app'), d = null;
    try { d = app.contentDocument; if (d) void d.body.getBoundingClientRect; } catch (e) { d = null; }
    if (!d || !d.body) { frameH = FRAME_MAX; fitFrame(); return; }
    function measure() {
      var h = Math.ceil(d.body.getBoundingClientRect().height) + 2;
      h = Math.min(2400, Math.max(700, h));
      if (Math.abs(h - frameH) > 1) { frameH = h; fitFrame(); }
    }
    measure();
    try { new app.contentWindow.ResizeObserver(measure).observe(d.body); } catch (e) { /* the height stays as measured */ }
  }

  function boot() {
    var tapes = AXM.tapes || {};
    state.kept = tapes['evening-shift'] || tapes['public-line'] || null;
    if (state.kept && AXM.report) show(state.kept, false);
    else status('The report could not be loaded on this copy of the page.', 'warn');

    $('source-form').addEventListener('submit', function (e) { e.preventDefault(); readNow(); });
    $('source-preset').addEventListener('change', function () {
      var own = !this.value;
      $('source-url').hidden = !own;
      if (own) $('source-url').focus();
    });
    if (helper()) {
      $('source-preset').value = '';
      $('source-url').hidden = false;
      $('source-url').placeholder = 'http://your-server:port/v1';
      status('Running from the kit on this computer. Type the address of your i3X server and press Read the line now.');
    }
    $('read-kept').addEventListener('click', function () { if (state.kept) { show(state.kept, false); status(''); } });
    $('profile-dl').addEventListener('click', downloadProfile);

    /* Captions only where a browser is allowed to fetch them (not from a file opened off disk). */
    if (/^https?:$/.test(location.protocol)) {
      [['film-two', 'part-two.vtt'], ['film-one', 'demo.vtt']].forEach(function (p) {
        var v = $(p[0]); if (!v) return;
        var tr = document.createElement('track');
        tr.kind = 'captions'; tr.srclang = 'en'; tr.label = 'English'; tr.src = p[1];
        v.appendChild(tr);
      });
    }
    fitFrame();
    window.addEventListener('resize', fitFrame);
    var appFrame = $('app');
    if (appFrame) { appFrame.addEventListener('load', followApp); if (appFrame.contentDocument && appFrame.contentDocument.readyState === 'complete' && appFrame.contentDocument.body && appFrame.contentDocument.body.children.length) followApp(); }
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
