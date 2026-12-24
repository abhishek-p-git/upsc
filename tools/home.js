/* Home dashboard: countdown sheet, "pick up" tiles and subject progress. Reads only this browser's localStorage. */
(function () {
  'use strict';
  var C = window.CAT || {};
  function g(k) { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } }
  function L() { return (window.SITE_LANG && window.SITE_LANG()) || 'both'; }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function bi(en, hi) { var l = L(); if (l === 'hi' && hi) return esc(hi); if (l === 'en' || !hi) return esc(en); return esc(en) + '<span class="hi-in" style="display:block;font-size:.92em">' + esc(hi) + '</span>'; }
  function day(s) { var p = s.split('-'); return new Date(+p[0], +p[1] - 1, +p[2]); }
  function today() { var n = new Date(); return new Date(n.getFullYear(), n.getMonth(), n.getDate()); }
  function iso(d) { return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); }
  var MON = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];
  var MON_HI = ['जन', 'फ़र', 'मार्च', 'अप्रै', 'मई', 'जून', 'जुला', 'अग', 'सित', 'अक्टू', 'नव', 'दिस'];

  function sheet() {
    var ex = day(C.exam), td = today(), left = Math.round((ex - td) / 864e5);
    var cd = document.getElementById('cd'); if (cd) cd.textContent = Math.max(0, left);
    var box = document.getElementById('omr'); if (!box) return;
    var ms = {}; (C.ms || []).forEach(function (m) { ms[m[0]] = m; });
    var first = new Date(td.getFullYear(), td.getMonth(), 1), start = new Date(first);
    start.setDate(start.getDate() - ((start.getDay() + 6) % 7));           // back to Monday
    var end = new Date(ex); end.setDate(end.getDate() + (6 - (end.getDay() + 6) % 7));
    var weeks = Math.round((end - start) / 864e5 / 7) + 1, l = L(), hi = l === 'hi';
    var dn = hi ? ['सो', 'मं', 'बु', 'गु', 'शु', 'श', 'र'] : ['M', 'T', 'W', 'T', 'F', 'S', 'S'];
    var h = '<table role="presentation"><tr><th></th>';
    for (var w = 0; w < weeks; w++) {
      var d0 = new Date(start); d0.setDate(d0.getDate() + w * 7);
      var lab = '';
      for (var k = 0; k < 7; k++) { var dd = new Date(d0); dd.setDate(dd.getDate() + k); if (w === 0) { lab = (hi ? MON_HI : MON)[first.getMonth()]; break; } if (dd.getDate() === 1) { lab = (hi ? MON_HI : MON)[dd.getMonth()]; break; } }
      h += '<th><span>' + lab + '</span></th>';
    }
    h += '</tr>';
    for (var r = 0; r < 7; r++) {
      h += '<tr><th>' + dn[r] + '</th>';
      for (w = 0; w < weeks; w++) {
        var d = new Date(start); d.setDate(d.getDate() + w * 7 + r);
        var key = iso(d), cls = 'b', title = d.toDateString();
        if (d > ex || d < first) cls += ' none';
        else if (key === C.exam) { cls += ' exam'; title += ': ' + ms[key][1]; }
        else if (ms[key]) { cls += ' ms'; title += ': ' + ms[key][1]; }
        else if (d < td) cls += ' past';
        if (key === iso(td)) cls += ' today';
        h += '<td><span class="' + cls + '" title="' + esc(title) + '"></span></td>';
      }
      h += '</tr>';
    }
    box.innerHTML = h + '</table>';
  }

  function savedAttempts() {
    var out = [];
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var k = localStorage.key(i);
        if (k.indexOf('upsc:') !== 0) continue;
        var s = g(k); if (!s || s.done || !s.u) continue;
        out.push({ id: k.slice(5), s: s });
      }
    } catch (e) {}
    return out.sort(function (a, b) { return (b.s.t0 || 0) - (a.s.t0 || 0); });
  }

  function tiles() {
    var box = document.getElementById('today'); if (!box) return;
    var W = g('upsc-wrong') || {}, BM = g('upsc-bm') || {}, last = g('upsc-last'), sv = savedAttempts();
    var nw = Object.keys(W).length, nd = SRS.dueIds(W).length, nb = Object.keys(BM).length, nc = SRS.dueIds(g('upsc-cards')).length, h = '';
    if (sv.length) {
      var s = sv[0].s, n = Object.keys(s.ans || {}).length;
      h += '<a class="tile go" href="' + esc(s.u) + '"><span class="t">' + bi('Resume your test', 'अपना टेस्ट जारी रखें') + '</span><span class="d">' + bi(s.ti + ': ' + n + ' answered', (s.th || s.ti) + ': ' + n + ' उत्तरित') + '</span></a>';
    } else if (last) {
      h += '<a class="tile go" href="' + esc(last.u) + '"><span class="t">' + bi('Last test: ' + last.s + ' / ' + last.m, 'पिछला टेस्ट: ' + last.s + ' / ' + last.m) + '</span><span class="d">' + bi(last.ti + '. Open it to retake or review.', (last.th || last.ti) + '। दोबारा देने या समीक्षा के लिए खोलें।') + '</span></a>';
    } else {
      h += '<a class="tile go" href="other-questions/polity-01.html"><span class="t">' + bi('Start with Polity', 'राजव्यवस्था से शुरू करें') + '</span><span class="d">' + bi('The subject UPSC tests most consistently. Use Practice mode the first time.', 'वह विषय जिसे UPSC सबसे नियमित रूप से पूछता है। पहली बार अभ्यास मोड चुनें।') + '</span></a>';
    }
    h += '<a class="tile" href="revision.html"><span class="t">' + (nd ? bi('Revise ' + nd + (nd === 1 ? ' mistake' : ' mistakes') + ' due today', 'आज ' + nd + ' गलतियाँ दोहराएँ') : nw ? bi('No mistakes due today', 'आज कोई गलती नहीं दोहरानी') : bi('Mistakes list is empty', 'गलतियों की सूची खाली है')) + '</span><span class="d">' +
      (nw ? bi(nw + ' in your list. Each returns after 1, 3, 7 and 21 days until you know it.', 'सूची में ' + nw + ' प्रश्न। हर प्रश्न याद होने तक 1, 3, 7 और 21 दिन बाद लौटता है।') : bi('Wrong answers from any test will collect here.', 'किसी भी टेस्ट के गलत उत्तर यहाँ जमा होंगे।'))
      + (nb ? ' ' + bi(nb + ' bookmarked.', nb + ' बुकमार्क।') : '') + '</span></a>';
    h += '<a class="tile" href="flashcards.html"><span class="t">' + (nc ? bi(nc + (nc === 1 ? ' flashcard' : ' flashcards') + ' due today', 'आज ' + nc + ' फ़्लैशकार्ड') : bi('Flashcards', 'फ़्लैशकार्ड')) + '</span><span class="d">' + bi('Key facts from the notes, a few minutes a day.', 'नोट्स के मुख्य तथ्य, रोज़ कुछ मिनट।') + '</span></a>';
    h += '<a class="tile" href="mock.html"><span class="t">' + bi('Random full mock', 'यादृच्छिक पूर्ण मॉक') + '</span><span class="d">' + bi('100 fresh GS questions in UPSC proportions, 2 hours.', 'UPSC अनुपात में 100 नए सामान्य अध्ययन प्रश्न, 2 घंटे।') + '</span></a>';
    box.innerHTML = h;
  }

  var SUB_HI = { 'Polity': 'राजव्यवस्था', 'History': 'इतिहास', 'Art & Culture': 'कला एवं संस्कृति', 'Geography': 'भूगोल', 'Economy': 'अर्थव्यवस्था', 'Environment': 'पर्यावरण', 'Science & Technology': 'विज्ञान एवं प्रौद्योगिकी', 'Security & Defence': 'सुरक्षा एवं रक्षा', 'Society & Social Justice': 'समाज एवं सामाजिक न्याय', 'Current Affairs': 'करेंट अफेयर्स', 'CSAT': 'CSAT' };
  function progress() {
    var box = document.getElementById('prog'); if (!box) return;
    var S = g('upsc-stats') || {}, keys = Object.keys(S);
    if (!keys.length) { box.innerHTML = '<div class="empty">' + bi('Submit any test and your accuracy by subject appears here.', 'कोई भी टेस्ट जमा करें, विषयवार सटीकता यहाँ दिखेगी।') + '</div>'; return; }
    var tot = 0, h = '';
    keys.sort(function (a, b) { var x = S[a], y = S[b]; return (y.c + y.w) - (x.c + x.w); }).forEach(function (k) {
      var x = S[k], att = x.c + x.w, p = att ? Math.round(x.c / att * 100) : 0; tot += att + x.k;
      h += '<div class="pg"><span>' + bi(k, SUB_HI[k]) + '</span><div class="bar"><span style="width:' + p + '%"></span></div><b>' + p + '%</b></div>';
    });
    box.innerHTML = h + '<p class="small muted">' + bi(tot + ' questions seen so far. Below 60% in a subject? Read its notes, then retake its test in Practice mode.', 'अब तक ' + tot + ' प्रश्न देखे। किसी विषय में 60% से कम? उसके नोट्स पढ़ें, फिर अभ्यास मोड में टेस्ट दोबारा दें।') + '</p>';
  }

  function all() { sheet(); tiles(); progress(); }
  all();
  document.addEventListener('langchange', all);
})();
