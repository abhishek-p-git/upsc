/* app.html: save the site for use without internet, install it, and back up or restore the reader's progress.
   Saved pages live in the browser's Cache Storage under the names sw.js uses; __saved.json there lists what was saved.
   Progress is every localStorage key that starts with "upsc-" or "upsc:". */
(function () {
  'use strict';
  var PAGES = 'upsc-pages-v1', FONTS = 'upsc-fonts-v1', BASE = new URL('./', location.href).href, META = BASE + '__saved.json';
  var can = 'caches' in window && 'serviceWorker' in navigator && /^http/.test(location.protocol);
  var M = null, S = { f: {}, t: {} }, busy = false;
  function $(id) { return document.getElementById(id); }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"]/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]; }); }
  function bi(en, hi) { return '<span class="l-en">' + esc(en) + '</span><span class="l-hi sub">' + esc(hi) + '</span>'; }
  function say(id, cls, en, hi) { $(id).innerHTML = en ? '<p class="msgb ' + cls + '" role="status">' + bi(en, hi) + '</p>' : ''; }
  function date(ms) { return new Date(ms).toLocaleDateString('en-GB', { day: 'numeric', month: 'short', year: 'numeric' }); }
  function mb(kb) { return kb < 10000 ? (kb / 1000).toFixed(1) : String(Math.round(kb / 1000)); }

  /* ---------- pages saved for use without internet ---------- */
  function store() { return caches.open(PAGES).then(function (c) { return c.put(META, new Response(JSON.stringify(S), { headers: { 'Content-Type': 'application/json' } })); }); }
  function state(p) {
    var fs = Object.keys(p.f), n = fs.filter(function (f) { return S.f[f] === p.f[f]; }).length;
    return { all: fs.length, n: n, left: fs.length - n, was: S.t[p.id] };
  }
  function packs() {
    var need = 0, any = false, stale = 0;
    $('packs').innerHTML = M.packs.map(function (p) {
      var s = state(p), txt, btn; need += p.kb * s.left / s.all;
      if (s.was) any = true;
      if (!s.left) txt = bi('Saved on ' + date(s.was), date(s.was) + ' को सहेजा');
      else if (s.was) { stale += s.left; txt = bi(s.left + ' of ' + s.all + ' pages are new or have changed', s.all + ' में से ' + s.left + ' पृष्ठ नए हैं या बदले हैं'); }
      else txt = bi(s.all + ' pages, about ' + mb(p.kb) + ' MB', s.all + ' पृष्ठ, लगभग ' + mb(p.kb) + ' MB');
      btn = s.left ? '<button class="btn" data-save="' + p.id + '"' + (busy ? ' disabled' : '') + '>' + (s.was ? bi('Update', 'अपडेट करें') : bi('Save', 'सहेजें')) + '</button>' : '';
      if (s.was) btn += '<button class="btn" data-del="' + p.id + '"' + (busy ? ' disabled' : '') + '>' + bi('Remove', 'हटाएँ') + '</button>';
      return '<div class="tr pk' + (s.left ? '' : ' ok') + '"><div><b>' + bi(p.en, p.hi) + '</b><div class="ds">' + txt + '</div></div><div class="row">' + btn + '</div></div>';
    }).join('');
    var b = $('all'); b.hidden = need < 1; b.disabled = busy;
    b.innerHTML = stale && any ? bi('Save everything and update (about ' + mb(need) + ' MB)', 'सब कुछ सहेजें और अपडेट करें (लगभग ' + mb(need) + ' MB)') : bi('Save everything (about ' + mb(need) + ' MB)', 'सब कुछ सहेजें (लगभग ' + mb(need) + ' MB)');
    var disk = M.packs.reduce(function (a, p) { return a + p.disk; }, 0);
    $('disk').innerHTML = b.hidden ? '' : bi('Everything together takes about ' + mb(disk) + ' MB of space on the device.', 'सब कुछ मिलाकर डिवाइस पर लगभग ' + mb(disk) + ' MB जगह लेता है।');
    $('packs').querySelectorAll('[data-save]').forEach(function (x) { x.onclick = function () { save(M.packs.filter(function (p) { return p.id === x.getAttribute('data-save'); })); }; });
    $('packs').querySelectorAll('[data-del]').forEach(function (x) { x.onclick = function () { drop(M.packs.filter(function (p) { return p.id === x.getAttribute('data-del'); })[0]); }; });
  }
  function get(url) {        // the header tells sw.js to stand aside, so a slow connection never saves an old copy as new
    return fetch(url, { cache: 'no-cache', headers: { 'x-fresh': '1' } }).then(function (r) { if (!r.ok) throw new Error(r.status); return r; });
  }
  function fonts() {
    var l = document.querySelector('link[href*="fonts.googleapis.com/css2"]'); if (!l) return Promise.resolve();
    return caches.open(FONTS).then(function (c) {
      return fetch(l.href, { mode: 'cors', credentials: 'omit' }).then(function (r) { return r.clone().text().then(function (css) {
        var want = css.split('/*').filter(function (x) { return /^ (devanagari|latin) \*\//.test(x); }).map(function (x) { return (x.match(/url\((https:[^)]+)\)/) || [])[1]; }).filter(Boolean);
        return Promise.all([c.put(l.href, r)].concat(want.map(function (u) { return fetch(u, { mode: 'cors', credentials: 'omit' }).then(function (x) { if (x.ok) return c.put(u, x); }); })));
      }); });
    }).catch(function () {});
  }
  function save(list) {
    var q = [], total, done = 0, bad = 0, full = false;
    list.forEach(function (p) { Object.keys(p.f).forEach(function (f) { if (S.f[f] !== p.f[f]) q.push([f, p.f[f]]); }); });
    total = q.length; busy = true; packs(); say('msg', '', '');
    if (navigator.storage && navigator.storage.persist) navigator.storage.persist().catch(function () {});
    $('pbar').hidden = false;
    caches.open(PAGES).then(function (c) {
      function one(x, again) {
        return get(BASE + x[0]).then(function (r) { return c.put(BASE + x[0], r); }).then(function () { S.f[x[0]] = x[1]; }, function (err) {
          if (err && err.name === 'QuotaExceededError') { full = true; q.length = 0; return; }
          if (!again) return new Promise(function (ok) { setTimeout(ok, 800); }).then(function () { return one(x, true); });
          bad++;
        });
      }
      function worker() {
        var x = q.shift(); if (!x) return Promise.resolve();
        return one(x).then(function () {
          done++;
          $('pbar').querySelector('i').style.width = Math.round(done * 100 / total) + '%';
          $('ptxt').innerHTML = bi('Saving ' + done + ' of ' + total + '. Keep this page open.', total + ' में से ' + done + ' सहेजे गए। यह पृष्ठ खुला रखें।');
          return (done % 60 ? Promise.resolve() : store()).then(worker);
        });
      }
      return Promise.all([fonts(), worker(), worker(), worker(), worker(), worker(), worker()]);
    }).then(function () {
      list.forEach(function (p) { if (state(p).n) S.t[p.id] = Date.now(); });
      return store();
    }).catch(function () { bad = bad || 1; }).then(function () {
      busy = false; $('pbar').hidden = true; $('ptxt').innerHTML = ''; packs();
      if (full) say('msg', 'bad', 'This device has no space left for more pages. What was saved so far will work. Free some space, then tap again.', 'इस डिवाइस में और पृष्ठों के लिए जगह नहीं है। अब तक सहेजे पृष्ठ काम करेंगे। थोड़ी जगह खाली करके फिर दबाएँ।');
      else if (bad) say('msg', 'bad', bad + ' pages could not be saved. Check the internet and tap again; only the missing pages will be fetched.', bad + ' पृष्ठ सहेजे नहीं जा सके। इंटरनेट देखें और फिर दबाएँ; केवल छूटे हुए पृष्ठ आएँगे।');
      else say('msg', 'ok', 'Saved. These pages now open without internet.', 'सहेज लिया। ये पृष्ठ अब बिना इंटरनेट खुलेंगे।');
    });
  }
  function drop(p) {
    busy = true; packs();
    caches.open(PAGES).then(function (c) { return Promise.all(Object.keys(p.f).map(function (f) { delete S.f[f]; return c.delete(BASE + f); })); })
      .then(function () { delete S.t[p.id]; return store(); }).then(function () { busy = false; packs(); say('msg', 'ok', 'Removed from this device. Your scores are not affected.', 'इस डिवाइस से हटा दिया। आपके अंकों पर कोई असर नहीं।'); });
  }
  function start() {
    if (!can) { $('all').hidden = true; say('msg', '', 'Saving pages works on the website itself, in an up-to-date browser. It is not available here.', 'पृष्ठ सहेजना वेबसाइट पर, नए ब्राउज़र में काम करता है। यहाँ उपलब्ध नहीं है।'); return; }
    caches.open(PAGES).then(function (c) { return c.match(META); }).then(function (r) { return r ? r.json() : S; }).then(function (s) {
      S = s; return fetch('assets/offline.json', { cache: 'no-cache' });
    }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }).then(function (m) { M = m; $('all').onclick = function () { save(M.packs); }; packs(); })
      .catch(function () { $('all').hidden = true; say('msg', '', 'The list of pages could not be loaded. Open this page again when there is internet.', 'पृष्ठों की सूची नहीं खुली। इंटरनेट आने पर यह पृष्ठ फिर खोलें।'); });
  }

  /* ---------- install ---------- */
  var ask = null, app = window.matchMedia && matchMedia('(display-mode: standalone)').matches || navigator.standalone;
  if (app) { $('how').hidden = true; say('inst', 'ok', 'You are using the installed app now.', 'आप अभी इंस्टॉल किया हुआ ऐप ही इस्तेमाल कर रहे हैं।'); }
  window.addEventListener('beforeinstallprompt', function (e) {
    e.preventDefault(); ask = e; $('inst').innerHTML = '<button class="btn pri" id="ib">' + bi('Install the app', 'ऐप इंस्टॉल करें') + '</button>';
    $('ib').onclick = function () { ask.prompt(); ask.userChoice.then(function (c) { if (c.outcome === 'accepted') say('inst', 'ok', 'Installed. Look for the UPSC icon on your screen.', 'इंस्टॉल हो गया। स्क्रीन पर UPSC का आइकन देखें।'); }); };
  });

  /* ---------- backup and restore ---------- */
  var KEEP = 'upsc-backup', APP = 'upsc-prelims-2027';
  function mine(k) { return /^upsc[-:]/.test(k) && k !== KEEP; }
  function keys() { var o = []; for (var i = 0; i < localStorage.length; i++) if (mine(localStorage.key(i))) o.push(localStorage.key(i)); return o; }
  function snap() { var d = {}; keys().forEach(function (k) { d[k] = localStorage.getItem(k); }); return d; }
  function put(d) {
    var old = snap();
    try { keys().forEach(function (k) { localStorage.removeItem(k); }); Object.keys(d).forEach(function (k) { localStorage.setItem(k, d[k]); }); return true; }
    catch (e) { keys().forEach(function (k) { localStorage.removeItem(k); }); Object.keys(old).forEach(function (k) { localStorage.setItem(k, old[k]); }); return false; }
  }
  function size(s) { try { return Object.keys(JSON.parse(s) || {}).length; } catch (e) { return 0; } }
  function sum(d) {
    var t = Object.keys(d).filter(function (k) { return k.indexOf('upsc-hist:') === 0; }).length;
    return [['Tests taken', 'दिए गए टेस्ट', t], ['Mistakes to revise', 'दोहराने वाली गलतियाँ', size(d['upsc-wrong'])], ['Bookmarks', 'बुकमार्क', size(d['upsc-bm'])],
      ['Flashcards started', 'शुरू किए गए फ़्लैशकार्ड', size(d['upsc-cards'])], ['Chapters read', 'पढ़े गए अध्याय', size(d['upsc-read'])], ['Mains answers', 'मुख्य परीक्षा के उत्तर', size(d['upsc-mains'])]];
  }
  function now() {
    var s = sum(snap()), t = +localStorage.getItem(KEEP);
    $('have').innerHTML = '<div class="stats">' + s.map(function (x) { return '<div class="stat"><b>' + x[2] + '</b>' + bi(x[0], x[1]) + '</div>'; }).join('') + '</div>' +
      '<p class="sub">' + (t ? bi('Last backup: ' + date(t), 'पिछला बैकअप: ' + date(t)) : bi('No backup has been made in this browser yet.', 'इस ब्राउज़र में अभी तक कोई बैकअप नहीं बना।')) + '</p>';
  }
  function file() {
    var n = new Date(), nm = 'upsc-progress-' + n.getFullYear() + '-' + String(n.getMonth() + 1).padStart(2, '0') + '-' + String(n.getDate()).padStart(2, '0') + '.txt';
    return new File([JSON.stringify({ app: APP, v: 1, at: n.toISOString(), data: snap() })], nm, { type: 'text/plain' });
  }
  function made() { localStorage.setItem(KEEP, String(Date.now())); now(); }
  $('bk').onclick = function () {
    var f = file(), a = document.createElement('a'); a.href = URL.createObjectURL(f); a.download = f.name; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 60000); made();
    say('bmsg', 'ok', 'The file ' + f.name + ' is in your downloads. Keep a copy outside this device too, for example in your email or Drive.', 'फ़ाइल ' + f.name + ' आपके डाउनलोड में है। एक प्रति इस डिवाइस के बाहर भी रखें, जैसे ईमेल या Drive में।');
  };
  try { if (navigator.canShare && navigator.canShare({ files: [file()] })) $('sh').hidden = false; } catch (e) {}
  $('sh').onclick = function () { navigator.share({ files: [file()], title: 'UPSC progress' }).then(made, function () {}); };
  $('rf').onchange = function () {
    var f = $('rf').files[0]; $('rf').value = ''; if (!f) return;
    f.text().then(function (t) {
      var o; try { o = JSON.parse(t); } catch (e) { o = null; }
      var ok = o && o.app === APP && o.data && typeof o.data === 'object' && Object.keys(o.data).every(function (k) {
        if (!mine(k) || typeof o.data[k] !== 'string') return false; try { JSON.parse(o.data[k]); return true; } catch (e) { return false; } });
      if (!ok) { $('cmp').innerHTML = ''; say('bmsg', 'bad', 'This is not a backup file made by this page. Nothing was changed.', 'यह इस पृष्ठ से बनी बैकअप फ़ाइल नहीं है। कुछ नहीं बदला गया।'); return; }
      var a = sum(snap()), b = sum(o.data); say('bmsg', '', '');
      $('cmp').innerHTML = '<table><thead><tr><th></th><th class="n">' + bi('Here now', 'अभी यहाँ') + '</th><th class="n">' + bi('In the file (' + date(o.at) + ')', 'फ़ाइल में (' + date(o.at) + ')') + '</th></tr></thead><tbody>' +
        a.map(function (x, i) { return '<tr><td>' + bi(x[0], x[1]) + '</td><td class="n">' + x[2] + '</td><td class="n">' + b[i][2] + '</td></tr>'; }).join('') + '</tbody></table>' +
        '<p>' + bi('Restoring replaces the progress in this browser with the progress in the file.', 'वापस लाने पर इस ब्राउज़र की प्रगति की जगह फ़ाइल वाली प्रगति आ जाएगी।') + '</p>' +
        '<div class="row"><button class="btn pri" id="yesr">' + bi('Replace with the file', 'फ़ाइल वाली प्रगति लाएँ') + '</button><button class="btn" id="nor">' + bi('Cancel', 'रहने दें') + '</button></div>';
      $('nor').onclick = function () { $('cmp').innerHTML = ''; };
      $('yesr').onclick = function () {
        var old = snap(); $('cmp').innerHTML = '';
        if (!put(o.data)) { say('bmsg', 'bad', 'There was not enough space to restore the file. Your old progress is still here.', 'फ़ाइल वापस लाने के लिए जगह कम थी। आपकी पुरानी प्रगति वैसी ही है।'); return; }
        now(); say('bmsg', 'ok', 'Restored. Open the task board to go on.', 'प्रगति वापस आ गई। आगे बढ़ने के लिए आज के काम खोलें।');
        $('cmp').innerHTML = '<button class="btn" id="undo">' + bi('Undo', 'पहले जैसा करें') + '</button>';
        $('undo').onclick = function () { put(old); $('cmp').innerHTML = ''; now(); say('bmsg', 'ok', 'Undone. Your earlier progress is back.', 'पहले जैसा कर दिया। आपकी पिछली प्रगति लौट आई।'); };
      };
    });
  };
  try { now(); } catch (e) {}
  start();
})();
