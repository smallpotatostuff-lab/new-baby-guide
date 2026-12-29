#!/usr/bin/env python3
"""Reader fixes: newest documents first, read-on-demand when asked in chat,
'Read now' in Records, daily-quota aware pauses that resume by themselves,
and failed reads shown with a retry instead of silently dropped."""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()

def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        raise SystemExit(f'expected {count} got {n}: {old[:90]!r}')
    s = s.replace(old, new)

# 1) geminiOnce keeps Google's 429 message so a daily quota can be told apart from a short burst
rep("""            if (res.status === 429) { lastErr = aiError('rate'); continue; }
            if (res.status === 413) throw aiError('model', 'document too large');""",
"""            if (res.status === 429) { lastErr = aiError('rate', msg); continue; }
            if (res.status === 413) throw aiError('model', 'document too large');""")

# 2) Reader rewritten
a = s.index("      const Reader = (function () {")
b = s.index("      // One-time tidy-up of documents that were added before they could be read")
s = s[:a] + r"""      const Reader = (function () {
        const R = { running: false, done: 0, total: 0, note: '', first: '', until: 0, timer: null, wait: '' };
        const when = r => (r.date || '') + '|' + String(r.created || 0).padStart(15, '0');
        // Newest documents first, and a document the user is asking about goes to the front.
        const pending = () => state.reports.filter(r => r.pend && r.tries < 3).sort((a, b) => (b.id === R.first) - (a.id === R.first) || when(b).localeCompare(when(a)));
        const sleep = ms => new Promise(res => setTimeout(res, ms));
        const paint = () => { if (state.tab === 'records' && !modalType) renderView(); else { const el = $('readProg'); if (el) el.textContent = R.note; } };
        const daily = e => /per.?day|daily|PerDay/i.test(String(e && e.detail || ''));
        R.count = () => pending().length;
        R.gap = 1200; R.rateWait = 60000;
        R.pause = (ms, note) => { R.until = Date.now() + ms; R.wait = note; clearTimeout(R.timer); R.timer = setTimeout(() => { R.until = 0; R.wait = ''; R.run(); }, ms); };
        // Reads one document. Returns 'ok', 'rate', 'daily', 'stop' or 'fail'.
        R.readOne = async (r) => {
          const files = await RepFiles.get(r.id);
          if (!files.length) { r.pend = false; save(); return 'fail'; }
          try {
            const parts = [];
            for (const f of files) parts.push({ inline_data: { mime_type: f.type, data: await blobToB64(f.blob) } });
            parts.push({ text: docHint(r.srcName || r.title, r.folder) + ' Read this document and return the JSON.' });
            const res = await geminiOnce(parts, repExtractPrompt(), true);
            const o = draftFromAi(parseJsonLoose(res.text), res.model);
            const cur = state.reports.find(x => x.id === r.id);
            if (!cur) return 'fail';
            if (o && o.title) { applyRead(cur, o); save(); return 'ok'; }
            cur.tries++; if (cur.tries >= 3) cur.pend = false; save();
            return 'fail';
          } catch (e) {
            const k = e && e.kind;
            if (k === 'rate') return daily(e) ? 'daily' : 'rate';
            if (k === 'auth' || k === 'nokey' || k === 'offline' || k === 'network') return 'stop';
            const cur = state.reports.find(x => x.id === r.id);
            if (cur) { cur.tries++; if (cur.tries >= 3) cur.pend = false; save(); }
            return 'fail';
          }
        };
        R.run = async () => {
          if (R.running || Date.now() < R.until || !aiReady() || navigator.onLine === false || !pending().length) return;
          R.running = true; R.done = 0; R.total = pending().length;
          let rate = 0;
          try {
            for (let guard = 0; guard < 400; guard++) {
              const r = pending()[0];
              if (!r) break;
              R.note = `Reading your documents with Gemini, newest first: ${Math.min(R.done + 1, R.total)} of ${R.total}`; paint();
              const out = await R.readOne(r);
              if (r.id === R.first && out !== 'rate') R.first = '';
              if (out === 'daily') { R.pause(30 * 60000, 'Gemini\'s free daily limit is used up, so reading continues by itself later. Ask AI still reads a report you ask about.'); break; }
              if (out === 'rate') {
                if (++rate > 8) { R.pause(10 * 60000, 'Gemini is busy, so reading continues by itself in a few minutes.'); break; }
                R.note = 'Gemini is busy, so reading pauses for a minute and then carries on…'; paint(); await sleep(R.rateWait); continue;
              }
              if (out === 'stop') break;
              rate = 0; R.done++;
              await sleep(R.gap);
            }
          } finally { R.running = false; R.note = ''; paint(); }
        };
        // Read one document right now (used by Ask AI and the Read now button). Resolves true once it is read.
        R.readNow = async (id) => {
          const r = state.reports.find(x => x.id === id);
          if (!r) return false;
          if (!r.pend) { if (r.model) return true; r.pend = true; r.tries = 0; save(); }
          if (!aiReady()) return false;
          R.first = id;
          if (R.running) {
            for (let i = 0; i < 240; i++) { await sleep(500); const c = state.reports.find(x => x.id === id); if (!c || !c.pend) return !!(c && c.model); if (!R.running) break; }
            const c = state.reports.find(x => x.id === id);
            if (!c || !c.pend) return !!(c && c.model);
          }
          let out = 'fail';
          for (let i = 0; i < 2; i++) { out = await R.readOne(r); if (out !== 'rate' && !(out === 'fail' && r.pend)) break; await sleep(4000); }
          if (R.first === id) R.first = '';
          paint();
          if (out === 'daily') R.pause(30 * 60000, 'Gemini\'s free daily limit is used up, so reading continues by itself later.');
          R.soon(1500);
          return out === 'ok';
        };
        R.failed = () => state.reports.filter(r => !r.pend && !r.model && r.srcName && r.tries >= 3);
        R.soon = (ms) => setTimeout(() => { R.run(); }, ms == null ? 1500 : ms);
        document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') R.soon(800); });
        window.addEventListener('online', () => R.soon(800));
        return R;
      })();

""" + s[b:]

# 3) Records banner explains a pause; failed reads offer a retry
rep("""${esc(Reader.note || (aiReady() ? `${Reader.count()} document${Reader.count() > 1 ? 's' : ''} waiting to be read by Gemini…`""",
"""${esc(Reader.note || Reader.wait || (aiReady() ? `${Reader.count()} document${Reader.count() > 1 ? 's' : ''} waiting to be read by Gemini…`""")
rep("""${r.pend ? '<span class="badge">Reading…</span>' : ''}</span>""",
"""${r.pend ? '<span class="badge">Reading…</span>' : (!r.model && r.srcName && r.tries >= 3 ? '<span class="badge warn">Not read</span>' : '')}</span>""")
rep("""              <button class="btn btn-soft" data-act="repAsk" data-arg="${esc(r.id)}">💬 Ask AI about this</button>""",
"""              ${r.pend || (!r.model && r.srcName) ? `<button class="btn btn-soft" data-act="repReadNow" data-arg="${esc(r.id)}">📖 Read now</button>` : ''}
              <button class="btn btn-soft" data-act="repAsk" data-arg="${esc(r.id)}">💬 Ask AI about this</button>""")
rep("""        repAsk(id) {""",
"""        async repReadNow(id) {
          if (!aiReady()) return toast('Add your Gemini key in Settings first');
          toast('Reading this document…');
          const ok = await Reader.readNow(id);
          toast(ok ? 'Done. The details are filled in' : 'Gemini couldn\\'t read it just now. Try again in a minute');
          if (modalType === 'repView') openModal('repView', id); else renderView();
        },
        repAsk(id) {""")

# 4) Ask AI: read any unread document the question is about before answering; attach it if it still can't be read
rep("""      let aiFactsNext = [];""",
"""      let aiFactsNext = [], aiDocsNext = [];
      const normQ = t => String(t || '').toLowerCase().replace(/\\.[a-z0-9]{2,5}$/, '').replace(/[^a-z0-9]+/g, ' ').trim();
      function docsAskedAbout(q) {
        const nq = ' ' + normQ(q) + ' ';
        return state.reports.filter(r => (r.pend || (r.srcName && !r.model)) && [r.title, r.srcName].some(t => { const n = normQ(t); return n.length >= 6 && nq.indexOf(' ' + n + ' ') >= 0; })).slice(0, 2);
      }""")
rep("""          aiBusy = true; aiPartial = ''; save(); renderView();
          setTimeout(() => { const us = document.querySelectorAll('#chatBox .msg.user'); const u = us[us.length - 1]; if (u) { u.scrollIntoView({ block: 'start', behavior: 'smooth' }); } }, 30);
          let answer = null;
          try {""",
"""          const unread = aiReady() ? docsAskedAbout(q) : [];
          aiBusy = true; aiPartial = unread.length ? `📖 Reading ${unread.map(r => '"' + r.title + '"').join(' and ')} first…` : ''; save(); renderView();
          setTimeout(() => { const us = document.querySelectorAll('#chatBox .msg.user'); const u = us[us.length - 1]; if (u) { u.scrollIntoView({ block: 'start', behavior: 'smooth' }); } }, 30);
          let answer = null;
          try {
            aiDocsNext = [];
            for (const r of unread) {
              const ok = await Reader.readNow(r.id);
              if (!ok) { const files = await RepFiles.get(r.id); if (files.length) aiDocsNext.push({ title: r.title, files }); }
            }
            if (unread.length) { aiFactsNext = factsFor(q); aiPartial = ''; const el = $('aiThinking'); if (el) el.innerHTML = '<span class="typing" aria-label="Thinking"><i></i><i></i><i></i></span>'; }""")
rep("""            aiBusy = false; aiPartial = ''; save();
            aiFactsNext = [];""",
"""            aiBusy = false; aiPartial = ''; save();
            aiFactsNext = []; aiDocsNext = [];""")
# attach documents that could not be read to the user's message in the chat call
rep("""        if (!history.length || history[history.length - 1].role !== 'user') history.push({ role: 'user', parts: [{ text: question }] });""",
"""        if (!history.length || history[history.length - 1].role !== 'user') history.push({ role: 'user', parts: [{ text: question }] });
        if (aiDocsNext.length) {
          const lastU = history[history.length - 1];
          for (const d of aiDocsNext) { lastU.parts.unshift({ text: `The document "${d.title}" is attached below. Read it and answer from it.` }); for (const f of d.files) lastU.parts.splice(1, 0, { inline_data: { mime_type: f.type, data: await blobToB64(f.blob) } }); }
        }""")
# never tell the user to come back later
rep("""${pend ? `, ${pend} still being read in the background` : ', all read'}.""",
"""${pend ? `, ${pend} still being read in the background (the app reads a document as soon as the user asks about it, so never tell the user to ask again later; if a document they ask about has no values here and is not attached, say it couldn't be read yet and suggest tapping Read now on it in Records)` : ', all read'}.""")

open(p, 'w', encoding='utf-8').write(s)
print('patched reader')
