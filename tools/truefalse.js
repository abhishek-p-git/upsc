/* True or false: one statement or pair at a time from the question bank. Index: window.TF (assets/tf.js) = {subject letter:
   {test: '001tft014ft'}}; the texts of a subject are in assets/tf-<letter>.js (window.TFD). Chapters come from window.UNITS.
   Progress: upsc-tf = {s: {question: '10-'} last answer per statement, w: {'question.2': SRS entry}, c: [right on true, true, right on false, false]}. */
(function () {
  'use strict';
  var U = window.UNITS, T = window.TF, TFD = window.TFD = window.TFD || {};
  var SRC = { all: ['pyq', 'gs', 'map', 'mock', 'ncert', 'ca', 'live'], upsc: ['pyq'], test: ['gs', 'map', 'mock'], ncert: ['ncert'], ca: ['ca', 'live'] };
  function $(i) { return document.getElementById(i); }
  function g(k) { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } }
  function s(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  function L() { return (window.SITE_LANG && window.SITE_LANG()) || 'both'; }
  function esc(x) { return String(x == null ? '' : x).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }).replace(/\*{1,2}([^\s*](?:[^*\n]*[^\s*])?)\*{1,2}/g, '<em>$1</em>').replace(/\n/g, '<br>'); }
  function tx(en, hi, block) {
    var l = L();
    if (l === 'hi') return esc(hi);
    if (l === 'en') return esc(en);
    return esc(en) + (block ? '<span class="hi-in" style="display:block;font-size:.94em;margin-top:3px">' + esc(hi) + '</span>' : ' <span class="hi-in">/ ' + esc(hi) + '</span>');
  }
  function shuffle(a) { for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)), t = a[i]; a[i] = a[j]; a[j] = t; } return a; }
  function store() { var x = g('upsc-tf') || {}; return { s: x.s || {}, w: x.w || {}, c: x.c && x.c.length === 4 ? x.c : [0, 0, 0, 0] }; }

  var O = g('upsc-tf-opt') || {};
  if (O.set !== 'all' && !T[O.set]) O.set = 'all';
  if (!SRC[O.src]) O.src = 'all';
  if (['new', 'any'].indexOf(O.which) < 0) O.which = 'new';
  if ([10, 20, 40].indexOf(O.n) < 0) O.n = 20;

  var SETS = U.sets.filter(function (x) { return T[x.c]; }), NAME = {}, ALL = [], BY = {}, chap = '', R = null;
  SETS.forEach(function (x) { NAME[x.c] = x; });
  function unitOf(test, n) { return U.tests[test][1].substr((n - 1) * 2, 2); }
  Object.keys(T).forEach(function (c) {
    Object.keys(T[c]).forEach(function (t) {
      T[c][t].replace(/(\d{3})([tf]+)/g, function (_, n, tr) {
        for (var i = 0; i < tr.length; i++) { var x = { q: t + '-' + n, n: i + 1, c: c, u: unitOf(t, +n), k: U.tests[t][0], t: tr[i] === 't', test: t }; ALL.push(x); BY[x.q + '.' + x.n] = x; }
      });
    });
  });

  // a fixed mock is best taken whole, so its statements join only after it has been taken
  function takenTests() { var o = {}; try { for (var i = 0; i < localStorage.length; i++) { var k = localStorage.key(i); if (k.indexOf('upsc-lastans:') === 0) o[k.slice(13)] = 1; } } catch (e) {} return o; }
  function pool(set, S, tk) {
    return ALL.filter(function (x) {
      if (chap ? x.u !== chap : set !== 'all' && x.c !== set) return false;
      if (SRC[O.src].indexOf(x.k) < 0 || (x.k === 'mock' && !tk[x.test])) return false;
      return O.which === 'any' || ((S.s[x.q] || '')[x.n - 1] || '-') === '-';
    });
  }
  /* half right and half wrong where the pool allows it, so that always saying "right" does not pay; two statements of one question only if needed */
  function draw(P, n) {
    var a = [shuffle(P.filter(function (x) { return x.t; })), shuffle(P.filter(function (x) { return !x.t; }))], used = {}, out = [], late = [];
    var want = Math.min(n, P.length), i = Math.random() < .5 ? 0 : 1;
    while (out.length < want && (a[0].length || a[1].length)) {
      var from = a[i].length ? a[i] : a[1 - i], x = from.pop();
      if (used[x.q]) { late.push(x); continue; }
      used[x.q] = 1; out.push(x); i = 1 - i;
    }
    while (out.length < want && late.length) out.push(late.pop());
    return shuffle(out);
  }
  function dueList(S) { return SRS.dueIds(S.w).filter(function (id) { return BY[id]; }); }

  function seg(name, list) {
    return '<div class="filters" role="group">' + list.map(function (x) { return '<button data-o="' + name + '" data-v="' + x[0] + '"' + (String(O[name]) === String(x[0]) ? ' class="on" aria-pressed="true"' : ' aria-pressed="false"') + '>' + tx(x[1], x[2]) + '</button>'; }).join('') + '</div>';
  }
  function pct(a, b) { return b ? Math.round(a / b * 100) : 0; }
  function habit(c) {
    if (c[1] < 20 || c[3] < 20) return '';
    var t = pct(c[0], c[1]), f = pct(c[2], c[3]), en, hi;
    if (t - f >= 12) { en = 'You believe wrong statements too often. Look for the one word that spoils a sentence: a date, a name, "only", "all", or the wrong body.'; hi = 'आप गलत कथनों पर ज़्यादा भरोसा कर लेते हैं। वह एक शब्द ढूँढें जो वाक्य को गलत बनाता है: तारीख़, नाम, "केवल", "सभी" या गलत संस्था।'; }
    else if (f - t >= 12) { en = 'You doubt right statements too often. If you cannot name what is wrong with a statement, lean towards right.'; hi = 'आप सही कथनों पर ज़्यादा शक करते हैं। यदि आप नहीं बता सकते कि कथन में गलत क्या है, तो उसे सही मानने की ओर झुकें।'; }
    else { en = 'You judge right and wrong statements about equally well.'; hi = 'आप सही और गलत कथनों को लगभग बराबर अच्छी तरह पहचानते हैं।'; }
    return '<p class="card small" style="margin:12px 0">' + tx('So far: ' + t + '% of the right statements and ' + f + '% of the wrong ones judged correctly. ' + en, 'अब तक: ' + t + '% सही कथन और ' + f + '% गलत कथन ठीक पहचाने। ' + hi, 1) + '</p>';
  }
  function chName(u) { var x = NAME[u[0]], c = x && x.ch[parseInt(u[1], 36) - 1]; return c ? [x.t + ': ' + c[0], x.th + ': ' + c[1], x.f + '#s' + (parseInt(u[1], 36) - 1)] : null; }

  function menu() {
    R = null; document.body.classList.remove('tf-on');
    var S = store(), tk = takenTests(), P = pool(O.set, S, tk), due = dueList(S), h = '';
    if (due.length) h += '<p class="card" style="display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center;margin:0 0 16px">' + tx(due.length + (due.length === 1 ? ' statement you got wrong is' : ' statements you got wrong are') + ' due again today.', 'आज ' + due.length + ' कथन दोबारा जाँचने हैं जो आपसे गलत हुए थे।') + ' <button class="btn pri" id="tf-due">' + tx('Judge again', 'दोबारा जाँचें') + '</button></p>';
    if (chap) { var n = chName(chap); h += '<p>' + tx('Chapter: ' + n[0], 'अध्याय: ' + n[1]) + ' <button class="btn" id="tf-allch">' + tx('Choose something else', 'कुछ और चुनें') + '</button></p>'; }
    else h += seg('set', [['all', 'Mixed', 'मिश्रित']].concat(SETS.map(function (x) { return [x.c, x.t, x.th]; })));
    h += seg('src', [['all', 'All questions', 'सभी प्रश्न'], ['upsc', 'Real UPSC statements', 'UPSC के असली कथन'], ['test', 'Subject tests', 'विषय टेस्ट'], ['ncert', 'NCERT', 'NCERT'], ['ca', 'Current affairs', 'करेंट अफेयर्स']]);
    h += seg('which', [['new', 'Not judged yet', 'जो अभी नहीं जाँचे'], ['any', 'All', 'सभी']]) + seg('n', [[10, '10 statements', '10 कथन'], [20, '20', '20'], [40, '40', '40']]);
    h += P.length ? '<p><button class="btn pri" id="tf-go">' + tx('Start: ' + Math.min(O.n, P.length) + ' statements', 'शुरू करें: ' + Math.min(O.n, P.length) + ' कथन') + '</button> <span class="small muted">' + tx(P.length + ' left in this choice', 'इस चुनाव में ' + P.length + ' बचे हैं') + '</span></p>'
      : '<p class="empty">' + tx('You have judged every statement in this choice. Choose "All" to go through them again.', 'इस चुनाव के सभी कथन आप जाँच चुके हैं। दोबारा करने के लिए "सभी" चुनें।') + '</p>';
    h += habit(S.c) + '<p class="small muted">' + tx('Statements of a full mock join only after you have taken that mock.', 'पूरे मॉक के कथन यहाँ तभी आते हैं जब आप वह मॉक दे चुके हों।', 1) + '</p>';
    $('tf').innerHTML = h;
    $('tf').querySelectorAll('[data-o]').forEach(function (b) { b.onclick = function () { var k = b.getAttribute('data-o'), v = b.getAttribute('data-v'); O[k] = k === 'n' ? +v : v; s('upsc-tf-opt', O); menu(); }; });
    if ($('tf-go')) $('tf-go').onclick = function () {
      var Q = P;
      if (O.set === 'all' && !chap) {   // three subjects at a time, so that a phone loads three small files and not twelve
        var c = {}; Q.forEach(function (x) { c[x.c] = 1; });
        var pick = shuffle(Object.keys(c)).slice(0, 3); Q = Q.filter(function (x) { return pick.indexOf(x.c) >= 0; });
      }
      begin(draw(Q, O.n));
    };
    if ($('tf-due')) $('tf-due').onclick = function () { begin(shuffle(due.slice(0, 40).map(function (id) { return BY[id]; }))); };
    if ($('tf-allch')) $('tf-allch').onclick = function () { chap = ''; history.replaceState(null, '', location.pathname); menu(); };
  }

  function begin(list) {
    if (!list.length) return;
    var need = {}, left;
    list.forEach(function (x) { if (!TFD[x.c]) need[x.c] = 1; });
    need = Object.keys(need); left = need.length;
    function go() { R = { L: list, i: 0, ans: [], ok: 0 }; document.body.classList.add('tf-on'); show(); window.scrollTo(0, 0); }
    if (!left) return go();
    $('tf').innerHTML = '<p role="status">' + tx('Loading the statements…', 'कथन लोड हो रहे हैं…') + '</p>';
    need.forEach(function (c) {
      var e = document.createElement('script'); e.src = 'assets/tf-' + c + '.js';
      e.onload = function () { if (!--left) go(); };
      e.onerror = function () { $('tf').innerHTML = '<p>' + tx('The statements could not be loaded. Check your connection and try again.', 'कथन लोड नहीं हो सके। कनेक्शन जाँचें और फिर कोशिश करें।') + '</p>'; };
      document.body.appendChild(e);
    });
  }
  function data(x) { var a = TFD[x.c]; if (!a.by) { a.by = {}; a.forEach(function (q) { a.by[q.i] = q; }); } return a.by[x.q]; }
  function words(x, q) { return q.p ? [['Is this pair right?', 'क्या यह जोड़ी सही है?'], ['the pair is right', 'यह जोड़ी सही है'], ['the pair is wrong', 'यह जोड़ी गलत है']] : q.l || q.m ? [['Does this belong to the answer?', 'क्या यह उत्तर में आता है?'], ['yes, it does', 'हाँ, आता है'], ['no, it does not', 'नहीं, नहीं आता']] : [['Is this right?', 'क्या यह सही है?'], ['the statement is right', 'यह कथन सही है'], ['the statement is wrong', 'यह कथन गलत है']]; }

  function show() {
    var x = R.L[R.i], q = data(x), a = R.ans[R.i], w = words(x, q), n = chName(x.u), h;
    h = '<div class="pgbar" style="margin-bottom:12px"><i style="width:' + Math.round((R.i + (a == null ? 0 : 1)) / R.L.length * 100) + '%"></i></div><div class="card tf-c"><p class="small muted">' + (R.i + 1) + ' / ' + R.L.length + (n ? ' · ' + tx(n[0], n[1]) : '') + (x.k === 'pyq' ? ' · UPSC ' + x.test.slice(4, 8) : '') + '</p>';
    h += '<p class="tf-s">' + tx(q.s[0], q.s[1], 1) + '</p><p class="tf-x" id="tf-x">' + tx(q.x[x.n - 1][0], q.x[x.n - 1][1], 1) + '</p>' + (q.l ? '<p class="tf-s">' + tx(q.l[0], q.l[1], 1) + '</p>' : '');
    if (a == null) h += '<p class="tf-q">' + tx(w[0][0], w[0][1]) + '</p><div class="tf-b"><button class="btn" data-a="1">✓ ' + (q.l || q.m ? tx('Yes', 'हाँ') : tx('Right', 'सही')) + '</button><button class="btn" data-a="0">✗ ' + (q.l || q.m ? tx('No', 'नहीं') : tx('Wrong', 'गलत')) + '</button></div>';
    else {
      var good = a === x.t, r = q.r ? q.r[x.n - 1] : q.e;
      h += '<div class="tf-r ' + (good ? 'ok' : 'no') + '" id="tf-res"><b>' + tx((good ? 'Well judged: ' : 'Not so: ') + w[x.t ? 1 : 2][0] + '.', (good ? 'ठीक पहचाना: ' : 'ऐसा नहीं: ') + w[x.t ? 1 : 2][1] + '।', 1) + '</b><p>' + tx(r[0], r[1], 1) + '</p>' + (q.r ? '' : '<p class="small muted">' + tx('This was statement ' + x.n + ' of the question.', 'प्रश्न में यह कथन ' + x.n + ' था।') + '</p>') + '</div>';
      h += '<div class="tf-b"><button class="btn pri" id="tf-next">' + (R.i + 1 < R.L.length ? tx('Next', 'अगला') : tx('See the result', 'परिणाम देखें')) + '</button>' + (n ? '<a class="btn" href="' + n[2] + '" target="_blank" rel="noopener">' + tx('Read the chapter', 'अध्याय पढ़ें') + '</a>' : '') + '</div>';
      h += '<details class="small" style="margin-top:12px"><summary>' + tx('The other statements of this question', 'इस प्रश्न के बाकी कथन') + '</summary><ul>' + q.x.map(function (y, i) { return i === x.n - 1 ? '' : '<li><b>' + (q.t[i] === 't' ? '✓ ' + tx('Right', 'सही') : '✗ ' + tx('Wrong', 'गलत')) + ':</b> ' + tx(y[0], y[1], 1) + (q.r ? '<div class="muted">' + tx(q.r[i][0], q.r[i][1], 1) + '</div>' : '') + '</li>'; }).join('') + '</ul></details>';
    }
    h += '</div><p><button class="btn" id="tf-stop">' + tx('Stop here', 'यहीं रोकें') + '</button></p>';
    $('tf').innerHTML = h;
    $('tf').querySelectorAll('[data-a]').forEach(function (b) { b.onclick = function () { answer(b.getAttribute('data-a') === '1'); }; });
    if ($('tf-next')) { $('tf-next').onclick = next; $('tf-next').focus({ preventScroll: true }); }
    $('tf-stop').onclick = function () { if (R.ans.length) finish(); else menu(); };
  }
  function answer(v) {
    var x = R.L[R.i], id = x.q + '.' + x.n, S = store(), ok = v === x.t, old = (S.s[x.q] || '').split(''), i;
    R.ans[R.i] = v; if (ok) R.ok++;
    for (i = 0; i < data(x).t.length; i++) if (!old[i]) old[i] = '-';
    old[x.n - 1] = ok ? '1' : '0'; S.s[x.q] = old.join('');
    S.c[x.t ? 1 : 3]++; if (ok) S.c[x.t ? 0 : 2]++;
    if (!ok) S.w[id] = SRS.wrong(S.w[id], x.test);
    else if (S.w[id]) { var y = SRS.right(S.w[id]); if (y) S.w[id] = y; else delete S.w[id]; }
    s('upsc-tf', S);
    if (R.ans.length === 10 || R.ans.length === R.L.length) { var d = new Date(), k = 'upsc-day:' + d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'), l = g(k) || []; if (l.indexOf('truefalse') < 0) { l.push('truefalse'); s(k, l); } }
    show();
  }
  function next() { if (R.i + 1 < R.L.length) { R.i++; show(); $('tf').scrollIntoView({ block: 'nearest' }); } else finish(); }
  function finish() {
    var D = R.L.slice(0, R.ans.length), bad = D.filter(function (x, i) { return R.ans[i] !== x.t; }), c = [0, 0, 0, 0];
    D.forEach(function (x, i) { c[x.t ? 1 : 3]++; if (R.ans[i] === x.t) c[x.t ? 0 : 2]++; });
    var h = '<h2 id="tf-end">' + tx(R.ok + ' of ' + D.length + ' judged correctly', D.length + ' में से ' + R.ok + ' ठीक पहचाने') + '</h2><p>' + tx('Right statements: ' + c[0] + ' of ' + c[1] + '. Wrong statements: ' + c[2] + ' of ' + c[3] + '.', 'सही कथन: ' + c[1] + ' में से ' + c[0] + '। गलत कथन: ' + c[3] + ' में से ' + c[2] + '।', 1) + '</p>' + habit(store().c);
    if (bad.length) h += '<h3>' + tx('Look at these again', 'इन्हें फिर देखें') + '</h3><p class="small muted">' + tx('They come back here after 1, 3, 7 and 21 days.', 'ये 1, 3, 7 और 21 दिन बाद यहाँ फिर आएँगे।', 1) + '</p><ul class="tf-l">' + bad.map(function (x) {
      var q = data(x), n = chName(x.u), r = q.r ? q.r[x.n - 1] : q.e;
      return '<li><b>' + (x.t ? '✓ ' + tx('Right', 'सही') : '✗ ' + tx('Wrong', 'गलत')) + ':</b> ' + tx(q.x[x.n - 1][0], q.x[x.n - 1][1], 1) + '<div class="small muted">' + tx(q.s[0], q.s[1], 1) + '</div><div class="small">' + tx(r[0], r[1], 1) + '</div>' + (n ? '<a class="small" href="' + n[2] + '">' + tx(n[0], n[1]) + '</a>' : '') + '</li>';
    }).join('') + '</ul>';
    h += '<div class="tf-b"><button class="btn pri" id="tf-more">' + tx('Go on', 'आगे बढ़ें') + '</button></div>';
    $('tf').innerHTML = h; $('tf-more').onclick = menu; R.done = 1; window.scrollTo(0, 0);
  }
  document.addEventListener('keydown', function (e) {
    if (!R || R.done || e.ctrlKey || e.metaKey || e.altKey || /^(INPUT|SELECT|TEXTAREA)$/.test(e.target.tagName)) return;
    if (R.ans[R.i] == null && (e.key === '1' || e.key === '2')) { e.preventDefault(); answer(e.key === '1'); }
    else if (R.ans[R.i] != null && e.key === 'n') { e.preventDefault(); next(); }
  });
  function route() { var k = location.hash.slice(1); chap = ''; if (k && NAME[k[0]]) { if (k.length === 2 && chName(k)) chap = k; else if (k.length === 1) O.set = k; } menu(); }
  document.addEventListener('langchange', function () { if (R && !R.done) show(); else if (!R) menu(); });
  window.addEventListener('hashchange', route);
  route();
})();
