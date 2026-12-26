/* Government schemes: list with search and topic filter, and a quiz. Data: window.SCHEMES = {g: [[key, en, hi]], m: {key: [en, hi]}, s: [scheme]},
   scheme = {i, n, nh, g, m, y, p ('all' | 'shared'), a (other ministries), v, w, x, z: [en, hi]} = gives, for whom, trap, new in 2026.
   Progress: upsc-schemes = {scheme: 1 (last answer right) | 0 (wrong)}. Address: schemes.html#<scheme>, #<group> or #<group>/quiz */
(function () {
  'use strict';
  var D = window.SCHEMES, S = D.s, BY = {}, G = {}, mode = 'list', grp = D.g[0][0], q = '', R = null;
  S.forEach(function (x) { BY[x.i] = x; }); D.g.forEach(function (x) { G[x[0]] = x; });
  function $(i) { return document.getElementById(i); }
  function g() { try { return JSON.parse(localStorage.getItem('upsc-schemes')) || {}; } catch (e) { return {}; } }
  function keep(o) { try { localStorage.setItem('upsc-schemes', JSON.stringify(o)); } catch (e) {} }
  function L() { return (window.SITE_LANG && window.SITE_LANG()) || 'both'; }
  function esc(x) { return String(x == null ? '' : x).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function tx(en, hi, block) {
    var l = L();
    if (l === 'hi') return esc(hi);
    if (l === 'en') return esc(en);
    return esc(en) + (block ? '<span class="hi-in" style="display:block;font-size:.94em;margin-top:2px">' + esc(hi) + '</span>' : ' <span class="hi-in">/ ' + esc(hi) + '</span>');
  }
  function shuffle(a) { for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)), t = a[i]; a[i] = a[j]; a[j] = t; } return a; }
  function inG(x) { return grp === 'all' || (grp === 'new' ? !!x.z : grp === 'miss' ? g()[x.i] === 0 : x.g === grp); }

  function card(x, open) {
    var ok = g()[x.i];
    function row(k, en, hi, v) { return v ? '<div class="sc-r ' + k + '"><b>' + tx(en, hi) + '</b><span>' + tx(v[0], v[1], 1) + '</span></div>' : ''; }
    return '<article class="card sc" id="s-' + x.i + '"' + (open ? ' data-open="1"' : '') + '><h3>' + tx(x.n, x.nh, 1) + '</h3><p class="sc-m small">' + tx(D.m[x.m][0], D.m[x.m][1]) + ' · ' + x.y
      + (x.p ? ' · ' + (x.p === 'all' ? tx('Centre pays all', 'पूरा खर्च केंद्र का') : tx('Centre and States share', 'केंद्र और राज्य मिलकर')) : '')
      + (ok === 1 ? ' · <span class="sc-ok">✓ ' + tx('right last time', 'पिछली बार सही') + '</span>' : ok === 0 ? ' · <span class="sc-no">✗ ' + tx('missed last time', 'पिछली बार गलत') + '</span>' : '') + '</p>'
      + row('', 'Gives', 'क्या मिलता है', x.v) + row('', 'For', 'किसके लिए', x.w) + row('trap', 'Watch out', 'ध्यान दें', x.x) + row('new', 'New in 2026', '2026 में नया', x.z) + '</article>';
  }

  function chips() {
    var s = g(), h = '', miss = S.filter(function (x) { return s[x.i] === 0; }).length;
    function b(k, en, hi, n) { return '<button data-g="' + k + '"' + (grp === k ? ' class="on" aria-pressed="true"' : ' aria-pressed="false"') + '>' + tx(en, hi) + ' <span class="sc-n">' + n + '</span></button>'; }
    D.g.forEach(function (x) { h += b(x[0], x[1], x[2], S.filter(function (y) { return y.g === x[0]; }).length); });
    h += b('new', 'New in 2026', '2026 में नया', S.filter(function (y) { return y.z; }).length) + b('all', 'All', 'सभी', S.length);
    if (miss || grp === 'miss') h += b('miss', 'Missed in the quiz', 'क्विज़ में गलत', miss);
    $('sc-g').innerHTML = h;
    $('sc-g').querySelectorAll('button').forEach(function (e) { e.onclick = function () { grp = e.getAttribute('data-g'); q = ''; $('sc-q').value = ''; place(); mode === 'quiz' ? start() : draw(); }; });
    var on1 = $('sc-g').querySelector('.on'), box = $('sc-g'); if (on1) box.scrollLeft = on1.offsetLeft - box.offsetLeft - 16;   // phones: one row that slides
    $('sc-t').querySelectorAll('button').forEach(function (e) { var on = e.getAttribute('data-m') === mode; e.className = on ? 'on' : ''; e.setAttribute('aria-pressed', on); });
  }
  function place() { history.replaceState(null, '', location.pathname + location.search + '#' + grp + (mode === 'quiz' ? '/quiz' : '')); }

  function draw() {
    chips(); $('sc-find').hidden = mode === 'quiz';
    if (mode === 'quiz') return;
    var w = q.toLowerCase().split(/\s+/).filter(Boolean), A = S.filter(function (x) {
      if (!w.length) return inG(x);
      var t = x.t || (x.t = [x.n, x.nh, D.m[x.m].join(' '), x.y].concat(x.v, x.w, x.x || [], x.z || []).join(' ').toLowerCase());
      return w.every(function (k) { return t.indexOf(k) >= 0; });
    });
    if (w.length) A.sort(function (a, b) { function f(x) { return (x.n + ' ' + x.nh).toLowerCase().indexOf(w[0]) >= 0 ? 0 : 1; } return f(a) - f(b); });
    $('sc').innerHTML = '<p class="small muted" role="status">' + (w.length ? tx(A.length + ' found in all topics', 'सभी विषयों में ' + A.length + ' मिलीं') : tx(A.length + ' schemes', A.length + ' योजनाएँ')) + '</p>'
      + (A.length ? '<div class="sc-l">' + A.map(function (x) { return card(x); }).join('') + '</div>' : '<p class="empty">' + (w.length ? tx('No scheme matches. Try a shorter word.', 'कोई योजना नहीं मिली। छोटा शब्द लिखें।') : tx('Nothing here. You have not missed any scheme in the quiz.', 'यहाँ कुछ नहीं। क्विज़ में आपसे कोई योजना नहीं छूटी।')) + '</p>');
  }

  /* ---------- quiz ---------- */
  function near(x, f, n) {   // wrong answers: from the same topic first, all different
    var seen = {}, out = [], me = f(x); seen[me[0]] = 1;
    shuffle(S.slice()).sort(function (a, b) { return (a.g === x.g ? 0 : 1) - (b.g === x.g ? 0 : 1); }).some(function (y) {
      var v = f(y); if (y.i === x.i || seen[v[0]] || (f === fm && x.a && x.a.indexOf(y.m) >= 0)) return false;
      seen[v[0]] = 1; out.push(v); return out.length === n;
    });
    return out;
  }
  function fm(x) { return D.m[x.m]; }
  function fn(x) { return [x.n, x.nh]; }
  function fw(x) { return x.w; }
  function make(x, k) {
    if (k === 0 && x.a && x.a.indexOf('*') >= 0) k = 1;
    var f = [fm, fn, fw][k], o = [f(x)].concat(near(x, f, 3)), c = o[0];
    shuffle(o);
    return { x: x, k: k, o: o, c: o.indexOf(c) };
  }
  function start() {
    mode = 'quiz'; chips(); $('sc-find').hidden = true;
    var s = g(), P = S.filter(inG);
    if (!P.length) { $('sc').innerHTML = '<p class="empty">' + tx('Nothing to ask here. Choose a topic.', 'यहाँ पूछने को कुछ नहीं। कोई विषय चुनें।') + '</p>'; return; }
    // not asked yet first, then missed, then known
    P = shuffle(P).sort(function (a, b) { function f(v) { return v === undefined ? 0 : v === 0 ? 1 : 2; } return f(s[a.i]) - f(s[b.i]); }).slice(0, 10);
    R = { L: shuffle(P).map(function (x, i) { return make(x, i % 3); }), i: 0, ok: 0, a: null, miss: [] };
    show();
  }
  function show() {
    var c = R.L[R.i], x = c.x, h, ask = [
      ['Which ministry runs this scheme?', 'यह योजना कौन-सा मंत्रालय चलाता है?'],
      ['Which scheme is this?', 'यह कौन-सी योजना है?'],
      ['Who is this scheme for?', 'यह योजना किसके लिए है?']][c.k];
    h = '<div class="pgbar"><i style="width:' + Math.round((R.i + (R.a === null ? 0 : 1)) / R.L.length * 100) + '%"></i></div><div class="card sc-qz"><p class="small muted">' + (R.i + 1) + ' / ' + R.L.length + '</p><p class="sc-ask">' + tx(ask[0], ask[1]) + '</p>'
      + (c.k === 1 ? '<div class="sc-r"><b>' + tx('Gives', 'क्या मिलता है') + '</b><span>' + tx(x.v[0], x.v[1], 1) + '</span></div><div class="sc-r"><b>' + tx('For', 'किसके लिए') + '</b><span>' + tx(x.w[0], x.w[1], 1) + '</span></div>' : '<p class="sc-big">' + tx(x.n, x.nh, 1) + '</p>');
    h += '<div class="sc-o">' + c.o.map(function (o, i) {
      var k = R.a === null ? '' : i === c.c ? ' ok' : i === R.a ? ' no' : '';
      return '<button class="btn' + k + '" data-o="' + i + '"' + (R.a === null ? '' : ' disabled') + '><b>' + 'abcd'[i] + ')</b> <span>' + tx(o[0], o[1], 1) + '</span>' + (k === ' ok' ? ' <b>✓</b>' : k === ' no' ? ' <b>✗</b>' : '') + '</button>';
    }).join('') + '</div>';
    if (R.a !== null) h += '<p class="sc-res ' + (R.a === c.c ? 'ok' : 'no') + '" id="sc-res" role="status"><b>' + (R.a === c.c ? tx('Right.', 'सही।') : tx('Not this one.', 'यह नहीं।')) + '</b></p>' + card(x) + '<p><button class="btn pri" id="sc-next">' + (R.i + 1 < R.L.length ? tx('Next', 'अगला') : tx('See the result', 'परिणाम देखें')) + '</button></p>';
    $('sc').innerHTML = h + '</div>';
    $('sc').querySelectorAll('[data-o]').forEach(function (b) { b.onclick = function () { answer(+b.getAttribute('data-o')); }; });
    if ($('sc-next')) { $('sc-next').onclick = next; $('sc-next').focus({ preventScroll: true }); }
  }
  function answer(i) {
    if (!R || R.a !== null) return;
    var c = R.L[R.i], s = g(), ok = i === c.c;
    R.a = i; if (ok) R.ok++; else R.miss.push(c.x);
    s[c.x.i] = ok ? 1 : 0; keep(s); show();
  }
  function next() {
    R.a = null; R.i++;
    if (R.i < R.L.length) { show(); $('sc').scrollIntoView({ block: 'nearest' }); return; }
    var s = g(), known = S.filter(function (x) { return s[x.i] === 1; }).length, m = R.miss, n = R.L.length;
    $('sc').innerHTML = '<div class="card sc-qz" id="sc-end"><p class="sc-big">' + tx(R.ok + ' of ' + n + ' right', n + ' में से ' + R.ok + ' सही') + '</p><p>' + tx('You last answered ' + known + ' of the ' + S.length + ' schemes correctly.', S.length + ' में से ' + known + ' योजनाओं का आपका पिछला उत्तर सही था।')
      + '</p><p style="display:flex;flex-wrap:wrap;gap:10px"><button class="btn pri" id="sc-again">' + tx('Ten more', 'दस और') + '</button><button class="btn" id="sc-list">' + tx('Read the list', 'सूची पढ़ें') + '</button></p></div>'
      + (m.length ? '<h3>' + tx('Read these again', 'इन्हें फिर पढ़ें') + '</h3><div class="sc-l">' + m.map(function (x) { return card(x); }).join('') + '</div>' : '');
    R = null; chips();
    $('sc-again').onclick = start; $('sc-list').onclick = function () { mode = 'list'; place(); draw(); };
  }

  $('sc-t').querySelectorAll('button').forEach(function (e) { e.onclick = function () { mode = e.getAttribute('data-m'); if (mode === 'quiz') { q = ''; $('sc-q').value = ''; } else R = null; place(); mode === 'quiz' ? start() : draw(); }; });
  $('sc-q').oninput = function () { q = this.value.trim(); draw(); };
  document.addEventListener('keydown', function (e) {
    if (mode !== 'quiz' || !R || e.ctrlKey || e.metaKey || e.altKey || /INPUT|SELECT|TEXTAREA/.test(e.target.tagName)) return;
    var i = '1234'.indexOf(e.key); if (i < 0) i = 'abcd'.indexOf(e.key.toLowerCase());
    if (i >= 0 && e.key.length === 1 && R.a === null && i < R.L[R.i].o.length) { answer(i); e.preventDefault(); }
  });
  document.addEventListener('langchange', function () { if (mode === 'quiz' && R) { chips(); show(); } else draw(); });
  function go() {
    var h = decodeURIComponent(location.hash.slice(1)).split('/'), x = BY[h[0]];
    if (x) grp = x.g; else if (G[h[0]] || h[0] === 'all' || h[0] === 'new') grp = h[0];
    mode = h[1] === 'quiz' ? 'quiz' : 'list';
    if (mode === 'quiz') start(); else { draw(); if (x) { var e = $('s-' + x.i); e.classList.add('hit'); e.scrollIntoView({ block: 'center' }); } }
  }
  window.addEventListener('hashchange', go);
  window.SCHEME_TEST = { right: function () { return R.L[R.i].c; }, make: make, all: S };
  go();
})();
