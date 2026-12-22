"""Accurate, readable Ask AI:
- Test values are looked up locally from what Gemini read; the answer must use only those numbers, and a
  "From your reports" table (with Open buttons) is shown under the answer so every number is checkable
- Whole archive goes to Gemini (no silent cut-off of older reports); lower temperature for archive questions
- Chat flows with the page (no scroll box inside the page), last messages shown with "Show earlier"
- Proper lists, paragraphs and headings in answers; bigger, calmer text
- Report names stay on one line with the marquee; meta lines on one line
Usage: python3 -I patch_chat2.py <file.html>"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count: sys.exit(f'ANCHOR x{n}: {old[:100]!r}')
    s = s.replace(old, new)

# ---------- Markdown: real lists and paragraphs ----------
rep("""      function formatMd(t) {
        return esc(t)
          .replace(/\\*\\*(.+?)\\*\\*/g, '<strong>$1</strong>')
          .replace(/^\\s*[-*•]\\s+/gm, '• ')
          .replace(/\\n/g, '<br/>');
      }""", r"""      function formatMd(t) {
        const inline = x => x.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>').replace(/(^|[\s(])\*([^*\s][^*]*?)\*(?=[\s).,;:!?]|$)/g, '$1<em>$2</em>');
        let out = '', list = '';
        const close = () => { if (list) { out += `</${list}>`; list = ''; } };
        esc(t).split('\n').forEach(line => {
          let m;
          if ((m = /^\s*[-*•]\s+(.*)$/.exec(line))) { if (list !== 'ul') { close(); out += '<ul class="md-ul">'; list = 'ul'; } out += `<li>${inline(m[1])}</li>`; return; }
          if ((m = /^\s*(\d{1,2})[.)]\s+(.*)$/.exec(line))) { if (list !== 'ol') { close(); out += '<ol class="md-ol">'; list = 'ol'; } out += `<li>${inline(m[2])}</li>`; return; }
          close();
          if ((m = /^\s*#{1,4}\s+(.*)$/.exec(line))) { out += `<div class="md-h">${inline(m[1])}</div>`; return; }
          if (!line.trim()) { out += '<div class="md-gap"></div>'; return; }
          out += `<div class="md-p">${inline(line)}</div>`;
        });
        close();
        return out.replace(/^(<div class="md-gap"><\/div>)+|(<div class="md-gap"><\/div>)+$/g, '');
      }""")

# ---------- Facts: values looked up locally ----------
FACTS = r"""
      // ---- Verified values: looked up from what Gemini read in each document, never generated ----
      const TEST_SYN = [
        ['Haemoglobin', /\b(hb|hgb|haemoglobin|hemoglobin)\b/i, /mean|corpuscular|\bmch|a1c|glyc|a2|\bhbf|\bf\b|fetal|variant|fraction|electro|\ba0\b|\ba\b|\bs\b|\bc\b|\bd\b|\be\b|window|peak|retention/i],
        ['HbA1c', /\b(hba1c|a1c|glycated|glycosylated)\b/i, null],
        ['TSH', /\b(tsh|thyroid)\b/i, null],
        ['Free T4', /\b(t4|ft4|thyroxine)\b/i, null],
        ['Glucose', /\b(glucose|sugar|fbs|ppbs|rbs|gtt|ogtt)\b/i, null],
        ['Platelets', /\b(platelets?|plt)\b/i, null],
        ['Ferritin', /\bferritin\b/i, null],
        ['Iron', /\b(serum iron|iron)\b/i, /ferritin|tibc|binding/i],
        ['Vitamin D', /\b(vit(amin)?\.?\s?d3?|25[- ]?oh)\b/i, null],
        ['Vitamin B12', /\b(b12|cobalamin)\b/i, null],
        ['WBC', /\b(wbc|white blood|tlc|leucocyte|leukocyte)\b/i, /differential|%/i],
        ['Calcium', /\bcalcium\b/i, null],
        ['Creatinine', /\bcreatinine\b/i, null],
        ['Bilirubin', /\bbilirubin\b/i, null],
        ['Urine protein', /\b(urine protein|albumin|proteinuria)\b/i, null],
        ['Blood pressure', /\b(bp|blood pressure)\b/i, null]
      ];
      function factsFor(q) {
        const keys = TEST_SYN.filter(([, re]) => re.test(q));
        if (!keys.length) return [];
        const out = [], seen = new Set();
        state.reports.forEach(r => r.tests.forEach(t => {
          for (const [label, re, not] of keys) {
            const nm = t.name || '';
            if (!re.test(nm) || (not && not.test(nm)) || (label === 'Haemoglobin' && /%/.test(t.unit || ''))) continue;
            if (!t.value) continue;
            const k = (r.date || '') + '|' + label + '|' + t.value;
            if (seen.has(k)) continue;
            seen.add(k);
            out.push({ rid: r.id, date: r.date || '', label, name: nm, value: t.value, unit: t.unit || '', range: t.range || '', flag: t.flag || '', title: r.title });
          }
        }));
        return out.sort((a, b) => (a.date || '9999').localeCompare(b.date || '9999')).slice(-40);
      }
      function factsHtml(f) {
        if (!f || !f.length) return '';
        return `<div class="facts"><div class="facts-h">📋 From your reports <span class="src">(exact values, tap to open)</span></div>
          ${f.map(x => `<button class="fact" data-act="repDoc" data-arg="${esc(x.rid)}"><span class="fact-d">${esc(x.date ? fmtDay(x.date) : 'No date')}</span><span class="fact-v">${esc(x.label === x.name ? x.name : x.name)} <b>${esc(x.value)}${x.unit ? ' ' + esc(x.unit) : ''}</b>${x.flag ? ` <span class="badge warn">${esc(x.flag)}</span>` : ''}</span><span class="fact-o" aria-hidden="true">›</span></button>`).join('')}
        </div>`;
      }
      let aiFactsNext = [];
      let chatShowAll = false;
"""
rep("""      async function callGemini(question, onChunk) {""", FACTS + """      async function callGemini(question, onChunk) {""")

# whole archive, low temperature, strict numbers
rep("""        const arch = state.reports.length ? repContextForAI(16000) : '';""",
    """        const arch = state.reports.length ? repContextForAI(90000) : '';
        const facts = aiFactsNext || [];
        const factBlock = facts.length ? `\\n\\nVERIFIED RESULTS for this question, copied exactly from the user's documents and sorted oldest to newest:\\n${facts.map(x => `- ${x.date || 'undated'}: ${x.name} = ${x.value}${x.unit ? ' ' + x.unit : ''}${x.range ? ' (ref ' + x.range + ')' : ''}${x.flag ? ' [' + x.flag + ']' : ''} — "${x.title}"`).join('\\n')}\\nUse ONLY these numbers and dates for this test. Do not add, round, average or estimate any other value. The app shows this exact table under your answer, so just describe the trend in 2 to 4 short bullets.` : '';""")
rep("""        const payload = JSON.stringify({ contents: history, systemInstruction: { parts: [{ text: sysFull }] }, generationConfig: { temperature: 0.6, maxOutputTokens: deep ? 2048 : 900 } });""",
    """        const payload = JSON.stringify({ contents: history, systemInstruction: { parts: [{ text: sysFull + factBlock + (arch ? '\\n\\nStrict rule: every number you mention about the user must appear word for word in the archive above. If it does not, say you could not find it.' : '') }] }, generationConfig: { temperature: arch ? 0.2 : 0.6, maxOutputTokens: deep ? 2048 : 900 } });""")

# sendAi: compute facts, store them, scroll to the question
rep("""          state.aiChat.push({ role: 'user', text: q });
          aiBusy = true; aiPartial = ''; save(); renderView();""", """          state.aiChat.push({ role: 'user', text: q });
          const prevQ = (state.aiChat.slice(0, -1).filter(m => m.role === 'user').slice(-1)[0] || {}).text || '';
          aiFactsNext = factsFor(q);
          if (!aiFactsNext.length && /^(tell me more|explain it more simply|why|and|what about|how about|is (that|this|it))/i.test(q)) aiFactsNext = factsFor(prevQ);
          aiBusy = true; aiPartial = ''; save(); renderView();
          setTimeout(() => { const us = document.querySelectorAll('#chatBox .msg.user'); const u = us[us.length - 1]; if (u) { u.scrollIntoView({ block: 'start', behavior: 'smooth' }); } }, 30);""")
rep("""              if (el) { el.innerHTML = formatMd(t); const box = $('chatBox'); if (box) box.scrollTop = box.scrollHeight; }""",
    """              if (el) el.innerHTML = formatMd(t);""")
rep("""            state.aiChat.push({ role: 'ai', text: answer, model: res.model, f: sp.f });""",
    """            state.aiChat.push({ role: 'ai', text: answer, model: res.model, f: sp.f, facts: aiFactsNext.slice(0, 40).map(x => ({ rid: x.rid, date: x.date, label: x.label, name: x.name, value: x.value, unit: x.unit, flag: x.flag })) });""")
rep("""            if (state.tab === 'ai') { renderView(); const box = $('chatBox'); if (box) box.scrollTop = box.scrollHeight; }""",
    """            aiFactsNext = [];
            if (state.tab === 'ai') renderView();""")
rep("""        if (state.tab === 'ai') { const box = $('chatBox'); if (box) box.scrollTop = box.scrollHeight; }""", "")
# keep facts through reloads
rep("""            if (text) o.aiChat.push({ role: m.role, text, model: str(m.model, 60), err: m.err === true, f });""",
    """            const facts = Array.isArray(m.facts) ? m.facts.filter(isObj).slice(0, 40).map(x => ({ rid: str(x.rid, 40), date: parseYMD(x.date) ? x.date : '', label: str(x.label, 40), name: str(x.name, 80), value: str(x.value, 40), unit: str(x.unit, 20), flag: str(x.flag, 20) })) : [];
            if (text) o.aiChat.push({ role: m.role, text, model: str(m.model, 60), err: m.err === true, f, facts });""")

# ---------- Chat view: flows with the page, last messages, readable ----------
rep("""                state.aiChat.map((m, i) => m.role === 'user' ? `<div class="msg user">${esc(m.text)}</div>` : `""",
    """                (n > 6 && !chatShowAll ? `<button class="btn btn-ghost chat-more" data-act="chatShowAll">Show ${n - 6} earlier message${n - 6 > 1 ? 's' : ''}</button>` : '') +
                state.aiChat.map((m, i) => (n > 6 && !chatShowAll && i < n - 6) ? '' : m.role === 'user' ? `<div class="msg user">${esc(m.text)}</div>` : `""")
rep("""                    <div>${formatMd(m.text)}</div>""", """                    <div class="md">${formatMd(m.text)}</div>
                    ${m.err ? '' : factsHtml(m.facts)}""")
rep("""              ${aiBusy ? `<div class="msg ai" id="aiThinking">${aiPartial ? formatMd(aiPartial) : 'Thinking…'}</div>` : ''}""",
    """              ${aiBusy ? `<div class="msg ai md" id="aiThinking">${aiPartial ? formatMd(aiPartial) : '<span class="typing" aria-label="Thinking"><i></i><i></i><i></i></span>'}</div>` : ''}""")
rep("""            <div class="voice-status" id="voiceStatus" role="status">${Voice.state !== 'idle' || n ? Voice.statusText() : ''}</div>""",
    """            <div class="voice-status" id="voiceStatus" role="status">${Voice.state !== 'idle' ? Voice.statusText() : ''}</div>""")
rep("""        useFollow(i) {""", """        chatShowAll() { chatShowAll = true; renderView(); },
        useFollow(i) {""")
rep("""        clearAi() {""", """        clearAi() {
          chatShowAll = false;""")

# ---------- Report names: one line + marquee ----------
rep("""            <span class="rep-main"><span class="rep-title">${esc(r.title)}</span>""",
    """            <span class="rep-main"><span class="rep-title mq-line" title="${esc(r.title)}"><span class="mq">${esc(r.title)}</span></span>""")
rep("""          const names = root.querySelectorAll('.item-row .item-name');
          if (mqObserver && (root.id === 'mainView' || root.id === 'shopList')) mqObserver.disconnect();""",
    """          const names = root.querySelectorAll('.item-row .item-name, .mq-line');
          if (mqObserver && (root.id === 'mainView' || root.id === 'shopList' || root.id === 'repList')) mqObserver.disconnect();""")
rep("""      function renderRepList() { const el = $('repList'); if (el) el.innerHTML = repListHtml(); }""",
    """      function renderRepList() { const el = $('repList'); if (el) { el.innerHTML = repListHtml(); setupMarquees(el); } }""")

# Land on the latest exchange when opening Ask AI
rep("""          lastViewKey = key; lastTabKey = tabKey;
          if (state.tab === 'ai') {""", """          const enteringAi = state.tab === 'ai' && tabKey !== lastTabKey && state.aiChat.length > 1;
          lastViewKey = key; lastTabKey = tabKey;
          if (enteringAi) setTimeout(() => { const us = document.querySelectorAll('#chatBox .msg.user'); const u = us[us.length - 1]; if (u) { const y = u.getBoundingClientRect().top + window.scrollY - 76; window.scrollTo(0, Math.max(0, y)); } }, 80);
          if (state.tab === 'ai') {""")
# Reports area order: header, reading banner, Log, to-dos, folder setup last
rep("""          <div class="card stack">
            <div class="row-between"><div class="sec-title">📒 Log</div>""", """          <div class="card stack rep-log">
            <div class="row-between"><div class="sec-title">📒 Log</div>""")
rep("""          ${Watch.cardHtml()}""", """          <div class="rep-watch">${Watch.cardHtml()}</div>""")
rep("""            <div class="src">Ask questions about these in 💬 Chat, for example "What was my HbA1c in November?"</div>""",
    """            <div class="src">Ask about these in the chat above, for example "How has my Hb changed?"</div>""")

# Long sections: show 8, then "Show all"
rep("""        if (repKind !== 'all') return list.map(repRowHtml).join('');""",
    """        const capped = (rows, key) => { const lim = repMore.has(key) || repQuery ? rows.length : 8; return rows.slice(0, lim).map(repRowHtml).join('') + (rows.length > lim ? `<button class="btn btn-ghost rep-more" data-act="repMore" data-arg="${esc(key)}">Show all ${rows.length}</button>` : ''); };
        if (repKind !== 'all') return capped(list, 'k:' + repKind);""")
rep("""            <div class="rep-sec-body">${rows.map(repRowHtml).join('')}</div>""",
    """            <div class="rep-sec-body">${capped(rows, 's:' + k)}</div>""")
rep("""      function renderRepList() {""", """      const repMore = new Set();
      function renderRepList() {""")
rep("""        chatShowAll() {""", """        repMore(k) { repMore.add(String(k || '')); renderRepList(); },
        chatShowAll() {""")

# Hide the due-date / region pill on the Ask AI page (SOS and Settings stay)
rep("""        const pill = $('ctxPill');
        if (pill) pill.textContent =""", """        const pill = $('ctxPill');
        document.documentElement.setAttribute('data-tab', state.tab);
        if (pill) pill.textContent =""")
rep("""        if (state.tab === 'listen') populateVoiceSelects();""", """        document.documentElement.setAttribute('data-tab', state.tab);
        if (state.tab === 'listen') populateVoiceSelects();""")

CSS = """
    html[data-tab="ai"] .ctx-pill { display: none; }
    .rep-wrap { display: flex; flex-direction: column; }
    .rep-wrap > .rep-log { order: 2; }
    .rep-wrap > .card:not(.rep-log):not(:first-child) { order: 3; }
    .rep-wrap > .rep-watch { order: 4; }
    .rep-wrap > .src:last-child { order: 5; }
    /* ==================== Readable chat, verified values, one-line names ==================== */
    .chat-box { max-height: none !important; overflow: visible !important; gap: 12px; }
    .msg { font-size: 0.95rem; line-height: 1.6; padding: 12px 15px; }
    .msg.user { max-width: 85%; }
    .msg.ai { max-width: 100%; width: 100%; }
    .msg .md-p + .md-p { margin-top: 6px; }
    .msg .md-gap { height: 8px; }
    .msg .md-h { font-weight: 700; margin: 8px 0 2px; }
    .msg .md-ul, .msg .md-ol { margin: 4px 0; padding-left: 20px; }
    .msg .md-ul li, .msg .md-ol li { margin: 4px 0; padding-left: 2px; }
    .msg .md-ul li::marker { color: var(--accent); }
    .chat-more { align-self: center; }
    .typing { display: inline-flex; gap: 4px; align-items: center; height: 1.2em; }
    .typing i { width: 7px; height: 7px; border-radius: 50%; background: var(--text-2); opacity: .4; animation: typingDot 1.2s infinite ease-in-out; }
    .typing i:nth-child(2) { animation-delay: .15s; } .typing i:nth-child(3) { animation-delay: .3s; }
    @keyframes typingDot { 0%, 80%, 100% { opacity: .25; transform: translateY(0); } 40% { opacity: .9; transform: translateY(-3px); } }
    .facts { border: 1px solid var(--border); border-radius: var(--r-sm); background: var(--surface); overflow: hidden; }
    .facts-h { font-weight: 700; font-size: 0.82rem; padding: 8px 12px; border-bottom: 1px solid var(--border); }
    .fact { display: flex; width: 100%; align-items: center; gap: 10px; padding: 9px 12px; text-align: left; border-top: 1px solid var(--border); font-size: 0.86rem; min-height: 44px; }
    .fact:first-of-type { border-top: 0; }
    .fact-d { flex: 0 0 92px; color: var(--text-2); font-size: 0.78rem; }
    .fact-v { flex: 1 1 auto; min-width: 0; }
    .fact-o { color: var(--text-2); }
    .rep-title.mq-line { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; overflow-wrap: normal; word-break: normal; display: block; }
    .rep-title.mq-line > .mq { display: inline-block; will-change: transform; }
    .rep-title.mq-line.mq-on { text-overflow: clip; -webkit-mask-image: linear-gradient(90deg, #000 0, #000 calc(100% - 14px), transparent); mask-image: linear-gradient(90deg, #000 0, #000 calc(100% - 14px), transparent); }
    .rep-title.mq-line.mq-on > .mq { animation: itemMarquee var(--mq-dur, 8s) ease-in-out var(--mq-delay, 0s) infinite; }
    .rep-meta { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; overflow-wrap: normal; }
    @media (prefers-reduced-motion: reduce) { .rep-title.mq-line.mq-on > .mq { animation: none !important; } }
"""
i = s.index('  </style>'); s = s[:i] + CSS + s[i:]
open(p, 'w', encoding='utf-8').write(s)
print('chat2 patched')
