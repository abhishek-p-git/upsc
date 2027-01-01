/* Mains answer writing. Saved under "upsc-mains": {question id: {t: text, d: day finished, c: [checks], s: own marks, p: 1 if on paper}} */
(function () {
  var M = window.MAINS, root = document.getElementById('mw'), KEY = 'upsc-mains', D = {};
  try { D = JSON.parse(localStorage.getItem(KEY)) || {}; } catch (e) {}
  function save() { try { localStorage.setItem(KEY, JSON.stringify(D)); } catch (e) {} }
  function bi(a, b) { return '<span class="l-en">' + a + '</span><span class="l-hi sub">' + b + '</span>'; }
  var by = {}, ids = {}; M.q.forEach(function (q) { (by[q.p] = by[q.p] || []).push(q); ids[q.id] = q; });
  // Monday GS I, Tuesday GS II, Wednesday GS III, Thursday GS IV, Friday GS II, Saturday GS III, Sunday: plan an essay
  var WEEK = ['essay', 'gs1', 'gs2', 'gs3', 'gs4', 'gs2', 'gs3'], DAY = 864e5;
  function dayNo(d) { return Math.floor((Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) - Date.UTC(2027, 0, 1)) / DAY); }
  function today() {
    var n = Math.max(0, dayNo(new Date())), start = new Date(2027, 0, 1).getDay(), count = {}, p = 'gs1', i;
    for (i = 0; i <= n; i++) { p = WEEK[(start + i) % 7]; if (!by[p]) p = 'gs1'; count[p] = (count[p] || 0) + 1; }
    return by[p][(count[p] - 1) % by[p].length];
  }
  function stamp() { var d = new Date(); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); }
  function words(t) { t = t.trim(); return t ? t.split(/\s+/).length : 0; }
  var CHECK = [
    ['I answered every part of the question.', 'मैंने प्रश्न के हर भाग का उत्तर दिया।'],
    ['I did what the last word asks (discuss, examine, comment ...).', 'मैंने वही किया जो निर्देश शब्द कहता है (विवेचना, परीक्षण, टिप्पणी ...)।'],
    ['The opening is two or three lines and to the point.', 'शुरुआत दो-तीन पंक्तियों की और सीधे विषय पर है।'],
    ['Headings or clear paragraphs show the parts.', 'शीर्षक या स्पष्ट अनुच्छेद भागों को दिखाते हैं।'],
    ['Each main point has a fact, a place, a law or an example.', 'हर मुख्य बिंदु के साथ तथ्य, स्थान, क़ानून या उदाहरण है।'],
    ['Where the question allows two views, both are there.', 'जहाँ दो मत संभव हैं, वहाँ दोनों हैं।'],
    ['There is a small map, diagram or table if it helps.', 'जहाँ काम आए वहाँ छोटा मानचित्र, आरेख या तालिका है।'],
    ['The ending says what should be done or what follows.', 'अंत बताता है कि क्या किया जाए या निष्कर्ष क्या है।'],
    ['I stayed near the word limit and finished in time.', 'मैं शब्द सीमा के पास रहा/रही और समय पर पूरा किया।']];
  var tick = null, left = 0, cur = null;
  function fmt(s) { var a = Math.abs(s); return (s < 0 ? '−' : '') + Math.floor(a / 60) + ':' + String(a % 60).padStart(2, '0'); }
  function plain(h) { var d = document.createElement('div'); d.innerHTML = h.replace(/<br>/g, '\n'); return d.textContent; }

  function show(q) {
    cur = q; clearInterval(tick); tick = null;
    var w = M.w[q.m][0], mins = M.w[q.m][1], r = D[q.id] || {}, isToday = q === today();
    left = mins * 60;
    var wl = q.m === 125 ? '1,000–1,200' : w;
    root.className = 'mw';
    root.innerHTML = '<div class="mw-bar"><select id="mw-p" aria-label="Paper">' + Object.keys(M.p).filter(function (k) { return by[k]; }).map(function (k) {
      return '<option value="' + k + '"' + (k === q.p ? ' selected' : '') + '>' + M.p[k][0] + ' / ' + M.p[k][1] + '</option>'; }).join('') + '</select>'
      + '<select id="mw-q" aria-label="Question">' + by[q.p].map(function (x) {
        return '<option value="' + x.id + '"' + (x === q ? ' selected' : '') + '>' + (D[x.id] && D[x.id].d ? '✓ ' : '') + x.y + ' · ' + x.n + ' · ' + plain(x.q).replace(/\s+/g, ' ').slice(0, 60) + '…</option>'; }).join('') + '</select>'
      + (isToday ? '<span class="tag">' + bi('Today’s question', 'आज का प्रश्न') + '</span>' : '<button class="btn" id="mw-today">' + bi('Today’s question', 'आज का प्रश्न') + '</button>') + '</div>'
      + '<div class="card"><div class="mq-h"><b>' + M.p[q.p][0] + ', ' + q.y + '</b><span class="tag">' + bi(q.m + ' marks', q.m + ' अंक') + '</span><span class="tag">' + bi(wl + ' words', wl + ' शब्द') + '</span><span class="tag">' + bi('about ' + mins + ' minutes', 'लगभग ' + mins + ' मिनट') + '</span></div>'
      + '<div class="mq-q"><p class="l-en">' + q.q + '</p><p class="l-hi sub" lang="hi">' + q.qh + '</p></div>'
      + '<div class="mw-bar" style="margin-top:10px"><span class="mw-clock" id="mw-c" role="timer">' + fmt(left) + '</span><button class="btn pri" id="mw-go">' + bi('Start', 'शुरू करें') + '</button><button class="btn" id="mw-re">' + bi('Reset', 'फिर से') + '</button><span class="mw-wc" id="mw-w"></span></div>'
      + '<textarea id="mw-t" spellcheck="true" placeholder="Write here in English or Hindi, or write on paper and tick the box below. / यहाँ लिखें, या काग़ज़ पर लिखकर नीचे निशान लगाएँ।" aria-label="Your answer"></textarea>'
      + '<label class="row" style="margin-top:8px"><input type="checkbox" id="mw-pp"' + (r.p ? ' checked' : '') + '> ' + bi('I wrote it on paper', 'मैंने इसे काग़ज़ पर लिखा') + '</label>'
      + '<h2>' + bi('Check it yourself', 'स्वयं जाँचें') + '</h2><ul class="mw-ck">' + CHECK.map(function (c, i) {
        return '<li><label><input type="checkbox" data-c="' + i + '"' + ((r.c || []).indexOf(i) >= 0 ? ' checked' : '') + '><span>' + bi(c[0], c[1]) + '</span></label></li>'; }).join('') + '</ul>'
      + '<div class="row"><button class="btn pri" id="mw-ok">' + bi('Save as finished', 'पूरा हुआ, सहेजें') + '</button><button class="btn" id="mw-cp">' + bi('Copy for feedback', 'राय लेने के लिए कॉपी करें') + '</button><span id="mw-m" class="small muted" role="status"></span></div>'
      + (q.o ? '<details id="mw-o"><summary>' + bi('Outline of a good answer', 'अच्छे उत्तर की रूपरेखा') + '</summary><div class="mo"><div class="l-en">' + q.o + '</div><div class="l-hi" lang="hi">' + q.oh + '</div></div></details>'
        : '<p class="small muted">' + bi('The outline for this year is not ready yet. Copy your answer for feedback instead.', 'इस वर्ष की रूपरेखा अभी तैयार नहीं है। राय लेने के लिए अपना उत्तर कॉपी करें।') + '</p>') + '</div>'
      + '<p class="small muted" id="mw-n"></p>';
    var $ = function (i) { return document.getElementById(i); }, t = $('mw-t');
    t.value = r.t || '';
    function count() { var n = words(t.value); $('mw-w').innerHTML = n ? bi(n + ' of ' + wl + ' words', wl + ' में से ' + n + ' शब्द') : ''; $('mw-w').classList.toggle('over', n > w * 1.15); }
    function rec() { return D[q.id] = D[q.id] || {}; }
    function done() { var n = Object.keys(D).filter(function (k) { return D[k].d; }).length; $('mw-n').innerHTML = n ? bi('Answers finished so far: ' + n, 'अब तक पूरे किए उत्तर: ' + n) : ''; }
    function say(a, b) { $('mw-m').innerHTML = bi(a, b); }
    count(); done();
    t.oninput = function () { rec().t = t.value; save(); count(); if (!tick && left === mins * 60) $('mw-go').click(); };
    $('mw-go').onclick = function () {
      if (tick) { clearInterval(tick); tick = null; $('mw-go').innerHTML = bi('Go on', 'जारी रखें'); return; }
      $('mw-go').innerHTML = bi('Pause', 'रोकें');
      tick = setInterval(function () { left--; $('mw-c').textContent = fmt(left); $('mw-c').classList.toggle('over', left < 0); }, 1000);
    };
    $('mw-re').onclick = function () { clearInterval(tick); tick = null; left = mins * 60; $('mw-c').textContent = fmt(left); $('mw-c').classList.remove('over'); $('mw-go').innerHTML = bi('Start', 'शुरू करें'); };
    root.querySelectorAll('[data-c]').forEach(function (x) { x.onchange = function () { rec().c = [].filter.call(root.querySelectorAll('[data-c]'), function (y) { return y.checked; }).map(function (y) { return +y.getAttribute('data-c'); }); save(); }; });
    $('mw-pp').onchange = function () { rec().p = this.checked ? 1 : 0; save(); };
    $('mw-ok').onclick = function () {
      if (!t.value.trim() && !$('mw-pp').checked) { say('Write something first, or tick “I wrote it on paper”.', 'पहले कुछ लिखें, या “काग़ज़ पर लिखा” पर निशान लगाएँ।'); return; }
      rec().d = stamp(); save(); if (tick) $('mw-go').click(); say('Saved in this browser.', 'इस ब्राउज़र में सहेजा गया।'); done(); if ($('mw-o')) $('mw-o').open = true;
    };
    $('mw-cp').onclick = function () {
      var x = 'Please check my UPSC Mains answer. Tell me what is missing, what is wrong, and how many marks it might get out of ' + q.m + '.\n\nQuestion (' + M.p[q.p][0] + ', ' + q.y + ', ' + q.m + ' marks, ' + wl + ' words):\n' + plain(q.q) + '\n\nMy answer (' + words(t.value) + ' words):\n' + (t.value.trim() || '[paste or photograph your handwritten answer here]');
      var ok = function () { say('Copied. Paste it in your chat with Claude.', 'कॉपी हो गया। इसे Claude की चैट में चिपकाएँ।'); };
      var old = function () { var a = document.createElement('textarea'); a.value = x; document.body.appendChild(a); a.select(); try { document.execCommand('copy'); ok(); } catch (e) { say('Could not copy. Select your answer and copy it by hand.', 'कॉपी नहीं हुआ। अपना उत्तर चुनकर हाथ से कॉपी करें।'); } a.remove(); };
      if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(x).then(ok, old); else old();
    };
    $('mw-p').onchange = function () { go(by[this.value].filter(function (x) { return !(D[x.id] && D[x.id].d); })[0] || by[this.value][0]); };
    $('mw-q').onchange = function () { go(ids[this.value]); };
    if ($('mw-today')) $('mw-today').onclick = function () { go(today()); };
  }
  function go(q) { if (location.hash.slice(1) === q.id) show(q); else location.hash = q.id; }
  function route() { show(ids[location.hash.slice(1)] || today()); }
  addEventListener('hashchange', route); route();
})();
