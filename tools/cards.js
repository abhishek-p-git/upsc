/* Flashcards: 20 new cards a day by default, plus every card that is due (gaps of 1, 3, 7, 21 and 45 days; see srs.js). */
(function () {
  'use strict';
  var D = window.CARDS, $ = function (i) { return document.getElementById(i); };
  function g(k) { try { return JSON.parse(localStorage.getItem(k)); } catch (e) { return null; } }
  function s(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) {} }
  function esc(x) { return String(x == null ? '' : x).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function bi(en, hi) { return '<span class="l-en">' + en + '</span>' + (hi ? '<span class="l-hi sub">' + hi + '</span>' : ''); }
  function ymd() { var d = new Date(); return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0'); }
  var C = g('upsc-cards') || {}, limit = +(g('upsc-cards-new') || 20), deck = g('upsc-cards-deck') || 'all';
  if (deck !== 'all' && !D.decks.some(function (d) { return d.id === deck; })) deck = 'all';
  var DK = 'upsc-cards-day:' + ymd(), T = g(DK) || { n: 0, r: 0 }, queue = [], missed = {}, open = false;

  function inDeck(c, k) { return k === 'all' || c.d === k; }
  function split(k) {
    var due = [], fresh = [];
    D.cards.forEach(function (c) { if (!inDeck(c, k)) return; var x = C[c.id]; if (!x) fresh.push(c); else if (SRS.isDue(x)) due.push(c); });
    due.sort(function (a, b) { return C[a.id].due - C[b.id].due; });
    return { due: due, fresh: fresh };
  }
  function fill() { var x = split(deck); queue = x.due.concat(x.fresh.slice(0, Math.max(0, limit - T.n))); missed = {}; open = false; }

  function decks() {
    $('decks').innerHTML = [{ id: 'all', t: 'All', th: 'सभी' }].concat(D.decks).map(function (d) {
      var x = split(d.id), n = x.due.length;
      return '<button data-d="' + d.id + '"' + (deck === d.id ? ' class="on"' : '') + '>' + bi(esc(d.t), esc(d.th)) + (n ? ' <b>' + n + '</b>' : '') + '</button>';
    }).join('');
    $('decks').querySelectorAll('button').forEach(function (b) { b.onclick = function () { deck = b.getAttribute('data-d'); s('upsc-cards-deck', deck); fill(); render(); }; });
  }
  function stats() {
    var all = D.cards.filter(function (c) { return inDeck(c, deck); }), seen = 0, firm = 0;
    all.forEach(function (c) { var x = C[c.id]; if (x) { seen++; if (x.b >= 3) firm++; } });
    $('cstat').innerHTML = bi('Seen ' + seen + ' of ' + all.length + ' cards · ' + firm + ' firmly remembered · today: ' + T.n + ' new, ' + T.r + ' revised',
      all.length + ' में से ' + seen + ' कार्ड देखे · ' + firm + ' पक्के याद · आज: ' + T.n + ' नए, ' + T.r + ' दोहराए');
    $('cbar').style.width = (all.length ? Math.round(seen * 100 / all.length) : 0) + '%';
  }
  function finished() {
    if (T.n + T.r > 0) { var k = 'upsc-day:' + ymd(), l = g(k) || []; if (l.indexOf('flashcards') < 0) { l.push('flashcards'); s(k, l); } }
    var left = split(deck).fresh.length;
    $('card').innerHTML = '<div class="fc done"><h2>' + bi(T.n + T.r ? 'Done for today' : 'No cards due here', T.n + T.r ? 'आज का काम पूरा' : 'यहाँ आज कोई कार्ड नहीं') + '</h2><p>' +
      bi('Cards you knew return after a longer gap. Cards you missed return tomorrow.', 'जो कार्ड याद थे वे लंबे अंतर के बाद लौटेंगे। जो छूटे वे कल लौटेंगे।') + '</p>' +
      (left ? '<button class="btn" id="more">' + bi('Learn 10 more new cards', '10 और नए कार्ड सीखें') + '</button>' : '') + '</div>';
    if (left) $('more').onclick = function () { queue = split(deck).fresh.slice(0, 10); open = false; render(); };
  }
  function render() {
    decks(); stats();
    if (!queue.length) { finished(); return; }
    var c = queue[0], d = D.decks.filter(function (x) { return x.id === c.d; })[0];
    $('card').innerHTML = '<div class="fc"><div class="fc-m"><span>' + bi(esc(d.t) + ' › ' + esc(c.s), c.sh ? esc(d.th) + ' › ' + esc(c.sh) : '') + '</span><span>' + queue.length + ' ' + bi('left', 'शेष') + '</span></div>' +
      (c.c ? '<div class="fc-c">' + bi(esc(c.c), esc(c.ch || '')) + '</div>' : '') +
      '<div class="fc-f">' + bi(c.f, c.fh) + '</div>' +
      (open ? '<div class="fc-a"><div class="l-en">' + c.a + '</div>' + (c.ah ? '<div class="l-hi sub" lang="hi">' + c.ah + '</div>' : '') + '</div>' +
        '<div class="row"><button class="btn danger" id="no">' + bi('Missed it', 'याद नहीं था') + '</button><button class="btn ok" id="yes">' + bi('Knew it', 'याद था') + '</button>' +
        '<a class="btn" href="notes/' + esc(c.d) + '.html">' + bi('Open notes', 'नोट्स खोलें') + '</a></div>'
        : '<div class="row"><button class="btn pri" id="show">' + bi('Show answer', 'उत्तर देखें') + '</button></div>') + '</div>';
    if (open) { $('no').onclick = function () { rate(false); }; $('yes').onclick = function () { rate(true); }; }
    else $('show').onclick = function () { open = true; render(); };
  }
  function rate(knew) {
    var c = queue.shift(), old = C[c.id];
    if (missed[c.id]) { if (!knew) queue.push(c); }        // second look in the same sitting: already set to return tomorrow
    else {
      if (old && old.due > Date.now()) old = null; else if (old) T.r++; else T.n++;
      C[c.id] = SRS.card(old, knew); s('upsc-cards', C); s(DK, T);
      if (!knew) { missed[c.id] = 1; queue.push(c); }
    }
    open = false; render();
  }
  document.addEventListener('keydown', function (e) {
    if (!queue.length || /^(SELECT|INPUT|BUTTON|A)$/.test(e.target.tagName)) return;
    if (!open && (e.key === ' ' || e.key === 'Enter')) { e.preventDefault(); open = true; render(); }
    else if (open && e.key === '1') rate(false);
    else if (open && e.key === '2') rate(true);
  });
  var ns = $('newn'); ns.value = String(limit); ns.onchange = function () { limit = +ns.value; s('upsc-cards-new', limit); fill(); render(); };
  fill(); render();
})();
