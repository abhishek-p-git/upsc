/* Task board and day-by-day plan to Prelims.
   tasksFor(date, S) returns one day's tasks from the state S (what has been read and taken).
   Today's list is made once and kept, so ticking a task never swaps in a new one. The plan ahead is the same
   function run forward day by day, assuming each day gets done; miss a day and everything after it moves. */
(function () {
  'use strict';
  var D = window.TB, $ = function (i) { return document.getElementById(i); };
  function g(k) { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } }
  function sv(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  function ymd(d) { return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); }
  function at(s) { var p = s.split('-'); return new Date(+p[0], p[1] - 1, +p[2]); }
  function plus(d, n) { return new Date(d.getFullYear(), d.getMonth(), d.getDate() + n); }
  function gap(a, b) { return Math.round((b - a) / 864e5); }
  function esc(s) { return String(s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function bi(en, hi) { return '<span class="l-en">' + esc(en) + '</span>' + (hi ? '<span class="l-hi sub">' + esc(hi) + '</span>' : ''); }

  var now = new Date(), today = new Date(now.getFullYear(), now.getMonth(), now.getDate()), exam = at(D.exam), TK = ymd(today);
  var REVISE = at('2027-03-01'), FINAL = at('2027-05-01');
  var R = g('upsc-read') || {}, pace = g('upsc-tb-pace2') || 'auto', T = {};
  D.tests.forEach(function (t) { T[t.id] = t; });

  /* ---------- state ---------- */
  function start() {                       // as it stood this morning: what was done today still counts as today's work
    var S = { read: {}, taken: {}, best: {}, sim: false }, done = g('upsc-day:' + TK) || [];
    Object.keys(R).forEach(function (k) { if (R[k] < today.getTime()) S.read[k] = 1; });
    D.tests.concat([{ id: 'mock' }]).forEach(function (t) {
      var h = g('upsc-hist:' + t.id) || [], n = h.length - (done.indexOf(t.id) >= 0 ? 1 : 0);
      if (n > 0) { S.taken[t.id] = n; S.best[t.id] = h.slice(0, n).reduce(function (a, x) { return Math.max(a, x.s / (x.m || 1)); }, -1); }
    });
    return S;
  }
  function apply(L, S) { L.forEach(function (t) { if (t.read) S.read[t.read] = 1; if (t.test) { S.taken[t.test] = (S.taken[t.test] || 0) + 1; if (S.best[t.test] == null) S.best[t.test] = 0.5; } }); }
  function phase(d) { return d < REVISE ? 'build' : d < FINAL ? 'revise' : d < exam ? 'final' : 'exam'; }

  /* ---------- pieces of a day ---------- */
  // reading queue, subject by subject: detailed chapters, the short notes, then the NCERT chapters
  function units(S) {
    var q = [];
    D.blocks.forEach(function (b, i) {
      function add(detailed) { b.ch.forEach(function (k) { if (!S.read[k] && (D.ch[k].y != null) === detailed) q.push({ ch: D.ch[k], k: k, b: i }); }); }
      add(true);
      b.parts.forEach(function (p) { if (!S.read['n1:' + p.k]) q.push({ note: p, b: i }); });
      add(false);
    });
    return q;
  }
  function weight(d) { return d.getDay() === 0 ? 0 : d.getDay() === 6 ? 0.5 : 1; }
  function perDay(d, S, left) {
    if (pace !== 'auto') return Math.ceil(+pace * weight(d));
    var w = 0; for (var x = d; x < REVISE; x = plus(x, 1)) w += weight(x);
    return Math.min(8, Math.ceil(left / Math.max(w, 0.5) * weight(d)));
  }
  function noteTask(p, pass, verb, verbHi, tag) {
    var of = p.of > 1 ? ' (part ' + p.i + ' of ' + p.of + ')' : '', ofh = p.of > 1 ? ' (भाग ' + p.i + '/' + p.of + ')' : '';
    return { id: 'note:' + pass + ':' + p.k, read: 'n' + pass + ':' + p.k, u: p.u, t: verb + p.t + of, th: verbHi + p.th + ofh, tag: tag, m: p.m };
  }
  function chTasks(k, L) {                 // c.y: a detailed chapter of these notes, with c.y real UPSC questions; otherwise an NCERT chapter
    var c = D.ch[k], det = c.y != null;
    L.push({ id: 'read:' + k, read: k, u: c.u, t: 'Read ' + c.b + (det ? ' in detail' : '') + ', chapter ' + c.n + ': ' + c.t, th: 'पढ़ें: ' + c.bh + (det ? ' विस्तार से' : '') + ', अध्याय ' + c.n + ': ' + (c.th || c.t), tag: 'Read', m: c.m || 10 });
    if (c.q) L.push({ id: 'quiz:' + c.qid, test: c.qid, u: c.q, t: det ? 'Answer the UPSC questions on chapter ' + c.n + ' (' + c.y + ')' : 'Take the chapter ' + c.n + ' quiz', th: det ? 'अध्याय ' + c.n + ' पर UPSC के प्रश्न हल करें (' + c.y + ')' : 'अध्याय ' + c.n + ' की प्रश्नोत्तरी दें', tag: 'Quiz', m: det ? Math.max(5, Math.round(c.y * 1.5)) : 10 });
  }
  // least taken first, then the lowest best score; ties keep the list order
  function pick(S, f) {
    return D.tests.filter(f).map(function (t, i) { return [S.taken[t.id] || 0, S.best[t.id] == null ? -1 : S.best[t.id], i, t]; })
      .sort(function (a, b) { return a[0] - b[0] || a[1] - b[1] || a[2] - b[2]; }).map(function (x) { return x[3]; })[0] || null;
  }
  function kind(k) { return function (t) { return t.k === k; }; }
  function isCsatPyq(t) { return t.k === 'pyq' && /csat$/.test(t.id); }
  function isGsPyq(t) { return t.k === 'pyq' && !/csat$/.test(t.id); }
  function isDrill(t) { return t.k === 'csat' && /-drill-/.test(t.id); }
  function isCsatFull(t) { return t.k === 'csat' && !isDrill(t); }
  // the next untaken full paper: real papers (oldest first) and this site's fixed papers in turn
  function nextPaper(S, isReal, isFixed) {
    function next(f) { return D.tests.filter(function (t) { return f(t) && !S.taken[t.id]; }).sort(function (a, b) { return a.id < b.id ? -1 : 1; })[0]; }
    function done(f) { return D.tests.filter(function (t) { return f(t) && S.taken[t.id]; }).length; }
    var real = next(isReal), fixed = next(isFixed);
    return (done(isReal) <= done(isFixed) ? real || fixed : fixed || real) || null;
  }
  function csat(S) { return nextPaper(S, isCsatPyq, isCsatFull) || pick(S, function (t) { return isCsatPyq(t) || isCsatFull(t); }); }
  function drill(S) { return D.tests.filter(function (t) { return isDrill(t) && !S.taken[t.id]; })[0] || null; }
  function testTask(t) {
    if (!t) return null;
    var paper = t.k === 'pyq' || t.k === 'csat' || t.k === 'mock';
    return { id: 'test:' + t.id, test: t.id, u: t.u, t: (t.k === 'pyq' ? 'Solve the real paper: ' : 'Take the test: ') + t.t + ' (' + t.n + ' questions)', th: (t.k === 'pyq' ? 'असली प्रश्नपत्र हल करें: ' : 'टेस्ट दें: ') + (t.th || t.t) + ' (' + t.n + ' प्रश्न)', tag: 'Test', m: Math.round(t.n * (paper ? 1.2 : 1) / 10) * 10 + (t.n >= 80 ? 60 : 15) };
  }
  // a full GS paper: real papers (oldest first) and the fixed mocks in turn, then a random mock
  function fullGs(S) {
    var p = nextPaper(S, isGsPyq, kind('mock'));
    return p ? testTask(p) : { id: 'mock', test: 'mock', u: 'mock.html', t: 'Full-length GS mock (100 questions, 2 hours; try 9:30 to 11:30 like the real exam)', th: 'पूर्ण-लंबाई GS मॉक (100 प्रश्न, 2 घंटे; असली परीक्षा की तरह 9:30 से 11:30)', tag: 'Mock', m: 180 };
  }
  // test of a subject whose reading is finished
  function blockTest(S, left) {
    for (var i = 0; i < D.blocks.length; i++) {
      if (left.some(function (u) { return u.b === i; })) continue;
      var id = D.blocks[i].tests.filter(function (x) { return T[x] && !S.taken[x]; })[0];
      if (id) return T[id];
    }
    return null;
  }
  // later passes through the notes, pass by pass, so every page is seen again
  function reviseNotes(S, n, L) {
    for (var pass = 2; pass <= 7 && n > 0; pass++) D.parts.forEach(function (p) {
      if (n > 0 && !S.read['n' + pass + ':' + p.k]) { L.push(noteTask(p, pass, 'Revise the notes: ', 'नोट्स दोहराएँ: ', 'Revise')); n--; }
    });
  }

  /* ---------- one day ---------- */
  var MAPS = [['india/river', 'the rivers of India', 'भारत की नदियाँ'], ['world/strait', 'straits, canals and capes', 'जलडमरूमध्य, नहरें और अंतरीप'], ['india/park', 'national parks and reserves', 'राष्ट्रीय उद्यान और अभयारण्य'],
    ['world/asia', 'the countries of Asia', 'एशिया के देश'], ['india/water', 'dams, lakes and wetlands', 'बाँध, झीलें और आर्द्रभूमि'], ['world/sea', 'seas, gulfs and bays', 'सागर और खाड़ियाँ'], ['india/state', 'states and their neighbours', 'राज्य और उनके पड़ोसी'],
    ['world/africa', 'the countries of Africa', 'अफ़्रीका के देश'], ['india/pass', 'passes and gaps', 'दर्रे'], ['world/news', 'regions and cities in the news', 'चर्चित क्षेत्र और नगर'], ['india/hill', 'mountains, hills and glaciers', 'पर्वत, पहाड़ियाँ और हिमनद'],
    ['world/europe', 'the countries of Europe', 'यूरोप के देश'], ['india/energy', 'minerals and energy', 'खनिज और ऊर्जा'], ['world/lake', 'lakes and river mouths of the world', 'विश्व की झीलें और नदियों के मुहाने'], ['india/port', 'ports and space centres', 'बंदरगाह और अंतरिक्ष केंद्र'],
    ['world/relief', 'mountains, deserts and plateaus of the world', 'विश्व के पर्वत, मरुस्थल और पठार'], ['india/site', 'places of history and heritage', 'इतिहास और धरोहर के स्थान'], ['world/am', 'the Americas and Oceania', 'अमेरिका और ओशिआनिया'],
    ['india/sea', 'islands, gulfs and channels of India', 'भारत के द्वीप, खाड़ियाँ और चैनल'], ['world/island', 'islands and bases', 'द्वीप और सैन्य ठिकाने']];
  function tasksFor(d, S) {
    var L = [], dow = d.getDay(), ph = phase(d), key = ymd(d), toExam = gap(d, exam), main = null;
    D.ms.forEach(function (m) { if (m[0] === key && key !== D.exam) L.push({ id: 'ms:' + key, u: 'https://upsc.gov.in/', t: m[1] + ': check upsc.gov.in and apply online', th: m[2] + ': upsc.gov.in देखें और ऑनलाइन आवेदन करें', tag: 'Date', m: 0 }); });
    if (ph === 'exam') return key !== D.exam ? L : [{ id: 'exam', t: 'Prelims day: GS Paper I 9:30–11:30, CSAT 2:30–4:30. Carry your admit card and photo ID; reach early.', th: 'प्रारंभिक परीक्षा का दिन: GS प्रश्नपत्र I 9:30–11:30, CSAT 2:30–4:30। प्रवेश पत्र और फ़ोटो पहचान पत्र साथ रखें; समय से पहले पहुँचें।', tag: 'Exam', m: 240 }];
    var left = units(S);
    if (ph === 'build') {
      left.slice(0, perDay(d, S, left.length)).forEach(function (u) { if (u.note) L.push(noteTask(u.note, 1, 'Read the notes: ', 'नोट्स पढ़ें: ', 'Read')); else chTasks(u.k, L); });
      if (!left.length && dow) { D.more.filter(function (k) { return !S.read[k]; }).slice(0, 2).forEach(function (k) { chTasks(k, L); }); reviseNotes(S, 1, L); }
      if (dow === 0) main = fullGs(S);
      else main = testTask(blockTest(S, left) || (dow === 2 ? pick(S, kind('ca')) : dow === 4 ? pick(S, kind('map')) : dow === 5 ? drill(S) : dow === 6 ? csat(S) : null));
    } else if (toExam > 2) {
      left.slice(0, 3).forEach(function (u) { if (u.note) L.push(noteTask(u.note, 1, 'Read the notes: ', 'नोट्स पढ़ें: ', 'Read')); else chTasks(u.k, L); });
      reviseNotes(S, Math.max(1, Math.ceil(D.parts.length / (ph === 'revise' ? 25 : 18))), L);
      if (ph === 'revise') {
        if (!left.length && dow !== 0 && dow !== 3) D.more.filter(function (k) { return !S.read[k]; }).slice(0, 1).forEach(function (k) { chTasks(k, L); });
        main = dow === 0 || dow === 3 ? fullGs(S) : testTask(dow === 1 ? pick(S, kind('gs')) : dow === 2 ? pick(S, kind('ca')) : dow === 4 ? pick(S, kind('map')) : dow === 5 ? drill(S) || pick(S, kind('gs')) : csat(S));
      } else main = toExam % 2 ? fullGs(S) : toExam % 4 === 0 ? testTask(csat(S)) : testTask(pick(S, function (t) { return t.k === 'gs' || t.k === 'ca'; }));
    }
    if (main) L.push(main);
    // current affairs: the oldest set not yet taken
    var c = D.tests.filter(function (t) { return t.k === 'live' && t.d && !/month/.test(t.id) && !S.taken[t.id]; }).sort(function (a, b) { return a.d < b.d ? -1 : 1; })[0];
    if (c) {
      if (c.g) L.push({ id: 'dig:' + c.id, u: c.u.replace(/[^/]+$/, '') + c.g, t: 'Read the news digest: ' + c.t, th: 'समाचार सार पढ़ें: ' + (c.th || c.t), tag: 'CA', m: 10 });
      L.push({ id: 'test:' + c.id, test: c.id, u: c.u, t: 'Take the current-affairs set: ' + c.t, th: 'करेंट अफेयर्स सेट दें: ' + (c.th || c.t), tag: 'CA', m: 30 });
    } else if (S.sim && d.getDate() % 3 === 2) L.push({ id: 'live', u: 'ca-live/index.html', t: 'Read the digest and take the new current-affairs set', th: 'समाचार सार पढ़ें और नया करेंट अफेयर्स सेट दें', tag: 'CA', m: 40 });
    // the chapters the reader gets wrong most, once some tests have been taken
    if (toExam > 2 && Object.keys(S.taken).length && (ph === 'build' ? dow === 3 : dow === 2 || dow === 5)) L.push({ id: 'weak', u: 'practice.html', test: 'practice', t: 'Practise your weakest chapters (10 to 25 questions)', th: 'अपने सबसे कमज़ोर अध्यायों का अभ्यास करें (10 से 25 प्रश्न)', tag: 'Revise', m: 25 });
    // the map: one layer of the atlas twice a week, so that all twenty come round twice before the exam
    if (toExam > 2 && (dow === 1 || dow === 4)) {
      var a = MAPS[(((21 - Math.floor(toExam / 7)) * 2 + (dow === 4 ? 1 : 0)) % MAPS.length + MAPS.length) % MAPS.length];
      L.push({ id: 'map', u: 'atlas.html#' + a[0] + '/learn', t: 'Map atlas: learn and find ' + a[1], th: 'मानचित्र एटलस: सीखें और ढूँढें: ' + a[2], tag: 'Map', m: 12 });
    }
    // single statements, three times a week: most UPSC questions are lists of statements
    if (toExam > 2 && (dow === 2 || dow === 5 || dow === 0)) L.push({ id: 'tf', u: 'truefalse.html', test: 'truefalse', t: 'Right or wrong? Judge 20 statements', th: 'सही या गलत? 20 कथन जाँचें', tag: 'Revise', m: 8 });
    // government schemes: one topic every Saturday, so that all eleven come round before the exam
    if (toExam > 2 && dow === 6) {
      var sc = D.sch[(((21 - Math.floor(toExam / 7)) % D.sch.length) + D.sch.length) % D.sch.length];
      L.push({ id: 'sch', u: 'schemes.html#' + sc[0], t: 'Government schemes: read and take the quiz: ' + sc[1], th: 'सरकारी योजनाएँ: पढ़ें और क्विज़ दें: ' + sc[2], tag: 'Revise', m: 20 });
    }
    // daily recall
    var due = S.sim ? 0 : SRS.dueIds(g('upsc-wrong')).length;
    if (due) L.push({ id: 'rev', u: 'revision.html', test: 'revision', t: 'Retest the mistakes due today (' + due + ')', th: 'आज की ग़लतियाँ दोबारा परखें (' + due + ')', tag: 'Revise', m: Math.min(60, Math.max(5, Math.round(due * 0.8))) });
    else if (S.sim) L.push({ id: 'rev', u: 'revision.html', t: 'Retest the mistakes due that day', th: 'उस दिन की ग़लतियाँ दोबारा परखें', tag: 'Revise', m: 15 });
    L.push({ id: 'cards', u: 'flashcards.html', test: 'flashcards', t: 'Flashcards: the cards due' + (toExam > 21 ? ' and today’s new ones' : ''), th: 'फ़्लैशकार्ड: आज दोहराने वाले' + (toExam > 21 ? ' और नए कार्ड' : ' कार्ड'), tag: 'Revise', m: 15 });
    if (toExam <= 2) L.push({ id: 'rest', t: 'No new material and no full test. Check your admit card, centre and route, and sleep on time.', th: 'कोई नई सामग्री या पूरा टेस्ट नहीं। प्रवेश पत्र, केंद्र और रास्ता जाँचें, और समय पर सोएँ।', tag: 'Rest', m: 0 });
    return L;
  }

  /* ---------- today ---------- */
  function todayList(fresh) {
    var K = 'upsc-tb-list:' + TK, x = g(K);
    if (x && x.v === D.v && !fresh) return x.L;
    var L = tasksFor(today, start());
    try { Object.keys(localStorage).forEach(function (k) { if (k.indexOf('upsc-tb-list:') === 0 && k !== K) localStorage.removeItem(k); }); } catch (e) {}
    sv(K, { v: D.v, L: L });
    return L;
  }
  function doneAuto(t) {
    if (t.read) return !!R[t.read];
    if (!t.test) return false;
    var dl = g('upsc-day:' + TK) || [];
    return dl.indexOf(t.test) >= 0 || (t.test === 'revision' && dl.some(function (x) { return x === 'revision-due' || x === 'revision-wrong'; })) || (t.test === 'practice' && dl.some(function (x) { return x.indexOf('practice-') === 0; }));
  }
  function hours(L) { var m = L.reduce(function (a, t) { return a + (t.m || 0); }, 0); return m < 60 ? [m + ' min', m + ' मिनट'] : [(Math.round(m / 30) / 2) + ' h', (Math.round(m / 30) / 2) + ' घंटे']; }
  function render() {
    var L = todayList(), M = g('upsc-tb:' + TK) || {}, done = 0;
    $('tasks').innerHTML = L.map(function (t) {
      var ok = doneAuto(t) || !!M[t.id]; if (ok) done++;
      return '<label class="task' + (ok ? ' ok' : '') + '"><input type="checkbox" data-id="' + esc(t.id) + '"' + (t.read ? ' data-read="' + esc(t.read) + '"' : '') + (ok ? ' checked' : '') + '><span class="tg">' + esc(t.tag || '') + '</span><span class="tx">' + bi(t.t, t.th) + '</span>' +
        (t.u ? '<a class="btn" href="' + esc(t.u) + '">' + bi('Open', 'खोलें') + '</a>' : '') + '</label>';
    }).join('') || '<p class="sub">' + bi('Nothing scheduled. Rest well.', 'आज कुछ निर्धारित नहीं। अच्छी तरह आराम करें।') + '</p>';
    $('bar').style.width = (L.length ? Math.round(done * 100 / L.length) : 0) + '%';
    var h = hours(L);
    $('cnt').innerHTML = bi(done + ' of ' + L.length + ' done · about ' + h[0], L.length + ' में से ' + done + ' पूरे · लगभग ' + h[1]);
    $('tasks').querySelectorAll('input').forEach(function (c) {
      c.onchange = function () {
        var id = c.getAttribute('data-id'), rk = c.getAttribute('data-read');
        if (rk) { if (c.checked) R[rk] = Date.now(); else delete R[rk]; sv('upsc-read', R); } else { M[id] = c.checked; sv('upsc-tb:' + TK, M); }
        render();
      };
    });
    sv('upsc-tbsum:' + TK, { d: done, n: L.length });
    var all = Object.keys(D.ch).filter(function (k) { return D.ch[k].y == null; }), rd = all.filter(function (k) { return R[k]; }).length;
    $('ncp').innerHTML = bi('NCERT chapters read: ' + rd + ' of ' + all.length, 'पढ़े गए NCERT अध्याय: ' + all.length + ' में से ' + rd);
    week();
  }
  function week() {
    var out = '', streak = 0;
    for (var i = 6; i >= 0; i--) {
      var d = plus(today, -i), r = g('upsc-tbsum:' + ymd(d)), p = r && r.n ? Math.round(r.d * 100 / r.n) : 0;
      out += '<div class="wd' + (i === 0 ? ' now' : '') + '"><b>' + ['Su', 'Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa'][d.getDay()] + '</b><i style="height:' + Math.max(4, p) + '%"></i><span>' + p + '%</span></div>';
    }
    for (var j = 0; j < 365; j++) { var r2 = g('upsc-tbsum:' + ymd(plus(today, -j))); if (r2 && r2.n && r2.d >= r2.n) streak++; else if (j > 0) break; }
    $('week').innerHTML = out;
    $('streak').innerHTML = bi('Streak: ' + streak + ' day' + (streak === 1 ? '' : 's') + ' with every task done', 'लगातार ' + streak + ' दिन सभी काम पूरे');
  }

  /* ---------- the plan ahead ---------- */
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'], MONH = ['जन', 'फ़र', 'मार्च', 'अप्रै', 'मई', 'जून', 'जुला', 'अग', 'सित', 'अक्टू', 'नव', 'दिस'];
  var DAY = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'], DAYH = ['रवि', 'सोम', 'मंगल', 'बुध', 'गुरु', 'शुक्र', 'शनि'];
  function ahead() {
    var S = start(), weeks = [], cur = null, finish = null, d;
    apply(todayList(), S); S.sim = true;
    if (!units(S).length) finish = today;
    for (d = plus(today, 1); d <= exam; d = plus(d, 1)) {
      var L = tasksFor(d, S); apply(L, S);
      if (!finish && !units(S).length) finish = d;
      if (!cur || d.getDay() === 1) { cur = { a: d, days: [] }; weeks.push(cur); }
      cur.days.push([d, L]); cur.b = d;
    }
    $('fin').innerHTML = finish ? bi('At this pace the notes and the first-priority NCERT chapters are finished on ' + finish.getDate() + ' ' + MON[finish.getMonth()] + '.', 'इस गति से नोट्स और पहली प्राथमिकता वाले NCERT अध्याय ' + finish.getDate() + ' ' + MONH[finish.getMonth()] + ' को पूरे होंगे।')
      : bi('At this pace the first reading is not finished before the exam. Choose more units a day.', 'इस गति से पहला पाठ परीक्षा से पहले पूरा नहीं होगा। प्रतिदिन अधिक इकाइयाँ चुनें।');
    var NAMES = { build: ['Build', 'नींव'], revise: ['Revise and test', 'दोहराव और टेस्ट'], final: ['Final revision', 'अंतिम दोहराव'], exam: ['Exam', 'परीक्षा'] };
    $('ahead').innerHTML = weeks.map(function (w, i) {
      var ph = NAMES[phase(w.a)];
      return '<details class="wk"' + (i === 0 ? ' open' : '') + '><summary><b>' + bi(w.a.getDate() + ' ' + MON[w.a.getMonth()] + ' – ' + w.b.getDate() + ' ' + MON[w.b.getMonth()], w.a.getDate() + ' ' + MONH[w.a.getMonth()] + ' – ' + w.b.getDate() + ' ' + MONH[w.b.getMonth()]) + '</b> <span class="muted">' + bi(ph[0], ph[1]) + '</span></summary>' +
        w.days.map(function (x) {
          var h = hours(x[1]);
          return '<div class="dy"><div class="dd"><b>' + bi(DAY[x[0].getDay()] + ' ' + x[0].getDate() + ' ' + MON[x[0].getMonth()], DAYH[x[0].getDay()] + ' ' + x[0].getDate() + ' ' + MONH[x[0].getMonth()]) + '</b><span class="muted">' + bi(h[0], h[1]) + '</span></div><ul>' +
            x[1].map(function (t) { return '<li>' + (t.u ? '<a href="' + esc(t.u) + '">' + bi(t.t, t.th) + '</a>' : bi(t.t, t.th)) + '</li>'; }).join('') + '</ul></div>';
        }).join('') + '</details>';
    }).join('');
  }

  var PN = { build: ['Build the base: notes, NCERTs and a test after each subject', 'नींव: नोट्स, NCERT और हर विषय के बाद टेस्ट'], revise: ['Revise and test: full papers twice a week, CSAT every Saturday', 'दोहराव और टेस्ट: हफ़्ते में दो पूरे प्रश्नपत्र, हर शनिवार CSAT'], final: ['Final weeks: full papers, CSAT, quick revision', 'अंतिम सप्ताह: पूरे प्रश्नपत्र, CSAT, त्वरित दोहराव'], exam: ['Exam day', 'परीक्षा का दिन'] }[phase(today)];
  var left = gap(today, exam);
  $('ph').innerHTML = bi(PN[0], PN[1]);
  $('left').innerHTML = bi(left > 0 ? left + ' days to Prelims' : 'Prelims', left > 0 ? 'प्रारंभिक परीक्षा में ' + left + ' दिन' : 'प्रारंभिक परीक्षा');
  $('dt').textContent = today.toLocaleDateString(undefined, { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' });
  var ps = $('pace'); ps.value = String(pace);
  ps.onchange = function () { pace = ps.value; sv('upsc-tb-pace2', pace); todayList(true); render(); ahead(); };
  render(); ahead();
  /* scores live only in this browser: remind the reader when there is something to lose and no recent backup */
  (function () {
    var n = Object.keys(R).length, last = +g('upsc-backup') || 0; try { for (var i = 0; i < localStorage.length; i++) if (localStorage.key(i).indexOf('upsc-hist:') === 0) n++; } catch (e) {}
    if (n < 5 || Date.now() - last < 14 * 864e5) return;
    $('bkn').hidden = false;
    $('bkn').innerHTML = (last ? bi('Your last backup is more than two weeks old.', 'आपका पिछला बैकअप दो सप्ताह से पुराना है।') : bi('Your scores are kept only in this browser and have no backup yet.', 'आपके अंक केवल इसी ब्राउज़र में हैं और उनका अभी कोई बैकअप नहीं है।')) + ' <a href="app.html">' + bi('Save a backup file', 'बैकअप फ़ाइल बनाएँ') + '</a>';
  })();
})();
