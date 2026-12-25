/* Practise by chapter: every question on the site filed under the chapters of the detailed notes, with the reader's own
   accuracy. Data: window.UNITS (assets/units.js, written by build.py). Answers come from this browser's localStorage. */
(function () {
  'use strict';
  var U = window.UNITS, SRC = { all: ['pyq', 'gs', 'map', 'mock', 'ncert', 'ca', 'live'], upsc: ['pyq'], test: ['gs', 'map', 'mock'], ncert: ['ncert'], ca: ['ca', 'live'] };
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
  function pad(n) { return String(n).padStart(3, '0'); }

  var O = g('upsc-practice') || {};
  if (!SRC[O.src]) O.src = 'all';
  if (['new', 'wrong', 'any'].indexOf(O.which) < 0) O.which = 'new';
  if ([10, 25, 50].indexOf(O.n) < 0) O.n = 10;

  /* chapters and their questions */
  var CH = {}, KIND = {}, KEY = {}, UNIT = {};
  U.sets.forEach(function (t) { t.ch.forEach(function (c, i) { var code = t.c + (i + 1).toString(36); CH[code] = { code: code, set: t, n: i + 1, t: c[0], th: c[1], asked: c[2], years: c[3], ids: [] }; }); });
  Object.keys(U.tests).forEach(function (t) {
    var x = U.tests[t], n = x[2].length;
    for (var i = 0; i < n; i++) {
      var id = t + '-' + pad(i + 1), u = x[1].substr(i * 2, 2);
      KIND[id] = x[0]; KEY[id] = x[2][i];
      if (CH[u] && x[2][i] !== 'x') { UNIT[id] = u; CH[u].ids.push(id); }
    }
  });
  Object.keys(U.also).forEach(function (u) { U.also[u].forEach(function (id) { if (KEY[id] !== 'x') CH[u].ids.push(id); }); });

  /* what the reader has answered: id -> 1 right, 0 wrong. The engine keeps upsc-seen; older results are read from upsc-lastans. */
  var DONE = {}, TAKEN = {};
  function read() {
    var old = [], k, i;
    DONE = {}; TAKEN = {};
    try { for (i = 0; i < localStorage.length; i++) { k = localStorage.key(i); if (k.indexOf('upsc-lastans:') === 0) { TAKEN[k.slice(13)] = 1; old.push(g(k)); } } } catch (e) {}
    old.filter(function (x) { return x && x.a; }).sort(function (a, b) { return a.d - b.d; }).forEach(function (x) {
      Object.keys(x.a).forEach(function (id) { if (KEY[id] && KEY[id] !== 'x') DONE[id] = 'abcd'[x.a[id]] === KEY[id] || (U.two[id] === x.a[id]) ? 1 : 0; });
    });
    var S = g('upsc-seen') || {};
    Object.keys(S).forEach(function (id) { if (KEY[id]) DONE[id] = S[id]; });
  }
  function score(ids) { var r = 0, w = 0; ids.forEach(function (id) { if (DONE[id] === 1) r++; else if (DONE[id] === 0) w++; }); return { r: r, w: w, n: r + w, p: r + w ? Math.round(r / (r + w) * 100) : null }; }
  // a fixed mock is best taken whole, so its questions join only after it has been taken
  function allowed(id) { return KIND[id] !== 'mock' || TAKEN[id.replace(/-\d+$/, '')] || DONE[id] != null; }
  function pool(codes) {
    var ids = [], seen = {}, ks = SRC[O.src];
    codes.forEach(function (c) { CH[c].ids.forEach(function (id) { if (!seen[id] && ks.indexOf(KIND[id]) >= 0 && allowed(id)) { seen[id] = 1; ids.push(id); } }); });
    return ids.filter(function (id) { return O.which === 'any' || (O.which === 'new' ? DONE[id] == null : DONE[id] === 0); });
  }
  function codesOf(key) {
    if (key === 'weak') return weak().map(function (x) { return x.c.code; });
    if (key.length === 1) return U.sets.filter(function (t) { return t.c === key; })[0].ch.map(function (_, i) { return key + (i + 1).toString(36); });
    return [key];
  }
  /* weakest first: many mistakes count for more in chapters UPSC asks from often */
  function weak() {
    return Object.keys(CH).map(function (k) { return { c: CH[k], s: score(CH[k].ids) }; })
      .filter(function (x) { return x.s.n >= 5 && x.s.p < 75; })
      .sort(function (a, b) { return (100 - b.s.p) * (4 + b.c.asked) - (100 - a.s.p) * (4 + a.c.asked); }).slice(0, 6);
  }
  function saved(key) { var a = g('upsc:practice-' + key); return a && !a.done && a.qids && a.qids.length && a.qids.every(function (id) { return KEY[id]; }) ? a : null; }

  function acts(key, n, noun) {
    var sv = saved(key);
    return '<div class="acts">' + (sv ? '<a href="#' + key + '" class="btn pri" data-go="' + key + '" data-res="1">' + tx('Resume', 'जारी रखें') + '</a>' : '') +
      (n ? '<a href="#' + key + '" class="btn' + (sv ? '' : ' pri') + '" data-go="' + key + '">' + tx('Practise ' + Math.min(n, O.n), Math.min(n, O.n) + ' प्रश्न हल करें') + '</a>' : '<span class="small muted">' + tx('nothing left here', 'यहाँ कुछ नहीं बचा') + '</span>') + (noun || '') + '</div>';
  }
  function bar(sc) { return sc.n ? '<div class="pg" style="grid-template-columns:minmax(0,1fr) auto;max-width:320px;padding:2px 0"><div class="bar"><span style="width:' + sc.p + '%"></span></div><span class="small">' + tx(sc.p + '% right of ' + sc.n, sc.n + ' में से ' + sc.p + '% सही') + '</span></div>' : ''; }
  function row(c) {
    var sc = score(c.ids), n = pool([c.code]).length, tot = c.ids.filter(allowed).length;
    var asked = c.asked ? tx('UPSC asked ' + c.asked + (c.asked === 1 ? ' question' : ' questions') + ' in ' + c.years + ' of 10 years', 'UPSC ने 10 में से ' + c.years + ' वर्षों में ' + c.asked + ' प्रश्न पूछे') : tx('Not asked by UPSC in 2017 to 2026', '2017 से 2026 तक UPSC ने नहीं पूछा');
    return '<div class="tr" id="u-' + c.code + '"><span class="bub' + (sc.n >= 10 && sc.p >= 75 ? ' done' : sc.n ? ' half' : '') + '" aria-hidden="true"></span><div><span class="nm">' + tx(c.n + '. ' + c.t, c.n + '. ' + c.th, 1) + '</span><div class="ds">' + asked + ' · ' + tx(tot + ' questions here', 'यहाँ ' + tot + ' प्रश्न') + '</div>' + bar(sc) + '</div>' +
      acts(c.code, n, '<a class="btn" href="' + c.set.f + '#s' + (c.n - 1) + '">' + tx('Read', 'पढ़ें') + '</a>') + '</div>';
  }
  function seg(name, list) {
    return '<div class="filters" role="group">' + list.map(function (x) { return '<button data-o="' + name + '" data-v="' + x[0] + '"' + (String(O[name]) === String(x[0]) ? ' class="on" aria-pressed="true"' : ' aria-pressed="false"') + '>' + tx(x[1], x[2]) + '</button>'; }).join('') + '</div>';
  }
  var open = {};
  function render() {
    read();
    var W = weak(), all = Object.keys(KEY).filter(function (id) { return UNIT[id]; }), sc = score(all), h = '';
    h += '<section class="sec"><h2>' + tx('Your weakest chapters', 'आपके सबसे कमज़ोर अध्याय') + '</h2>';
    if (W.length) {
      h += '<p class="sub">' + tx('Under 75% right, with chapters UPSC asks from often placed first. Read the chapter, then practise it.', 'जहाँ 75% से कम सही हैं; जिन अध्यायों से UPSC ज़्यादा पूछता है वे पहले। पहले अध्याय पढ़ें, फिर अभ्यास करें।', 1) + '</p>';
      h += '<div class="tl">' + W.map(function (x) {
        return '<div class="tr"><span class="bub half" aria-hidden="true"></span><div><span class="nm">' + tx(x.c.set.t + ': ' + x.c.t, x.c.set.th + ': ' + x.c.th, 1) + '</span>' + bar(x.s) + '</div>' + acts(x.c.code, pool([x.c.code]).length, '<a class="btn" href="' + x.c.set.f + '#s' + (x.c.n - 1) + '">' + tx('Read', 'पढ़ें') + '</a>') + '</div>'; }).join('') + '</div>';
      h += '<div class="row" style="margin-top:10px">' + acts('weak', pool(codesOf('weak')).length).replace(/Practise (\d+)/, 'Mix these chapters: $1').replace(/(\d+) प्रश्न हल करें/, 'इन अध्यायों से $1 प्रश्न') + '</div>';
    } else h += '<div class="empty">' + (sc.n ? tx('No weak chapter yet. A chapter is listed once you have answered 5 of its questions with under 75% right.', 'अभी कोई कमज़ोर अध्याय नहीं। किसी अध्याय के 5 प्रश्न हल करने पर 75% से कम सही हों, तो वह यहाँ आता है।', 1) : tx('Take any test on this site and your weak chapters appear here.', 'इस साइट का कोई भी टेस्ट दें, आपके कमज़ोर अध्याय यहाँ दिखेंगे।', 1)) + '</div>';
    h += '</section><section class="sec"><h2>' + tx('Choose what to practise', 'चुनें कि क्या अभ्यास करना है') + '</h2>';
    h += seg('src', [['all', 'All questions', 'सभी प्रश्न'], ['upsc', 'Real UPSC questions', 'UPSC के असली प्रश्न'], ['test', 'Subject tests', 'विषय टेस्ट'], ['ncert', 'NCERT', 'NCERT'], ['ca', 'Current affairs', 'करेंट अफेयर्स']]);
    h += seg('which', [['new', 'Not answered yet', 'जो अभी हल नहीं किए'], ['wrong', 'Answered wrongly', 'जो गलत हुए'], ['any', 'All', 'सभी']]);
    h += seg('n', [[10, '10 questions', '10 प्रश्न'], [25, '25', '25'], [50, '50', '50']]);
    h += '<p class="small muted">' + tx('Questions of a full mock join only after you have taken that mock.', 'पूरे मॉक के प्रश्न यहाँ तभी आते हैं जब आप वह मॉक दे चुके हों।', 1) + '</p>';
    h += U.sets.map(function (t) {
      var codes = codesOf(t.c), ids = []; codes.forEach(function (c) { ids = ids.concat(CH[c].ids); });
      var x = score(ids), asked = codes.reduce(function (a, c) { return a + CH[c].asked; }, 0);
      return '<details class="pr-set" data-c="' + t.c + '"' + (open[t.c] ? ' open' : '') + '><summary><b>' + tx(t.t, t.th) + '</b><span class="small muted">' + tx(codes.length + ' chapters · ' + asked + ' UPSC questions in 10 years', codes.length + ' अध्याय · 10 वर्षों में UPSC के ' + asked + ' प्रश्न') + (x.n ? ' · ' + tx(x.p + '% right of ' + x.n, x.n + ' में से ' + x.p + '% सही') : '') + '</span></summary>' +
        '<div class="row" style="margin:4px 0 10px">' + acts(t.c, pool(codes).length).replace(/Practise (\d+)/, 'Mix the whole subject: $1').replace(/(\d+) प्रश्न हल करें/, 'पूरे विषय से $1 प्रश्न') + '</div><div class="tl">' + codes.map(function (c) { return row(CH[c]); }).join('') + '</div></details>';
    }).join('') + '</section>';
    h += '<p class="small muted" style="margin-top:14px">' + tx('You have answered ' + sc.n + ' of ' + all.length + ' questions' + (sc.n ? ', ' + sc.p + '% right' : '') + '. Questions are matched to chapters by a program, so a few may sit in a neighbouring chapter.', 'आपने ' + all.length + ' में से ' + sc.n + ' प्रश्न हल किए' + (sc.n ? ', ' + sc.p + '% सही' : '') + '। प्रश्नों को अध्यायों से एक प्रोग्राम जोड़ता है, इसलिए कुछ प्रश्न पास के अध्याय में हो सकते हैं।', 1) + '</p>';
    var box = document.getElementById('pr'); box.innerHTML = h;
    box.querySelectorAll('[data-o]').forEach(function (b) { b.onclick = function () { var v = b.getAttribute('data-v'); O[b.getAttribute('data-o')] = b.getAttribute('data-o') === 'n' ? +v : v; s('upsc-practice', O); render(); }; });
    box.querySelectorAll('details').forEach(function (d) { d.ontoggle = function () { open[d.getAttribute('data-c')] = d.open; }; });
    box.querySelectorAll('[data-go]').forEach(function (a) { a.onclick = function (e) { e.preventDefault(); begin(a.getAttribute('data-go'), a.hasAttribute('data-res')); }; });
  }
  function begin(key, resume) {
    var sv = saved(key), ids = resume && sv ? sv.qids : shuffle(pool(codesOf(key))).slice(0, O.n);
    if (!ids.length) return;
    var kinds = {}, left = 0, have = {};
    ids.forEach(function (id) { kinds[KIND[id]] = 1; });
    (window.BANK || []).forEach(function (q) { have[q.k] = 1; });
    var need = Object.keys(kinds).filter(function (k) { return !have[k]; });
    document.getElementById('pr-wait').hidden = !need.length;
    function go() {
      var M = {}, c = CH[key], t = !c && key !== 'weak' ? U.sets.filter(function (x) { return x.c === key; })[0] : null;
      window.BANK.forEach(function (q) { M[q.id] = q; });
      document.getElementById('pr-wait').hidden = true; document.getElementById('pr-top').style.display = 'none';
      history.replaceState(null, '', '#' + key);
      window.UPSC.start({
        id: 'practice-' + key, mode: 'practice', back: 'practice.html', home: 'index.html', minutes: Math.max(5, Math.round(ids.length * 1.2)),
        title: 'Practice: ' + (c ? c.set.t + ', ' + c.t : t ? t.t : 'your weakest chapters'), title_hi: 'अभ्यास: ' + (c ? c.set.th + ', ' + c.th : t ? t.th : 'आपके सबसे कमज़ोर अध्याय'),
        desc: 'You see the explanation after each answer. Choose Exam mode below if you want it only at the end.', desc_hi: 'हर उत्तर के तुरंत बाद व्याख्या दिखती है। केवल अंत में देखनी हो तो नीचे परीक्षा मोड चुनें।',
        questions: ids.map(function (id) { return M[id]; }).filter(Boolean)
      });
    }
    if (!need.length) return go();
    left = need.length;
    need.forEach(function (k) {
      var e = document.createElement('script'); e.src = 'assets/bank-' + k + '.js';
      e.onload = function () { if (!--left) go(); };
      e.onerror = function () { document.getElementById('pr-wait').innerHTML = tx('The questions could not be loaded. Check your connection and try again.', 'प्रश्न लोड नहीं हो सके। कनेक्शन जाँचें और फिर कोशिश करें।'); };
      document.body.appendChild(e);
    });
  }
  function jump() {
    var k = location.hash.slice(1), c = CH[k];
    if (!c && !U.sets.some(function (t) { return t.c === k; })) return;
    open[k[0]] = true; render();
    var el = document.getElementById('u-' + k) || document.querySelector('[data-c="' + k[0] + '"]');
    if (el) { el.style.background = 'var(--brand2)'; el.scrollIntoView({ block: 'center' }); }
  }
  render(); jump();
  window.addEventListener('hashchange', function () { if (document.getElementById('pr-top').style.display !== 'none') jump(); });
  document.addEventListener('langchange', function () { if (document.getElementById('pr-top').style.display !== 'none') render(); });
})();
