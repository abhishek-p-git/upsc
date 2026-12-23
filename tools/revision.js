/* Revision: mistakes (from every submitted test) and bookmarks, with a "practise as a test" option. */
(function () {
  'use strict';
  var B = window.BANK || [], M = {}, L = 'abcd', tab = location.hash === '#bm' ? 'bm' : 'wrong', arm = false;
  B.forEach(function (q) { M[q.id] = q; });
  function g(k) { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } }
  function s(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  function lang() { return (window.SITE_LANG && window.SITE_LANG()) || 'both'; }
  function esc(x) { return String(x == null ? '' : x).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function tx(en, hi, block) {
    var l = lang();
    if (l === 'hi' && hi) return esc(hi);
    if (l === 'en' || !hi) return esc(en);
    return esc(en) + (block ? '<div class="hiq">' + esc(hi) + '</div>' : ' <span class="hi-in">/ ' + esc(hi) + '</span>');
  }
  function lists() {
    var W = g('upsc-wrong') || {}, BM = g('upsc-bm') || {};
    return {
      W: W, BM: BM,
      wrong: Object.keys(W).filter(function (id) { return M[id]; }).sort(function (a, b) { return (W[b].n - W[a].n) || (W[b].d - W[a].d); }),
      bm: Object.keys(BM).filter(function (id) { return M[id]; }).sort(function (a, b) { return BM[b] - BM[a]; })
    };
  }
  function render() {
    var x = lists(), ids = x[tab], l = lang();
    document.getElementById('tabs').innerHTML =
      '<button data-t="wrong"' + (tab === 'wrong' ? ' class="on"' : '') + '>' + tx('Mistakes', 'गलतियाँ') + ' (' + x.wrong.length + ')</button>' +
      '<button data-t="bm"' + (tab === 'bm' ? ' class="on"' : '') + '>' + tx('Bookmarks', 'बुकमार्क') + ' (' + x.bm.length + ')</button>';
    document.querySelectorAll('#tabs button').forEach(function (b) { b.onclick = function () { tab = b.getAttribute('data-t'); arm = false; history.replaceState(null, '', tab === 'bm' ? '#bm' : '#'); render(); }; });
    var acts = document.getElementById('acts');
    if (ids.length) {
      acts.innerHTML = '<button class="btn pri" id="go">' + tx('Practise ' + Math.min(ids.length, 100) + ' of these as a test', 'इनमें से ' + Math.min(ids.length, 100) + ' का टेस्ट दें') + '</button>' +
        '<button class="btn" id="clr">' + (arm ? tx('Click again to clear the list', 'सूची हटाने के लिए फिर क्लिक करें') : tx('Clear list', 'सूची हटाएँ')) + '</button>';
      document.getElementById('go').onclick = function () { practise(ids.slice(0, 100)); };
      document.getElementById('clr').onclick = function () {
        if (!arm) { arm = true; render(); return; }
        s(tab === 'bm' ? 'upsc-bm' : 'upsc-wrong', {}); arm = false; render();
      };
    } else acts.innerHTML = '';
    var list = document.getElementById('list');
    if (!ids.length) {
      list.innerHTML = '<div class="empty">' + (tab === 'bm'
        ? tx('No bookmarks yet. Use the ☆ Bookmark button on any question during a test or in the review.', 'अभी कोई बुकमार्क नहीं। टेस्ट या समीक्षा में किसी भी प्रश्न पर ☆ बुकमार्क दबाएँ।')
        : tx('No mistakes saved yet. Submit a test and every wrong answer will appear here for revision.', 'अभी कोई गलती सहेजी नहीं गई। कोई टेस्ट जमा करें, हर गलत उत्तर यहाँ दोहराव के लिए आ जाएगा।')) + '</div>';
      return;
    }
    list.innerHTML = ids.map(function (id) {
      var q = M[id], h = q.h || {}, w = x.W[id];
      var opts = q.o.map(function (o, k) { return '<li><b>(' + L[k] + ')</b> ' + tx(o, (h.o || [])[k], true) + '</li>'; }).join('');
      var why = q.w.map(function (t, k) { return '<div><b>(' + L[k] + ')</b> ' + tx(t, (h.w || [])[k], true) + '</div>'; }).join('');
      return '<div class="qcard"><div class="meta"><span>' + esc(q.s) + ' / ' + tx(q.t, h.t) + (w ? ' / ' + tx('wrong ' + w.n + '×', w.n + ' बार गलत') : '') + '</span>' +
        '<button class="btn" data-rm="' + esc(id) + '" style="padding:3px 10px;font-size:.85rem">' + tx('Remove', 'हटाएँ') + '</button></div>' +
        '<div class="q">' + tx(q.q, h.q, true) + '</div><ol>' + opts + '</ol>' +
        '<details><summary>' + tx('Answer and explanation', 'उत्तर और व्याख्या') + '</summary><div class="ex"><b>(' + (q.x ? 'x' : L[q.a]) + ')</b> ' + tx(q.ex, h.ex, true) + '</div><div class="why">' + why + '</div></details></div>';
    }).join('');
    list.querySelectorAll('[data-rm]').forEach(function (b) {
      b.onclick = function () { var k = tab === 'bm' ? 'upsc-bm' : 'upsc-wrong', o = g(k) || {}; delete o[b.getAttribute('data-rm')]; s(k, o); render(); };
    });
  }
  function practise(ids) {
    document.getElementById('rv-top').style.display = 'none';
    var T = {
      id: 'revision-' + tab, title: tab === 'bm' ? 'Revision: bookmarked questions' : 'Revision: your mistakes',
      title_hi: tab === 'bm' ? 'दोहराव: बुकमार्क किए गए प्रश्न' : 'दोहराव: आपकी गलतियाँ',
      desc: 'Answer these correctly and they leave your mistakes list.', desc_hi: 'इन्हें सही करें और ये आपकी गलतियों की सूची से हट जाएँगे।',
      home: 'index.html', back: 'revision.html', minutes: Math.max(5, Math.round(ids.length * 1.2)),
      questions: ids.map(function (id) { return M[id]; })
    };
    window.UPSC.start(T);
  }
  render();
  document.addEventListener('langchange', render);
})();
