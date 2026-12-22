"""Records tab replaces Listen; audio moves into Care; one-tap Open without the account picker.
- Bottom nav: Home, Shop, Care, Records, Ask AI. Records = the full archive. Ask AI = the chat.
- Care: a speaker button on the right of every topic (studio audio chapter where one exists, otherwise the
  topic is read aloud); the full audio player stays reachable from Care.
- Open: uses the copy already saved on the phone (opens in the phone's PDF/photo viewer, no Google account
  needed). Drive link only as a fallback, opened with your default Google account (picked once, "use as
  default", changeable in Settings).
Usage: python3 -I patch_records.py <file.html>"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count: sys.exit(f'ANCHOR x{n}: {old[:100]!r}')
    s = s.replace(old, new)

# ---------- Navigation ----------
rep("""        { id: 'listen', ico: '🎧', lbl: 'Listen' },""", """        { id: 'records', ico: '🗂️', lbl: 'Records' },""")
rep("""        o.tab = oneOf(p.tab, NAV.map(n => n.id), 'home');""", """        o.tab = oneOf(p.tab, NAV.map(n => n.id).concat(['listen']), 'home');
        o.driveAccount = /^[^\\s@]{1,64}@[^\\s@]{1,190}$/.test(String(p.driveAccount || '')) ? String(p.driveAccount) : '';""")
rep("""          aiView: 'chat',""", """          aiView: 'chat',
          driveAccount: '',""")
rep("""        const views = { home: viewHome, shop: viewShop, care: viewCare, listen: viewListen, ai: viewAI };""",
    """        const views = { home: viewHome, shop: viewShop, care: viewCare, listen: viewListen, records: viewRecords, ai: viewAI };""")
rep("""        return viewAIChat() + `<div id="reportsSec" class="reports-sec">` + viewReports() + `</div>`;""",
    """        return viewAIChat();
      }
      function viewRecords() {
        return `<div id="reportsSec">` + viewReports() + `</div>`;""")

# reports refreshes follow the Records tab
for old in ["""        if (state.tab === 'ai') { try { Watch.maybeRun(); } catch (e) {} }""",
            """          if (state.tab === 'ai' && !modalType) renderView();
          else { const el = $('watchProg');""",
            """        document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible' && state.tab === 'ai') W.maybeRun(); });""",
            """        const paint = () => { if (state.tab === 'ai' && !modalType) renderView();""",
            """            repBusy = '';
            if (state.tab === 'ai') renderView();""",
            """          if (state.tab === 'ai') { const y = window.scrollY; renderView(); window.scrollTo(0, y); }""",
            """            repBusy = ''; save();
            if (state.tab === 'ai') renderView();"""]:
    rep(old, old.replace("state.tab === 'ai'", "state.tab === 'records'"))

rep("""          state.aiView = 'chat'; save(); renderView(); scrollTopNow();
          const inp = $('aiInp');""", """          state.tab = 'ai'; state.aiView = 'chat'; save(); rerender(); scrollTopNow();
          const inp = $('aiInp');""")
rep("""        easyReport() { state.tab = 'ai'; save(); rerender(); const f = $('repFile'); if (f) f.click(); },
        easyReports() { state.tab = 'ai'; save(); rerender(); setTimeout(() => { const el = $('reportsSec'); if (el) el.scrollIntoView({ block: 'start' }); }, 60); },
        setAiView(v) { state.tab = 'ai'; save(); renderView(); if (v === 'reports') setTimeout(() => { const el = $('reportsSec'); if (el) el.scrollIntoView({ block: 'start' }); }, 60); else scrollTopNow(); },""",
    """        easyReport() { state.tab = 'records'; save(); rerender(); scrollTopNow(); const f = $('repFile'); if (f) f.click(); },
        easyReports() { state.tab = 'records'; save(); rerender(); scrollTopNow(); },
        setAiView(v) { state.tab = v === 'reports' ? 'records' : 'ai'; save(); rerender(); scrollTopNow(); },""")
rep("""            <div class="src">Ask about these in the chat above, for example "How has my Hb changed?"</div>""",
    """            <button class="btn btn-soft" data-act="setAiView" data-arg="chat">💬 Ask Gemini about your records</button>""")
rep("""                  <div class="sec-sub">Or type below, or pick a question.${state.reports.length ? ' You can also ask about your saved reports and bills.' : ''}</div>""",
    """                  <div class="sec-sub">Or type below, or pick a question.${state.reports.length ? ` Gemini also knows your ${state.reports.length} records.` : ''}</div>""")

rep("""        setTab(id) {
          if (!NAV.some(n => n.id === id)) return;""", """        setTab(id) {
          if (!NAV.some(n => n.id === id) && id !== 'listen') return;""")

# ---------- Care: listen button per topic ----------
CARE = r"""
      // Care topics that have a studio-recorded chapter; the rest are read aloud.
      const CARE_AUDIO = { abcs: 0, feed: 0, pp: 2, myths: 3, family: 3 };
      function careText(id) {
        const d = document.createElement('div');
        d.innerHTML = viewCareDetail(id);
        d.querySelectorAll('button, .drill-bar, .disclaimer, input, select, textarea, script, style').forEach(x => x.remove());
        const t = CARE_TOPICS.find(x => x.id === id);
        return ((t ? t.title + '. ' : '') + d.textContent.replace(/\s+/g, ' ').trim()).slice(0, 6000);
      }
      let careSpeaking = '';
"""
rep("""      function viewCare() {""", CARE + """      function viewCare() {""")
rep("""            ${CARE_TOPICS.map(t => `<button class="nav-card" data-act="openCare" data-arg="${t.id}">
              <div class="nav-left"><div class="nav-ico-box" aria-hidden="true">${t.ico}</div>
              <div style="min-width:0"><div class="nav-title">${esc(t.title)}</div><div class="nav-sub">${esc(t.sub)}</div></div></div>
              <span class="chev" aria-hidden="true">›</span></button>`).join('')}""",
    """            ${CARE_TOPICS.map(t => `<div class="care-line"><button class="nav-card" data-act="openCare" data-arg="${t.id}">
              <div class="nav-left"><div class="nav-ico-box" aria-hidden="true">${t.ico}</div>
              <div style="min-width:0"><div class="nav-title">${esc(t.title)}</div><div class="nav-sub">${esc(t.sub)}</div></div></div>
              <span class="chev" aria-hidden="true">›</span></button>${t.id === 'docqs' ? '' : careListenBtn(t.id, t.title)}</div>`).join('')}""")
rep("""          <div class="page-head"><div class="sec-title">Care &amp; family guides</div><div class="sec-sub">Pick a topic. Content is matched to ${esc(reg.name)} (${esc(reg.authority)}).</div></div>""",
    """          <div class="page-head row-between"><div><div class="sec-title">Care &amp; family guides</div><div class="sec-sub">Pick a topic, or tap 🔊 to listen. Matched to ${esc(reg.name)} (${esc(reg.authority)}).</div></div><button class="btn btn-ghost" data-act="setTab" data-arg="listen">🎧 All audio</button></div>""")
rep("""        return `${drillBar('Back', 'closeCare', `${topic.ico} ${esc(topic.title)}`)}${body}${DISCLAIMER}`;""",
    """        return `${drillBar('Back', 'closeCare', `${topic.ico} ${esc(topic.title)}`)}${id === 'docqs' ? '' : `<div class="care-listen-row">${careListenBtn(id, topic.title, true)}</div>`}${body}${DISCLAIMER}`;""")
rep("""      function drillBar(label, act, badge) {""", """      function careListenBtn(id, title, wide) {
        const on = careSpeaking === id || (CARE_AUDIO[id] !== undefined && state.podcast.ch === CARE_AUDIO[id] && (podState === 'playing' || podState === 'loading'));
        return `<button class="care-listen ${wide ? 'wide' : ''} ${on ? 'on' : ''}" data-act="careListen" data-arg="${id}" aria-pressed="${on}" aria-label="${on ? 'Stop' : 'Listen to'} ${esc(title)}"><span aria-hidden="true">${on ? '⏹' : '🔊'}</span>${wide ? `<span>${on ? 'Stop' : 'Listen to this'}</span>` : ''}</button>`;
      }
      function drillBar(label, act, badge) {""")
rep("""        togglePod() {""", """        careListen(id) {
          const ch = CARE_AUDIO[id];
          if (ch !== undefined) {
            if (careSpeaking) { try { Voice.end(); } catch (e) {} careSpeaking = ''; }
            const playingThis = state.podcast.ch === ch && (podState === 'playing' || podState === 'loading');
            if (playingThis) pausePod();
            else { state.podcast.ch = ch; state.podcast.line = 0; saveSoon(); playLine(); }
            setTimeout(() => renderView(), 50);
            return;
          }
          if (podState === 'playing' || podState === 'loading') pausePod();
          if (careSpeaking === id) { careSpeaking = ''; try { Voice.end(); } catch (e) {} renderView(); return; }
          careSpeaking = id; renderView();
          Promise.resolve(Voice.speakOnce(careText(id))).finally(() => { if (careSpeaking === id) { careSpeaking = ''; if (state.tab === 'care') renderView(); } });
        },
        togglePod() {""")

# ---------- Open: phone copy first, Drive with a default account as fallback ----------
rep("""        async repDoc(id) {
          const r = state.reports.find(x => x.id === id);
          if (!r) return;
          if (r.src === 'drive' && r.srcId) return openExternal(driveLink(r.srcId));""", """        async repDoc(id) {
          const r = state.reports.find(x => x.id === id);
          if (!r) return;
          const files = await RepFiles.get(r.id);
          if (files.length) {
            const f = files[0];
            const ext = f.type === 'application/pdf' ? '.pdf' : f.type === 'image/png' ? '.png' : '.jpg';
            const name = ((r.title || 'document').replace(/[^\\w\\- ]+/g, '').trim().slice(0, 60) || 'document') + ext;
            if (FWp && FWp.openData) {
              try { await FWp.openData({ data: await blobToB64(f.blob), type: f.type, name }); return; } catch (e) { if (!(r.src === 'drive' && r.srcId)) return toast('No app on this phone can open this file'); }
            } else if (!(r.src === 'drive' && r.srcId)) return ACTIONS.repOpenFile(r.id + '|0');
            else { const url = URL.createObjectURL(f.blob); let w = null; try { w = window.open(url, '_blank', 'noopener'); } catch (e) {} setTimeout(() => URL.revokeObjectURL(url), 60000); if (w) return; }
          }
          if (r.src === 'drive' && r.srcId) {
            if (!state.driveAccount) { pendingDriveOpen = r.srcId; return openModal('driveAcct'); }
            return openExternal(driveLink(r.srcId) + '?authuser=' + encodeURIComponent(state.driveAccount));
          }""")
rep("""        retryAi() {""", """        async pickDriveAcct() {
          if (FWp && FWp.chooseAccount) {
            try { const r = await FWp.chooseAccount(); if (r && r.name) { const inp = $('acctEmail'); if (inp) inp.value = r.name; } } catch (e) {}
          }
        },
        useDriveAcct() {
          const inp = $('acctEmail'), def = $('acctDefault');
          const v = String(inp ? inp.value : '').trim();
          if (!/^[^\\s@]{1,64}@[^\\s@]{1,190}$/.test(v)) { toast('Pick or type the Google account email'); return; }
          if (!def || def.checked) { state.driveAccount = v; save(); }
          const id = pendingDriveOpen; pendingDriveOpen = '';
          closeModal();
          if (id) openExternal(driveLink(id) + '?authuser=' + encodeURIComponent(v));
          else if (modalReturn === 'settings') openModal('settings');
        },
        changeDriveAcct() { pendingDriveOpen = ''; modalReturn = 'settings'; openModal('driveAcct'); },
        retryAi() {""")
rep("""      let aiFactsNext = [];""", """      let aiFactsNext = [];
      let pendingDriveOpen = '', modalReturn = '';""")

# modal
rep("""        settings() {""", """        driveAcct() {
          const native = !!(FWp && FWp.chooseAccount);
          return ['☁️ Google account for Drive', `
            <div class="sec-sub">Which Google account has your reports folder? Drive opens your files with it, without asking every time.</div>
            ${native ? '<button class="btn btn-primary" data-act="pickDriveAcct">Choose an account on this phone</button>' : ''}
            <label class="field-lbl" for="acctEmail">Account email</label>
            <input id="acctEmail" class="input" type="email" autocomplete="email" maxlength="254" placeholder="you@gmail.com" value="${esc(state.driveAccount)}" />
            <label class="chk-row"><input type="checkbox" id="acctDefault" checked /> <span><strong>Use this as default</strong><br/><span class="src">Change it any time in Settings.</span></span></label>
            <button class="btn btn-primary" data-act="useDriveAcct">${pendingDriveOpen ? 'Open the file' : 'Save'}</button>
            <div class="src">Most files open straight from the copy saved on this phone, so this is only needed when that copy is missing.</div>`];
        },
        settings() {""")
# settings entry
rep("""              <details class="adv"><summary>Advanced: pin a model</summary>""",
    """              <div class="row-between" style="gap:8px;flex-wrap:wrap"><span><strong>Google account for Drive files</strong><br/><span class="src">${state.driveAccount ? esc(state.driveAccount) : 'Not set: you\\'ll be asked once'}</span></span><button class="btn btn-soft" data-act="changeDriveAcct">${state.driveAccount ? 'Change' : 'Set'}</button></div>
              <details class="adv"><summary>Advanced: pin a model</summary>""")

CSS = """
    /* ==================== Records tab, Care listen buttons ==================== */
    .care-line { display: flex; gap: 8px; align-items: stretch; }
    .care-line .nav-card { flex: 1 1 auto; min-width: 0; }
    .care-listen { flex: 0 0 54px; display: inline-flex; align-items: center; justify-content: center; gap: 8px; border-radius: var(--r-md); border: 1px solid var(--border); background: var(--surface); color: var(--accent); font-size: 1.25rem; font-weight: 700; }
    .care-listen.on { background: var(--accent); color: #fff; border-color: transparent; }
    .care-listen.wide { width: 100%; min-height: 48px; font-size: 0.95rem; }
    .care-listen-row { margin: 8px 0 12px; }
"""
i = s.index('  </style>'); s = s[:i] + CSS + s[i:]
open(p, 'w', encoding='utf-8').write(s)
print('records patched')
