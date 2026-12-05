/* UPSC Prelims test engine — self-contained, no dependencies.
   Usage: window.UPSC.start(TEST) where TEST = {id,title,desc,back,minutes,questions:[{id,t,q,o:[4],a:0-3,ex,w:[4]}]} */
(function () {
  'use strict';
  var L = 'abcd';
  var app, T, st, tick;
  function sv(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  function ld(k) { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } }
  function rm(k) { try { localStorage.removeItem(k); } catch (e) {} }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function fmt(sec) { sec = Math.max(0, Math.round(sec)); var h = Math.floor(sec / 3600), m = Math.floor(sec % 3600 / 60), s = sec % 60; return (h ? h + ':' : '') + String(m).padStart(2, '0') + ':' + String(s).padStart(2, '0'); }
  function r2(x) { return Math.round(x * 100) / 100; }
  function KEY() { return 'upsc:' + T.id; }
  function HKEY() { return 'upsc-hist:' + T.id; }
  function shuffle(a) { for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)); var t = a[i]; a[i] = a[j]; a[j] = t; } return a; }
  function Q(i) { return T.questions[st.order[i]]; }
  function save() { if (st && !st.done) { st.elapsed = elapsed(); sv(KEY(), st); } }
  function elapsed() { return st.elapsed0 + (Date.now() - st.t0) / 1000; }

  function home() {
    clearInterval(tick);
    var saved = ld(KEY()), hist = ld(HKEY()) || [];
    var n = T.questions.length, topics = {};
    T.questions.forEach(function (q) { topics[q.t] = (topics[q.t] || 0) + 1; });
    var tl = Object.keys(topics).map(function (k) { return esc(k) + ' (' + topics[k] + ')'; }).join(' · ');
    var mins = T.minutes || Math.round(n * 1.2);
    var h = '<div class="wrap">' + (T.back ? '<div class="crumb"><a href="' + esc(T.back) + '">← All tests</a></div>' : '') +
      '<div class="card"><h1>' + esc(T.title) + '</h1>' + (T.desc ? '<p class="muted">' + esc(T.desc) + '</p>' : '') +
      '<div class="stats"><div class="stat br"><b>' + n + '</b>questions</div><div class="stat"><b>' + (n * 2) + '</b>maximum marks</div><div class="stat"><b>' + mins + ' min</b>suggested time</div></div>' +
      '<p class="small muted"><b>Topics:</b> ' + tl + '</p>' +
      '<h2>Settings</h2>' +
      '<label class="opt2"><span style="min-width:150px">Mode</span><select id="mode"><option value="exam">Exam: answers revealed after submission</option><option value="practice">Practice: explanation after each answer</option></select></label>' +
      '<label class="opt2"><span style="min-width:150px">Marking</span><select id="neg"><option value="1">UPSC: +2 correct, −0.66 wrong</option><option value="0">No negative marking</option></select></label>' +
      '<label class="opt2"><span style="min-width:150px">Time limit (minutes)</span><input type="number" id="mins" min="0" max="600" value="' + mins + '"> <span class="small muted">0 = no timer</span></label>' +
      '<label class="opt2"><span style="min-width:150px">Question order</span><select id="shuf"><option value="0">As set</option><option value="1">Shuffled</option></select></label>' +
      '<div class="row" style="margin-top:16px"><button class="btn pri" id="go">Start test</button>' + (saved && !saved.done ? '<button class="btn" id="resume">Resume saved attempt (' + Object.keys(saved.ans).length + ' answered)</button>' : '') + '</div>' +
      '<p class="kbd" style="margin-top:14px">Keys while testing: 1–4 or A–D to choose · → / N next · ← / P previous · M mark for review</p></div>';
    if (hist.length) {
      h += '<div class="card" style="margin-top:16px"><h2>Your previous attempts</h2><table class="hist"><tr><th>Date</th><th class="n">Score</th><th class="n">Correct</th><th class="n">Wrong</th><th class="n">Skipped</th><th class="n">Time</th></tr>' +
        hist.slice(-10).reverse().map(function (x) { return '<tr><td>' + esc(x.d) + '</td><td class="n"><b>' + x.s + '</b>/' + x.m + '</td><td class="n">' + x.c + '</td><td class="n">' + x.w + '</td><td class="n">' + x.k + '</td><td class="n">' + fmt(x.t) + '</td></tr>'; }).join('') + '</table></div>';
    }
    app.innerHTML = h + '</div>';
    document.getElementById('go').onclick = function () {
      var order = T.questions.map(function (_, i) { return i; });
      if (document.getElementById('shuf').value === '1') shuffle(order);
      st = { order: order, ans: {}, mk: {}, vis: {}, cur: 0, mode: document.getElementById('mode').value, neg: document.getElementById('neg').value === '1', limit: (+document.getElementById('mins').value || 0) * 60, elapsed0: 0, t0: Date.now(), done: false, locked: {} };
      test();
    };
    var r = document.getElementById('resume');
    if (r) r.onclick = function () { st = saved; st.elapsed0 = saved.elapsed || 0; st.t0 = Date.now(); test(); };
    window.scrollTo(0, 0);
  }

  function counts() {
    var a = 0, m = 0;
    for (var i = 0; i < st.order.length; i++) { var id = st.order[i]; if (st.ans[id] != null) a++; if (st.mk[id]) m++; }
    return { a: a, m: m, u: st.order.length - a };
  }

  function test() {
    clearInterval(tick);
    app.innerHTML = '<div class="topbar"><div class="wrap"><div class="ttl">' + esc(T.title) + '</div><div class="timer" id="tm"></div><button class="btn danger" id="sub">Submit</button></div></div>' +
      '<div class="wrap"><div class="grid2"><div class="card" id="qp"></div><div class="card" id="pp"></div></div></div>';
    document.getElementById('sub').onclick = confirmSubmit;
    renderQ(); renderPal(); upTimer();
    tick = setInterval(function () { upTimer(); if (Math.round(elapsed()) % 5 === 0) save(); }, 1000);
    document.onkeydown = onKey;
  }

  function upTimer() {
    var el = document.getElementById('tm'); if (!el) return;
    var e = elapsed();
    if (st.limit) { var left = st.limit - e; el.textContent = '⏱ ' + fmt(left); el.className = 'timer' + (left < 300 ? ' low' : ''); if (left <= 0) { submit(); } }
    else el.textContent = '⏱ ' + fmt(e);
  }

  function renderQ() {
    var i = st.cur, q = Q(i), id = st.order[i];
    st.vis[id] = 1;
    var chosen = st.ans[id], locked = st.mode === 'practice' && st.locked[id];
    var h = '<div class="qmeta"><b>Question ' + (i + 1) + ' of ' + st.order.length + '</b><span class="tag">' + esc(q.t) + '</span></div>' +
      '<div class="qtext">' + esc(q.q) + '</div>';
    q.o.forEach(function (o, k) {
      var cls = 'opt';
      if (locked) { if (k === q.a) cls += ' right'; else if (k === chosen) cls += ' wrong'; }
      else if (k === chosen) cls += ' sel';
      h += '<button class="' + cls + '" data-k="' + k + '"' + (locked ? ' disabled' : '') + '><span class="lt">' + L[k] + '</span><span>' + esc(o) + '</span></button>';
    });
    if (locked) h += explain(q, chosen);
    h += '<div class="actions"><div class="row"><button class="btn" id="pv"' + (i === 0 ? ' disabled' : '') + '>← Previous</button>' +
      (st.mode === 'practice' && !locked ? '' : '') +
      '<button class="btn" id="cl"' + (chosen == null || locked ? ' disabled' : '') + '>Clear</button></div>' +
      '<div class="row"><button class="btn mk" id="mkb">' + (st.mk[id] ? 'Unmark' : 'Mark for review') + '</button>' +
      '<button class="btn pri" id="nx">' + (i === st.order.length - 1 ? 'Save' : 'Save &amp; next →') + '</button></div></div>';
    var qp = document.getElementById('qp'); qp.innerHTML = h;
    qp.querySelectorAll('.opt').forEach(function (b) { b.onclick = function () { choose(+b.getAttribute('data-k')); }; });
    document.getElementById('pv').onclick = function () { go(st.cur - 1); };
    document.getElementById('nx').onclick = function () { if (st.cur < st.order.length - 1) go(st.cur + 1); else { save(); renderPal(); } };
    document.getElementById('cl').onclick = function () { delete st.ans[id]; save(); renderQ(); renderPal(); };
    document.getElementById('mkb').onclick = function () { if (st.mk[id]) delete st.mk[id]; else st.mk[id] = 1; save(); renderQ(); renderPal(); };
  }

  function choose(k) {
    var id = st.order[st.cur];
    if (st.mode === 'practice' && st.locked[id]) return;
    st.ans[id] = k;
    if (st.mode === 'practice') st.locked[id] = 1;
    save(); renderQ(); renderPal();
  }
  function go(i) { if (i < 0 || i >= st.order.length) return; st.cur = i; save(); renderQ(); renderPal(); window.scrollTo(0, 0); }

  function renderPal() {
    var c = counts(), h = '<h2>Question palette</h2><div class="small muted">Answered ' + c.a + ' · Not answered ' + c.u + ' · Marked ' + c.m + '</div><div class="pal">';
    st.order.forEach(function (id, i) {
      var cls = st.ans[id] != null ? (st.mk[id] ? 'am' : 'an') : (st.mk[id] ? 'mk' : (st.vis[id] ? 'nv' : ''));
      if (i === st.cur) cls += ' cur';
      h += '<button class="' + cls + '" data-i="' + i + '">' + (i + 1) + '</button>';
    });
    h += '</div><div class="legend"><span><i style="background:var(--okbg);border-color:var(--ok)"></i>Answered</span><span><i style="background:var(--badbg);border-color:var(--bad)"></i>Not answered</span><span><i style="background:var(--mkbg);border-color:var(--mk)"></i>Marked</span><span><i></i>Not visited</span></div>' +
      '<button class="btn danger" style="width:100%;margin-top:14px" id="sub2">Submit test</button>';
    var pp = document.getElementById('pp'); pp.innerHTML = h;
    pp.querySelectorAll('.pal button').forEach(function (b) { b.onclick = function () { go(+b.getAttribute('data-i')); }; });
    document.getElementById('sub2').onclick = confirmSubmit;
  }

  function onKey(e) {
    if (!st || st.done || document.querySelector('.modal')) return;
    if (e.target && /INPUT|SELECT|TEXTAREA/.test(e.target.tagName)) return;
    var k = e.key.toLowerCase();
    if ('1234'.indexOf(k) >= 0 && k) choose(+k - 1);
    else if ('abcd'.indexOf(k) >= 0 && k.length === 1) choose(L.indexOf(k));
    else if (k === 'arrowright' || k === 'n') go(st.cur + 1);
    else if (k === 'arrowleft' || k === 'p') go(st.cur - 1);
    else if (k === 'm') { var id = st.order[st.cur]; if (st.mk[id]) delete st.mk[id]; else st.mk[id] = 1; save(); renderQ(); renderPal(); }
  }

  function confirmSubmit() {
    var c = counts(), d = document.createElement('div'); d.className = 'modal';
    d.innerHTML = '<div class="card"><h2>Submit the test?</h2><p>Answered <b>' + c.a + '</b> · Not answered <b>' + c.u + '</b> · Marked for review <b>' + c.m + '</b></p><p class="small muted">After submission you will see your score and a full explanation for every option.</p><div class="row" style="justify-content:flex-end"><button class="btn" id="no">Keep going</button><button class="btn danger" id="yes">Submit</button></div></div>';
    document.body.appendChild(d);
    d.querySelector('#no').onclick = function () { d.remove(); };
    d.querySelector('#yes').onclick = function () { d.remove(); submit(); };
  }

  function submit() {
    if (st.done) return;
    clearInterval(tick); document.onkeydown = null;
    st.elapsed = elapsed(); st.done = true;
    var r = score();
    var hist = ld(HKEY()) || [];
    hist.push({ d: new Date().toLocaleString(), s: r.net, m: r.max, c: r.c, w: r.w, k: r.k, t: Math.round(st.elapsed) });
    sv(HKEY(), hist.slice(-30)); rm(KEY());
    results(r);
  }

  function score() {
    var c = 0, w = 0, k = 0, by = {};
    st.order.forEach(function (id) {
      var q = T.questions[id], a = st.ans[id], t = by[q.t] || (by[q.t] = { n: 0, c: 0, w: 0, k: 0 });
      t.n++;
      if (a == null) { k++; t.k++; } else if (a === q.a) { c++; t.c++; } else { w++; t.w++; }
    });
    var pen = st.neg ? 2 / 3 : 0;
    return { c: c, w: w, k: k, by: by, pen: pen, net: r2(c * 2 - w * pen), max: st.order.length * 2, neg: r2(w * pen) };
  }

  function results(r) {
    var n = st.order.length, att = r.c + r.w;
    var h = '<div class="wrap">' + (T.back ? '<div class="crumb"><a href="' + esc(T.back) + '">← All tests</a></div>' : '') +
      '<div class="card"><h1>Result: ' + esc(T.title) + '</h1>' +
      '<div class="stats"><div class="stat br"><b>' + r.net + ' / ' + r.max + '</b>net score</div><div class="stat okk"><b>' + r.c + '</b>correct (+' + (r.c * 2) + ')</div><div class="stat bad"><b>' + r.w + '</b>wrong (−' + r.neg + ')</div><div class="stat"><b>' + r.k + '</b>not attempted</div><div class="stat"><b>' + (att ? Math.round(r.c / att * 100) : 0) + '%</b>accuracy</div><div class="stat"><b>' + fmt(st.elapsed) + '</b>time taken</div></div>' +
      '<p class="small muted">For reference, the UPSC Prelims GS Paper I general-category cut-off has usually fallen between roughly 75 and 100 out of 200 in recent years. Aim for a net score of 110+ in practice to be safe.</p>' +
      '<h2>Topic-wise performance</h2><table><tr><th>Topic</th><th class="n">Qs</th><th class="n">Correct</th><th class="n">Wrong</th><th class="n">Skipped</th><th>Accuracy</th></tr>' +
      Object.keys(r.by).map(function (t) { var x = r.by[t], p = x.c + x.w ? Math.round(x.c / (x.c + x.w) * 100) : 0; return '<tr><td>' + esc(t) + '</td><td class="n">' + x.n + '</td><td class="n">' + x.c + '</td><td class="n">' + x.w + '</td><td class="n">' + x.k + '</td><td><div class="row" style="gap:6px;flex-wrap:nowrap"><div class="bar" style="flex:1"><span style="width:' + p + '%"></span></div><span class="small">' + p + '%</span></div></td></tr>'; }).join('') +
      '</table><div class="row" style="margin-top:16px"><button class="btn pri" id="again">Retake test</button>' + (r.w + r.k ? '<button class="btn" id="redo">Retake only wrong + skipped (' + (r.w + r.k) + ')</button>' : '') + '</div></div>' +
      '<div class="card" style="margin-top:16px"><h2>Answers and explanations</h2><div class="filters" id="flt"></div><div id="rvl"></div></div></div>';
    app.innerHTML = h;
    document.getElementById('again').onclick = home;
    var rd = document.getElementById('redo');
    if (rd) rd.onclick = function () {
      var ids = st.order.filter(function (id) { return st.ans[id] !== T.questions[id].a; });
      st = { order: ids, ans: {}, mk: {}, vis: {}, cur: 0, mode: st.mode, neg: st.neg, limit: Math.round(ids.length * 72), elapsed0: 0, t0: Date.now(), done: false, locked: {} };
      test();
    };
    var F = [['all', 'All (' + n + ')'], ['wrong', 'Wrong (' + r.w + ')'], ['skip', 'Not attempted (' + r.k + ')'], ['right', 'Correct (' + r.c + ')'], ['mk', 'Marked (' + Object.keys(st.mk).length + ')']];
    var fl = document.getElementById('flt');
    fl.innerHTML = F.map(function (f, i) { return '<button data-f="' + f[0] + '"' + (i === 0 ? ' class="on"' : '') + '>' + f[1] + '</button>'; }).join('');
    fl.querySelectorAll('button').forEach(function (b) { b.onclick = function () { fl.querySelectorAll('button').forEach(function (x) { x.className = ''; }); b.className = 'on'; review(b.getAttribute('data-f')); }; });
    review('all'); window.scrollTo(0, 0);
  }

  function explain(q, chosen) {
    var h = '<div class="expl"><b>Answer: (' + L[q.a] + ') ' + esc(q.o[q.a]) + '</b>\n' + esc(q.ex) + '</div>';
    if (q.w && q.w.length) {
      h += '<div class="why">';
      q.w.forEach(function (w, k) { if (!w) return; h += '<div class="' + (k === q.a ? 'c' : '') + '"><b>(' + L[k] + ')' + (k === q.a ? ' ✓ correct' : ' ✗ incorrect') + (k === chosen ? ' · your answer' : '') + ':</b> ' + esc(w) + '</div>'; });
      h += '</div>';
    }
    return h;
  }

  function review(f) {
    var out = '';
    st.order.forEach(function (id, i) {
      var q = T.questions[id], a = st.ans[id], status = a == null ? 'skip' : (a === q.a ? 'right' : 'wrong');
      if (f === 'wrong' && status !== 'wrong') return; if (f === 'skip' && status !== 'skip') return; if (f === 'right' && status !== 'right') return; if (f === 'mk' && !st.mk[id]) return;
      var badge = status === 'right' ? '<span class="badge ok">Correct +2</span>' : status === 'wrong' ? '<span class="badge bad">Wrong −' + r2(st.neg ? 2 / 3 : 0) + '</span>' : '<span class="badge sk">Not attempted 0</span>';
      out += '<div class="rv card"><div class="head"><b>Q' + (i + 1) + '. <span class="tag">' + esc(q.t) + '</span></b>' + badge + '</div><div class="qtext">' + esc(q.q) + '</div>';
      q.o.forEach(function (o, k) { var cls = 'opt' + (k === q.a ? ' right' : (k === a ? ' wrong' : '')); out += '<div class="' + cls + '"><span class="lt">' + L[k] + '</span><span>' + esc(o) + '</span></div>'; });
      out += '<div class="small muted">Your answer: ' + (a == null ? 'not attempted' : '(' + L[a] + ')') + ' · Correct answer: (' + L[q.a] + ')</div>' + explain(q, a) + '</div>';
    });
    document.getElementById('rvl').innerHTML = out || '<p class="muted">No questions in this view.</p>';
  }

  window.UPSC = { start: function (test) { T = test; app = document.getElementById('app'); home(); } };
})();
