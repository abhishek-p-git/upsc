/* The test engine draws into the same page, so ids here start with rv- to keep them apart.
   Revision: mistakes from every submitted test (spaced repetition, see srs.js) and bookmarks, with a "practise as a test" option. */
(function () {
  'use strict';
  var B = window.BANK || [], M = {}, L = 'abcd', arm = false;
  var tab = { '#bm': 'bm', '#all': 'wrong' }[location.hash] || 'due';
  B.forEach(function (q) { M[q.id] = q; });
  function g(k) { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } }
  function s(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  function lang() { return (window.SITE_LANG && window.SITE_LANG()) || 'both'; }
  function esc(x) { return String(x == null ? '' : x).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }).replace(/\*{1,2}([^\s*](?:[^*\n]*[^\s*])?)\*{1,2}/g, '<em>$1</em>'); }
  function tx(en, hi, block) {
    var l = lang();
    if (l === 'hi' && hi) return esc(hi);
    if (l === 'en' || !hi) return esc(en);
    return esc(en) + (block ? '<div class="hiq">' + esc(hi) + '</div>' : ' <span class="hi-in">/ ' + esc(hi) + '</span>');
  }
  var TITLES = {
    due: ['Revision: due today', 'दोहराव: आज के प्रश्न', 'Get a question right and it returns after a longer gap: 3, 7, then 21 days. Get it wrong and it returns tomorrow.', 'सही करने पर प्रश्न लंबे अंतर के बाद लौटेगा: 3, 7, फिर 21 दिन। गलत करने पर कल लौटेगा।'],
    wrong: ['Revision: all your mistakes', 'दोहराव: आपकी सभी गलतियाँ', 'Extra practice. Questions that are not due yet keep their date, even if you get them right now.', 'अतिरिक्त अभ्यास। जिन प्रश्नों की तिथि अभी नहीं आई, सही करने पर भी उनकी तिथि वही रहेगी।'],
    bm: ['Revision: bookmarked questions', 'दोहराव: बुकमार्क किए गए प्रश्न', 'Questions you starred during tests and reviews.', 'टेस्ट और समीक्षा के दौरान चिह्नित प्रश्न।']
  };
  function known(id) { return !!M[id]; }
  function lists() {
    var W = g('upsc-wrong') || {}, BM = g('upsc-bm') || {};
    return {
      W: W, BM: BM,
      due: SRS.dueIds(W).filter(known),
      wrong: Object.keys(W).filter(known).sort(function (a, b) { return SRS.due(W[a]) - SRS.due(W[b]) || W[b].n - W[a].n; }),
      bm: Object.keys(BM).filter(known).sort(function (a, b) { return BM[b] - BM[a]; })
    };
  }
  function when(w) {
    var n = SRS.daysTo(w);
    return n <= 0 ? tx('due today', 'आज') : n === 1 ? tx('returns tomorrow', 'कल लौटेगा') : tx('returns in ' + n + ' days', n + ' दिन में लौटेगा');
  }
  function saved() { var a = g('upsc:revision-' + tab); return a && !a.done && a.qids && a.qids.every(known) ? a : null; }
  function render() {
    var x = lists(), ids = x[tab], sv = saved();
    document.getElementById('tabs').innerHTML = [['due', 'Due today', 'आज दोहराएँ'], ['wrong', 'All mistakes', 'सभी गलतियाँ'], ['bm', 'Bookmarks', 'बुकमार्क']].map(function (t) {
      return '<button data-t="' + t[0] + '"' + (tab === t[0] ? ' class="on"' : '') + '>' + tx(t[1], t[2]) + ' (' + x[t[0]].length + ')</button>'; }).join('');
    document.querySelectorAll('#tabs button').forEach(function (b) { b.onclick = function () { tab = b.getAttribute('data-t'); arm = false; history.replaceState(null, '', tab === 'bm' ? '#bm' : tab === 'wrong' ? '#all' : '#'); render(); }; });
    var acts = document.getElementById('acts'), h = '';
    if (sv) h += '<button class="btn pri" id="rv-res">' + tx('Resume: ' + Object.keys(sv.ans || {}).length + ' of ' + sv.qids.length + ' answered', 'जारी रखें: ' + sv.qids.length + ' में से ' + Object.keys(sv.ans || {}).length + ' उत्तरित') + '</button>';
    if (ids.length) {
      var n = Math.min(ids.length, 100);
      h += '<button class="btn' + (sv ? '' : ' pri') + '" id="rv-go">' + tx('Practise ' + n + ' as a test', n + ' प्रश्नों का टेस्ट दें') + '</button>';
      if (tab !== 'due') h += '<button class="btn" id="rv-clr">' + (arm ? tx('Click again to clear the list', 'सूची हटाने के लिए फिर क्लिक करें') : tx('Clear list', 'सूची हटाएँ')) + '</button>';
    }
    acts.innerHTML = h;
    if (sv) document.getElementById('rv-res').onclick = function () { practise(sv.qids); };
    if (ids.length) {
      document.getElementById('rv-go').onclick = function () { practise(ids.slice(0, 100)); };
      if (tab !== 'due') document.getElementById('rv-clr').onclick = function () {
        if (!arm) { arm = true; render(); return; }
        s(tab === 'bm' ? 'upsc-bm' : 'upsc-wrong', {}); arm = false; render();
      };
    }
    var list = document.getElementById('list');
    if (!ids.length) {
      list.innerHTML = '<div class="empty">' + (tab === 'bm'
        ? tx('No bookmarks yet. Use the ☆ Bookmark button on any question during a test or in the review.', 'अभी कोई बुकमार्क नहीं। टेस्ट या समीक्षा में किसी भी प्रश्न पर ☆ बुकमार्क दबाएँ।')
        : tab === 'due' && x.wrong.length
          ? tx('Nothing is due today. The next question ' + (SRS.daysTo(x.W[x.wrong[0]]) === 1 ? 'returns tomorrow.' : 'returns in ' + SRS.daysTo(x.W[x.wrong[0]]) + ' days.'), 'आज कुछ नहीं दोहराना है। अगला प्रश्न ' + (SRS.daysTo(x.W[x.wrong[0]]) === 1 ? 'कल लौटेगा।' : SRS.daysTo(x.W[x.wrong[0]]) + ' दिन में लौटेगा।'))
          : tx('No mistakes saved yet. Submit a test and every wrong answer will appear here for revision.', 'अभी कोई गलती सहेजी नहीं गई। कोई टेस्ट जमा करें, हर गलत उत्तर यहाँ दोहराव के लिए आ जाएगा।')) + '</div>';
      return;
    }
    // while a question is due, its answer stays folded so the test is a real recall
    list.innerHTML = ids.map(function (id) {
      var q = M[id], h = q.h || {}, w = tab === 'bm' ? null : x.W[id];
      var opts = q.o.map(function (o, k) { return '<li><b>(' + L[k] + ')</b> ' + tx(o, (h.o || [])[k], true) + '</li>'; }).join('');
      var why = q.w.map(function (t, k) { return '<div><b>(' + L[k] + ')</b> ' + tx(t, (h.w || [])[k], true) + '</div>'; }).join('');
      return '<div class="qcard"><div class="meta"><span>' + esc(q.s) + ' / ' + tx(q.t, h.t) + (w ? ' / ' + tx('wrong ' + w.n + '×', w.n + ' बार गलत') + ' / ' + when(w) : '') + '</span>' +
        '<button class="btn" data-rm="' + esc(id) + '" style="padding:3px 10px;font-size:.85rem">' + tx('Remove', 'हटाएँ') + '</button></div>' +
        '<div class="q">' + QTEXT(q, lang(), 'hiq') + '</div><ol>' + opts + '</ol>' +
        '<details><summary>' + tx('Answer and explanation', 'उत्तर और व्याख्या') + '</summary><div class="ex"><b>(' + (q.x ? 'x' : L[q.a] + (q.b != null ? ' / ' + L[q.b] : '')) + ')</b> ' + tx(q.ex, h.ex, true) + '</div><div class="why">' + why + '</div></details></div>';
    }).join('');
    list.querySelectorAll('[data-rm]').forEach(function (b) {
      b.onclick = function () { var k = tab === 'bm' ? 'upsc-bm' : 'upsc-wrong', o = g(k) || {}; delete o[b.getAttribute('data-rm')]; s(k, o); render(); };
    });
  }
  function practise(ids) {
    document.getElementById('rv-top').style.display = 'none';
    var t = TITLES[tab];
    window.UPSC.start({
      id: 'revision-' + tab, title: t[0], title_hi: t[1], desc: t[2], desc_hi: t[3],
      home: 'index.html', back: 'revision.html', minutes: Math.max(5, Math.round(ids.length * 1.2)),
      questions: ids.map(function (id) { return M[id]; })
    });
  }
  render();
  document.addEventListener('langchange', render);
})();
