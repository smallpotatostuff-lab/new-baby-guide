"""Reports overhaul:
- One Ask AI page: chat on top, reports archive below
- Background reader: every auto-added document is read by Gemini (paced, waits out rate limits, resumes later)
- Type and date guessed from the file name and folder until Gemini has read it; date taken from the document, never the upload day
- One-tap Open on each row: Google Drive link, phone file, or the stored copy
- Chat answers from the extracted values and never sends you to open files
- Gemini key and folder links mirrored to native storage so updates or a wiped WebView don't disconnect them
- SF Pro font (Apple devices) with Inter as the built-in look-alike everywhere else
Usage: python3 -I patch_docs.py <file.html> <inter-latin.b64>"""
import sys
p, fontb64 = sys.argv[1], sys.argv[2]
s = open(p, encoding='utf-8').read()
INTER = open(fontb64).read().strip()
def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count: sys.exit(f'ANCHOR x{n}: {old[:100]!r}')
    s = s.replace(old, new)

# ---------------- Font: SF Pro, Inter fallback ----------------
rep("""        h.setAttribute('data-font', s && s.fontOverride === 'system' ? 'system' : 'quicksand');""",
    """        h.setAttribute('data-font', s && (s.fontOverride === 'system' || s.fontOverride === 'rounded') ? s.fontOverride : 'sf');""")
rep("""    html[data-font="quicksand"] body { font-weight: 500; }""",
    """    html[data-font="rounded"] { --font: "Quicksand", system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans", Arial, sans-serif, "Apple Color Emoji", "Segoe UI Emoji", "Noto Color Emoji"; }
    html[data-font="rounded"] body { font-weight: 500; }
    html[data-font="sf"] { --font: -apple-system, BlinkMacSystemFont, "SF Pro Text", "SF Pro Display", "SF Pro", "Inter", "Helvetica Neue", "Segoe UI", Roboto, Arial, sans-serif, "Apple Color Emoji", "Segoe UI Emoji", "Noto Color Emoji"; }
    html[data-font="sf"] body { font-weight: 400; letter-spacing: -0.006em; -webkit-font-smoothing: antialiased; }
    html[data-font="sf"] button, html[data-font="sf"] input, html[data-font="sf"] select, html[data-font="sf"] textarea { font-family: inherit; }""")
i = s.index('    @font-face { font-family: "Quicksand";')
s = s[:i] + '    @font-face { font-family: "Inter"; font-style: normal; font-weight: 100 900; font-display: swap; src: url(data:font/woff2;base64,' + INTER + ') format("woff2"); unicode-range: U+0000-00FF, U+0131, U+0152-0153, U+02BB-02BC, U+02C6, U+02DA, U+02DC, U+0304, U+0308, U+0329, U+2000-206F, U+20AC, U+2122, U+2191, U+2193, U+2212, U+2215, U+FEFF, U+FFFD; }\n' + s[i:]
rep("""          fontOverride: 'quicksand',""", """          fontOverride: 'sf',""")
rep("""        o.fontOverride = oneOf(p.fontOverride, ['quicksand', 'system'], 'quicksand');""",
    """        o.fontOverride = oneOf(p.fontOverride, ['sf', 'rounded', 'system'], 'sf');""")
rep("""        html.setAttribute('data-font', state.fontOverride === 'system' ? 'system' : 'quicksand');""",
    """        html.setAttribute('data-font', state.fontOverride === 'system' || state.fontOverride === 'rounded' ? state.fontOverride : 'sf');""")
rep("""                <option value="quicksand" ${state.fontOverride !== 'system' ? 'selected' : ''}>Quicksand (default, built in)</option>
                <option value="system" ${state.fontOverride === 'system' ? 'selected' : ''}>Device font (if you find it easier to read)</option>""",
    """                <option value="sf" ${state.fontOverride === 'sf' ? 'selected' : ''}>San Francisco (default; Inter on Android and Windows)</option>
                <option value="rounded" ${state.fontOverride === 'rounded' ? 'selected' : ''}>Rounded (Quicksand)</option>
                <option value="system" ${state.fontOverride === 'system' ? 'selected' : ''}>Device font</option>""")
rep("""        setFont(v) { state.fontOverride = oneOf(v, ['quicksand', 'system'], 'quicksand');""",
    """        setFont(v) { state.fontOverride = oneOf(v, ['sf', 'rounded', 'system'], 'sf');""")

# ---------------- Report record: source link, pending read ----------------
rep("""          model: str(r.model, 60),
          created: typeof r.created === 'number' && isFinite(r.created) ? r.created : 0
        };""", """          model: str(r.model, 60),
          created: typeof r.created === 'number' && isFinite(r.created) ? r.created : 0,
          src: oneOf(r.src, ['drive', 'phone', ''], ''),
          srcId: str(r.srcId, 2000),
          srcName: str(r.srcName, 200) || ((/Added automatically from [^(]*\\((.{1,200})\\)\\.(?:\\s|$)/.exec(String(r.notes || '')) || [])[1] || ''),
          folder: str(r.folder, 120),
          pend: typeof r.pend === 'boolean' ? r.pend : (!str(r.model, 60) && /Added automatically from /.test(String(r.notes || ''))),
          tries: intIn(r.tries, 0, 9, 0),
          g: r.g === true
        };""")

HELP = r"""
      // ---- File name / folder hints (used until Gemini has read the document) ----
      const MON3 = { jan: 1, feb: 2, mar: 3, apr: 4, may: 5, jun: 6, jul: 7, aug: 8, sep: 9, oct: 10, nov: 11, dec: 12 };
      function guessDate(name) {
        const t = String(name || '').replace(/[_]+/g, ' ');
        const mk = (y, mo, d) => {
          y = String(y).replace(/\D/g, ''); if (y.length === 2) y = '20' + y;
          const v = `${y}-${String(mo).padStart(2, '0')}-${String(d).padStart(2, '0')}`;
          const pp = parseYMD(v);
          if (!pp || +y < 2000 || pp.t > todayParts().t + 366 * DAY) return '';
          return v;
        };
        const M = 'jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec';
        let m = new RegExp(`(?:^|[^0-9])(\\d{1,2})(?:st|nd|rd|th)?[\\s.,-]*(${M})[a-z]*[\\s.,'-]*(\\d{4}|\\d{2})(?![0-9])`, 'i').exec(t);
        if (m) { const v = mk(m[3], MON3[m[2].toLowerCase()], m[1]); if (v) return v; }
        m = new RegExp(`(${M})[a-z]*[\\s.,-]*(\\d{1,2})(?:st|nd|rd|th)?[\\s.,-]+(\\d{4})(?![0-9])`, 'i').exec(t);
        if (m) { const v = mk(m[3], MON3[m[1].toLowerCase()], m[2]); if (v) return v; }
        m = /(20\d{2})[-.\s](\d{1,2})[-.\s](\d{1,2})(?![0-9])/.exec(t);
        if (m) { const v = mk(m[1], m[2], m[3]); if (v) return v; }
        m = /(?:^|[^0-9])(\d{1,2})[-.\/](\d{1,2})[-.\/](20\d{2}|\d{2})(?![0-9])/.exec(t);
        if (m) { const v = mk(m[3], m[2], m[1]); if (v) return v; }
        m = /(?:^|[^0-9])(20\d{2})(\d{2})(\d{2})(?![0-9])/.exec(t);
        if (m) { const v = mk(m[1], m[2], m[3]); if (v) return v; }
        return '';
      }
      const KIND_RULES = [
        ['bill', /\b(bill|bills|invoice|inv|billing|payment|paid|estimate)\b/],
        ['receipt', /\b(receipt|receipts|pharmacy|chemist|medplus|apollo pharmacy|1mg|pharmeasy)\b/],
        ['insurance', /\b(insurance|claim|claims|policy|tpa|cashless|reimburse\w*)\b/],
        ['discharge', /\b(discharge|summary of stay)\b/],
        ['vaccine', /\b(vaccin\w*|immuni[sz]\w*|tdap|tt ?injection)\b/],
        ['prescription', /\b(prescription|prescriptions|presc|rx|medicines?|medication)\b/],
        ['scan', /\b(usg|ultrasound|ultra sound|sonograph\w*|scan|scans|nt|nuchal|anomaly|tiffa|level ?2|doppler|growth|echo|fetal echo|x-?ray|mri|ct|nst|ctg|biophysical|bpp)\b/],
        ['report', /\b(lab|labs|result|results|report|reports|test|tests|cbc|hb|hba1c|tsh|thyroid|glucose|sugar|gtt|ogtt|urine|blood|profile|panel|culture|hplc|hcg|beta|serology|vitamin|ferritin|iron|lft|kft|rft|lipid|double marker|quadruple|nipt|pathology|haemoglobin|hemoglobin|labresult)\b/]
      ];
      function guessKind(name, folder) {
        const norm = x => ' ' + String(x || '').replace(/\.[A-Za-z0-9]{2,5}$/, '').replace(/([a-z])([A-Z])/g, '$1 $2').replace(/[_.\-+()[\]]+/g, ' ').toLowerCase() + ' ';
        const hit = t => { for (const [k, re] of KIND_RULES) if (re.test(t)) return k; return ''; };
        return hit(norm(folder)) || hit(norm(name)) || '';
      }
      function docHint(name, folder) {
        return `File name: "${String(name || '').slice(0, 160)}"${folder ? `, inside the folder "${String(folder).slice(0, 80)}"` : ''}. Use the name and folder only as hints for what kind of document this is. Take the date from the document itself (the test, scan, visit or bill date printed on it), never the date it was saved or uploaded. If no date is printed, use a date in the file name, else "".`;
      }
      function openExternal(url) {
        if (!/^https:\/\//.test(url)) return;
        const C = window.Capacitor;
        if (C && C.isNativePlatform && C.isNativePlatform()) { window.location.href = url; return; }
        let w = null; try { w = window.open(url, '_blank', 'noopener'); } catch (e) {}
        if (!w) window.location.href = url;
      }
      const driveLink = id => 'https://drive.google.com/file/d/' + encodeURIComponent(id) + '/view';
      const FWp = (function () { try { const C = window.Capacitor; if (C && C.isNativePlatform && C.isNativePlatform()) return (C.Plugins && C.Plugins.FolderWatch) || (C.registerPlugin ? C.registerPlugin('FolderWatch') : null); } catch (e) {} return null; })();

      // Apply what Gemini read to a record (keeps the link, the files and anything the user ticked).
      function applyRead(r, o) {
        r.kind = o.kind || r.kind; r.title = o.title || r.title;
        if (o.date) r.date = o.date;
        r.who = o.who || r.who; r.provider = o.provider || r.provider;
        if (o.amount != null) { r.amount = o.amount; r.currency = o.currency || r.currency; }
        r.summary = o.summary || r.summary; r.tests = o.tests && o.tests.length ? o.tests : r.tests;
        if (!r.todos.length && o.todos) r.todos = o.todos;
        r.model = o.model || 'gemini'; r.pend = false;
        r.notes = String(r.notes || '').replace(' Tap Edit to fill in the details.', '');
      }

      // ---- Background reader: reads every auto-added document Gemini hasn't read yet ----
      const Reader = (function () {
        const R = { running: false, done: 0, total: 0, note: '' };
        const pending = () => state.reports.filter(r => r.pend && r.tries < 3);
        const sleep = ms => new Promise(res => setTimeout(res, ms));
        const paint = () => { if (state.tab === 'ai' && !modalType) renderView(); else { const el = $('readProg'); if (el) el.textContent = R.note; } };
        R.count = () => pending().length;
        R.gap = 2500; R.rateWait = 60000;
        R.run = async () => {
          if (R.running || !aiReady() || navigator.onLine === false || !pending().length) return;
          R.running = true; R.done = 0; R.total = pending().length;
          let rate = 0;
          try {
            for (let guard = 0; guard < 400; guard++) {
              const r = pending()[0];
              if (!r) break;
              R.note = `Reading your documents with Gemini: ${Math.min(R.done + 1, R.total)} of ${R.total}`; paint();
              const files = await RepFiles.get(r.id);
              if (!files.length) { r.pend = false; save(); continue; }
              try {
                const parts = [];
                for (const f of files) parts.push({ inline_data: { mime_type: f.type, data: await blobToB64(f.blob) } });
                parts.push({ text: docHint(r.srcName || r.title, r.folder) + ' Read this document and return the JSON.' });
                const res = await geminiOnce(parts, repExtractPrompt(), true);
                const o = draftFromAi(parseJsonLoose(res.text), res.model);
                const cur = state.reports.find(x => x.id === r.id);
                if (cur) { if (o && o.title) applyRead(cur, o); else { cur.tries++; if (cur.tries >= 3) cur.pend = false; } }
                R.done++; rate = 0;
              } catch (e) {
                const k = e && e.kind;
                if (k === 'rate') { if (++rate > 8) break; R.note = 'Gemini is busy, so reading pauses for a minute and then carries on…'; paint(); await sleep(R.rateWait); continue; }
                if (k === 'auth' || k === 'nokey' || k === 'offline' || k === 'network') break;
                const cur = state.reports.find(x => x.id === r.id);
                if (cur) { cur.tries++; if (cur.tries >= 3) cur.pend = false; }
                R.done++;
              }
              save();
              await sleep(R.gap);
            }
          } finally { R.running = false; R.note = ''; paint(); }
        };
        R.soon = (ms) => setTimeout(() => { R.run(); }, ms == null ? 1500 : ms);
        document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') R.soon(800); });
        window.addEventListener('online', () => R.soon(800));
        return R;
      })();

      // One-time tidy-up of documents that were added before they could be read: fix the type and date from the file name.
      function fixUnreadGuesses() {
        let changed = false;
        state.reports.forEach(r => {
          if (!r.pend || r.g) return;
          const name = r.srcName || r.title;
          const k = guessKind(name, r.folder);
          if (k) r.kind = k;
          const d = guessDate(name);
          const made = r.created ? ymd(r.created - new Date(r.created).getTimezoneOffset() * 60000) : '';
          if (d) r.date = d; else if (r.date && (r.date === made || r.src === 'drive')) r.date = '';
          r.g = true; changed = true;
        });
        if (changed) save();
      }

      // ---- Keep the Gemini key and folder links safe across updates (Android: app preferences) ----
      const Keep = (function () {
        let last = '';
        const snap = () => JSON.stringify({ apiKey: state.aiSettings.apiKey || '', watch: (function () { try { return localStorage.getItem('welcomingBaby_watch') || ''; } catch (e) { return ''; } })() });
        return {
          sync() {
            if (!FWp || !FWp.keep) return;
            const v = snap();
            if (v === last) return;
            last = v;
            FWp.keep({ key: 'v1', value: v }).catch(() => {});
          },
          async restore() {
            if (!FWp || !FWp.recall) return false;
            let o = null;
            try { const r = await FWp.recall({ key: 'v1' }); o = r && r.value ? JSON.parse(r.value) : null; } catch (e) { o = null; }
            if (!isObj(o)) return false;
            let changed = false;
            if (!state.aiSettings.apiKey && typeof o.apiKey === 'string' && o.apiKey.trim()) { state.aiSettings.apiKey = o.apiKey.trim().slice(0, 200); changed = true; save(); }
            let cur = null; try { cur = JSON.parse(localStorage.getItem('welcomingBaby_watch') || 'null'); } catch (e) {}
            const hasLinks = c => isObj(c) && (isObj(c.phone) || isObj(c.drive));
            if (!hasLinks(cur) && typeof o.watch === 'string' && o.watch) {
              let w = null; try { w = JSON.parse(o.watch); } catch (e) {}
              if (hasLinks(w)) {
                if (!state.reports.length) { w.seen = { phone: [], drive: [] }; w.count = { phone: 0, drive: 0 }; }
                try { localStorage.setItem('welcomingBaby_watch', JSON.stringify(w)); } catch (e) {}
                try { Watch.reload(); } catch (e) {}
                changed = true;
              }
            }
            last = snap();
            return changed;
          }
        };
      })();
      window.__keepSync = () => { try { Keep.sync(); } catch (e) {} };
"""
rep("""      function fmtDay(s) {""", HELP + """
      function fmtDay(s) {""")

# save() mirrors the key
rep("""        try { safeStore.set(STORE_KEY, JSON.stringify(state)); } catch (e) {}
      }""", """        try { safeStore.set(STORE_KEY, JSON.stringify(state)); } catch (e) {}
        if (window.__keepSync) window.__keepSync();
      }""")
# watch persist mirrors the links; reload hook
rep("""        function persist() { try { localStorage.setItem(KEY, JSON.stringify(cfg)); } catch (e) {} }
        W.cfg = () => cfg;""", """        function persist() { try { localStorage.setItem(KEY, JSON.stringify(cfg)); } catch (e) {} if (window.__keepSync) window.__keepSync(); }
        W.cfg = () => cfg;
        W.reload = () => { cfg = load(); };""")

# Drive + phone lists carry the folder name
rep("""              if (FW) { const r = await FW.list({ uri: cfg.phone.uri }); return (r && r.files || []).map(f => ({ id: f.id, name: f.name, type: typeOf(f.type, f.name), size: f.size, modified: f.modified })); }""",
    """              if (FW) { const r = await FW.list({ uri: cfg.phone.uri }); return (r && r.files || []).map(f => ({ id: f.id, name: f.name, type: typeOf(f.type, f.name), size: f.size, modified: f.modified, folder: typeof f.folder === 'string' ? f.folder : '' })); }""")
rep("""                  out.push({ id: prefix + f.name + '|' + f.size + '|' + f.lastModified, name: f.name, type: typeOf(f.type, f.name), size: f.size, modified: f.lastModified, file: f });""",
    """                  out.push({ id: prefix + f.name + '|' + f.size + '|' + f.lastModified, name: f.name, type: typeOf(f.type, f.name), size: f.size, modified: f.lastModified, file: f, folder: prefix.replace(/\\/$/, '') });""")
rep("""              return (j && Array.isArray(j.files) ? j.files : []).map(f => ({ id: String(f.id), name: String(f.name || 'file'), type: typeOf(f.type, f.name), size: +f.size || 0, modified: +f.modified || 0 }));""",
    """              return (j && Array.isArray(j.files) ? j.files : []).map(f => ({ id: String(f.id), name: String(f.name || 'file'), type: typeOf(f.type, f.name), size: +f.size || 0, modified: +f.modified || 0, folder: typeof f.folder === 'string' ? f.folder : '' }));""")
# new Drive script also reports sub-folder names (older scripts keep working)
rep("""          '    files.push({ id: f.getId(), name: f.getName(), type: t, size: f.getSize(), modified: f.getLastUpdated().getTime() });',""",
    """          "    files.push({ id: f.getId(), name: f.getName(), type: t, size: f.getSize(), modified: f.getLastUpdated().getTime(), folder: depth ? dir.getName() : '' });",""")

# Import: hints, real document date, link, pending read
rep("""                parts.push({ text: 'Read this document and return the JSON.' });
                const res = await geminiOnce(parts, repExtractPrompt(), true);
                const o = draftFromAi(parseJsonLoose(res.text), res.model);
                if (o && o.title) ai = o;
                else break;
              } catch (e) {
                if (e && e.kind === 'rate' && attempt === 0) { W.prog = 'Gemini is busy, waiting a moment…'; rerenderIfVisible(); await new Promise(r => setTimeout(r, 20000)); continue; }
                break;""", """                parts.push({ text: docHint(it.name, it.folder) + ' Read this document and return the JSON.' });
                const res = await geminiOnce(parts, repExtractPrompt(), true);
                const o = draftFromAi(parseJsonLoose(res.text), res.model);
                if (o && o.title) ai = o;
                else break;
              } catch (e) {
                break; // not read now: the background reader picks it up and retries with pacing
""")
rep("""          const b = ai || {};
          const day = it.modified ? ymd(it.modified - new Date(it.modified).getTimezoneOffset() * 60000) : '';""",
    """          const b = ai || {};
          const day = guessDate(it.name) || (src === 'phone' && it.modified ? ymd(it.modified - new Date(it.modified).getTimezoneOffset() * 60000) : '');""")
rep("""            kind: b.kind || 'report', date: b.date || day,""", """            kind: b.kind || guessKind(it.name, it.folder) || 'other', date: b.date || day,""")
rep("""            tests: b.tests || [], todos: b.todos || [], files: prep.files.length, model: b.model || '', created: Date.now()
          });""", """            tests: b.tests || [], todos: b.todos || [], files: prep.files.length, model: b.model || '', created: Date.now(),
            src: src === 'drive' ? 'drive' : (it.file ? '' : 'phone'), srcId: it.file ? '' : String(it.id), srcName: it.name, folder: it.folder || '', pend: !ai, g: true
          });""")
# After listing: link documents that were added before links were stored
rep("""          const seen = new Set(cfg.seen[src]);""", """          try {
            const byName = new Map(); items.forEach(it => { if (!byName.has(it.name)) byName.set(it.name, it); });
            let linked = false;
            state.reports.forEach(r => {
              if (r.srcId || !r.srcName) return;
              const it = byName.get(r.srcName);
              if (!it || it.file) return;
              r.src = src === 'drive' ? 'drive' : 'phone'; r.srcId = String(it.id);
              if (it.folder && !r.folder) { r.folder = it.folder; if (r.pend) { const k = guessKind(r.srcName, it.folder); if (k) r.kind = k; } }
              linked = true;
            });
            if (linked) save();
          } catch (e) {}
          const seen = new Set(cfg.seen[src]);""")
rep("""          if (total) toast(`${total} new document${total > 1 ? 's' : ''} added to your archive`);""",
    """          Reader.soon(500);
          if (total) toast(`${total} new document${total > 1 ? 's' : ''} added to your archive`);""")

# Better type definitions for Gemini
rep(""" "title": short name, e.g. "Thyroid profile (TSH, T3, T4)", "HbA1c test", "Delivery bill",""",
    """ (kind guide: "bill" = an invoice or bill to pay, even when it is for a scan or a test; "receipt" = pharmacy or shop receipt; "report" = lab or blood/urine test results; "scan" = ultrasound or imaging report; "prescription" = medicines or advice written by a doctor; "discharge" = hospital discharge summary; "vaccine" = vaccination record; "insurance" = policy or claim papers)
 "title": short name, e.g. "Thyroid profile (TSH, T3, T4)", "HbA1c test", "Delivery bill",""")
rep(""" "date": "YYYY-MM-DD" of the test, visit or bill ("" if not visible),""",
    """ "date": "YYYY-MM-DD" printed on the document: sample collection or report date for tests, scan date, visit date, or bill date ("" if not visible; never today's date unless printed),""")

# ---------------- Chat answers from the archive ----------------
rep("""Use it to answer questions about their results, test dates, prescriptions, bills and follow-ups. Quote the value with its unit and the report date and name. If several tests match, list them by date. If it isn't in the archive, say so plainly and don't guess.""",
    """These values were read from the documents themselves, so answer directly from them: give the actual numbers with units and dates, and describe the trend over time when asked (for example "Hb went from X g/dL on the first date to Y g/dL on the next"). Never tell the user to open, check or refer to the files themselves. If several tests match, list them by date. If it isn't in the archive, say so plainly and don't guess.${Reader.count() ? ` ${Reader.count()} documents are still being read in the background; if the answer may be in them, say so and suggest asking again in a few minutes.` : ''}""")

# ---------------- One page: chat on top, reports below ----------------
rep("""        const rep = state.aiView === 'reports';
        return `<div class="seg ai-switch" role="group" aria-label="Ask AI section">
            <button class="seg-btn ${rep ? '' : 'active'}" data-act="setAiView" data-arg="chat" aria-pressed="${!rep}">💬 Chat</button>
            <button class="seg-btn ${rep ? 'active' : ''}" data-act="setAiView" data-arg="reports" aria-pressed="${rep}">🗂️ Reports${open ? ` <span class="badge warn">${open}</span>` : ''}</button>
          </div>` + (rep ? viewReports() : viewAIChat());""",
    """        return viewAIChat() + `<div id="reportsSec" class="reports-sec">` + viewReports() + `</div>`;""")
n = s.count("state.tab === 'ai' && state.aiView === 'reports'")
if n < 3: sys.exit('aiView refs %d' % n)
s = s.replace("state.tab === 'ai' && state.aiView === 'reports'", "state.tab === 'ai'")
rep("""        easyReport() { state.tab = 'ai'; state.aiView = 'reports'; save(); rerender(); scrollTopNow(); const f = $('repFile'); if (f) f.click(); },
        easyReports() { state.tab = 'ai'; state.aiView = 'reports'; save(); rerender(); scrollTopNow(); },""",
    """        easyReport() { state.tab = 'ai'; save(); rerender(); const f = $('repFile'); if (f) f.click(); },
        easyReports() { state.tab = 'ai'; save(); rerender(); setTimeout(() => { const el = $('reportsSec'); if (el) el.scrollIntoView({ block: 'start' }); }, 60); },
        setAiView(v) { state.tab = 'ai'; save(); renderView(); if (v === 'reports') setTimeout(() => { const el = $('reportsSec'); if (el) el.scrollIntoView({ block: 'start' }); }, 60); else scrollTopNow(); },""")
rep("""        setAiView(v) { state.aiView = oneOf(v, ['chat', 'reports'], 'chat'); save(); renderView(); scrollTopNow(); },
""", "")

# Reading progress in the reports header
rep("""          ${Watch.cardHtml()}""", """          ${Reader.running || Reader.count() ? `<div class="banner read-banner" role="status"><span aria-hidden="true">📖</span> <span id="readProg">${esc(Reader.note || (aiReady() ? `${Reader.count()} document${Reader.count() > 1 ? 's' : ''} waiting to be read by Gemini…` : `${Reader.count()} document${Reader.count() > 1 ? 's' : ''} will be read once you add your Gemini key in Settings.`))}</span></div>` : ''}
          ${Watch.cardHtml()}""")

# ---------------- One-tap open ----------------
rep("""        return `<button class="rep-row" data-act="repOpen" data-arg="${esc(r.id)}">""",
    """        return `<div class="rep-line"><button class="rep-row" data-act="repOpen" data-arg="${esc(r.id)}">""")
rep("""              ${flags ? `<span class="badge warn">⚠️ ${flags}</span>` : ''}${open ? `<span class="badge">☐ ${open}</span>` : ''}</span>
          </button>`;""", """              ${flags ? `<span class="badge warn">⚠️ ${flags}</span>` : ''}${open ? `<span class="badge">☐ ${open}</span>` : ''}${r.pend ? '<span class="badge">Reading…</span>' : ''}</span>
          </button>${r.files || r.srcId ? `<button class="rep-open" data-act="repDoc" data-arg="${esc(r.id)}" aria-label="Open ${esc(r.title)}"><span aria-hidden="true">${r.src === 'drive' && r.srcId ? '☁️' : '📄'}</span><small>Open</small></button>` : ''}</div>`;""")
rep("""            <div class="rep-actions">
              <button class="btn btn-soft" data-act="repAsk" data-arg="${esc(r.id)}">💬 Ask AI about this</button>""",
    """            <div class="rep-actions">
              ${r.files || r.srcId ? `<button class="btn btn-primary" data-act="repDoc" data-arg="${esc(r.id)}">${r.src === 'drive' && r.srcId ? '☁️ Open in Drive' : '📄 Open document'}</button>` : ''}
              <button class="btn btn-soft" data-act="repAsk" data-arg="${esc(r.id)}">💬 Ask AI about this</button>""")
rep("""        async repOpenFile(arg) {""", """        async repDoc(id) {
          const r = state.reports.find(x => x.id === id);
          if (!r) return;
          if (r.src === 'drive' && r.srcId) return openExternal(driveLink(r.srcId));
          if (r.src === 'phone' && r.srcId && FWp && FWp.open) {
            try { await FWp.open({ id: r.srcId, type: (await RepFiles.get(r.id)).map(f => f.type)[0] || 'application/pdf' }); return; } catch (e) {}
          }
          return ACTIONS.repOpenFile(r.id + '|0');
        },
        async repOpenFile(arg) {""")

CSS = """
    /* ==================== One Ask AI page + one-tap open ==================== */
    .reports-sec { margin-top: 14px; scroll-margin-top: 70px; }
    .chat-box { max-height: 46vh; }
    .rep-line { display: flex; gap: 6px; align-items: stretch; }
    .rep-line .rep-row { flex: 1 1 auto; min-width: 0; }
    .rep-open { flex: 0 0 58px; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 2px; border: 1px solid var(--border); border-radius: var(--r-sm); background: var(--surface); color: var(--accent); font-size: 1.15rem; }
    .rep-open small { font-size: 0.66rem; font-weight: 700; color: var(--accent); }
    .rep-open:hover { background: var(--surface-2); }
    .read-banner { background: var(--accent-soft); color: var(--text); }
"""
i = s.index('  </style>'); s = s[:i] + CSS + s[i:]

# ---------------- Boot: restore links, tidy unread, start reading ----------------
rep("""      function boot() {
        try {
          applyAppearance();
          renderChrome();
          renderView();
          if (bootNotice) save(); // persist the healed state""", """      function boot() {
        try {
          applyAppearance();
          try { fixUnreadGuesses(); } catch (e) {}
          renderChrome();
          renderView();
          if (bootNotice) save(); // persist the healed state
          Keep.restore().then(ch => { if (ch) { renderView(); try { Watch.maybeRun(); } catch (e) {} } Keep.sync(); Reader.soon(3000); }, () => Reader.soon(3000));""")
rep("""      window.__WNB__ = { getState: () => JSON.parse(JSON.stringify(state)),""",
    """      window.__WNB__ = { reader: Reader, guessDate: (x) => guessDate(x), guessKind: (a, b) => guessKind(a, b), getState: () => JSON.parse(JSON.stringify(state)),""")

open(p, 'w', encoding='utf-8').write(s)
print('docs patched')
