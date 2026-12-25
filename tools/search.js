/* Question explorer: search the whole bank (English and Hindi). */
(function () {
  'use strict';
  var B = [], idx = [], left = window.BANKS.length, PER = 25, page = 0, hits = [];
  var q = document.getElementById('q'), sub = document.getElementById('sub'), ans = document.getElementById('ans');
  var res = document.getElementById('res'), cnt = document.getElementById('cnt'), pg = document.getElementById('pg');
  var L = 'abcd';
  function lang() { return (window.SITE_LANG && window.SITE_LANG()) || 'both'; }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }).replace(/\*{1,2}([^\s*](?:[^*\n]*[^\s*])?)\*{1,2}/g, '<em>$1</em>'); }
  function tx(en, hi, block) {
    var l = lang();
    if (l === 'hi' && hi) return esc(hi);
    if (l === 'en' || !hi) return esc(en);
    return esc(en) + (block ? '<div class="hiq">' + esc(hi) + '</div>' : ' <span class="hi-in">/ ' + esc(hi) + '</span>');
  }
  // the bank comes in parts: each part is searchable as soon as it has loaded
  function take() {
    B = window.BANK || [];
    for (var i = idx.length; i < B.length; i++) {
      var x = B[i], h = x.h || {};
      idx.push([x.q, x.o.join(' '), x.t, x.s, x.ex, h.q || '', (h.o || []).join(' '), h.t || '', h.ex || ''].join(' ').toLowerCase());
    }
  }
  function card(x) {
    var h = x.h || {}, open = ans.checked ? ' open' : '';
    var opts = x.o.map(function (o, k) { return '<li' + (ans.checked && (k === x.a || k === x.b) ? ' class="ok"' : '') + '><b>(' + L[k] + ')</b> ' + tx(o, (h.o || [])[k], true) + '</li>'; }).join('');
    return '<div class="qcard"><div class="meta"><span>' + esc(x.s) + ' / ' + tx(x.t, h.t) + '</span><a href="' + esc(x.f) + '">' + esc(x.id) + '</a></div>' +
      '<div class="q">' + QTEXT(x, lang(), 'hiq') + '</div><ol>' + opts + '</ol>' +
      '<details' + open + '><summary>' + tx('Answer and explanation', 'उत्तर और व्याख्या') + '</summary><div class="ex"><b>(' + (x.x ? 'x' : L[x.a] + (x.b != null ? ' / ' + L[x.b] : '')) + ')</b> ' + tx(x.ex, h.ex, true) + '</div></details></div>';
  }
  function render() {
    var l = lang(), more = left ? (l === 'hi' ? ' बाकी प्रश्न लोड हो रहे हैं…' : ' Loading the rest…') : '';
    if (!hits.length) {
      cnt.textContent = (q.value || sub.value ? (l === 'hi' ? 'कोई प्रश्न नहीं मिला। कम या अलग शब्द आज़माएँ।' : 'No questions match. Try fewer or different words.') : (l === 'hi' ? B.length + ' प्रश्न खोजने के लिए तैयार।' : B.length + ' questions ready to search.')) + more;
      res.innerHTML = ''; pg.innerHTML = ''; return;
    }
    var pages = Math.ceil(hits.length / PER);
    cnt.textContent = (l === 'hi' ? hits.length + ' प्रश्न मिले' : hits.length + ' questions found') + (pages > 1 ? (l === 'hi' ? ', पृष्ठ ' : ', page ') + (page + 1) + '/' + pages : '') + more;
    res.innerHTML = hits.slice(page * PER, page * PER + PER).map(function (i) { return card(B[i]); }).join('');
    var p = '';
    if (pages > 1) {
      p += '<button class="btn" data-p="' + (page - 1) + '"' + (page ? '' : ' disabled') + '>' + (l === 'hi' ? 'पिछला' : 'Previous') + '</button>';
      p += '<button class="btn" data-p="' + (page + 1) + '"' + (page < pages - 1 ? '' : ' disabled') + '>' + (l === 'hi' ? 'अगला' : 'Next') + '</button>';
    }
    pg.innerHTML = p;
    pg.querySelectorAll('button').forEach(function (b) { b.onclick = function () { page = +b.getAttribute('data-p'); render(); window.scrollTo(0, 0); }; });
  }
  function run(keep) {
    var terms = q.value.toLowerCase().split(/\s+/).filter(Boolean), s = sub.value;
    hits = []; if (keep !== true) page = 0;
    if (terms.length || s) {
      for (var i = 0; i < B.length; i++) {
        if (s && B[i].s !== s) continue;
        var ok = true;
        for (var j = 0; j < terms.length; j++) if (idx[i].indexOf(terms[j]) < 0) { ok = false; break; }
        if (ok) hits.push(i);
      }
    }
    render();
    try { history.replaceState(null, '', q.value ? '?q=' + encodeURIComponent(q.value) : location.pathname); } catch (e) {}
  }
  var t;
  q.addEventListener('input', function () { clearTimeout(t); t = setTimeout(run, 220); });
  sub.addEventListener('change', function () { run(); });
  ans.addEventListener('change', render);
  document.addEventListener('langchange', render);
  var m = /[?&]q=([^&]+)/.exec(location.search);
  if (m) q.value = decodeURIComponent(m[1].replace(/\+/g, ' '));
  run();
  (function next(i) {
    if (i >= window.BANKS.length) return;
    var e = document.createElement('script');
    e.src = window.BANKS[i];
    e.onload = e.onerror = function () { left--; take(); run(true); next(i + 1); };
    document.body.appendChild(e);
  })(0);
  q.focus();
})();
