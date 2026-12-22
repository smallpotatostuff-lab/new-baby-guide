// Usage: node build.mjs <source.html> <outDir>
import fs from 'fs'; import crypto from 'crypto';
const [src, out] = process.argv.slice(2);
let html = fs.readFileSync(src, 'utf8');
const must = (cond, msg) => { if (!cond) { console.error('PATCH FAILED:', msg); process.exit(1); } };

// 1) Static manifest + icons in <head>
const headAdd = `  <link rel="manifest" href="manifest.webmanifest" />
  <link rel="apple-touch-icon" href="icons/apple-touch-icon.png" />
  <link rel="icon" type="image/png" sizes="64x64" href="icons/favicon-64.png" />
`;
must(html.includes('  <title>Welcoming a New Baby</title>'), 'title');
html = html.replace('  <title>Welcoming a New Baby</title>', headAdd + '  <title>Welcoming a New Baby</title>');

// 2) setupPWA: use the static manifest and register the service worker
const marker = "if (!/^https?:$/.test(location.protocol)) return; // file:// can't be installed";
must(html.includes(marker), 'setupPWA marker');
html = html.replace(marker, `if (!/^https?:$/.test(location.protocol)) return;
          if (document.querySelector('link[rel="manifest"][href="manifest.webmanifest"]')) {
            if ('serviceWorker' in navigator) {
              const hadCtrl = !!navigator.serviceWorker.controller;
              let reloading = false;
              const reloadNow = () => { if (reloading) return; reloading = true; location.reload(); };
              // A new version took over: reload straight away if the app is in the background,
              // otherwise offer a Refresh button and refresh automatically the next time it's reopened.
              navigator.serviceWorker.addEventListener('controllerchange', () => {
                if (!hadCtrl || reloading) return;
                if (document.visibilityState === 'hidden') return reloadNow();
                try { toast('A new version is ready', 'Refresh', reloadNow); } catch (e) {}
                document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'hidden') reloadNow(); }, { once: true });
              });
              navigator.serviceWorker.register('sw.js').then(reg => {
                const check = () => { try { reg.update(); } catch (e) {} };
                document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') check(); });
                setInterval(check, 30 * 60 * 1000);
              }).catch(() => {});
            }
            return;
          }
          // file:// can't be installed`);

// 3) Native (Android app) shim: Web Share + file saving through Capacitor plugins. No-op in browsers.
const shim = `  <script>
    (function () {
      try {
        var C = window.Capacitor;
        if (!C || !C.isNativePlatform || !C.isNativePlatform()) return;
        document.documentElement.setAttribute('data-native', '1');
        // The app's WebView has no tabs: opening a blob: URL would replace the app, so callers fall back to save/share.
        var nativeOpen = window.open;
        window.open = function (u) { if (/^blob:/i.test(String(u || ''))) return null; return nativeOpen.apply(window, arguments); };
        var P = C.Plugins || {};
        var cancel = function (e) { var m = String(e && e.message || e); if (/cancel/i.test(m)) { var a = new Error(m); a.name = 'AbortError'; throw a; } throw e; };
        if (P.Share) {
          navigator.share = function (d) { d = d || {}; return P.Share.share({ title: d.title, text: d.text, url: d.url, dialogTitle: d.title || 'Share' }).catch(cancel); };
        }
        if (P.Filesystem && P.Share) {
          window.__nativeSaveBlob = function (blob, name) {
            var isText = /^text[/]|json|csv|html|xml/i.test(blob.type || '');
            var dataP = isText ? blob.text() : new Promise(function (res, rej) {
              var fr = new FileReader();
              fr.onload = function () { res(String(fr.result).split(',')[1] || ''); };
              fr.onerror = function () { rej(fr.error); };
              fr.readAsDataURL(blob);
            });
            return dataP.then(function (data) {
              var o = { path: name, data: data, directory: 'CACHE' };
              if (isText) o.encoding = 'utf8'; // binary (PDF, photos) goes as base64
              return P.Filesystem.writeFile(o);
            }).then(function () { return P.Filesystem.getUri({ path: name, directory: 'CACHE' }); })
              .then(function (r) { return P.Share.share({ title: name, files: [r.uri], dialogTitle: 'Save or send ' + name }); })
              .catch(function (e) { if (!/cancel/i.test(String(e && e.message || e))) throw e; });
          };
        }
      } catch (e) {}
    })();
  </script>
`;
must(html.includes('  <style>'), 'style anchor');
html = html.replace('  <style>', shim + '  <style>');

// 4) Route blob downloads through the native shim when present
const dl = "      function downloadBlob(blob, name) {\n";
must(html.includes(dl), 'downloadBlob');
html = html.replace(dl, dl + "        if (window.__nativeSaveBlob) { window.__nativeSaveBlob(blob, name).catch(() => toast('Could not save the file')); return; }\n");

// 5) Settings install callout: say so when already running as an installed app
const inst = "${deferredInstall ? '<button class=\"btn btn-primary\" data-act=\"installApp\">Install app</button>' : `";
must(html.includes(inst), 'install callout');
html = html.replace(inst, "${(document.documentElement.getAttribute('data-native') || (window.matchMedia && matchMedia('(display-mode: standalone)').matches) || navigator.standalone) ? '<div class=\"src\">✅ You\\'re using the installed app. Everything except Ask AI works offline.</div>' : deferredInstall ? '<button class=\"btn btn-primary\" data-act=\"installApp\">Install app</button>' : `");

fs.mkdirSync(out, { recursive: true });
fs.writeFileSync(out + '/index.html', html);

const version = crypto.createHash('sha256').update(html).digest('hex').slice(0, 12);
const manifest = {
  id: './', name: 'Welcoming a New Baby', short_name: 'New Baby',
  description: 'Offline guide for expecting parents: shopping checklist, newborn care, vaccines, postpartum recovery and red flags.',
  start_url: './', scope: './', display: 'standalone', orientation: 'portrait',
  background_color: '#F7F4F0', theme_color: '#46746E', lang: 'en', categories: ['health', 'lifestyle', 'education'],
  icons: [
    { src: 'icons/icon-192.png', sizes: '192x192', type: 'image/png', purpose: 'any' },
    { src: 'icons/icon-512.png', sizes: '512x512', type: 'image/png', purpose: 'any' },
    { src: 'icons/maskable-192.png', sizes: '192x192', type: 'image/png', purpose: 'maskable' },
    { src: 'icons/maskable-512.png', sizes: '512x512', type: 'image/png', purpose: 'maskable' }
  ]
};
fs.writeFileSync(out + '/manifest.webmanifest', JSON.stringify(manifest, null, 2));

const sw = `// Offline-first service worker. VERSION changes whenever index.html changes.
const VERSION = '${version}';
const CACHE = 'new-baby-' + VERSION;
const ASSETS = ['./', './index.html', './manifest.webmanifest', './icons/icon-192.png', './icons/icon-512.png',
  './icons/maskable-192.png', './icons/maskable-512.png', './icons/apple-touch-icon.png', './icons/favicon-64.png'];
self.addEventListener('install', e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(ASSETS.map(u => new Request(u, { cache: 'reload' })))).then(() => self.skipWaiting()));
});
self.addEventListener('activate', e => {
  e.waitUntil(caches.keys().then(ks => Promise.all(ks.filter(k => k.startsWith('new-baby-') && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});
self.addEventListener('fetch', e => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return; // never touch AI/API calls
  if (req.mode === 'navigate') {
    // App shell: serve cached copy instantly (works offline); new versions arrive via SW update.
    e.respondWith(caches.match('./index.html').then(r => r || fetch(req)));
    return;
  }
  e.respondWith(caches.match(req, { ignoreSearch: true }).then(r => r || fetch(req).then(res => {
    if (res.ok && res.type === 'basic') { const copy = res.clone(); caches.open(CACHE).then(c => c.put(req, copy)); }
    return res;
  })));
});
`;
fs.writeFileSync(out + '/sw.js', sw);
fs.writeFileSync(out + '/.nojekyll', '');
fs.writeFileSync(out + '/404.html', '<!DOCTYPE html><meta charset="utf-8"><meta http-equiv="refresh" content="0; url=./"><title>Welcoming a New Baby</title><a href="./">Open the guide</a>');
console.log('built', version);
