/* UPSC Prelims test engine — bilingual (English / Hindi), self-contained, no dependencies.
   Usage: window.UPSC.start(TEST)
   TEST = {id,title,title_hi,desc,desc_hi,back,home,minutes,mode,mark,neg,qual,subject,questions:[{id,t,q,g,o:[4],a,ex,w:[4],h:{t,q,g,o,ex,w},s}]}   (g = figure as SVG, drawn at [fig] in q; see qtext.js)
   mark = marks per correct answer (default 2), neg = fraction of mark deducted per wrong answer (default 1/3), qual = qualifying marks (CSAT), mode = 'practice' to preselect it. */
(function () {
  'use strict';
  var L = 'abcd';
  var app, T, st, tick, view = 'home', lastR = null, lastF = 'all';
  var LANG = 'both';
  function sv(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  function ld(k) { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } }
  function rm(k) { try { localStorage.removeItem(k); } catch (e) {} }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }).replace(/\*{1,2}([^\s*](?:[^*\n]*[^\s*])?)\*{1,2}/g, '<em>$1</em>'); }
  function fmt(sec) { sec = Math.max(0, Math.round(sec)); var h = Math.floor(sec / 3600), m = Math.floor(sec % 3600 / 60), s = sec % 60; return (h ? h + ':' : '') + String(m).padStart(2, '0') + ':' + String(s).padStart(2, '0'); }
  function r2(x) { return Math.round(x * 100) / 100; }
  function MK() { return T.mark || 2; }
  function PEN() { return MK() * (T.neg != null ? T.neg : 1 / 3); }
  function KEY() { return 'upsc:' + T.id; }
  function HKEY() { return 'upsc-hist:' + T.id; }
  function shuffle(a) { for (var i = a.length - 1; i > 0; i--) { var j = Math.floor(Math.random() * (i + 1)); var t = a[i]; a[i] = a[j]; a[j] = t; } return a; }
  function Q(i) { return T.questions[st.order[i]]; }
  function save() { if (st && !st.done) { st.elapsed = elapsed(); sv(KEY(), st); } }
  function elapsed() { return st.elapsed0 + (Date.now() - st.t0) / 1000; }

  /* ---------- i18n ---------- */
  var UI = {
    all: ['← All tests', '← सभी टेस्ट'], chap: ['← The chapter', '← अध्याय'], qs: ['questions', 'प्रश्न'], max: ['maximum marks', 'अधिकतम अंक'], sug: ['suggested time', 'सुझाया गया समय'],
    topics: ['Topics', 'विषय'], settings: ['Settings', 'सेटिंग्स'], mode: ['Mode', 'मोड'],
    exam: ['Exam: answers revealed after submission', 'परीक्षा: उत्तर जमा करने के बाद दिखेंगे'], prac: ['Practice: explanation after each answer', 'अभ्यास: हर उत्तर के बाद व्याख्या'],
    mark: ['Marking', 'अंकन'], ups: ['UPSC marking', 'UPSC अंकन'], noneg: ['No negative marking', 'कोई ऋणात्मक अंकन नहीं'],
    time: ['Time limit (minutes)', 'समय सीमा (मिनट)'], notimer: ['0 = no timer', '0 = कोई टाइमर नहीं'], order: ['Question order', 'प्रश्न क्रम'],
    asset: ['As set', 'निर्धारित क्रम'], shuf: ['Shuffled', 'मिश्रित क्रम'], lang: ['Language', 'भाषा'], start: ['Start test', 'टेस्ट शुरू करें'],
    resume: ['Resume saved attempt', 'सहेजा गया प्रयास जारी रखें'], answered: ['answered', 'उत्तरित'],
    keys: ['Keys while testing: 1–4 or A–D to choose · → / N next · ← / P previous · M mark for review', 'कुंजियाँ: 1–4 या A–D उत्तर चुनें · → / N अगला · ← / P पिछला · M समीक्षा हेतु चिह्नित'],
    prev: ['Your previous attempts', 'आपके पिछले प्रयास'], date: ['Date', 'तिथि'], score: ['Score', 'अंक'], correct: ['Correct', 'सही'], wrong: ['Wrong', 'गलत'],
    skipped: ['Skipped', 'छोड़े'], timeT: ['Time', 'समय'], submit: ['Submit', 'जमा करें'], question: ['Question', 'प्रश्न'], of: ['of', '/'],
    back: ['← Previous', '← पिछला'], clear: ['Clear', 'हटाएँ'], mfr: ['Mark for review', 'समीक्षा हेतु चिह्नित करें'], unmark: ['Unmark', 'चिह्न हटाएँ'],
    next: ['Save & next →', 'सहेजें और आगे →'], saveL: ['Save', 'सहेजें'], pal: ['Question palette', 'प्रश्न पैलेट'], ans: ['Answered', 'उत्तरित'],
    notans: ['Not answered', 'अनुत्तरित'], marked: ['Marked', 'चिह्नित'], notvis: ['Not visited', 'नहीं देखा'], subtest: ['Submit test', 'टेस्ट जमा करें'],
    confirm: ['Submit the test?', 'क्या टेस्ट जमा करना है?'], after: ['After submission you will see your score and a full explanation for every option.', 'जमा करने के बाद आपको अंक और हर विकल्प की पूरी व्याख्या दिखेगी।'],
    keep: ['Keep going', 'जारी रखें'], result: ['Result', 'परिणाम'], net: ['net score', 'शुद्ध अंक'], acc: ['accuracy', 'सटीकता'], taken: ['time taken', 'लिया गया समय'],
    na: ['not attempted', 'अनुत्तरित'],
    cut: ['For reference, the UPSC Prelims GS Paper I general-category cut-off has usually fallen between roughly 75 and 100 out of 200 in recent years. Aim for a net score of 110+ in practice to be safe.', 'संदर्भ के लिए: हाल के वर्षों में UPSC प्रारंभिक परीक्षा सामान्य अध्ययन प्रश्नपत्र-I का सामान्य वर्ग कट-ऑफ लगभग 75 से 100 (200 में से) के बीच रहा है। सुरक्षित रहने के लिए अभ्यास में 110+ शुद्ध अंक का लक्ष्य रखें।'],
    tperf: ['Topic-wise performance', 'विषयवार प्रदर्शन'], topic: ['Topic', 'विषय'], qn: ['Qs', 'प्रश्न'], retake: ['Retake test', 'टेस्ट दोबारा दें'],
    redo: ['Retake only wrong + skipped', 'केवल गलत + छोड़े गए दोबारा'], ae: ['Answers and explanations', 'उत्तर और व्याख्या'], allf: ['All', 'सभी'],
    answer: ['Answer', 'उत्तर'], ok: ['✓ correct', '✓ सही'], bad: ['✗ incorrect', '✗ गलत'], yours: ['your answer', 'आपका उत्तर'],
    yourA: ['Your answer', 'आपका उत्तर'], corrA: ['Correct answer', 'सही उत्तर'], none: ['No questions in this view.', 'इस दृश्य में कोई प्रश्न नहीं।'],
    corr2: ['Correct', 'सही'], drop: ['Dropped by UPSC: not scored', 'UPSC द्वारा हटाया गया: अंक नहीं'], wrongB: ['Wrong', 'गलत'], na0: ['Not attempted 0', 'अनुत्तरित 0'], why: ['Option-wise explanation', 'विकल्पवार व्याख्या'], home: ['Home', 'मुख पृष्ठ'],
    weakl: ['Your weakest chapters across all tests →', 'सभी टेस्ट में आपके सबसे कमज़ोर अध्याय →'],
    qualT: ['Qualifying', 'अर्हक'], bm: ['Bookmark', 'बुकमार्क'], bmd: ['Bookmarked', 'बुकमार्क किया'],
    qualcut: ['CSAT is qualifying: you need at least 66.67 out of 200 (33%). Aim for 100+ in practice so a tough paper cannot catch you out.', 'CSAT अर्हक है: 200 में से कम से कम 66.67 (33%) अंक चाहिए। अभ्यास में 100+ का लक्ष्य रखें ताकि कठिन प्रश्नपत्र में भी जोखिम न रहे।']
  };
  function lb(k) { var v = UI[k]; if (!v) return k; return LANG === 'en' ? v[0] : LANG === 'hi' ? v[1] : v[0] + ' / ' + v[1]; }
  function hasHi(q) { return !!(q && q.h); }
  /* bilingual text: en string, hi string; block=true puts Hindi on its own line */
  function bi(en, hi, block) {
    if (LANG === 'hi') return esc(hi || en);
    if (LANG === 'en' || !hi) return esc(en);
    return esc(en) + (block ? '<div class="hi">' + esc(hi) + '</div>' : ' <span class="hi-in">/ ' + esc(hi) + '</span>');
  }
  function H(q, f, i) { if (!q.h) return ''; return i == null ? q.h[f] : (q.h[f] || [])[i]; }
  function langBar() {
    return '<div class="langbar" role="group" aria-label="Language">' + [['en', 'EN'], ['hi', 'हिन्दी'], ['both', 'EN + हिं']].map(function (p) {
      return '<button data-lang="' + p[0] + '"' + (LANG === p[0] ? ' class="on"' : '') + '>' + p[1] + '</button>'; }).join('') + '</div>';
  }
  function wireLang(root) {
    (root || document).querySelectorAll('.langbar button').forEach(function (b) {
      b.onclick = function () { LANG = b.getAttribute('data-lang'); sv('upsc-lang', LANG); var c = document.body.classList; c.remove('lang-en', 'lang-hi', 'lang-both'); c.add('lang-' + LANG); refresh(); };
    });
  }
  function crumb() {
    var h = T.home ? '<a href="' + esc(T.home) + '">' + lb('home') + '</a>' : '';
    if (T.back) h += (h ? ' <span class="muted">/</span> ' : '') + '<a href="' + esc(T.back) + '">' + lb(T.chapter ? 'chap' : 'all') + '</a>';
    return h ? '<div class="crumb">' + h + '</div>' : '<span></span>';
  }
  function setView(v) { view = v; try { document.body.classList.toggle('testing', v === 'test'); } catch (e) {} }
  function bmGet() { return ld('upsc-bm') || {}; }
  function bmBtn(q) { var on = !!bmGet()[q.id]; return '<button class="btn bmk' + (on ? ' on' : '') + '" data-bm="' + esc(q.id) + '" aria-pressed="' + on + '">' + (on ? '★ ' + lb('bmd') : '☆ ' + lb('bm')) + '</button>'; }
  function wireBm(root) {
    (root || document).querySelectorAll('[data-bm]').forEach(function (b) {
      b.onclick = function () { var B = bmGet(), id = b.getAttribute('data-bm'); if (B[id]) delete B[id]; else B[id] = Date.now(); sv('upsc-bm', B); var on = !!B[id]; b.className = 'btn bmk' + (on ? ' on' : ''); b.setAttribute('aria-pressed', on); b.innerHTML = on ? '★ ' + lb('bmd') : '☆ ' + lb('bm'); };
    });
  }
  function refresh() {
    if (view === 'home') home();
    else if (view === 'test') { renderTop(); renderQ(); renderPal(); }
    else if (view === 'results') results(lastR, lastF);
  }

  /* ---------- home ---------- */
  function home() {
    setView('home'); clearInterval(tick); document.onkeydown = null;
    var saved = ld(KEY()), hist = ld(HKEY()) || [];
    // a saved attempt stores question positions, so it only fits the same list of questions
    if (saved && saved.qids && saved.qids.join() !== T.questions.map(function (q) { return q.id; }).join()) saved = null;
    var n = T.questions.length, topics = {}, topicsHi = {};
    T.questions.forEach(function (q) { var g = grp(q); topics[g] = (topics[g] || 0) + 1; topicsHi[g] = grpHi(q) || topicsHi[g]; });
    var tl = Object.keys(topics).map(function (k) { return bi(k, topicsHi[k]) + ' (' + topics[k] + ')'; }).join(' · ');
    var mins = T.minutes || Math.round(n * 1.2);
    var h = '<div class="wrap"><div class="row" style="justify-content:space-between">' + crumb() + langBar() + '</div>' +
      '<div class="card"><h1>' + bi(T.title, T.title_hi, true) + '</h1>' + (T.desc ? '<p class="muted">' + bi(T.desc, T.desc_hi, true) + '</p>' : '') +
      '<div class="stats"><div class="stat br"><b>' + n + '</b>' + lb('qs') + '</div><div class="stat"><b>' + r2((n - T.questions.filter(function (q) { return q.x; }).length) * MK()) + '</b>' + lb('max') + '</div><div class="stat"><b>' + mins + ' min</b>' + lb('sug') + '</div>' + (T.qual ? '<div class="stat"><b>' + T.qual + '</b>' + lb('qualT') + '</div>' : '') + '</div>' +
      '<p class="small muted"><b>' + lb('topics') + ':</b> ' + tl + '</p>' +
      '<h2>' + lb('settings') + '</h2>' +
      '<label class="opt2"><span class="lab">' + lb('mode') + '</span><select id="mode"><option value="exam">' + lb('exam') + '</option><option value="practice"' + (T.mode === 'practice' ? ' selected' : '') + '>' + lb('prac') + '</option></select></label>' +
      '<label class="opt2"><span class="lab">' + lb('mark') + '</span><select id="neg"><option value="1">' + lb('ups') + ': +' + MK() + ' / −' + r2(PEN()) + '</option><option value="0">' + lb('noneg') + '</option></select></label>' +
      '<label class="opt2"><span class="lab">' + lb('time') + '</span><input type="number" id="mins" min="0" max="600" value="' + mins + '"> <span class="small muted">' + lb('notimer') + '</span></label>' +
      '<label class="opt2"><span class="lab">' + lb('order') + '</span><select id="shuf"><option value="0">' + lb('asset') + '</option><option value="1">' + lb('shuf') + '</option></select></label>' +
      '<div class="row" style="margin-top:16px"><button class="btn pri" id="go">' + lb('start') + '</button>' + (saved && !saved.done ? '<button class="btn" id="resume">' + lb('resume') + ' (' + Object.keys(saved.ans).length + ' ' + lb('answered') + ')</button>' : '') + '</div>' +
      '<p class="kbd" style="margin-top:14px">' + lb('keys') + '</p></div>';
    if (hist.length) {
      h += '<div class="card" style="margin-top:16px"><h2>' + lb('prev') + '</h2><table class="hist"><tr><th>' + lb('date') + '</th><th class="n">' + lb('score') + '</th><th class="n">' + lb('correct') + '</th><th class="n">' + lb('wrong') + '</th><th class="n">' + lb('skipped') + '</th><th class="n">' + lb('timeT') + '</th></tr>' +
        hist.slice(-10).reverse().map(function (x) { return '<tr><td>' + esc(x.d) + '</td><td class="n"><b>' + x.s + '</b>/' + x.m + '</td><td class="n">' + x.c + '</td><td class="n">' + x.w + '</td><td class="n">' + x.k + '</td><td class="n">' + fmt(x.t) + '</td></tr>'; }).join('') + '</table></div>';
    }
    app.innerHTML = h + '</div>';
    wireLang(app);
    document.getElementById('go').onclick = function () {
      var order = T.questions.map(function (_, i) { return i; });
      if (document.getElementById('shuf').value === '1') shuffle(order);
      st = { u: location.href, ti: T.title, th: T.title_hi, qids: T.questions.map(function (q) { return q.id; }), order: order, ans: {}, mk: {}, vis: {}, cur: 0, mode: document.getElementById('mode').value, neg: document.getElementById('neg').value === '1', limit: (+document.getElementById('mins').value || 0) * 60, elapsed0: 0, t0: Date.now(), done: false, locked: {} };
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

  /* ---------- test ---------- */
  function test() {
    setView('test'); clearInterval(tick);
    app.innerHTML = '<div class="topbar" id="tb"></div><div class="wrap"><div class="grid2"><div class="card" id="qp"></div><div class="card" id="pp"></div></div></div>';
    renderTop(); renderQ(); renderPal(); upTimer();
    tick = setInterval(function () { upTimer(); if (Math.round(elapsed()) % 5 === 0) save(); }, 1000);
    document.onkeydown = onKey;
  }
  function renderTop() {
    var tb = document.getElementById('tb'); if (!tb) return;
    tb.innerHTML = '<div class="wrap"><div class="ttl">' + bi(T.title, T.title_hi) + '</div>' + langBar() + '<div class="timer" id="tm"></div><button class="btn danger" id="sub">' + lb('submit') + '</button></div>';
    wireLang(tb); document.getElementById('sub').onclick = confirmSubmit; upTimer();
  }
  function upTimer() {
    var el = document.getElementById('tm'); if (!el || !st) return;
    var e = elapsed();
    if (st.limit) { var left = st.limit - e; el.textContent = '⏱ ' + fmt(left); el.className = 'timer' + (left < 300 ? ' low' : ''); if (left <= 0) { submit(); } }
    else el.textContent = '⏱ ' + fmt(e);
  }
  function renderQ() {
    var i = st.cur, q = Q(i), id = st.order[i];
    st.vis[id] = 1;
    var chosen = st.ans[id], locked = st.mode === 'practice' && st.locked[id];
    var h = '<div class="qmeta"><b>' + lb('question') + ' ' + (i + 1) + ' ' + (LANG === 'hi' ? '/' : 'of') + ' ' + st.order.length + '</b><span class="tag">' + bi(q.t, H(q, 't')) + YR(q) + '</span></div>' +
      '<div class="qtext">' + QTEXT(q, LANG, 'hi') + '</div>';
    q.o.forEach(function (o, k) {
      var cls = 'opt';
      if (locked) { if (isR(q, k)) cls += ' right'; else if (k === chosen) cls += q.x ? ' sel' : ' wrong'; }
      else if (k === chosen) cls += ' sel';
      h += '<button class="' + cls + '" data-k="' + k + '"' + (locked ? ' disabled' : '') + '><span class="lt">' + L[k] + '</span><span>' + bi(o, H(q, 'o', k), true) + '</span></button>';
    });
    if (locked) h += explain(q, chosen);
    h += '<div class="actions"><div class="row"><button class="btn" id="pv"' + (i === 0 ? ' disabled' : '') + '>' + lb('back') + '</button>' +
      '<button class="btn" id="cl"' + (chosen == null || locked ? ' disabled' : '') + '>' + lb('clear') + '</button></div>' +
      '<div class="row">' + bmBtn(q) + '<button class="btn mk" id="mkb">' + (st.mk[id] ? lb('unmark') : lb('mfr')) + '</button>' +
      '<button class="btn pri" id="nx">' + (i === st.order.length - 1 ? lb('saveL') : lb('next')) + '</button></div></div>';
    var qp = document.getElementById('qp'); qp.innerHTML = h;
    qp.querySelectorAll('.opt').forEach(function (b) { b.onclick = function () { choose(+b.getAttribute('data-k')); }; });
    wireBm(qp);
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
    var c = counts(), h = '<h2>' + lb('pal') + '</h2><div class="small muted">' + lb('ans') + ' ' + c.a + ' · ' + lb('notans') + ' ' + c.u + ' · ' + lb('marked') + ' ' + c.m + '</div><div class="pal">';
    st.order.forEach(function (id, i) {
      var cls = st.ans[id] != null ? (st.mk[id] ? 'am' : 'an') : (st.mk[id] ? 'mk' : (st.vis[id] ? 'nv' : ''));
      if (i === st.cur) cls += ' cur';
      h += '<button class="' + cls + '" data-i="' + i + '">' + (i + 1) + '</button>';
    });
    h += '</div><div class="legend"><span><i style="background:var(--okbg);border-color:var(--ok)"></i>' + lb('ans') + '</span><span><i style="background:var(--badbg);border-color:var(--bad)"></i>' + lb('notans') + '</span><span><i style="background:var(--mkbg);border-color:var(--mk)"></i>' + lb('marked') + '</span><span><i></i>' + lb('notvis') + '</span></div>' +
      '<button class="btn danger" style="width:100%;margin-top:14px" id="sub2">' + lb('subtest') + '</button>';
    var pp = document.getElementById('pp'); pp.innerHTML = h;
    pp.querySelectorAll('.pal button').forEach(function (b) { b.onclick = function () { go(+b.getAttribute('data-i')); }; });
    document.getElementById('sub2').onclick = confirmSubmit;
  }
  function onKey(e) {
    if (!st || st.done || document.querySelector('.modal')) return;
    if (e.target && /INPUT|SELECT|TEXTAREA/.test(e.target.tagName)) return;
    var k = (e.key || '').toLowerCase();
    if (k.length === 1 && '1234'.indexOf(k) >= 0) choose(+k - 1);
    else if (k.length === 1 && 'abcd'.indexOf(k) >= 0) choose(L.indexOf(k));
    else if (k === 'arrowright' || k === 'n') go(st.cur + 1);
    else if (k === 'arrowleft' || k === 'p') go(st.cur - 1);
    else if (k === 'm') { var id = st.order[st.cur]; if (st.mk[id]) delete st.mk[id]; else st.mk[id] = 1; save(); renderQ(); renderPal(); }
  }
  function confirmSubmit() {
    var c = counts(), d = document.createElement('div'); d.className = 'modal';
    d.innerHTML = '<div class="card"><h2>' + lb('confirm') + '</h2><p>' + lb('ans') + ' <b>' + c.a + '</b> · ' + lb('notans') + ' <b>' + c.u + '</b> · ' + lb('marked') + ' <b>' + c.m + '</b></p><p class="small muted">' + lb('after') + '</p><div class="row" style="justify-content:flex-end"><button class="btn" id="no">' + lb('keep') + '</button><button class="btn danger" id="yes">' + lb('submit') + '</button></div></div>';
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
    try {
      var la = {}; st.order.forEach(function (id) { if (st.ans[id] != null) la[T.questions[id].id] = st.ans[id]; });
      sv('upsc-lastans:' + T.id, { d: Date.now(), a: la });
      var dt = new Date(), dk = 'upsc-day:' + dt.getFullYear() + '-' + String(dt.getMonth() + 1).padStart(2, '0') + '-' + String(dt.getDate()).padStart(2, '0');
      var dl = ld(dk) || []; if (dl.indexOf(T.id) < 0) dl.push(T.id); sv(dk, dl);
    } catch (e) {}
    track(r);
    results(r, 'all');
  }
  function track(r) {
    try {
      var W = ld('upsc-wrong') || {}, S = ld('upsc-stats') || {}, SN = ld('upsc-seen') || {}, now = Date.now();
      st.order.forEach(function (id) {
        var q = T.questions[id], a = st.ans[id], sub = q.s || T.subject || 'Other', x = S[sub] || (S[sub] = { c: 0, w: 0, k: 0 });
        if (q.x) return;
        if (a == null) { x.k++; return; }
        SN[q.id] = isR(q, a) ? 1 : 0;   // last result of every question, read by practice.js
        if (isR(q, a)) { x.c++; if (W[q.id]) { var nw = SRS.right(W[q.id]); if (nw) W[q.id] = nw; else delete W[q.id]; } }
        else { x.w++; W[q.id] = SRS.wrong(W[q.id], T.id); }
      });
      sv('upsc-wrong', W); sv('upsc-stats', S); sv('upsc-seen', SN);
      sv('upsc-last', { id: T.id, ti: T.title, th: T.title_hi, u: location.href, d: now, s: r.net, m: r.max });
    } catch (e) {}
  }
  // Papers that mix subjects (previous papers, mocks) are reported by subject; single-subject tests by topic.
  var SUB_HI = { 'Polity': 'राजव्यवस्था', 'History': 'इतिहास', 'Art & Culture': 'कला एवं संस्कृति', 'Geography': 'भूगोल', 'Economy': 'अर्थव्यवस्था', 'Environment': 'पर्यावरण', 'Science & Technology': 'विज्ञान एवं प्रौद्योगिकी', 'Security & Defence': 'सुरक्षा एवं रक्षा', 'Society & Social Justice': 'समाज एवं सामाजिक न्याय', 'Current Affairs': 'करेंट अफेयर्स', 'CSAT': 'CSAT' };
  function YR(q) { return q.y ? ' · UPSC ' + q.y : ''; }   // year of a real question shown outside its paper
  function grp(q) { return q.s || q.t; }
  function grpHi(q) { return q.s ? SUB_HI[q.s] : q.h && q.h.t; }
  function score() {
    var c = 0, w = 0, k = 0, dr = 0, by = {}, byHi = {};
    st.order.forEach(function (id) {
      if (T.questions[id].x) { dr++; return; }
      var q = T.questions[id], a = st.ans[id], g = grp(q), t = by[g] || (by[g] = { n: 0, c: 0, w: 0, k: 0 });
      byHi[g] = grpHi(q) || byHi[g];
      t.n++;
      if (a == null) { k++; t.k++; } else if (isR(q, a)) { c++; t.c++; } else { w++; t.w++; }
    });
    var pen = st.neg ? PEN() : 0;
    return { c: c, w: w, k: k, by: by, byHi: byHi, pen: pen, net: r2(c * MK() - w * pen), max: r2((st.order.length - dr) * MK()), neg: r2(w * pen), dr: dr };
  }

  /* ---------- results ---------- */
  function results(r, f) {
    setView('results'); lastR = r; lastF = f || 'all';
    var n = st.order.length, att = r.c + r.w;
    var h = '<div class="wrap"><div class="row" style="justify-content:space-between">' + crumb() + langBar() + '</div>' +
      '<div class="card"><h1>' + lb('result') + ': ' + bi(T.title, T.title_hi) + '</h1>' +
      '<div class="stats"><div class="stat br"><b>' + r.net + ' / ' + r.max + '</b>' + lb('net') + '</div><div class="stat okk"><b>' + r.c + '</b>' + lb('correct') + ' (+' + r2(r.c * MK()) + ')</div><div class="stat bad"><b>' + r.w + '</b>' + lb('wrong') + ' (−' + r.neg + ')</div><div class="stat"><b>' + r.k + '</b>' + lb('na') + '</div><div class="stat"><b>' + (att ? Math.round(r.c / att * 100) : 0) + '%</b>' + lb('acc') + '</div><div class="stat"><b>' + fmt(st.elapsed) + '</b>' + lb('taken') + '</div></div>' +
      (r.dr ? '<p class="small muted">' + r.dr + ' × ' + lb('drop') + '</p>' : '') + '<p class="small muted">' + lb(T.qual ? 'qualcut' : 'cut') + '</p>' +
      '<h2>' + lb('tperf') + '</h2><table><tr><th>' + lb('topic') + '</th><th class="n">' + lb('qn') + '</th><th class="n">' + lb('correct') + '</th><th class="n">' + lb('wrong') + '</th><th class="n">' + lb('skipped') + '</th><th>' + lb('acc') + '</th></tr>' +
      Object.keys(r.by).map(function (t) { var x = r.by[t], p = x.c + x.w ? Math.round(x.c / (x.c + x.w) * 100) : 0; return '<tr><td>' + bi(t, r.byHi[t]) + '</td><td class="n">' + x.n + '</td><td class="n">' + x.c + '</td><td class="n">' + x.w + '</td><td class="n">' + x.k + '</td><td><div class="row" style="gap:6px;flex-wrap:nowrap"><div class="bar" style="flex:1"><span style="width:' + p + '%"></span></div><span class="small">' + p + '%</span></div></td></tr>'; }).join('') +
      '</table>' + (T.qual || !T.home ? '' : '<p class="small"><a href="' + esc(T.home.replace(/index\.html$/, 'practice.html')) + '">' + lb('weakl') + '</a></p>') + '<div class="row" style="margin-top:16px"><button class="btn pri" id="again">' + lb('retake') + '</button>' + (r.w + r.k ? '<button class="btn" id="redo">' + lb('redo') + ' (' + (r.w + r.k) + ')</button>' : '') + '</div></div>' +
      '<div class="card" style="margin-top:16px"><h2>' + lb('ae') + '</h2><div class="filters" id="flt"></div><div id="rvl"></div></div></div>';
    app.innerHTML = h;
    wireLang(app);
    document.getElementById('again').onclick = home;
    var rd = document.getElementById('redo');
    if (rd) rd.onclick = function () {
      var ids = st.order.filter(function (id) { return !T.questions[id].x && !isR(T.questions[id], st.ans[id]); });
      st = { order: ids, ans: {}, mk: {}, vis: {}, cur: 0, mode: st.mode, neg: st.neg, limit: Math.round(ids.length * ((T.minutes || 120) * 60 / Math.max(1, T.questions.length))), elapsed0: 0, t0: Date.now(), done: false, locked: {} };
      test();
    };
    var F = [['all', lb('allf') + ' (' + n + ')'], ['wrong', lb('wrong') + ' (' + r.w + ')'], ['skip', lb('na') + ' (' + r.k + ')'], ['right', lb('correct') + ' (' + r.c + ')'], ['mk', lb('marked') + ' (' + Object.keys(st.mk).length + ')']];
    var fl = document.getElementById('flt');
    fl.innerHTML = F.map(function (x) { return '<button data-f="' + x[0] + '"' + (x[0] === lastF ? ' class="on"' : '') + '>' + x[1] + '</button>'; }).join('');
    fl.querySelectorAll('button').forEach(function (b) { b.onclick = function () { fl.querySelectorAll('button').forEach(function (x) { x.className = ''; }); b.className = 'on'; lastF = b.getAttribute('data-f'); review(lastF); }; });
    review(lastF); if (!f || f === 'all') window.scrollTo(0, 0);
  }
  // q.b is a second option that UPSC also accepted as correct (rare; written "ANS: c/d")
  function isR(q, k) { return k != null && (k === q.a || k === q.b); }
  function ansL(q) { return '(' + L[q.a] + ')' + (q.b != null ? ' / (' + L[q.b] + ')' : ''); }
  function explain(q, chosen) {
    var hiOpt = H(q, 'o', q.a), hiEx = H(q, 'ex');
    var h = '<div class="expl">';
    if (q.x) h += '<b>' + lb('drop') + '</b>\n' + bi(q.ex, hiEx, true);
    else if (LANG !== 'hi' || !hasHi(q)) h += '<b>' + UI.answer[0] + ': ' + ansL(q) + ' ' + (q.b != null ? '' : esc(q.o[q.a])) + '</b>\n' + esc(q.ex);
    if (!q.x && LANG !== 'en' && hasHi(q)) h += (LANG === 'both' ? '<div class="hi">' : '<div>') + '<b>' + UI.answer[1] + ': ' + ansL(q) + ' ' + (q.b != null ? '' : esc(hiOpt)) + '</b>\n' + esc(hiEx) + '</div>';
    h += '</div>';
    if (q.w && q.w.length) {
      h += '<div class="why"><div class="whyh">' + lb('why') + '</div>';
      q.w.forEach(function (w, k) {
        if (!w) return;
        var tag = (q.x ? '' : isR(q, k) ? lb('ok') : lb('bad')) + (k === chosen ? ' · ' + lb('yours') : '');
        h += '<div class="' + (isR(q, k) ? 'c' : '') + '"><b>(' + L[k] + ') ' + tag + ':</b> ' + bi(w, H(q, 'w', k), true) + '</div>';
      });
      h += '</div>';
    }
    return h;
  }
  function review(f) {
    var out = '';
    st.order.forEach(function (id, i) {
      var q = T.questions[id], a = st.ans[id], status = q.x ? 'drop' : a == null ? 'skip' : (isR(q, a) ? 'right' : 'wrong');
      if (f === 'wrong' && status !== 'wrong') return; if (f === 'skip' && status !== 'skip') return; if (f === 'right' && status !== 'right') return; if (f === 'mk' && !st.mk[id]) return;
      var badge = status === 'drop' ? '<span class="badge sk">' + lb('drop') + '</span>' : status === 'right' ? '<span class="badge ok">' + lb('corr2') + ' +' + MK() + '</span>' : status === 'wrong' ? '<span class="badge bad">' + lb('wrongB') + ' −' + r2(st.neg ? PEN() : 0) + '</span>' : '<span class="badge sk">' + lb('na0') + '</span>';
      out += '<div class="rv card"><div class="head"><b>Q' + (i + 1) + '. <span class="tag">' + bi(q.t, H(q, 't')) + YR(q) + '</span></b>' + badge + '</div><div class="qtext">' + QTEXT(q, LANG, 'hi') + '</div>';
      q.o.forEach(function (o, k) { var cls = 'opt' + (isR(q, k) ? ' right' : (k === a ? (q.x ? ' sel' : ' wrong') : '')); out += '<div class="' + cls + '"><span class="lt">' + L[k] + '</span><span>' + bi(o, H(q, 'o', k), true) + '</span></div>'; });
      out += '<div class="small muted">' + lb('yourA') + ': ' + (a == null ? lb('na') : '(' + L[a] + ')') + (q.x ? '' : ' · ' + lb('corrA') + ': ' + ansL(q)) + '</div>' + explain(q, a) + '<div class="row" style="margin-top:10px">' + bmBtn(q) + '</div></div>';
    });
    var rv = document.getElementById('rvl'); rv.innerHTML = out || '<p class="muted">' + lb('none') + '</p>'; wireBm(rv);
  }

  window.UPSC = { start: function (test) { T = test; app = document.getElementById('app'); var l = ld('upsc-lang'); if (l === 'en' || l === 'hi' || l === 'both') LANG = l; home(); } };
})();
