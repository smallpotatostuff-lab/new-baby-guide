"""Design-review pass:
- Easy mode (bigger text and buttons, fewer details, shorter AI answers)
- Home "Today" card: the 1-3 next things + four big one-tap shortcuts
- Ask AI: messaging-style composer (Enter to send, mic + send next to the box, sticky), follow-up suggestions,
  "Simpler" / "Tell me more" quick replies, plainer mode names
- Always-latest Gemini models: detected from the Models API with the user's key (cached a day), aliases as fallback
- Settings: Easy mode switch at the top, model details tucked under "Advanced"
Usage: python3 -I patch_ux.py <file.html>"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count: sys.exit(f'ANCHOR x{n}: {old[:90]!r}')
    s = s.replace(old, new)

CSS = """
    /* ==================== Easy mode + Today card + chat composer ==================== */
    .today { display: flex; flex-direction: column; gap: 10px; }
    .today-steps { display: flex; flex-direction: column; gap: 6px; margin: 0; padding: 0; list-style: none; }
    .today-step { display: flex; align-items: center; gap: 10px; width: 100%; text-align: left; padding: 10px 12px; border-radius: 12px; background: var(--surface-2); font-size: 0.86rem; font-weight: 600; color: var(--text); }
    .today-step .ts-ico { font-size: 1.15rem; flex: 0 0 auto; }
    .today-step .ts-txt { flex: 1 1 auto; min-width: 0; }
    .today-step .ts-sub { display: block; font-size: 0.74rem; font-weight: 500; color: var(--text-2); }
    .quick-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; }
    .quick-btn { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 4px; min-height: 76px; padding: 8px 4px; border-radius: 14px; background: var(--surface-2); color: var(--text); font-size: 0.74rem; font-weight: 700; text-align: center; line-height: 1.2; }
    .quick-btn .q-ico { font-size: 1.55rem; line-height: 1; }
    .quick-btn.sos { background: var(--red-bg); color: var(--red-text); }
    .easy-chip { align-self: flex-start; }

    .ai-dock { position: sticky; bottom: calc(70px + env(safe-area-inset-bottom, 0px)); z-index: 5; display: flex; flex-direction: column; gap: 8px; padding-top: 6px; background: linear-gradient(to bottom, transparent, var(--surface) 14px); }
    @media (min-width: 768px) { .ai-dock { bottom: 12px; } }
    .ai-composer { background: var(--surface); border: 1px solid var(--border); border-radius: 18px; padding: 6px; box-shadow: 0 6px 24px rgba(0,0,0,.08); display: flex; align-items: flex-end; gap: 6px; }
    .ai-tools .seg-btn { white-space: nowrap; }
    .follow { flex-wrap: nowrap !important; overflow-x: auto; scrollbar-width: none; }
    .follow .chip { flex: 0 0 auto; }
    .ai-composer textarea { flex: 1 1 auto; min-width: 0; border: 0 !important; background: transparent; resize: none; min-height: 44px; max-height: 140px; padding: 11px 8px; line-height: 1.35; font-size: 16px; }
    .ai-composer textarea:focus { outline: none; }
    .comp-btn { flex: 0 0 auto; width: 46px; height: 46px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; font-size: 1.2rem; background: var(--surface-2); color: var(--text); }
    .comp-btn.send { background: var(--accent); color: #fff; }
    .comp-btn.send:disabled { opacity: .45; }
    .comp-btn.live { background: var(--red-text); color: #fff; animation: micPulse 1.2s ease-in-out infinite; }
    .follow { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 2px; }
    .follow .chip { min-height: 38px; font-size: 0.78rem; }
    .ai-start { display: flex; flex-direction: column; align-items: center; gap: 10px; padding: 18px 8px; text-align: center; }
    .ai-start .big-mic { width: 84px; height: 84px; border-radius: 50%; font-size: 2.1rem; background: var(--accent); color: #fff; display: inline-flex; align-items: center; justify-content: center; box-shadow: 0 8px 24px rgba(52,82,225,.35); }
    .ai-start .big-mic.live { background: var(--red-text); animation: micPulse 1.2s ease-in-out infinite; }
    .ai-tools { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }
    .switch-row { display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 12px; border-radius: 14px; background: var(--accent-soft); }
    .switch-row input[type="checkbox"] { width: 26px; height: 26px; flex: 0 0 auto; accent-color: var(--accent); }
    details.adv > summary { cursor: pointer; font-weight: 700; font-size: 0.8rem; color: var(--text-2); padding: 6px 0; }

    /* Easy mode: larger type and targets, fewer side notes */
    html[data-easy="1"] { font-size: 112.5%; }
    html[data-easy="1"] .btn, html[data-easy="1"] .chip, html[data-easy="1"] .seg-btn { min-height: 50px; }
    html[data-easy="1"] .tri.tri-sm .tri-btn { min-height: 50px; font-size: 0.8rem; padding: 0 10px; }
    html[data-easy="1"] .item-name { font-size: 0.95rem; }
    html[data-easy="1"] .msg { font-size: 0.95rem; line-height: 1.55; }
    html[data-easy="1"] .quick-btn { min-height: 90px; font-size: 0.82rem; }
    html[data-easy="1"] .quick-btn .q-ico { font-size: 1.9rem; }
    html[data-easy="1"] .hero-sub, html[data-easy="1"] .prep, html[data-easy="1"] .rep-tips,
    html[data-easy="1"] .page-head .sec-sub, html[data-easy="1"] .rep-wrap > .card > .src,
    html[data-easy="1"] .watch-sub, html[data-easy="1"] .voice-status:empty, html[data-easy="1"] .item-meta .badge { display: none !important; }
"""
i = s.index('  </style>'); s = s[:i] + CSS + s[i:]

# Easy mode applied before first paint
rep("""  <title>Welcoming a New Baby</title>""", """  <script>(function () { try { if (localStorage.getItem('welcomingBaby_easy') === '1') document.documentElement.setAttribute('data-easy', '1'); } catch (e) {} })();</script>
  <title>Welcoming a New Baby</title>""")

# ---------- Latest models ----------
MODELS = r"""
      // ---- Always-latest Gemini models: read the live model list with the user's key (cached for a day). ----
      const Models = (function () {
        const KEY = 'welcomingBaby_models';
        let c = null, inflight = null;
        try { c = JSON.parse(localStorage.getItem(KEY) || 'null'); } catch (e) {}
        if (!isObj(c)) c = null;
        const keyTag = () => { const k = String(state.aiSettings.apiKey || '').trim(); return k ? k.slice(-6) : ''; };
        const fresh = () => !!(c && c.tag === keyTag() && Date.now() - (c.at || 0) < 864e5);
        function rank(models) {
          const rows = [];
          let tts = [];
          (models || []).forEach(m => {
            const name = String(m && m.name || '').replace(/^models\//, '');
            const meth = (m && m.supportedGenerationMethods) || [];
            if (meth.indexOf('generateContent') < 0) return;
            const t = /^gemini-(\d+(?:\.\d+)?)-(flash|pro)(?:-[\w.-]*)?-tts$/.exec(name);
            if (t) { tts.push({ name, v: parseFloat(t[1]), pre: /preview|exp/.test(name) }); return; }
            if (/image|audio|live|tts|embed|thinking|computer|robotics|learnlm|nano|gemma/i.test(name)) return;
            const x = /^gemini-(\d+(?:\.\d+)?)-(flash-lite|flash|pro)(?:-(preview|exp)[\w.-]*)?$/.exec(name);
            if (!x) return;
            rows.push({ name, v: parseFloat(x[1]), fam: x[2], pre: !!x[3] });
          });
          const order = (a, b) => (b.v - a.v) || (a.pre - b.pre) || (a.name.length - b.name.length);
          const best = fam => {
            const r = rows.filter(x => x.fam === fam).sort(order);
            const stable = r.find(x => !x.pre);
            return [r[0] && r[0].name, stable && stable.name].filter(Boolean);
          };
          tts.sort(order);
          return { 'flash-lite': best('flash-lite'), flash: best('flash'), pro: best('pro'), tts: tts[0] ? tts[0].name : '' };
        }
        async function refresh() {
          const key = String(state.aiSettings.apiKey || '').trim();
          if (!key || navigator.onLine === false) return;
          const ctl = typeof AbortController === 'function' ? new AbortController() : null;
          const t = setTimeout(() => ctl && ctl.abort(), 6000);
          try {
            const res = await fetch('https://generativelanguage.googleapis.com/v1beta/models?pageSize=1000', { headers: { 'x-goog-api-key': key }, signal: ctl ? ctl.signal : undefined });
            if (!res.ok) return;
            const j = await res.json();
            const r = rank(j && j.models);
            if (!r.flash.length && !r['flash-lite'].length) return;
            c = { at: Date.now(), tag: keyTag(), ...r };
            try { localStorage.setItem(KEY, JSON.stringify(c)); } catch (e) {}
          } catch (e) {} finally { clearTimeout(t); }
        }
        const uniq = a => a.filter((x, i) => x && a.indexOf(x) === i);
        const got = fam => (c && Array.isArray(c[fam]) ? c[fam].filter(n => typeof n === 'string' && /^[\w.-]{3,80}$/.test(n)) : []);
        return {
          ensure() {
            if (fresh()) return Promise.resolve();
            if (!inflight) inflight = refresh().finally(() => { inflight = null; });
            return Promise.race([inflight, new Promise(r => setTimeout(r, 2500))]);
          },
          chain(kind) {
            if (kind === 'deep') return uniq([...got('pro'), 'gemini-pro-latest', ...got('flash'), 'gemini-flash-latest']);
            if (kind === 'vision') return uniq([...got('flash'), 'gemini-flash-latest', ...got('flash-lite'), 'gemini-flash-lite-latest']);
            return uniq([...got('flash-lite'), 'gemini-flash-lite-latest', ...got('flash'), 'gemini-flash-latest']);
          },
          tts() { const t = c && typeof c.tts === 'string' && /^[\w.-]{3,80}$/.test(c.tts) ? c.tts : ''; return t || 'gemini-2.5-flash-preview-tts'; },
          summary() { const ch = this.chain('fast'); return { fast: ch[0], deep: this.chain('deep')[0], checked: c && c.at }; },
          _rank: rank
        };
      })();
"""
rep("""      const FAST_CHAIN = ['gemini-flash-lite-latest', 'gemini-2.5-flash-lite', 'gemini-flash-latest', 'gemini-2.5-flash'];""",
    MODELS + """      const FAST_CHAIN = ['gemini-flash-lite-latest', 'gemini-2.5-flash-lite', 'gemini-flash-latest', 'gemini-2.5-flash'];""")
rep("""        const base = deep ? DEEP_CHAIN : FAST_CHAIN;""", """        await Models.ensure();
        const base = Models.chain(deep ? 'deep' : 'fast');""")
rep("""        const models = custom ? [custom].concat(VISION_CHAIN.filter(m => m !== custom)) : VISION_CHAIN.slice();""",
    """        await Models.ensure();
        const VCHAIN = Models.chain('vision');
        const models = custom ? [custom].concat(VCHAIN.filter(m => m !== custom)) : VCHAIN.slice();""")
rep("""fetch('https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash-preview-tts:generateContent', {""",
    """fetch('https://generativelanguage.googleapis.com/v1beta/models/' + encodeURIComponent(Models.tts()) + ':generateContent', {""")

# ---------- Follow-up suggestions + easy answers ----------
rep("""${voiceHint}`;""", """${voiceHint}${isEasy() ? ' The parent is tired: answer in under 80 words with simple everyday words, the most important point first.' : ''} After the answer, add one last line that starts with "FOLLOWUPS:" and then 3 short follow-up questions the parent might ask next (each under 8 words), separated by " | ".`;""")
rep("""            const res = await callGemini(q, t => {
              aiPartial = t;""", """            const res = await callGemini(q, t => {
              t = splitFollowups(t).text;
              aiPartial = t;""")
rep("""            answer = res.text.slice(0, 8000);
            state.aiChat.push({ role: 'ai', text: answer, model: res.model });""",
    """            const sp = splitFollowups(res.text);
            answer = sp.text.slice(0, 8000);
            state.aiChat.push({ role: 'ai', text: answer, model: res.model, f: sp.f });""")
rep("""            if (text) o.aiChat.push({ role: m.role, text, model: str(m.model, 60), err: m.err === true });""",
    """            const f = Array.isArray(m.f) ? m.f.filter(x => typeof x === 'string' && x.trim()).slice(0, 3).map(x => x.slice(0, 80)) : [];
            if (text) o.aiChat.push({ role: m.role, text, model: str(m.model, 60), err: m.err === true, f });""")

HELPERS = r"""
      // ---- Easy mode + follow-ups ----
      const isEasy = () => document.documentElement.getAttribute('data-easy') === '1';
      function setEasy(on) {
        try { localStorage.setItem('welcomingBaby_easy', on ? '1' : '0'); } catch (e) {}
        if (on) document.documentElement.setAttribute('data-easy', '1'); else document.documentElement.removeAttribute('data-easy');
      }
      function splitFollowups(t) {
        t = String(t || '');
        const i = t.search(/\n?\s*\**\s*FOLLOW-?UPS?\s*\**\s*:/i);
        if (i < 0) {
          // hide a half-streamed marker such as "FOLLOW" at the very end
          const tail = /\n\s*\**\s*F(O(L(L(O(W(-?U(P(S)?)?)?)?)?)?)?)?\s*$/i.exec(t);
          return { text: (tail ? t.slice(0, tail.index) : t).trim(), f: [] };
        }
        const f = t.slice(i).replace(/^[\s\S]*?:/, '').split(/\s*\|\s*|\n/).map(x => x.replace(/^[-*•\d.)\s]+/, '').replace(/\*\*/g, '').trim()).filter(x => x && x.length <= 90).slice(0, 3);
        return { text: t.slice(0, i).trim(), f };
      }
      window.__babyUx = { get Models() { return Models; }, splitFollowups };
      function todaySteps() {
        const out = [];
        try {
          const td = openTodos();
          if (td.length) out.push({ ico: td[0].d.cls === 'late' ? '⏰' : '✅', txt: td[0].t.text, sub: (td[0].d.txt ? td[0].d.txt + ' · ' : '') + td[0].r.title, act: 'easyReports' });
          const next = getShopItems().filter(i => stOf(i.id) === 'buy').sort((a, b) => (a.phase - b.phase) || ((a.prio || 99) - (b.prio || 99)))[0];
          if (next) out.push({ ico: '🛒', txt: 'Next to buy: ' + next.name, sub: getCounts().buy + ' left on your list', act: 'easyShop' });
          const tl = getTimeline();
          if (!tl.set) out.unshift({ ico: '📅', txt: 'Add your due date', sub: 'So tips, vaccines and reminders fit your dates', act: 'easyContext' });
          else if (!tl.born) out.push({ ico: '🎒', txt: 'Check the hospital bag list', sub: 'Mum, baby, partner and documents', act: 'easyBag' });
        } catch (e) {}
        return out.slice(0, 3);
      }
      function todayCardHtml() {
        const steps = todaySteps();
        return `<div class="card today">
          <div class="row-between"><div class="sec-title">🌤️ Today</div><button class="chip easy-chip" data-act="toggleEasy" aria-pressed="${isEasy()}">${isEasy() ? '✓ Easy mode' : 'Aa Easy mode'}</button></div>
          ${steps.length ? `<ul class="today-steps">${steps.map(st => `<li><button class="today-step" data-act="${st.act}"><span class="ts-ico" aria-hidden="true">${st.ico}</span><span class="ts-txt">${esc(st.txt)}<span class="ts-sub">${esc(st.sub)}</span></span><span class="chev" aria-hidden="true">›</span></button></li>`).join('')}</ul>` : '<div class="sec-sub">Nothing urgent. Rest if you can. 💛</div>'}
          <div class="quick-grid">
            <button class="quick-btn" data-act="easyVoice"><span class="q-ico" aria-hidden="true">🎙️</span>Ask by voice</button>
            <button class="quick-btn" data-act="easyReport"><span class="q-ico" aria-hidden="true">📷</span>Add a report</button>
            <button class="quick-btn" data-act="easyShop"><span class="q-ico" aria-hidden="true">🛒</span>Shopping</button>
            <button class="quick-btn sos" data-act="openModal" data-arg="redflags"><span class="q-ico" aria-hidden="true">🆘</span>SOS</button>
          </div>
        </div>`;
      }
"""
rep("""      function viewHome() {""", HELPERS + """      function viewHome() {""")

# Today card right after the hero
rep("""          </div>

          <details class="why card" style="padding:0">""", """          </div>
          ${todayCardHtml()}

          <details class="why card" style="padding:0">""")

# ---------- Chat view: messaging-style ----------
start = s.index('      function viewAIChat() {')
end = s.index('      function formatMd(t) {')
s = s[:start] + r"""      function viewAIChat() {
        const mode = state.aiSettings.mode;
        const offline = navigator.onLine === false;
        const n = state.aiChat.length;
        const last = state.aiChat[n - 1];
        const vLive = Voice.state === 'listening';
        const micLbl = Voice.state === 'listening' ? 'Stop listening' : Voice.state === 'speaking' ? 'Stop talking' : Voice.state === 'thinking' ? 'Stop voice chat' : 'Talk to me';
        const follow = (!aiBusy && last && last.role === 'ai' && !last.err) ? (last.f || []).concat(['Explain it more simply', 'Tell me more']) : [];
        return `
          <div class="card stack">
            <div class="row-between" style="flex-wrap:wrap;gap:8px">
              <div class="page-head"><div class="sec-title">Ask Gemini</div><div class="sec-sub">Tailored to ${esc(getTimeline().monthShort)} • ${esc(getReg().name)} (${esc(getReg().authority)})</div></div>
              <div class="ai-tools">
                <div class="seg" role="group" aria-label="Answer length">
                  <button class="seg-btn ${mode === 'fast' ? 'active' : ''}" data-act="setAiMode" data-arg="fast" aria-pressed="${mode === 'fast'}">⚡ Quick</button>
                  <button class="seg-btn ${mode === 'deep' ? 'active' : ''}" data-act="setAiMode" data-arg="deep" aria-pressed="${mode === 'deep'}">🧠 Detailed</button>
                </div>
                ${Voice.canSpeak() ? `<button type="button" class="btn btn-ghost" data-act="toggleReadAloud" aria-pressed="${Voice.readAloud}" title="Read answers aloud in voice chat">${Voice.readAloud ? '🔊' : '🔇'}</button>` : ''}
                ${n ? '<button class="btn btn-ghost" data-act="clearAi">New chat</button>' : ''}
              </div>
            </div>
            ${offline ? `<div class="banner" role="status">📴 <span>You're offline. Ask AI needs internet, but SOS, Care guides, Shop and your checklists all still work.</span></div>` : ''}
            <div class="chat-box" id="chatBox" aria-live="polite">
              ${n === 0 ? `<div class="ai-start">
                  <button type="button" class="big-mic ${vLive ? 'live' : ''}" data-act="voiceTap" aria-label="${micLbl}">${Voice.state === 'idle' ? '🎙️' : '⏹'}</button>
                  <div class="sec-title" style="font-size:1rem">${Voice.state === 'idle' ? 'Tap and just ask' : esc(micLbl)}</div>
                  <div class="sec-sub">Or type below, or pick a question.${state.reports.length ? ' You can also ask about your saved reports and bills.' : ''}</div>
                </div>` :
                state.aiChat.map((m, i) => m.role === 'user' ? `<div class="msg user">${esc(m.text)}</div>` : `
                  <div class="msg ai stack" style="gap:6px;${m.err ? 'border:1px solid var(--red-text)' : ''}">
                    <div>${formatMd(m.text)}</div>
                    ${m.err ? (i === n - 1 ? `<div class="row-wrap" style="gap:6px"><button class="btn btn-soft" data-act="retryAi">↻ Try again</button><button class="btn btn-soft" data-act="openModal" data-arg="settings">⚙️ Settings</button></div>` : '') : `<div class="row-between" style="border-top:1px solid var(--border);padding-top:6px;flex-wrap:wrap;gap:6px">
                      <span class="badge">${esc(m.model || 'gemini')}</span>
                      <span style="display:flex;gap:10px;flex-wrap:wrap">${Voice.canSpeak() ? `<button class="tip-btn" style="margin:0" data-act="readAi" data-arg="${i}">🔊 Read aloud</button>` : ''}<button class="tip-btn" style="margin:0" data-act="saveQFromAi" data-arg="${i}">+ Doctor Questions</button></span></div>`}
                  </div>`).join('')}
              ${aiBusy ? `<div class="msg ai" id="aiThinking">${aiPartial ? formatMd(aiPartial) : 'Thinking…'}</div>` : ''}
            </div>
            <div class="voice-status" id="voiceStatus" role="status">${Voice.state !== 'idle' || n ? Voice.statusText() : ''}</div>
            <div class="ai-dock">
            ${follow.length ? `<div class="follow" aria-label="Suggested replies">${follow.map((f, i) => `<button class="chip" data-act="useFollow" data-arg="${i}">${esc(f)}</button>`).join('')}</div>`
              : n === 0 ? `<div class="h-scroll">${aiChips().map((c, i) => `<button class="chip" data-act="useChip" data-arg="${i}">${esc(c)}</button>`).join('')}</div>` : ''}
            <form data-submit="sendAi" class="ai-composer">
              <label class="sr-only" for="aiInp">Your question</label>
              <textarea id="aiInp" rows="1" maxlength="2000" placeholder="${vLive ? 'Listening…' : 'Ask anything…'}" enterkeyhint="send"></textarea>
              <button type="button" id="micBtn" class="comp-btn ${vLive ? 'live' : ''}" data-act="voiceTap" aria-pressed="${Voice.state !== 'idle'}" aria-label="${micLbl}" title="${micLbl}" ${aiBusy && Voice.state === 'idle' ? 'disabled' : ''}>${Voice.state === 'idle' ? '🎙️' : '⏹'}</button>
              <button type="submit" class="comp-btn send" aria-label="Send" ${aiBusy ? 'disabled' : ''}>${aiBusy ? '…' : '➤'}</button>
            </form>
            </div>
            <div class="row-between" style="flex-wrap:wrap;gap:6px"><div class="src" style="flex:1 1 200px">AI answers can be wrong and aren't medical advice. For anything on the SOS list, call your emergency number.</div><button type="button" class="btn btn-ghost" data-act="handoffGemini">Gemini app ↗</button></div>
          </div>`;
      }

""" + s[end:]

# Enter to send + auto-grow composer
rep("""      function formatMd(t) {""", """      document.addEventListener('keydown', e => {
        const t = e.target;
        if (!t || t.id !== 'aiInp' || e.key !== 'Enter' || e.shiftKey || e.isComposing) return;
        e.preventDefault();
        if (!aiBusy && t.value.trim()) ACTIONS.sendAi();
      });
      document.addEventListener('input', e => {
        const t = e.target;
        if (!t || t.id !== 'aiInp') return;
        t.style.height = 'auto'; t.style.height = Math.min(140, t.scrollHeight) + 'px';
      });

      function formatMd(t) {""")

# ---------- Actions ----------
rep("""        retryAi() {""", """        useFollow(i) {
          const last = state.aiChat[state.aiChat.length - 1];
          if (!last || last.role !== 'ai') return;
          const list = (last.f || []).concat(['Explain it more simply', 'Tell me more']);
          const q = list[parseInt(i, 10)];
          if (q) return ACTIONS.sendAi(q);
        },
        toggleEasy() { setEasy(!isEasy()); renderView(); toast(isEasy() ? 'Easy mode on: bigger text, fewer details' : 'Easy mode off'); },
        setEasyFromSettings(v, el) { setEasy(!!(el && el.checked)); toast(isEasy() ? 'Easy mode on' : 'Easy mode off'); },
        easyVoice() { state.tab = 'ai'; state.aiView = 'chat'; save(); rerender(); scrollTopNow(); setTimeout(() => Voice.tap(), 50); },
        easyReport() { state.tab = 'ai'; state.aiView = 'reports'; save(); rerender(); scrollTopNow(); const f = $('repFile'); if (f) f.click(); },
        easyReports() { state.tab = 'ai'; state.aiView = 'reports'; save(); rerender(); scrollTopNow(); },
        easyShop() { ACTIONS.openShopFilter('buy'); },
        easyContext() { openModal('context'); },
        easyBag() { state.tab = 'care'; state.careTopic = CARE_TOPICS.some(t => t.id === 'bag') ? 'bag' : null; save(); rerender(); scrollTopNow(); },
        retryAi() {""")

# ---------- Settings: easy mode first, model details under Advanced ----------
rep("""          return ['⚙️ Settings', `
            <div class="stack" style="gap:6px">
              <label class="field-lbl" for="sTheme">Appearance</label>""", """          const ms = Models.summary();
          return ['⚙️ Settings', `
            <label class="switch-row"><span><strong>🌸 Easy mode</strong><br/><span class="src">Bigger text and buttons, fewer details, shorter AI answers.</span></span><input type="checkbox" data-change="setEasyFromSettings" ${isEasy() ? 'checked' : ''} /></label>
            <div class="stack" style="gap:6px">
              <label class="field-lbl" for="sTheme">Appearance</label>""")
rep("""              <label class="field-lbl" for="sModel">Custom model ID (optional)</label>
              <input id="sModel" class="input" maxlength="80" autocomplete="off" spellcheck="false" placeholder="Blank = automatic (e.g. gemini-2.5-pro)" value="${esc(state.aiSettings.customModelId)}" />
""", """              <div class="src">Models update themselves: the app picks Google's newest Gemini models for your key${ms.checked ? ` (now ${esc(ms.fast)} for quick answers, ${esc(ms.deep)} for detailed)` : ''}.</div>
              <details class="adv"><summary>Advanced: pin a model</summary>
                <label class="field-lbl" for="sModel">Custom model ID (optional)</label>
                <input id="sModel" class="input" maxlength="80" autocomplete="off" spellcheck="false" placeholder="Blank = newest automatically" value="${esc(state.aiSettings.customModelId)}" />
              </details>
""")

open(p, 'w', encoding='utf-8').write(s)
print('ux patched')
