/* Lets the site open without internet. Copied to /sw.js by build.py.
   Online, the newest page always comes from the network and a copy is kept. The copy is used only when there is
   no connection, or when the connection has not answered for a few seconds. */
var PAGES = 'upsc-pages-v1', FONTS = 'upsc-fonts-v1', WAIT = 4000, SCOPE = self.registration.scope;
var OFF = '<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>No internet</title>' +
  '<style>body{font:17px/1.6 system-ui,sans-serif;max-width:34rem;margin:15vh auto;padding:0 20px;color:#16203A;background:#F3F5FA}a{color:#2348C9}' +
  '@media (prefers-color-scheme:dark){body{color:#E7EBF5;background:#0F1525}a{color:#8AA6FF}}</style>' +
  '<h1>This page is not saved on this device</h1><p>There is no internet, and this page has not been opened or saved here before. <a href="' + SCOPE + 'plan.html">Open the task board</a> or <a href="' + SCOPE + 'app.html">see what is saved</a>.</p>' +
  '<p lang="hi">इंटरनेट नहीं है, और यह पृष्ठ इस डिवाइस पर पहले खोला या सहेजा नहीं गया है। <a href="' + SCOPE + 'plan.html">आज के काम खोलें</a> या <a href="' + SCOPE + 'app.html">देखें कि क्या सहेजा है</a>।</p></html>';

function key(url) { var u = new URL(url); u.search = ''; u.hash = ''; if (u.pathname.slice(-1) === '/') u.pathname += 'index.html'; return u.href; }
function good(r) { return r && r.ok && r.status === 200 && r.type === 'basic' && !r.redirected; }

self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(PAGES).then(function (c) {
    return Promise.all(['index.html', 'plan.html', 'revision.html', 'app.html'].map(function (p) {
      return fetch(SCOPE + p, { cache: 'no-cache' }).then(function (r) { if (good(r)) return c.put(SCOPE + p, r); }).catch(function () {});
    }));
  }).then(function () { return self.skipWaiting(); }));
});

self.addEventListener('activate', function (e) {
  e.waitUntil(caches.keys().then(function (ks) {       // other sites may share this address, so touch only our own old copies
    return Promise.all(ks.filter(function (k) { return /^upsc-(pages|fonts)-/.test(k) && k !== PAGES && k !== FONTS; }).map(function (k) { return caches.delete(k); }));
  }).then(function () { return self.clients.claim(); }));
});

function page(e) {
  var k = key(e.request.url), nav = e.request.mode === 'navigate';
  var saved = caches.open(PAGES).then(function (c) { return c.match(k); });
  var net = fetch(e.request);
  e.waitUntil(net.then(function (r) { if (good(r)) { var copy = r.clone(); return caches.open(PAGES).then(function (c) { return c.put(k, copy); }); } }).catch(function () {}));
  return saved.then(function (have) {
    if (!have) return net.catch(function () { return nav ? new Response(OFF, { headers: { 'Content-Type': 'text/html; charset=utf-8' } }) : Response.error(); });
    return Promise.race([
      net.then(function (r) { return r.status >= 500 ? have : r; }, function () { return have; }),
      new Promise(function (ok) { setTimeout(function () { ok(have); }, WAIT); })
    ]);
  });
}

function font(req) {       // fonts never change at the same address: use the copy first
  return caches.open(FONTS).then(function (c) {
    return c.match(req.url).then(function (have) {
      return have || fetch(req.url, { mode: 'cors', credentials: 'omit' }).then(function (r) { if (r.ok) c.put(req.url, r.clone()); return r; });
    });
  });
}

self.addEventListener('fetch', function (e) {
  if (e.request.method !== 'GET') return;
  var u = new URL(e.request.url);
  if (u.href.indexOf(SCOPE) === 0) { if (!e.request.headers.has('x-fresh')) e.respondWith(page(e)); }
  else if (u.hostname === 'fonts.googleapis.com' || u.hostname === 'fonts.gstatic.com') e.respondWith(font(e.request));
});
