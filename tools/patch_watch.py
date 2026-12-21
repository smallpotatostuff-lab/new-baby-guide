"""Reports: auto-import from a watched phone folder (Android app / desktop Chrome) and a Google Drive folder
(through a private Apps Script link). New files are read by Gemini (if a key is set) and archived on their own.
Usage: python3 -I patch_watch.py <file.html>"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
def rep(old, new):
    global s
    n = s.count(old)
    if n != 1: sys.exit(f'ANCHOR x{n}: {old[:90]!r}')
    s = s.replace(old, new)

CSS = """
    /* ==================== Reports: watched folders ==================== */
    .watch-row { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; padding: 10px 0; border-top: 1px solid var(--border); }
    .watch-row:first-of-type { border-top: 0; }
    .watch-ico { font-size: 1.3rem; flex: 0 0 auto; }
    .watch-main { flex: 1 1 180px; min-width: 0; }
    .watch-name { font-weight: 700; font-size: 0.86rem; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    .watch-sub { font-size: 0.74rem; color: var(--text-2); }
    .watch-btns { display: flex; gap: 6px; flex-wrap: wrap; }
    .watch-prog { font-size: 0.78rem; color: var(--accent); font-weight: 700; }
    .script-box { font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 0.7rem; min-height: 140px; white-space: pre; }
    .steps { margin: 0; padding-left: 20px; display: flex; flex-direction: column; gap: 6px; font-size: 0.82rem; }
"""
i = s.index('  </style>'); s = s[:i] + CSS + s[i:]

ENGINE = r"""
      // ---- Watched folders: new files dropped into a folder are archived the next time Reports opens. ----
      const Watch = (function () {
        const KEY = 'welcomingBaby_watch';
        const C = window.Capacitor;
        const native = !!(C && C.isNativePlatform && C.isNativePlatform());
        let FW = null;
        if (native) { try { FW = (C.Plugins && C.Plugins.FolderWatch) || (C.registerPlugin ? C.registerPlugin('FolderWatch') : null); } catch (e) { FW = null; } }
        const webDirOK = !native && typeof window.showDirectoryPicker === 'function';
        const W = { running: false, prog: '', lastRun: 0, needsGrant: false, pending: null };
        let cfg = load();
        function load() {
          let c = null;
          try { c = JSON.parse(localStorage.getItem(KEY) || 'null'); } catch (e) {}
          const o = { phone: null, drive: null, secret: '', seen: { phone: [], drive: [] }, last: { phone: 0, drive: 0 }, count: { phone: 0, drive: 0 }, err: { phone: '', drive: '' } };
          if (!isObj(c)) return o;
          if (isObj(c.phone) && typeof c.phone.name === 'string') o.phone = { uri: str(c.phone.uri, 2000), name: str(c.phone.name, 120), web: !!c.phone.web };
          if (isObj(c.drive) && /^https:\/\/script\.google(usercontent)?\.com\//.test(c.drive.url || '')) o.drive = { url: str(c.drive.url, 400), name: str(c.drive.name, 120) };
          o.secret = /^[A-Za-z0-9]{24,64}$/.test(c.secret || '') ? c.secret : '';
          ['phone', 'drive'].forEach(k => {
            if (isObj(c.seen) && Array.isArray(c.seen[k])) o.seen[k] = c.seen[k].filter(x => typeof x === 'string').slice(-3000);
            if (isObj(c.last) && typeof c.last[k] === 'number') o.last[k] = c.last[k];
            if (isObj(c.count) && typeof c.count[k] === 'number') o.count[k] = c.count[k];
          });
          return o;
        }
        function persist() { try { localStorage.setItem(KEY, JSON.stringify(cfg)); } catch (e) {} }
        W.cfg = () => cfg;
        W.phoneSupported = () => !!FW || webDirOK;
        W.secret = () => {
          if (!cfg.secret) {
            const a = new Uint8Array(24); (window.crypto || {}).getRandomValues ? crypto.getRandomValues(a) : a.forEach((_, i) => { a[i] = Math.floor(Math.random() * 256); });
            const abc = 'ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz23456789';
            cfg.secret = Array.from(a, b => abc[b % abc.length]).join('') + Date.now().toString(36).replace(/[^A-Za-z0-9]/g, '');
            persist();
          }
          return cfg.secret;
        };

        // Desktop Chrome keeps the folder handle in IndexedDB; Android uses the native FolderWatch plugin.
        function handleDb(mode, fn) {
          return new Promise((res, rej) => {
            const rq = indexedDB.open('welcomingBaby_watch', 1);
            rq.onupgradeneeded = () => { try { rq.result.createObjectStore('h'); } catch (e) {} };
            rq.onerror = () => rej(rq.error);
            rq.onsuccess = () => {
              try {
                const t = rq.result.transaction('h', mode); const st = t.objectStore('h'); const r = fn(st);
                t.oncomplete = () => res(r && r.result); t.onerror = () => rej(t.error);
              } catch (e) { rej(e); }
            };
          });
        }
        const getHandle = () => handleDb('readonly', st => st.get('phone')).catch(() => null);
        const b64ToBlob = (b64, type) => { const bin = atob(b64); const u = new Uint8Array(bin.length); for (let i = 0; i < bin.length; i++) u[i] = bin.charCodeAt(i); return new Blob([u], { type: type || 'application/octet-stream' }); };
        const okType = (t, n) => /^image\/(jpeg|png|webp|gif|bmp)$/i.test(t || '') || t === 'application/pdf' || /\.(pdf|jpe?g|png|webp)$/i.test(n || '');
        const typeOf = (t, n) => (t && t !== 'application/octet-stream') ? t : /\.pdf$/i.test(n) ? 'application/pdf' : /\.png$/i.test(n) ? 'image/png' : /\.webp$/i.test(n) ? 'image/webp' : 'image/jpeg';

        const SRC = {
          phone: {
            label: () => (cfg.phone ? cfg.phone.name : 'phone folder'),
            async list() {
              if (FW) { const r = await FW.list({ uri: cfg.phone.uri }); return (r && r.files || []).map(f => ({ id: f.id, name: f.name, type: typeOf(f.type, f.name), size: f.size, modified: f.modified })); }
              const h = await getHandle();
              if (!h) throw new Error('no-access');
              const perm = h.queryPermission ? await h.queryPermission({ mode: 'read' }) : 'granted';
              if (perm !== 'granted') { W.needsGrant = true; throw new Error('needs-grant'); }
              const out = [];
              const walk = async (dir, depth, prefix) => {
                for await (const e of dir.values()) {
                  if (e.kind === 'directory') { if (depth < 1) await walk(e, depth + 1, prefix + e.name + '/'); continue; }
                  const f = await e.getFile();
                  out.push({ id: prefix + f.name + '|' + f.size + '|' + f.lastModified, name: f.name, type: typeOf(f.type, f.name), size: f.size, modified: f.lastModified, file: f });
                }
              };
              await walk(h, 0, '');
              return out;
            },
            async read(it) {
              if (it.file) return it.file;
              const r = await FW.read({ id: it.id });
              return b64ToBlob(r.data, it.type);
            }
          },
          drive: {
            label: () => (cfg.drive ? (cfg.drive.name || 'Google Drive') : 'Google Drive'),
            async call(params) {
              const u = new URL(cfg.drive.url);
              u.searchParams.set('k', W.secret());
              Object.keys(params).forEach(k => u.searchParams.set(k, params[k]));
              const ctl = typeof AbortController === 'function' ? new AbortController() : null;
              const t = setTimeout(() => ctl && ctl.abort(), 60000);
              try {
                const res = await fetch(u.toString(), { method: 'GET', redirect: 'follow', signal: ctl ? ctl.signal : undefined });
                const j = await res.json();
                if (j && j.error) throw new Error(j.error);
                return j;
              } finally { clearTimeout(t); }
            },
            async list() {
              const j = await this.call({ op: 'list' });
              if (j && j.folder && cfg.drive && j.folder !== cfg.drive.name) { cfg.drive.name = str(j.folder, 120); persist(); }
              return (j && Array.isArray(j.files) ? j.files : []).map(f => ({ id: String(f.id), name: String(f.name || 'file'), type: typeOf(f.type, f.name), size: +f.size || 0, modified: +f.modified || 0 }));
            },
            async read(it) { const j = await this.call({ op: 'get', id: it.id }); return b64ToBlob(j.data, j.type || it.type); }
          }
        };
        const seenKey = it => it.id + '@' + (it.size || 0);

        async function importItem(src, it) {
          const blob = await SRC[src].read(it);
          const file = new File([blob], it.name, { type: it.type, lastModified: it.modified || Date.now() });
          const prep = await prepFiles([file]);
          if (!prep.files.length) return 'skip';
          let ai = null;
          if (aiReady()) {
            for (let attempt = 0; attempt < 2 && !ai; attempt++) {
              try {
                const parts = [];
                for (const f of prep.files) parts.push({ inline_data: { mime_type: f.type, data: await blobToB64(f.blob) } });
                parts.push({ text: 'Read this document and return the JSON.' });
                const res = await geminiOnce(parts, repExtractPrompt(), true);
                const o = draftFromAi(parseJsonLoose(res.text), res.model);
                if (o && o.title) ai = o;
                else break;
              } catch (e) {
                if (e && e.kind === 'rate' && attempt === 0) { W.prog = 'Gemini is busy, waiting a moment…'; rerenderIfVisible(); await new Promise(r => setTimeout(r, 20000)); continue; }
                break;
              }
            }
          }
          const b = ai || {};
          const day = it.modified ? ymd(it.modified - new Date(it.modified).getTimezoneOffset() * 60000) : '';
          const id = uid('rp_').replace(/[^A-Za-z0-9_]/g, '').slice(0, 33);
          const rec = sanitizeReport({
            id, title: b.title || it.name.replace(/\.[A-Za-z0-9]{2,5}$/, '').replace(/[_]+/g, ' ').trim() || 'Imported document',
            kind: b.kind || 'report', date: b.date || day, who: b.who || 'mother', provider: b.provider || '',
            amount: b.amount == null ? null : b.amount, currency: b.currency || '', ins: 'na',
            summary: b.summary || '', notes: 'Added automatically from ' + SRC[src].label() + ' (' + it.name + ').' + (ai ? '' : ' Tap Edit to fill in the details.'),
            tests: b.tests || [], todos: b.todos || [], files: prep.files.length, model: b.model || '', created: Date.now()
          });
          if (!rec) return 'skip';
          await RepFiles.put(id, prep.files);
          state.reports.push(rec);
          state.reports = state.reports.slice(-300);
          save();
          return 'ok';
        }
        function rerenderIfVisible() {
          if (state.tab === 'ai' && state.aiView === 'reports' && !modalType) renderView();
          else { const el = $('watchProg'); if (el) el.textContent = W.prog; }
        }
        async function runSource(src, onlyMark) {
          if (!cfg[src]) return 0;
          let items;
          try { items = await SRC[src].list(); cfg.err[src] = ''; }
          catch (e) {
            const m = String(e && e.message || e);
            cfg.err[src] = /needs-grant/.test(m) ? '' : /no-access/.test(m) ? 'Folder access was lost. Choose the folder again.' : /denied/.test(m) ? 'The Drive link or secret doesn\'t match. Set it up again.' : 'Couldn\'t check just now.';
            persist();
            return 0;
          }
          const seen = new Set(cfg.seen[src]);
          const fresh = items.filter(it => okType(it.type, it.name) && !seen.has(seenKey(it))).sort((a, b) => (a.modified || 0) - (b.modified || 0));
          if (onlyMark) { fresh.forEach(it => cfg.seen[src].push(seenKey(it))); cfg.last[src] = Date.now(); persist(); return 0; }
          let done = 0;
          for (let i = 0; i < fresh.length; i++) {
            const it = fresh[i];
            W.prog = `Adding ${i + 1} of ${fresh.length} from ${SRC[src].label()}…`; rerenderIfVisible();
            let r = 'fail';
            try { r = await importItem(src, it); } catch (e) { r = 'fail'; }
            if (r !== 'fail') { cfg.seen[src].push(seenKey(it)); cfg.seen[src] = cfg.seen[src].slice(-3000); persist(); }
            if (r === 'ok') done++;
          }
          cfg.last[src] = Date.now(); cfg.count[src] = (cfg.count[src] || 0) + done; persist();
          return done;
        }
        W.run = async (force) => {
          if (W.running || (!cfg.phone && !cfg.drive)) return;
          if (!force && Date.now() - W.lastRun < 30000) return;
          if (navigator.onLine === false && !cfg.phone) return;
          W.running = true; W.lastRun = Date.now(); W.prog = 'Checking for new files…'; rerenderIfVisible();
          let total = 0;
          try {
            if (cfg.phone) total += await runSource('phone');
            if (cfg.drive && navigator.onLine !== false) total += await runSource('drive');
          } finally {
            W.running = false; W.prog = '';
            rerenderIfVisible();
          }
          if (total) toast(`${total} new document${total > 1 ? 's' : ''} added to your archive`);
          else if (force) toast('No new files');
        };
        W.maybeRun = () => { if (cfg.phone || cfg.drive) setTimeout(() => W.run(false), 400); };
        document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible' && state.tab === 'ai' && state.aiView === 'reports') W.maybeRun(); });

        // First connection: offer to import what's already there, or only files added from now on.
        async function afterConnect(src) {
          let n = 0;
          try { const items = await SRC[src].list(); n = items.filter(it => okType(it.type, it.name)).length; } catch (e) { n = -1; }
          if (n > 0) { W.pending = { src, n }; openModal('watchFirst'); }
          else { cfg.last[src] = Date.now(); persist(); renderView(); toast(n < 0 ? 'Connected. I\'ll check it when you open Reports' : 'Connected. New files will be added when you open Reports'); }
        }
        W.firstChoice = async (all) => {
          const pd = W.pending; W.pending = null; closeModal();
          if (!pd) return;
          if (all) { W.lastRun = 0; await W.run(true); }
          else { await runSource(pd.src, true); renderView(); toast('Only files added from now on will be imported'); }
        };
        W.pickPhone = async () => {
          if (FW) {
            let r = null;
            try { r = await FW.pickFolder(); } catch (e) { if (!/cancel/i.test(String(e && e.message || e))) toast('Couldn\'t open the folder picker'); return; }
            if (cfg.phone && cfg.phone.uri && cfg.phone.uri !== r.uri) { try { FW.forget({ uri: cfg.phone.uri }); } catch (e) {} }
            cfg.phone = { uri: r.uri, name: str(r.name, 120) || 'Folder', web: false }; cfg.seen.phone = []; cfg.count.phone = 0; cfg.err.phone = ''; persist();
            return afterConnect('phone');
          }
          if (webDirOK) {
            let h = null;
            try { h = await window.showDirectoryPicker({ id: 'reports', mode: 'read' }); } catch (e) { return; }
            try { await handleDb('readwrite', st => st.put(h, 'phone')); } catch (e) { toast('This browser can\'t remember folders'); return; }
            cfg.phone = { uri: '', name: str(h.name, 120) || 'Folder', web: true }; cfg.seen.phone = []; cfg.count.phone = 0; cfg.err.phone = ''; W.needsGrant = false; persist();
            return afterConnect('phone');
          }
          toast('Folder sync works in the Android app and in Chrome on a computer');
        };
        W.regrant = async () => {
          const h = await getHandle();
          if (!h) return W.pickPhone();
          try { const p = await h.requestPermission({ mode: 'read' }); if (p === 'granted') { W.needsGrant = false; W.lastRun = 0; W.run(true); } } catch (e) {}
        };
        W.connectDrive = async (url) => {
          url = String(url || '').trim();
          if (!/^https:\/\/script\.google\.com\/macros\/s\/[A-Za-z0-9_-]+\/exec/.test(url)) { toast('Paste the Web app link that ends in /exec'); return false; }
          cfg.drive = { url: url.replace(/[?#].*$/, ''), name: 'Google Drive' }; cfg.seen.drive = []; cfg.count.drive = 0; cfg.err.drive = ''; persist();
          try { await SRC.drive.list(); }
          catch (e) {
            const m = String(e && e.message || e);
            cfg.drive = null; persist();
            toast(/denied/.test(m) ? 'The secret in the script doesn\'t match. Copy the script again and redeploy' : /folder/i.test(m) ? 'The script can\'t open that folder. Check the folder link in the script' : 'Couldn\'t reach the script. Check the link and that access is set to Anyone');
            return false;
          }
          closeModal();
          await afterConnect('drive');
          return true;
        };
        W.forget = async (src) => {
          if (src === 'phone' && cfg.phone) {
            if (FW && cfg.phone.uri) { try { await FW.forget({ uri: cfg.phone.uri }); } catch (e) {} }
            if (cfg.phone.web) { try { await handleDb('readwrite', st => st.delete('phone')); } catch (e) {} }
            cfg.phone = null; cfg.seen.phone = []; cfg.count.phone = 0;
          }
          if (src === 'drive') { cfg.drive = null; cfg.seen.drive = []; cfg.count.drive = 0; }
          persist(); renderView(); toast('Disconnected. Documents already added stay in your archive');
        };
        W.script = () => [
          '// Welcoming a New Baby: read-only link to ONE Google Drive folder for the Reports archive.',
          '// 1) Paste your folder link between the quotes below.',
          "const FOLDER = 'PASTE_YOUR_DRIVE_FOLDER_LINK_HERE';",
          "const SECRET = '" + W.secret() + "'; // made by your app; keep this script private",
          '',
          'function doGet(e) {',
          '  var p = (e && e.parameter) || {};',
          "  if (p.k !== SECRET) return out_({ error: 'denied' });",
          '  var folder;',
          "  try { var m = String(FOLDER).match(/[-\\w]{20,}/); folder = DriveApp.getFolderById(m ? m[0] : FOLDER); }",
          "  catch (err) { return out_({ error: 'folder not found' }); }",
          "  if (p.op === 'get') {",
          '    var file = DriveApp.getFileById(p.id), ok = false, ps = file.getParents();',
          '    while (ps.hasNext()) { var x = ps.next(); if (x.getId() === folder.getId() || inside_(x, folder)) ok = true; }',
          "    if (!ok) return out_({ error: 'denied' });",
          "    if (file.getSize() > 14 * 1024 * 1024) return out_({ error: 'too big' });",
          '    var b = file.getBlob();',
          '    return out_({ name: file.getName(), type: b.getContentType(), data: Utilities.base64Encode(b.getBytes()) });',
          '  }',
          '  var files = [];',
          '  list_(folder, files, 0);',
          '  return out_({ folder: folder.getName(), files: files });',
          '}',
          'function list_(dir, files, depth) {',
          '  var it = dir.getFiles();',
          '  while (it.hasNext() && files.length < 1000) {',
          '    var f = it.next(), t = f.getMimeType();',
          "    if (!/^image\\/|application\\/pdf/.test(t)) continue;",
          '    files.push({ id: f.getId(), name: f.getName(), type: t, size: f.getSize(), modified: f.getLastUpdated().getTime() });',
          '  }',
          '  if (depth < 1) { var ds = dir.getFolders(); while (ds.hasNext()) list_(ds.next(), files, depth + 1); }',
          '}',
          'function inside_(dir, root) { var ps = dir.getParents(); while (ps.hasNext()) { if (ps.next().getId() === root.getId()) return true; } return false; }',
          'function out_(o) { return ContentService.createTextOutput(JSON.stringify(o)).setMimeType(ContentService.MimeType.JSON); }',
          ''
        ].join('\n');
        const when = t => { if (!t) return 'not checked yet'; const m = Math.round((Date.now() - t) / 60000); return m < 1 ? 'checked just now' : m < 60 ? `checked ${m} min ago` : `checked ${new Date(t).toLocaleString([], { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' })}`; };
        W.cardHtml = () => {
          const row = (src, ico, title, sub, btns) => `<div class="watch-row"><div class="watch-ico" aria-hidden="true">${ico}</div><div class="watch-main"><div class="watch-name">${esc(title)}</div><div class="watch-sub">${sub}</div></div><div class="watch-btns">${btns}</div></div>`;
          const busy = W.running ? 'disabled' : '';
          const ph = cfg.phone
            ? row('phone', '📁', cfg.phone.name, (cfg.err.phone ? `⚠️ ${esc(cfg.err.phone)}` : W.needsGrant ? 'Tap Allow to keep checking this folder' : `${esc(when(cfg.last.phone))} · ${cfg.count.phone || 0} added`),
              (W.needsGrant ? `<button class="btn btn-primary" data-act="watchRegrant">Allow</button>` : cfg.err.phone ? `<button class="btn btn-primary" data-act="watchPickPhone">Choose again</button>` : '') + `<button class="btn btn-soft" data-act="watchForget" data-arg="phone" ${busy}>Disconnect</button>`)
            : W.phoneSupported()
              ? row('phone', '📁', 'Phone folder', 'Pick a folder once (like Downloads or WhatsApp Documents). New reports there are added each time you open this page.', `<button class="btn btn-soft" data-act="watchPickPhone" ${busy}>Choose folder</button>`)
              : row('phone', '📁', 'Phone folder', 'Works in the Android app and in Chrome on a computer.', '');
          const dr = cfg.drive
            ? row('drive', '☁️', cfg.drive.name || 'Google Drive', cfg.err.drive ? `⚠️ ${esc(cfg.err.drive)}` : `${esc(when(cfg.last.drive))} · ${cfg.count.drive || 0} added`,
              (cfg.err.drive ? `<button class="btn btn-primary" data-act="openModal" data-arg="driveSetup">Set up again</button>` : '') + `<button class="btn btn-soft" data-act="watchForget" data-arg="drive" ${busy}>Disconnect</button>`)
            : row('drive', '☁️', 'Google Drive folder', 'Drop reports into one Drive folder from any phone or computer, and they show up here.', `<button class="btn btn-soft" data-act="openModal" data-arg="driveSetup" ${busy}>Connect</button>`);
          return `<div class="card stack" style="gap:4px">
            <div class="row-between"><div class="sec-title">📥 Auto-add from folders</div>${(cfg.phone || cfg.drive) ? `<button class="btn btn-soft" data-act="watchCheck" ${busy}>${W.running ? 'Checking…' : '↻ Check now'}</button>` : ''}</div>
            ${W.prog ? `<div class="watch-prog" id="watchProg" role="status">${esc(W.prog)}</div>` : `<div class="watch-prog" id="watchProg" role="status"></div>`}
            ${ph}${dr}
            <div class="src">Photos and PDFs only. ${aiReady() ? 'Each new file is read by Gemini and filed with its details.' : 'Without a Gemini key, new files are added with their name and date for you to fill in.'} Files are only read, never changed or deleted.</div>
          </div>`;
        };
        return W;
      })();
"""
rep("""      const aiReady = () => !!String(state.aiSettings.apiKey || '').trim() || inGeminiCanvas();
""", """      const aiReady = () => !!String(state.aiSettings.apiKey || '').trim() || inGeminiCanvas();
""" + ENGINE)

# UI card between the archive header card and the to-do card
rep("""          ${n ? `<div class="card stack">
            <div class="row-between"><div class="sec-title">✅ Things to take care of</div>""",
    """          ${Watch.cardHtml()}
          ${n ? `<div class="card stack">
            <div class="row-between"><div class="sec-title">✅ Things to take care of</div>""")

# Check folders whenever Reports is shown
rep("""        main.innerHTML = html;
        try {
          const key = state.tab""", """        main.innerHTML = html;
        if (state.tab === 'ai' && state.aiView === 'reports') { try { Watch.maybeRun(); } catch (e) {} }
        try {
          const key = state.tab""")

# Modals
rep("""      const MODALS = {
""", r"""      const MODALS = {
        watchFirst() {
          const pd = Watch.pending || { n: 0, src: 'phone' };
          return ['Files already in this folder', `
            <div class="sec-sub">There ${pd.n === 1 ? 'is <b>1 file</b>' : `are <b>${pd.n} files</b>`} in this folder already. Add ${pd.n === 1 ? 'it' : 'them'} to your archive now, or only pick up files you add from now on?</div>
            ${pd.n > 15 && aiReady() ? '<div class="src">Reading many files with Gemini can take a few minutes. You can keep using the app meanwhile.</div>' : ''}
            <div class="row-wrap"><button class="btn btn-primary" style="flex:1 1 160px" data-act="watchFirstAll">Add ${pd.n === 1 ? 'it' : `all ${pd.n}`}</button>
            <button class="btn btn-soft" style="flex:1 1 160px" data-act="watchFirstNew">Only new files</button></div>`];
        },
        driveSetup() {
          return ['Connect a Google Drive folder', `
            <div class="sec-sub">A small script in your own Google account shares just one folder with this app. It only reads, and only answers when it gets the secret below. About 5 minutes, all in the browser.</div>
            <ol class="steps">
              <li>Open <a href="https://script.google.com/home/projects/create" target="_blank" rel="noopener">script.google.com</a> → <b>New project</b>. Delete what's there.</li>
              <li>Tap <b>Copy script</b> below and paste it in. Put your Drive folder link between the quotes on line 3, then <b>Save</b>.</li>
              <li><b>Deploy → New deployment →</b> type <b>Web app</b>. Execute as: <b>Me</b>. Who has access: <b>Anyone</b>. Tap <b>Deploy</b> and allow access to your Drive when Google asks.</li>
              <li>Copy the <b>Web app URL</b> (ends in /exec) and paste it here.</li>
            </ol>
            <textarea id="driveScript" class="input script-box" readonly aria-label="Script to copy">${esc(Watch.script())}</textarea>
            <button class="btn btn-soft" data-act="watchCopyScript">📋 Copy script</button>
            <label class="field-lbl" for="driveUrl">Web app URL</label>
            <input id="driveUrl" class="input" inputmode="url" autocomplete="off" spellcheck="false" placeholder="https://script.google.com/macros/s/…/exec" value="${esc(Watch.cfg().drive ? Watch.cfg().drive.url : '')}" />
            <button class="btn btn-primary" data-act="watchDriveConnect">Connect folder</button>
            <div class="src">Keep the script and link private: anyone with both could read that folder. To stop sharing, delete the deployment in Apps Script.</div>`];
        },
""")

# Actions
rep("""        repPick() { const f = $('repFile'); if (f) f.click(); },""",
    """        repPick() { const f = $('repFile'); if (f) f.click(); },
        watchPickPhone() { return Watch.pickPhone(); },
        watchRegrant() { return Watch.regrant(); },
        watchCheck() { Watch.lastRun = 0; return Watch.run(true); },
        watchForget(src) { return Watch.forget(src === 'drive' ? 'drive' : 'phone'); },
        watchFirstAll() { return Watch.firstChoice(true); },
        watchFirstNew() { return Watch.firstChoice(false); },
        watchCopyScript() { copyWithFeedback(Watch.script(), 'Script copied. Paste it into Apps Script'); },
        async watchDriveConnect() { const el = $('driveUrl'); const b = document.querySelector('[data-act="watchDriveConnect"]'); if (b) { b.disabled = true; b.textContent = 'Checking…'; } const ok = await Watch.connectDrive(el ? el.value : ''); if (!ok && b) { b.disabled = false; b.textContent = 'Connect folder'; } },""")

open(p, 'w', encoding='utf-8').write(s)
print('watch patched')
