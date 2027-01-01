/* Map atlas and quiz. Data: window.ATLAS.india / .world (assets/atlas-india.js, assets/atlas-world.js, written by build.py
   from data/atlas). An item is [id, name, Hindi name, x, y, fact, Hindi fact, path or nothing, small area 1/0 or points of a line].
   What the reader knows is kept in localStorage: upsc-atlas = {id: 1 right / 0 wrong the last time}. */
(function () {
  'use strict';
  var $ = function (q) { return document.querySelector(q); };
  function g(k) { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } }
  function s(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  function L() { return (window.SITE_LANG && window.SITE_LANG()) || 'both'; }
  function esc(x) { return String(x == null ? '' : x).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function tx(en, hi, block) {
    var l = L();
    if (l === 'hi') return esc(hi);
    if (l === 'en') return esc(en);
    return esc(en) + (block ? '<span class="hi-in" style="display:block;font-size:.92em">' + esc(hi) + '</span>' : ' <span class="hi-in">/ ' + esc(hi) + '</span>');
  }
  function shuffle(a) { for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)), t = a[i]; a[i] = a[j]; a[j] = t; } return a; }
  var MODES = [['learn', 'Learn', 'सीखें'], ['find', 'Find it', 'ढूँढें'], ['name', 'Name it', 'नाम बताएँ']];

  var O = g('upsc-atlas-view') || {}, KNOW = g('upsc-atlas') || {};
  if (O.map !== 'world') O.map = 'india';
  if (!MODES.some(function (m) { return m[0] === O.mode; })) O.mode = 'learn';
  if ([10, 20, 0].indexOf(O.n) < 0) O.n = 10;
  if (O.names == null) O.names = true;
  O.layer = O.layer || {};
  var h = location.hash.slice(1).split('/');        // atlas.html#world/strait/find
  if (h[0] === 'india' || h[0] === 'world') { O.map = h[0]; if (h[1]) O.layer[h[0]] = h[1]; if (h[2]) O.mode = h[2]; }

  var M, LAY, svg, box, V, K = 1, sel = null, R = null, busy = 0;
  function save() { s('upsc-atlas-view', { map: O.map, layer: O.layer, mode: O.mode, n: O.n, names: O.names }); }

  /* ---- loading and drawing the map ---- */
  function load() {
    window.ATLAS = window.ATLAS || {};
    if (window.ATLAS[O.map]) return open();
    $('#at-note').hidden = false;
    var e = document.createElement('script'), want = O.map;
    e.src = 'assets/atlas-' + want + '.js';
    e.onload = function () { if (O.map === want) open(); };
    e.onerror = function () { $('#at-note').textContent = L() === 'hi' ? 'मानचित्र लोड नहीं हुआ। पृष्ठ फिर से खोलें।' : 'The map did not load. Open the page again.'; };
    document.head.appendChild(e);
  }
  function open() {
    $('#at-note').hidden = true;
    M = window.ATLAS[O.map];
    LAY = M.layers.filter(function (x) { return x.k === O.layer[O.map]; })[0] || M.layers[0];
    O.layer[O.map] = LAY.k; save();
    var o = '<defs><marker id="m-aw" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="3.2" markerHeight="3.2" orient="auto"><path d="M0 0L10 5L0 10z" class="m-aw"/></marker><marker id="m-ac" viewBox="0 0 10 10" refX="6" refY="5" markerWidth="3.2" markerHeight="3.2" orient="auto"><path d="M0 0L10 5L0 10z" class="m-ac"/></marker></defs><rect class="m-sea" x="' + (-M.w) + '" y="' + (-M.h) + '" width="' + M.w * 3 + '" height="' + M.h * 3 + '"/><path class="m-near" d="' + M.near + '"/><g id="m-areas">';
    M.layers.forEach(function (l) { if (l.type === 'area') l.items.forEach(function (x) { o += '<path class="m-ar" data-id="' + x[0] + '" d="' + x[7] + '"/>'; }); });
    o += '</g><path class="m-lake" d="' + M.lakes + '"/>';
    var rv = M.rivers || ''; M.layers.forEach(function (l) { if (l.type === 'line' && !l.cur) l.items.forEach(function (x) { rv += x[7]; }); });
    o += '<path class="m-river" d="' + rv + '"/>';
    M.lines.forEach(function (x) { o += '<path class="m-line" d="' + x[0] + '"/>'; });
    o += '<g id="m-lt"></g><g id="m-marks"></g><g id="m-labels"></g>';
    svg.innerHTML = o;
    svg.setAttribute('aria-label', O.map === 'india' ? 'Map of India' : 'Map of the world');
    R = null; sel = null; fit(); chrome(); start();
  }
  function size() { box = svg.getBoundingClientRect(); }
  function fit() {
    // the whole world is wide and low: do not leave empty sea above and below it
    // rivers of one continent open on that continent, like the layers of countries
    var riv = O.map === 'world' && LAY.type === 'line' && !LAY.cur, wide = O.map === 'world' && LAY.type !== 'area' && !riv;
    svg.style.height = wide ? Math.max(300, Math.round(svg.parentNode.clientWidth * M.h / M.w)) + 'px' : '';
    size();
    var a = box.width / box.height, x0 = 0, y0 = 0, x1 = M.w, y1 = M.h, p;
    if (LAY.type === 'area' && O.map === 'world') {
      x0 = Math.min.apply(null, LAY.items.map(function (i) { return i[3]; })); x1 = Math.max.apply(null, LAY.items.map(function (i) { return i[3]; }));
      y0 = Math.min.apply(null, LAY.items.map(function (i) { return i[4]; })); y1 = Math.max.apply(null, LAY.items.map(function (i) { return i[4]; }));
      p = Math.max(x1 - x0, y1 - y0) * .12; x0 -= p; x1 += p; y0 -= p; y1 += p;
    }
    if (riv) {
      var xs = [], ys = [];
      LAY.items.forEach(function (i) { for (var k = 0; k < i[8].length; k += 2) { xs.push(i[8][k]); ys.push(i[8][k + 1]); } });
      x0 = Math.min.apply(null, xs); x1 = Math.max.apply(null, xs); y0 = Math.min.apply(null, ys); y1 = Math.max.apply(null, ys);
      p = Math.max(x1 - x0, y1 - y0) * .06; x0 -= p; x1 += p; y0 -= p; y1 += p;
    }
    var w = Math.max(x1 - x0, (y1 - y0) * a);
    V = { x: (x0 + x1 - w) / 2, y: (y0 + y1 - w / a) / 2, w: w }; V.full = w; view();
  }
  function wmax() { return Math.max(M.w, M.h * box.width / box.height); }
  function view() {
    var a = box.width / box.height, hh;
    V.w = Math.min(wmax(), Math.max(M.w / 40, V.w)); hh = V.w / a;
    V.x = Math.max(-V.w * .5, Math.min(M.w - V.w * .5, V.x)); V.y = Math.max(-hh * .5, Math.min(M.h - hh * .5, V.y));
    svg.setAttribute('viewBox', [V.x, V.y, V.w, hh].map(Math.round).join(' '));
    K = V.w / box.width;
    svg.style.touchAction = V.w < V.full * .98 ? 'none' : 'pan-y';
    if (!busy) { busy = 1; requestAnimationFrame(function () { busy = 0; marks(); }); }
  }
  function zoom(f, cx, cy) {
    var a = box.width / box.height;
    if (cx == null) { cx = V.x + V.w / 2; cy = V.y + V.w / a / 2; }
    var w = Math.min(wmax(), Math.max(M.w / 40, V.w * f)), t = w / V.w;
    V.x = cx - (cx - V.x) * t; V.y = cy - (cy - V.y) * t; V.w = w; view();
  }
  function go(it, w) { var a = box.width / box.height; V.w = Math.min(V.w, w); V.x = it[3] - V.w / 2; V.y = it[4] - V.w / a / 2; view(); }
  function unit(e) { return [V.x + (e.clientX - box.left) * K, V.y + (e.clientY - box.top) * K]; }

  /* ---- marks: always the same size on the screen ---- */
  function cls(it) {
    if (R && R.done) return it === R.q ? (R.ok ? 'ok' : 'hl') : it === R.tap ? 'bad' : 'dim';
    if (R && O.mode === 'name') return it === R.q ? 'hl' : 'dim';
    return it === sel ? 'hl' : '';
  }
  function nameOf(it) { return L() === 'hi' ? it[2] : it[1]; }
  function marks() {
    if (!M) return;
    var o = '', lb = '', put = [], fs = 12.5 * K, asking = R && !R.done, list = LAY.items;
    svg.querySelectorAll('.m-ar').forEach(function (p) { p.removeAttribute('data-c'); });
    if (LAY.type === 'area') {
      list.forEach(function (it) { var c = cls(it); if (c && c !== 'dim') { var p = svg.querySelector('.m-ar[data-id="' + it[0] + '"]'); if (p) p.setAttribute('data-c', c); } });
    } else if (LAY.type === 'line') {
      var cu = function (it) { return it[9] ? ' cur ' + (it[9] === 'w' ? 'warm' : 'cold') : ''; }, ar = function (it) { return it[9] ? ' marker-end="url(#m-a' + it[9] + ')"' : ''; };
      list.forEach(function (it) { var c = cls(it); o += '<path class="k-line' + cu(it) + ' ' + c + '" stroke-width="' + 3 * K + '"' + ar(it) + ' d="' + it[7] + '"/>'; });
      list.forEach(function (it) { var c = cls(it); if (c && c !== 'dim') o += '<path class="k-line case" stroke-width="' + 8 * K + '" d="' + it[7] + '"/><path class="k-line' + cu(it) + ' ' + c + '" stroke-width="' + 5 * K + '" d="' + it[7] + '"/>'; });
    }
    var dots = list.filter(function (it) { return LAY.type === 'dot' || (LAY.type === 'area' && (it[8] || (cls(it) && cls(it) !== 'dim' && it[8]))); });
    if (O.mode === 'name' && asking) dots = dots.filter(function (it) { return it === R.q; });
    dots.sort(function (a, b) { return rank(a) - rank(b); }).forEach(function (it) {
      var c = cls(it), big = c && c !== 'dim';
      o += '<circle class="k-dot ' + c + '" cx="' + it[3] + '" cy="' + it[4] + '" r="' + (big ? 8.5 : LAY.type === 'area' ? 4 : 5.5) * K + '" stroke-width="' + 1.6 * K + '"/>';
      put.push([it[3] - 5 * K, it[4] - 5 * K, it[3] + 5 * K, it[4] + 5 * K, it]);
    });
    // names: first the ones that matter now, then every other name that finds room
    var want = R ? (R.done && R.q ? [R.q].concat(R.tap && R.tap !== R.q ? [R.tap] : []) : []) : sel ? [sel] : [];
    if (!R && O.names) want = want.concat(list.filter(function (x) { return x !== sel && !(LAY.type === 'area' && x[8]); }), list.filter(function (x) { return x !== sel && LAY.type === 'area' && x[8]; }));
    want.forEach(function (it) {
      if (it[3] < V.x || it[3] > V.x + V.w || it[4] < V.y || it[4] > V.y + V.w * box.height / box.width) return;
      var n = nameOf(it).replace(/ \(.*\)$/, ''), w = n.length * fs * (L() === 'hi' ? .5 : .54), must = it === sel || R, d = LAY.type === 'dot' ? 9 * K : 0, i, b, ok = 0;
      var spots = LAY.type === 'dot' ? [[it[3] + d, it[4] + fs * .35, 'start'], [it[3] - d, it[4] + fs * .35, 'end'], [it[3], it[4] - d, 'middle'], [it[3], it[4] + d + fs * .8, 'middle']] : [[it[3], it[4] + fs * .35 + (LAY.type === 'line' || it[8] ? -8 * K : 0), 'middle']];
      for (i = 0; i < spots.length && !ok; i++) {
        var q = spots[i], x = q[2] === 'start' ? q[0] : q[2] === 'end' ? q[0] - w : q[0] - w / 2;
        b = [x, q[1] - fs * .85, x + w, q[1] + fs * .3];
        ok = !put.some(function (r) { return r[4] !== it && b[0] < r[2] && b[2] > r[0] && b[1] < r[3] && b[3] > r[1]; }) ? q : 0;
      }
      if (!ok && must) ok = spots[0];
      if (ok) { put.push(b); lb += '<text x="' + ok[0] + '" y="' + ok[1] + '" text-anchor="' + ok[2] + '" font-size="' + (must ? 1.12 : 1) * fs + '" stroke-width="' + 3.2 * K + '"' + (must ? ' class="b"' : '') + '>' + esc(n) + '</text>'; }
    });
    $('#m-marks').innerHTML = o; $('#m-labels').innerHTML = lb;
    $('#m-lt').innerHTML = M.lines.map(function (x) { return '<text class="lt" x="' + Math.max(x[3], x[0].charAt(1) === '0' ? V.x + 8 * K : x[3] + 5 * K) + '" y="' + (x[0].charAt(1) === '0' ? x[4] - 4 * K : Math.min(x[4], V.y + V.w * box.height / box.width - 8 * K)) + '" font-size="' + 10.5 * K + '">' + esc(L() === 'hi' ? x[2] : x[1]) + '</text>'; }).join('');
  }
  function rank(it) { var c = cls(it); return c === 'dim' ? 0 : c ? 2 : 1; }

  /* ---- taps ---- */
  function near(p, max) {          // the river nearest to the tap
    var best = null, bd = max * K;
    LAY.items.forEach(function (it) {
      for (var d = 1e9, i = 0, q = it[8]; i < q.length; i += 2) d = Math.min(d, Math.hypot(q[i] - p[0], q[i + 1] - p[1]));
      if (d < bd) { bd = d; best = it; }
    });
    return best;
  }
  function byId(id) { return LAY.items.filter(function (x) { return x[0] === id; })[0] || null; }
  function under(e, p, max) {     // everything a finger at this point could mean, the best guess first
    if (LAY.type === 'line') { var n = near(p, 26); return n ? [n] : []; }
    var a = [], t, h = null;
    LAY.items.forEach(function (it) { if (LAY.type === 'area' && !it[8]) return; var d = Math.hypot(it[3] - p[0], it[4] - p[1]) / K; if (d < max) a.push([d, it]); });
    a.sort(function (x, y) { return x[0] - y[0]; });
    if (LAY.type === 'dot') return a.filter(function (x) { return x[0] - a[0][0] < 14 && x[0] < 24 || x === a[0]; }).map(function (x) { return x[1]; });
    t = document.elementFromPoint(e.clientX, e.clientY); h = t && t.getAttribute && byId(t.getAttribute('data-id'));
    a = a.filter(function (x) { return x[0] < 13 || !h; }).map(function (x) { return x[1]; }).filter(function (x) { return x !== h; });
    return h ? [h].concat(a) : a;
  }
  function tap(e) {
    var p = unit(e), u = under(e, p, 26), it = u[0] || null;
    if (R && O.mode === 'find' && !R.done) {
      if (u.length > 1 && V.w > M.w / 39) { zoom(.38, p[0], p[1]); hint(); return; }   // too close together to tell: zoom in and ask again
      if (it) answer(it); return;
    }
    if (R) return;
    if (LAY.type === 'area' && u[1] && Math.hypot(u[1][3] - p[0], u[1][4] - p[1]) < 7 * K) it = u[1];
    sel = it; panel(); marks();
  }
  function wire() {
    var P = {}, n = 0, moved = 0, st, d0;
    svg.addEventListener('pointerdown', function (e) { size(); if (!P[e.pointerId]) n++; P[e.pointerId] = [e.clientX, e.clientY]; moved = n > 1 ? 1 : 0; st = [e.clientX, e.clientY]; d0 = 0; });
    svg.addEventListener('pointermove', function (e) {
      if (!P[e.pointerId]) return;
      var old = P[e.pointerId], ids = Object.keys(P); P[e.pointerId] = [e.clientX, e.clientY];
      if (n === 1) {
        if (!moved && Math.hypot(e.clientX - st[0], e.clientY - st[1]) < 8) { P[e.pointerId] = old; return; }
        if (!moved) { moved = 1; try { svg.setPointerCapture(e.pointerId); } catch (x) {} }
        V.x -= (e.clientX - old[0]) * K; V.y -= (e.clientY - old[1]) * K; view();
      } else if (n === 2) {
        var a = P[ids[0]], b = P[ids[1]], d = Math.hypot(a[0] - b[0], a[1] - b[1]);
        if (d0) { var c = unit({ clientX: (a[0] + b[0]) / 2, clientY: (a[1] + b[1]) / 2 }); zoom(d0 / d, c[0], c[1]); }
        d0 = d; moved = 1;
      }
    });
    function up(e) { if (!P[e.pointerId]) return; delete P[e.pointerId]; n = Math.max(0, n - 1); d0 = 0; if (e.type === 'pointerup' && !moved && !n) tap(e); if (!n) moved = 0; }
    svg.addEventListener('pointerup', up); svg.addEventListener('pointercancel', up); svg.addEventListener('pointerleave', function (e) { if (e.pointerType === 'mouse') up(e); });
    svg.addEventListener('wheel', function (e) { if (!e.ctrlKey && !e.metaKey) return; e.preventDefault(); size(); var c = unit(e); zoom(e.deltaY > 0 ? 1.18 : .85, c[0], c[1]); }, { passive: false });
    svg.addEventListener('dblclick', function (e) { e.preventDefault(); if (R) return; size(); var c = unit(e); zoom(.5, c[0], c[1]); });
    $('#z-in').onclick = function () { size(); zoom(.6); }; $('#z-out').onclick = function () { size(); zoom(1.67); }; $('#z-all').onclick = function () { fit(); };
    window.addEventListener('resize', function () { if (!M) return; var c = [V.x + V.w / 2, V.y + V.w * box.height / box.width / 2]; size(); V.x = c[0] - V.w / 2; V.y = c[1] - V.w * box.height / box.width / 2; view(); });
    document.addEventListener('keydown', function (e) {
      if (/INPUT|SELECT|TEXTAREA/.test(e.target.tagName) || e.ctrlKey || e.metaKey || e.altKey) return;
      if (R && !R.done && O.mode === 'name' && e.key >= '1' && e.key <= '4') { var b = document.querySelectorAll('#at-panel [data-opt]')[e.key - 1]; if (b) b.click(); }
    });
  }

  /* ---- a round of questions ---- */
  function know(items) { return items.filter(function (x) { return KNOW[x[0]] === 1; }).length; }
  function start(only) {
    sel = null;
    if (O.mode === 'learn') { R = null; panel(); list(); marks(); return; }
    var pool = only || LAY.items, by = [[], [], []];
    pool.forEach(function (x) { by[KNOW[x[0]] === 0 ? 0 : KNOW[x[0]] == null ? 1 : 2].push(x); });
    var q = shuffle(by[0]).concat(shuffle(by[1]), shuffle(by[2]));
    if (O.n && !only) q = q.slice(0, O.n);
    R = { all: shuffle(q), i: 0, right: 0, miss: [] };
    list(); ask();
  }
  function ask() {
    R.q = R.all[R.i]; R.done = 0; R.tap = null; R.ok = 0;
    if (O.mode === 'name') {
      var o = LAY.items.filter(function (x) { return x !== R.q; }).sort(function (a, b) { return Math.hypot(a[3] - R.q[3], a[4] - R.q[4]) - Math.hypot(b[3] - R.q[3], b[4] - R.q[4]); });
      var c = shuffle(o.slice(0, 6)).slice(0, 2), r = shuffle(o.slice(6)).slice(0, 1);
      R.opt = shuffle([R.q].concat(c, r.length ? r : o.slice(2, 3)));
      if (V.w > M.w / 2.4 || !inside(R.q)) { fit(); go(R.q, LAY.type === 'line' ? V.full * .75 : M.w / (O.map === 'world' ? 3.4 : 2)); }
    } else if (V.w < V.full * .98) { fit(); }
    panel(); marks();
  }
  function inside(it) { var hh = V.w * box.height / box.width; return it[3] > V.x + V.w * .1 && it[3] < V.x + V.w * .9 && it[4] > V.y + hh * .1 && it[4] < V.y + hh * .9; }
  function answer(it) {
    $('#at-hint').hidden = true;
    R.done = 1; R.tap = it; R.ok = it === R.q;            // it is null after "Show me"
    if (R.ok) R.right++; else R.miss.push(R.q);
    KNOW[R.q[0]] = R.ok ? 1 : 0; s('upsc-atlas', KNOW);
    if (!inside(R.q)) { fit(); }
    panel(); marks(); chips();
    var b = $('#at-next'); if (b) b.focus({ preventScroll: true });
  }
  function fact(it) { return '<p class="at-fact">' + tx(it[5], it[6], 1) + '</p>'; }
  function panel() {
    var p = $('#at-panel'), o = '';
    if (!R) {
      if (sel) o = '<h2>' + tx(sel[1], sel[2], 1) + '</h2>' + fact(sel) + '<p class="small muted">' + (KNOW[sel[0]] === 1 ? '✓ ' + tx('You got this right the last time.', 'पिछली बार आपका उत्तर सही था।') : KNOW[sel[0]] === 0 ? '✗ ' + tx('You missed this the last time.', 'पिछली बार आप इसमें चूके थे।') : '') + '</p>';
      else o = '<h2>' + tx(LAY.en, LAY.hi, 1) + '</h2><p>' + (LAY.cur ? tx('Red lines are warm currents and blue lines cold ones; the arrow shows where the water goes. Tap a line to read about it.', 'लाल रेखाएँ गर्म धाराएँ हैं और नीली ठंडी; तीर बताता है कि पानी किधर जाता है। पढ़ने के लिए किसी रेखा पर टैप करें।', 1) : LAY.type === 'line' ? tx('Tap a river to read about it.', 'किसी नदी पर टैप करें और उसके बारे में पढ़ें।', 1) : LAY.type === 'area' ? tx('Tap an area to see what it touches: neighbours, coast and lines of latitude.', 'किसी क्षेत्र पर टैप करें और देखें कि वह किनसे सटा है: पड़ोसी, तट और अक्षांश रेखाएँ।', 1) : tx('Tap a dot to read about the place. Zoom in and more names appear.', 'किसी बिंदु पर टैप करें और उस स्थान के बारे में पढ़ें। बड़ा करने पर और नाम दिखेंगे।', 1)) + '</p>' +
        '<label class="at-ck"><input type="checkbox" id="at-names"' + (O.names ? ' checked' : '') + '><span>' + tx('Show names on the map', 'मानचित्र पर नाम दिखाएँ', 1) + '</span></label>' +
        '<p><button class="btn pri" data-m="find">' + tx('Test yourself', 'स्वयं को जाँचें') + '</button></p>';
    } else if (R.i >= R.all.length) {
      o = '<h2>' + R.right + ' / ' + R.all.length + '</h2><p>' + (R.miss.length ? tx('Look at these again:', 'इन्हें फिर देखें:') : tx('Every one right.', 'सभी सही।')) + '</p>' +
        (R.miss.length ? '<ul class="at-miss">' + R.miss.map(function (x) { return '<li><b>' + tx(x[1], x[2]) + '</b><br><span class="small">' + tx(x[5], x[6], 1) + '</span></li>'; }).join('') + '</ul>' : '') +
        '<div class="row">' + (R.miss.length ? '<button class="btn pri" id="at-miss">' + tx('Only the ones I missed', 'केवल छूटे हुए') + '</button>' : '') + '<button class="btn' + (R.miss.length ? '' : ' pri') + '" id="at-again">' + tx('Another round', 'एक और दौर') + '</button></div>';
    } else {
      o = '<p class="small muted at-n">' + (R.i + 1) + ' / ' + R.all.length + ' · ' + tx('right', 'सही') + ' ' + R.right + '</p>';
      if (O.mode === 'find') o += '<h2><span class="small muted">' + tx('Tap on the map:', 'मानचित्र पर टैप करें:') + '</span><br>' + tx(R.q[1], R.q[2], 1) + '</h2>';
      else if (!R.done) o += '<h2>' + tx('Which place is marked?', 'कौन-सा स्थान चिह्नित है?', 1) + '</h2><div class="at-opts">' + R.opt.map(function (x, i) { return '<button class="btn" data-opt="' + i + '">' + tx(x[1], x[2], 1) + '</button>'; }).join('') + '</div>';
      else o += '<h2>' + tx(R.q[1], R.q[2], 1) + '</h2>';
      if (R.done) o += '<p class="at-res ' + (R.ok ? 'ok' : 'bad') + '" role="status">' + (R.ok ? '✓ ' + tx('Right', 'सही') : '✗ ' + (!R.tap ? tx('It is marked in yellow.', 'यह पीले रंग में है।', 1) : O.mode === 'find' ? tx('You tapped ' + R.tap[1] + '. The right place is marked in yellow.', 'आपने ' + R.tap[2] + ' पर टैप किया। सही स्थान पीले रंग में है।', 1) : tx('You chose ' + R.tap[1] + '.', 'आपने ' + R.tap[2] + ' चुना।', 1))) + '</p>' + fact(R.q) +
        '<button class="btn pri" id="at-next">' + (R.i + 1 < R.all.length ? tx('Next', 'आगे') : tx('See the result', 'परिणाम देखें')) + '</button>';
      else if (O.mode === 'find') o += '<button class="btn" id="at-skip">' + tx('Show me', 'दिखाएँ') + '</button>';
    }
    p.innerHTML = o; ban();
  }
  function hint() {              // laid over the map, so that nothing moves under the finger
    var h = $('#at-hint'); h.innerHTML = tx('Several places are close together here. Tap again.', 'यहाँ कई स्थान पास-पास हैं। फिर से टैप करें।', 1); h.hidden = false;
    clearTimeout(hint.t); hint.t = setTimeout(function () { h.hidden = true; }, 2600);
  }
  function ban() {               // the question on the map itself, so that a phone needs no scrolling
    var b = $('#at-ask');
    if (!R || R.i >= R.all.length) { b.innerHTML = '<span><b>' + tx(LAY.en, LAY.hi) + '</b></span>'; return; }
    if (O.mode === 'name' && !R.done) { b.innerHTML = '<span><b>' + tx('Which place is marked?', 'कौन-सा स्थान चिह्नित है?') + '</b></span>'; return; }
    b.innerHTML = '<span>' + (R.done ? '<b class="at-res ' + (R.ok ? 'ok">✓' : 'bad">✗') + '</b> ' : '<span class="muted">' + (L() === 'hi' ? 'टैप करें:' : 'Tap:') + '</span> ') + '<b>' + tx(R.q[1], R.q[2]) + '</b>' + '</span>' + (R.done ? '<button class="btn pri" data-next="1">' + tx('Next', 'आगे') + '</button>' : '');
  }
  document.addEventListener('click', function (e) {
    var b = e.target.closest && e.target.closest('button,[data-item]'); if (!b) return;
    if (b.id === 'at-next' || b.hasAttribute('data-next')) { R.i++; if (R.i < R.all.length) ask(); else { panel(); R.done = 1; R.q = R.tap = null; marks(); chips(); } }
    else if (b.id === 'at-skip') answer(null);
    else if (b.id === 'at-again') start();
    else if (b.id === 'at-miss') start(R.miss.slice());
    else if (b.hasAttribute('data-opt')) answer(R.opt[+b.getAttribute('data-opt')]);
    else if (b.hasAttribute('data-map')) { if (O.map !== b.getAttribute('data-map')) { O.map = b.getAttribute('data-map'); save(); load(); } }
    else if (b.hasAttribute('data-layer')) { LAY = M.layers.filter(function (l) { return l.k === b.getAttribute('data-layer'); })[0]; O.layer[O.map] = LAY.k; save(); R = null; fit(); chrome(); start(); }
    else if (b.hasAttribute('data-m')) { O.mode = b.getAttribute('data-m'); save(); R = null; fit(); chrome(); start(); }
    else if (b.hasAttribute('data-n')) { O.n = +b.getAttribute('data-n'); save(); chrome(); start(); }
    else if (b.hasAttribute('data-item')) { sel = byId(b.getAttribute('data-item')); size(); go(sel, M.w / (O.map === 'world' ? 5 : 3)); panel(); marks(); $('#at-map').scrollIntoView({ block: 'nearest' }); }
  });
  document.addEventListener('change', function (e) { if (e.target.id === 'at-names') { O.names = e.target.checked; save(); marks(); } });

  /* ---- buttons above the map, list below it ---- */
  function btn(attr, v, on, en, hi, extra) { return '<button data-' + attr + '="' + v + '"' + (on ? ' class="on" aria-pressed="true"' : ' aria-pressed="false"') + '>' + tx(en, hi) + (extra || '') + '</button>'; }
  function chips() { $('#at-layers').innerHTML = M.layers.map(function (l) { return btn('layer', l.k, l === LAY, l.en, l.hi, ' <span class="at-c">' + know(l.items) + '/' + l.items.length + '</span>'); }).join(''); }
  function chrome() {
    $('#at-maps').innerHTML = btn('map', 'india', O.map === 'india', 'India', 'भारत') + btn('map', 'world', O.map === 'world', 'World', 'विश्व');
    $('#at-modes').innerHTML = MODES.map(function (m) { return btn('m', m[0], O.mode === m[0], m[1], m[2]); }).join('');
    $('#at-ns').hidden = O.mode === 'learn';
    $('#at-ns').innerHTML = [[10, '10 places', '10 स्थान'], [20, '20 places', '20 स्थान'], [0, 'All', 'सभी']].map(function (x) { return btn('n', x[0], O.n === x[0], x[1], x[2]); }).join('');
    chips();
  }
  function list() {
    var e = $('#at-list');
    if (O.mode !== 'learn') { e.innerHTML = ''; return; }
    e.innerHTML = '<h2>' + tx('The same places as a list', 'यही स्थान सूची में') + '</h2><ul class="at-ul">' + LAY.items.slice().sort(function (a, b) { return a[1] < b[1] ? -1 : 1; }).map(function (x) {
      return '<li><button class="at-li" data-item="' + x[0] + '">' + tx(x[1], x[2]) + '</button><span class="small">' + tx(x[5], x[6], 1) + '</span></li>';
    }).join('') + '</ul>';
  }
  document.addEventListener('langchange', function () { if (!M) return; chrome(); panel(); list(); marks(); });
  window.ATLAS_TEST = { point: function (id) { var it = byId(id) || R.q; size(); return [box.left + (it[3] - V.x) / K, box.top + (it[4] - V.y) / K]; }, now: function () { return R && R.q && R.q[0]; }, state: function () { return R; } };
  svg = $('#at-map'); wire(); load();
})();
