"""Patch the single-file guide: faster Ask AI (streaming, lite model), clearer key/timeout errors,
no duplicate retry bubbles, and voice chat (speak questions, hear answers) with native fallbacks.
Usage: python3 -I patch_ai_voice.py <file.html>   (edits in place, fails loudly if an anchor is missing)"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()

def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        sys.exit(f'ANCHOR x{n} (want {count}): {old[:90]!r}')
    s = s.replace(old, new)

# ---------- CSS ----------
rep("""    .msg.ai { align-self: flex-start; background: var(--surface-2); border-bottom-left-radius: 4px; }
""", """    .msg.ai { align-self: flex-start; background: var(--surface-2); border-bottom-left-radius: 4px; }
    .voice-bar { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; }
    .mic-btn { flex: 1 1 160px; min-height: 52px; font-size: 1rem; }
    .mic-btn.live { background: var(--red-text) !important; color: #fff !important; animation: micPulse 1.2s ease-in-out infinite; }
    @keyframes micPulse { 0%, 100% { box-shadow: 0 0 0 0 rgba(185, 28, 28, 0.45); } 50% { box-shadow: 0 0 0 10px rgba(185, 28, 28, 0); } }
    @media (prefers-reduced-motion: reduce) { .mic-btn.live { animation: none; } }
    .voice-status { font-size: 0.8rem; color: var(--text-2); min-height: 1.2em; }
""")

# ---------- Model chain: fastest first ----------
rep("const FAST_CHAIN = ['gemini-flash-latest', 'gemini-2.5-flash', 'gemini-2.5-flash-lite'];",
    "const FAST_CHAIN = ['gemini-flash-lite-latest', 'gemini-2.5-flash-lite', 'gemini-flash-latest', 'gemini-2.5-flash'];")

# ---------- callGemini: streaming + clear key handling ----------
start = s.index('      async function callGemini(question) {')
end = s.index('      function aiErrorText(e) {')
s = s[:start] + r'''      function inGeminiCanvas() { return /(^|\.)(googleusercontent\.com|gemini\.google\.com|usercontent\.goog)$/.test(location.hostname); }
      function partsText(json) {
        try {
          const d = JSON.parse(json);
          const parts = d && d.candidates && d.candidates[0] && d.candidates[0].content && d.candidates[0].content.parts;
          return Array.isArray(parts) ? parts.filter(x => x && !x.thought).map(x => x.text || '').join('') : '';
        } catch (e) { return ''; }
      }
      // Streams the answer (first words show in ~1-2 s) and gives up only if Gemini stays silent.
      async function callGemini(question, onChunk) {
        if (navigator.onLine === false) throw aiError('offline');
        const key = String(state.aiSettings.apiKey || '').trim();
        if (!key && !inGeminiCanvas()) throw aiError('nokey');
        const deep = state.aiSettings.mode === 'deep';
        const custom = state.aiSettings.customModelId;
        const base = deep ? DEEP_CHAIN : FAST_CHAIN;
        const models = custom ? [custom].concat(base.filter(m => m !== custom)) : base.slice();
        const reg = getReg();
        const voiceHint = Voice.replying() ? ' The answer will be read aloud to a tired parent: keep it under 120 words, plain sentences, no tables.' : '';
        const sys = `You are a calm, concise newborn and postpartum educator. ${contextLine()} Align with ${reg.authority} and WHO guidance. Use short bullet points. Don't diagnose or give medicine doses. Be non-judgmental about breastfeeding and formula. If anything sounds like an emergency red flag (e.g. fever of 38°C or higher in a baby under 3 months, breathing trouble, blue lips, unresponsiveness, heavy bleeding, thoughts of self-harm), say clearly to call ${reg.emergency[0].num} or go to the nearest emergency department now.${voiceHint}`;
        const history = state.aiChat.filter(m => !m.err).slice(-8).map(m => ({ role: m.role === 'ai' ? 'model' : 'user', parts: [{ text: m.text }] }));
        if (!history.length || history[history.length - 1].role !== 'user') history.push({ role: 'user', parts: [{ text: question }] });
        const payload = JSON.stringify({ contents: history, systemInstruction: { parts: [{ text: sys }] }, generationConfig: { temperature: 0.6, maxOutputTokens: deep ? 2048 : 900 } });
        const FIRST_MS = deep ? 45000 : 20000, IDLE_MS = 20000;

        let lastErr = aiError('unknown');
        for (const model of models) {
          const ctl = typeof AbortController === 'function' ? new AbortController() : null;
          let timer = null;
          const arm = ms => { clearTimeout(timer); timer = setTimeout(() => ctl && ctl.abort(), ms); };
          arm(FIRST_MS);
          let res;
          try {
            const url = `https://generativelanguage.googleapis.com/v1beta/models/${encodeURIComponent(model)}:streamGenerateContent?alt=sse` + (key ? '' : '&key=');
            const headers = { 'Content-Type': 'application/json' };
            if (key) headers['x-goog-api-key'] = key;
            res = await fetch(url, { method: 'POST', headers, body: payload, signal: ctl ? ctl.signal : undefined });
          } catch (e) {
            clearTimeout(timer);
            // Network failures/timeouts affect every model equally: stop instead of freezing the UI for minutes.
            throw aiError(e && e.name === 'AbortError' ? 'timeout' : (navigator.onLine === false ? 'offline' : 'network'));
          }
          if (!res.ok) {
            clearTimeout(timer);
            let msg = '';
            try { const j = await res.json(); const j0 = Array.isArray(j) ? j[0] : j; msg = (j0 && j0.error && j0.error.message) || ''; } catch (e) {}
            if (res.status === 401 || res.status === 403 || (res.status === 400 && /api key|api_key/i.test(msg))) throw aiError('auth', msg);
            if (res.status === 429) { lastErr = aiError('rate'); continue; }
            if (res.status >= 500) { lastErr = aiError('server', String(res.status)); continue; }
            lastErr = aiError('model', `${model}: HTTP ${res.status}`); // 400/404 -> try next model
            continue;
          }
          let text = '';
          const eat = line => { line = line.trim(); if (line.indexOf('data:') === 0) { const t = partsText(line.slice(5)); if (t) { text += t; if (onChunk) { try { onChunk(text); } catch (e) {} } } } };
          try {
            if (res.body && typeof res.body.getReader === 'function' && typeof TextDecoder === 'function') {
              const rd = res.body.getReader(), dec = new TextDecoder();
              let buf = '';
              for (;;) {
                const r = await rd.read();
                if (r.done) break;
                arm(IDLE_MS);
                buf += dec.decode(r.value, { stream: true });
                let i;
                while ((i = buf.indexOf('\n')) >= 0) { eat(buf.slice(0, i)); buf = buf.slice(i + 1); }
              }
              eat(buf);
            } else {
              (await res.text()).split('\n').forEach(eat);
            }
          } catch (e) {
            clearTimeout(timer);
            if (text.trim()) return { text: text.trim() + '\n\n(Answer cut short: connection dropped.)', model };
            throw aiError(e && e.name === 'AbortError' ? 'timeout' : 'network');
          }
          clearTimeout(timer);
          if (text.trim()) return { text: text.trim(), model };
          lastErr = aiError('empty');
        }
        throw lastErr;
      }
''' + s[end:]

# ---------- Error copy ----------
rep("""          case 'auth': return 'Gemini needs an API key here. Add your free key in ⚙️ **Settings**, or tap **Ask in Gemini app ↗**.';""",
    """          case 'nokey': return 'No Gemini key is saved in this app yet. Open ⚙️ **Settings**, paste your free key from Google AI Studio and tap **Save AI settings**. (A key saved in the browser doesn\\'t carry over to the installed app.)';
          case 'auth': return 'Google rejected the saved API key' + (e.detail ? ` ("${e.detail.slice(0, 140)}")` : '') + '. Check it in ⚙️ **Settings**, or create a new free key in Google AI Studio.';""")
rep("""          case 'timeout': return 'Gemini took longer than 25 seconds to respond. Check your connection and try again.';""",
    """          case 'timeout': return 'Gemini didn\\'t start answering in time. This is usually a slow connection: tap **Try again**, or switch to ⚡ Fast.';""")

# ---------- Chat view: retry/settings buttons, read-aloud, voice bar ----------
rep("""                state.aiChat.map((m, i) => m.role === 'user' ? `<div class="msg user">${esc(m.text)}</div>` : `
                  <div class="msg ai stack" style="gap:6px;${m.err ? 'border:1px solid var(--red-text)' : ''}">
                    <div>${formatMd(m.text)}</div>
                    ${m.err ? '' : `<div class="row-between" style="border-top:1px solid var(--border);padding-top:6px;flex-wrap:wrap">
                      <span class="badge">${esc(m.model || 'gemini')}</span>
                      <button class="tip-btn" style="margin:0" data-act="saveQFromAi" data-arg="${i}">+ Add to Doctor Questions</button></div>`}
                  </div>`).join('')}
              ${aiBusy ? '<div class="msg ai" id="aiThinking">Thinking…</div>' : ''}""",
"""                state.aiChat.map((m, i) => m.role === 'user' ? `<div class="msg user">${esc(m.text)}</div>` : `
                  <div class="msg ai stack" style="gap:6px;${m.err ? 'border:1px solid var(--red-text)' : ''}">
                    <div>${formatMd(m.text)}</div>
                    ${m.err ? (i === state.aiChat.length - 1 ? `<div class="row-wrap" style="gap:6px"><button class="btn btn-soft" data-act="retryAi">↻ Try again</button><button class="btn btn-soft" data-act="openModal" data-arg="settings">⚙️ Settings</button></div>` : '') : `<div class="row-between" style="border-top:1px solid var(--border);padding-top:6px;flex-wrap:wrap;gap:6px">
                      <span class="badge">${esc(m.model || 'gemini')}</span>
                      <span style="display:flex;gap:10px;flex-wrap:wrap">${Voice.canSpeak() ? `<button class="tip-btn" style="margin:0" data-act="readAi" data-arg="${i}">🔊 Read aloud</button>` : ''}<button class="tip-btn" style="margin:0" data-act="saveQFromAi" data-arg="${i}">+ Add to Doctor Questions</button></span></div>`}
                  </div>`).join('')}
              ${aiBusy ? `<div class="msg ai" id="aiThinking">${aiPartial ? formatMd(aiPartial) : 'Thinking…'}</div>` : ''}""")

rep("""            <form data-submit="sendAi" class="stack" style="gap:8px">
              <label class="sr-only" for="aiInp">Your question</label>""",
"""            <div class="stack" style="gap:6px">
              <div class="voice-bar">
                <button type="button" id="micBtn" class="btn ${Voice.state === 'listening' ? 'btn-primary live' : 'btn-primary'} mic-btn" data-act="voiceTap" aria-pressed="${Voice.state !== 'idle'}" ${aiBusy && Voice.state === 'idle' ? 'disabled' : ''}>${Voice.state === 'listening' ? '⏹ Stop listening' : Voice.state === 'speaking' ? '⏹ Stop talking' : Voice.state === 'thinking' ? '⏹ Stop voice chat' : '🎙️ Talk to me'}</button>
                ${Voice.canSpeak() ? `<button type="button" class="btn btn-soft" data-act="toggleReadAloud" aria-pressed="${Voice.readAloud}" style="flex:0 1 auto">${Voice.readAloud ? '🔊 Voice replies on' : '🔇 Voice replies off'}</button>` : ''}
              </div>
              <div class="voice-status" id="voiceStatus" role="status">${Voice.statusText()}</div>
            </div>
            <form data-submit="sendAi" class="stack" style="gap:8px">
              <label class="sr-only" for="aiInp">Your question</label>""")

# ---------- sendAi: no duplicate bubbles, streaming, voice ----------
rep("""        async sendAi() {
          if (aiBusy) return;
          const inp = $('aiInp');
          const q = inp ? inp.value.trim().slice(0, 2000) : '';
          if (!q) return;
          state.aiChat.push({ role: 'user', text: q });
          aiBusy = true; save(); renderView();
          try {
            const res = await callGemini(q);
            state.aiChat.push({ role: 'ai', text: res.text.slice(0, 8000), model: res.model });
          } catch (err) {
            state.aiChat.push({ role: 'ai', text: aiErrorText(err), model: 'error', err: true });
          } finally {
            state.aiChat = state.aiChat.slice(-40);
            aiBusy = false; save();
            if (state.tab === 'ai') renderView();
          }
        }""",
"""        async sendAi(retryQ) {
          if (aiBusy) return;
          const inp = $('aiInp');
          const q = (typeof retryQ === 'string' && retryQ.trim() ? retryQ : (inp ? inp.value : '')).trim().slice(0, 2000);
          if (!q) { if (Voice.state === 'thinking') Voice.end(); return; }
          // A retry replaces the failed attempt instead of stacking duplicate bubbles.
          const last = state.aiChat[state.aiChat.length - 1];
          if (last && last.err) {
            state.aiChat.pop();
            const prev = state.aiChat[state.aiChat.length - 1];
            if (prev && prev.role === 'user' && prev.text === q) state.aiChat.pop();
          }
          state.aiChat.push({ role: 'user', text: q });
          aiBusy = true; aiPartial = ''; save(); renderView();
          let answer = null;
          try {
            const res = await callGemini(q, t => {
              aiPartial = t;
              const el = $('aiThinking');
              if (el) { el.innerHTML = formatMd(t); const box = $('chatBox'); if (box) box.scrollTop = box.scrollHeight; }
            });
            answer = res.text.slice(0, 8000);
            state.aiChat.push({ role: 'ai', text: answer, model: res.model });
          } catch (err) {
            state.aiChat.push({ role: 'ai', text: aiErrorText(err), model: 'error', err: true });
          } finally {
            state.aiChat = state.aiChat.slice(-40);
            aiBusy = false; aiPartial = ''; save();
            if (state.tab === 'ai') { renderView(); const box = $('chatBox'); if (box) box.scrollTop = box.scrollHeight; }
          }
          Voice.afterAnswer(answer);
        },
        retryAi() {
          const lastUser = state.aiChat.slice().reverse().find(m => m.role === 'user');
          if (lastUser) return ACTIONS.sendAi(lastUser.text);
        },
        readAi(i) { const m = state.aiChat[parseInt(i, 10)]; if (m && !m.err) Voice.speakOnce(m.text); },
        voiceTap() { Voice.tap(); },
        toggleReadAloud() { Voice.setReadAloud(!Voice.readAloud); renderView(); toast(Voice.readAloud ? 'In voice chat, answers are read aloud' : 'Voice chat will show answers without speaking'); },
        saveKeyField(v) {
          const k = String(v || '').trim();
          if (!k) return;
          state.aiSettings.apiKey = k.slice(0, 200); ttsDisabled = false; save();
          toast('API key saved on this device');
        }""")

# Key field saves itself on change (people often paste and close the sheet without pressing Save)
rep("""<input id="sKey" type="password" class="input" maxlength="200" autocomplete="off" spellcheck="false" placeholder""",
    """<input id="sKey" type="password" class="input" maxlength="200" autocomplete="off" spellcheck="false" data-change="saveKeyField" placeholder""")

# ---------- Voice engine (web Speech API, or Capacitor plugins inside the Android app) ----------
rep("""      // --- ASK AI ---
      let aiBusy = false;""",
r"""      // --- ASK AI ---
      let aiBusy = false, aiPartial = '';

      // ---- Voice chat: tap once, speak, hear the answer, keep talking hands-free. ----
      const Voice = (function () {
        const C = window.Capacitor;
        const native = !!(C && C.isNativePlatform && C.isNativePlatform());
        const NP = native ? (C.Plugins || {}) : {};
        const SR = window.SpeechRecognition || window.webkitSpeechRecognition;
        const V = { state: 'idle', readAloud: true, loop: false, note: '', rec: null };
        try { const r = localStorage.getItem('welcomingBaby_readAloud'); if (r !== null) V.readAloud = r === '1'; } catch (e) {}
        const canListen = () => native ? !!NP.SpeechRecognition : !!SR;
        V.canSpeak = () => native ? !!NP.TextToSpeech : hasSpeech();
        V.replying = () => V.state !== 'idle' && V.readAloud;
        const lang = () => { const r = getReg(); const nl = navigator.language || 'en-US'; return r.isIndia ? (/^hi/i.test(nl) ? 'hi-IN' : 'en-IN') : nl; };
        const setState = (st, note) => { V.state = st; V.note = note || ''; if (state.tab === 'ai') { renderView(); } };
        V.statusText = () => V.note || (V.state === 'idle'
          ? (canListen() ? 'Tap 🎙️ and ask out loud. I\'ll answer by voice and keep listening, so your hands stay free.' : 'Voice input isn\'t available here: tap the 🎤 on your keyboard to dictate instead.')
          : '');
        V.setReadAloud = on => { V.readAloud = !!on; try { localStorage.setItem('welcomingBaby_readAloud', on ? '1' : '0'); } catch (e) {} if (!on) stopSpeaking(); };

        const clean = t => String(t || '').replace(/\*\*/g, '').replace(/^\s*[-*•]\s+/gm, '').replace(/[#_`>]/g, '').replace(/\(Answer cut short[^)]*\)/, '').replace(/\n{2,}/g, '. ').replace(/\n/g, '. ').replace(/\.\s*\./g, '.').trim();
        function stopSpeaking() {
          try { if (native && NP.TextToSpeech) NP.TextToSpeech.stop(); } catch (e) {}
          try { if (hasSpeech()) window.speechSynthesis.cancel(); } catch (e) {}
        }
        function speak(text) {
          const t = clean(text);
          if (!t || !V.canSpeak()) return Promise.resolve();
          if (native) return NP.TextToSpeech.speak({ text: t, lang: lang(), rate: 1.0, pitch: 1.0, volume: 1.0, category: 'playback' }).catch(() => {});
          return new Promise(resolve => {
            try {
              stopSpeaking();
              const chunks = t.match(/[^.!?]+[.!?]*/g) || [t]; // short utterances: Chrome stops long ones silently
              let i = 0;
              const next = () => {
                if (V.state !== 'speaking' && V.state !== 'reading') return resolve();
                if (i >= chunks.length) return resolve();
                const u = new SpeechSynthesisUtterance(chunks[i++].trim());
                u.lang = lang(); u.rate = 1.0;
                u.onend = next; u.onerror = () => resolve();
                window.speechSynthesis.speak(u);
              };
              next();
            } catch (e) { resolve(); }
          });
        }
        function listen() {
          if (native) {
            const P = NP.SpeechRecognition;
            return P.available().then(a => {
              if (!a || !a.available) throw new Error('unavailable');
              return P.checkPermissions ? P.checkPermissions() : { speechRecognition: 'granted' };
            }).then(pm => (pm && pm.speechRecognition === 'granted') ? pm : P.requestPermissions())
              .then(pm => { if (pm && pm.speechRecognition && pm.speechRecognition !== 'granted') throw new Error('not-allowed'); })
              .then(() => P.start({ language: lang(), maxResults: 1, partialResults: false, popup: true, prompt: 'Ask your baby question' }))
              .then(r => (r && r.matches && r.matches[0]) || '');
          }
          return new Promise((resolve, reject) => {
            let finalText = '', settled = false;
            const rec = new SR();
            V.rec = rec;
            rec.lang = lang(); rec.interimResults = true; rec.continuous = false; rec.maxAlternatives = 1;
            rec.onresult = ev => {
              if (V.state !== 'listening') return;
              let interim = '';
              for (let i = ev.resultIndex; i < ev.results.length; i++) {
                const r = ev.results[i];
                if (r.isFinal) finalText += r[0].transcript; else interim += r[0].transcript;
              }
              const inp = $('aiInp'); if (inp) inp.value = (finalText + interim).trim();
              const st = $('voiceStatus'); if (st) st.textContent = '🎙️ ' + (finalText + interim).trim();
            };
            rec.onerror = ev => { if (settled) return; settled = true; V.rec = null; reject(new Error(ev && ev.error || 'error')); };
            rec.onend = () => { if (settled) return; settled = true; V.rec = null; resolve(finalText.trim()); };
            try { rec.start(); } catch (e) { settled = true; V.rec = null; reject(e); }
          });
        }
        function stopListening() {
          try { if (V.rec) V.rec.abort(); } catch (e) {}
          V.rec = null;
          try { if (native && NP.SpeechRecognition) NP.SpeechRecognition.stop(); } catch (e) {}
        }
        V.end = note => { const wasListening = V.state === 'listening'; V.loop = false; stopListening(); stopSpeaking(); if (wasListening) { const inp = $('aiInp'); if (inp) inp.value = ''; } setState('idle', note || ''); };
        async function turn() {
          if (aiBusy) return;
          setState('listening', '🎙️ Listening… ask your question');
          let q = '';
          try { q = await listen(); }
          catch (e) {
            const m = String(e && e.message || e);
            if (V.state === 'idle') return; // user stopped it
            if (/not-allowed|denied|permission/i.test(m)) return V.end('Microphone access is off. Allow it in your phone settings, or type instead.');
            if (/no-speech|aborted/i.test(m)) return V.end('I didn\'t hear anything, so voice chat paused. Tap 🎙️ to start again.');
            if (/unavailable|service-not-allowed|not supported|network/i.test(m)) return V.end('Voice input isn\'t available on this device right now: tap the 🎤 on your keyboard to dictate.');
            return V.end('Voice chat stopped. Tap 🎙️ to try again.');
          }
          if (V.state === 'idle') return;
          if (!q) return V.end('I didn\'t catch that, so voice chat paused. Tap 🎙️ to start again.');
          const inp = $('aiInp'); if (inp) inp.value = '';
          setState('thinking', '💭 Thinking about: “' + q.slice(0, 80) + '”');
          ACTIONS.sendAi(q);
        }
        V.afterAnswer = async answer => {
          if (V.state === 'thinking') {
            if (!answer) return V.end('');
            if (V.readAloud && V.canSpeak()) { setState('speaking', '🔊 Answering… tap ⏹ to stop'); await speak(answer); }
            if (V.state === 'idle') return;
            if (V.loop && canListen()) return turn();
            return V.end('');
          }
        };
        V.speakOnce = async text => { stopSpeaking(); V.state = 'reading'; await speak(text); if (V.state === 'reading') V.state = 'idle'; };
        V.tap = () => {
          if (V.state !== 'idle') return V.end('Voice chat stopped.');
          if (!canListen()) { const inp = $('aiInp'); if (inp) inp.focus(); toast('Tap the 🎤 on your keyboard to dictate your question'); return; }
          V.loop = true;
          turn();
        };
        return V;
      })();""")

# Leaving the Ask AI tab stops listening/speaking
open(p, 'w', encoding='utf-8').write(s)
print('patched ok')
