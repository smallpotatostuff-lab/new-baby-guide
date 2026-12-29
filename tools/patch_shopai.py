#!/usr/bin/env python3
"""Shop: tap a product to open its sheet (tips, status) with its own Ask AI chat."""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count: raise SystemExit(f'expected {count} got {n}: {old[:80]!r}')
    s = s.replace(old, new)

CSS = r"""
    /* ---- Shop: tappable products with their own Ask AI ---- */
    .item-open { all: unset; box-sizing: border-box; display: flex; flex-direction: column; justify-content: center; min-height: 44px; flex: 1 1 auto; min-width: 0; cursor: pointer; border-radius: 10px; padding: 2px 4px 2px 0; -webkit-tap-highlight-color: transparent; }
    .item-open:focus-visible { outline: 2px solid var(--accent); outline-offset: 2px; }
    .item-row:has(.item-open:active) { background: var(--surface-2); }
    .item-row { transition: background-color .15s ease; }
    .item-go { display: inline-flex; align-items: center; gap: 4px; font-size: 0.73rem; font-weight: 700; color: var(--accent); }
    .item-go .dot { width: 6px; height: 6px; border-radius: 50%; background: var(--accent); }
    .item-chev { color: var(--text-2); font-size: 1.1rem; line-height: 1; margin: 0 2px 0 -2px; opacity: .6; }
    .pd-head { display: flex; gap: 12px; align-items: flex-start; }
    .pd-ico { width: 48px; height: 48px; flex: 0 0 48px; border-radius: 14px; display: grid; place-items: center; font-size: 1.5rem; background: var(--accent-soft); }
    .pd-name { font-size: 1.08rem; font-weight: 800; line-height: 1.3; color: var(--text); }
    .pd-badges { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }
    .pd-sec { font-size: var(--fs-xs); font-weight: 800; letter-spacing: .06em; text-transform: uppercase; color: var(--text-2); margin-top: 6px; }
    .pc-wrap { display: flex; flex-direction: column; gap: 10px; border-top: 1px solid var(--border); padding-top: 14px; margin-top: 4px; }
    .pc-msgs { display: flex; flex-direction: column; gap: 10px; }
    .pc-msg { max-width: 92%; padding: 10px 13px; border-radius: 16px; font-size: 0.92rem; line-height: 1.5; overflow-wrap: anywhere; }
    .pc-msg.user { align-self: flex-end; background: var(--accent); color: #fff; border-bottom-right-radius: 6px; }
    html.dark .pc-msg.user { color: #10201D; }
    .pc-msg.ai { align-self: flex-start; background: var(--surface-2); color: var(--text); border-bottom-left-radius: 6px; }
    .pc-msg.ai.err { background: var(--red-bg); color: var(--red-text); }
    .pc-msg.ai ul { margin: 4px 0 0 18px; padding: 0; } .pc-msg.ai p { margin: 0 0 6px; } .pc-msg.ai p:last-child { margin: 0; }
    .pc-model { font-size: 0.7rem; color: var(--text-2); margin-top: 6px; }
    .pc-chips { display: flex; gap: 6px; overflow-x: auto; scrollbar-width: none; margin: 0 -2px; padding: 0 2px; }
    .pc-chips::-webkit-scrollbar { display: none; }
    .pc-chip { flex: 0 0 auto; min-height: 36px; padding: 0 12px; border-radius: 999px; border: 1px solid var(--border); background: var(--surface); color: var(--text); font-size: 0.8rem; font-weight: 600; }
    .pc-chip:active { background: var(--accent-soft); }
    .pc-dock { position: sticky; bottom: calc(-1 * env(safe-area-inset-bottom, 0px)); background: linear-gradient(to bottom, transparent, var(--surface) 14px); padding: 14px 0 6px; margin-bottom: -6px; display: flex; flex-direction: column; gap: 8px; z-index: 2; }
    .pc-form { display: flex; gap: 8px; align-items: flex-end; background: var(--surface); border: 1px solid var(--border); border-radius: 22px; padding: 5px 5px 5px 14px; box-shadow: var(--shadow); }
    .pc-form textarea { flex: 1; border: 0; background: transparent; resize: none; font: inherit; font-size: 0.95rem; color: var(--text); padding: 9px 0; max-height: 120px; min-height: 22px; outline: none; }
    .pc-send { width: 42px; height: 42px; flex: 0 0 42px; border-radius: 50%; background: var(--accent); color: #fff; display: grid; place-items: center; font-size: 1.05rem; }
    .pc-send:disabled { opacity: .45; }
    .pc-empty { font-size: var(--fs-sm); color: var(--text-2); }
    .pc-clear { all: unset; cursor: pointer; font-size: 0.75rem; font-weight: 700; color: var(--text-2); }
"""
rep("  </style>", CSS + "  </style>")

# Row: the name area opens the product
rep("""            <div class="item-main">
              <div class="item-name" title="${esc(item.name)}"><span class="mq">${esc(item.name)}</span></div>
              <div class="item-meta">
                ${item.prio > 0 ? '<span class="badge warn">Essential</span>' : ''}
                ${item.custom ? `<span class="badge">${esc(item.cat)}</span>
                  <button class="tip-btn" data-act="editItem" data-arg="${esc(item.id)}" aria-label="Edit item">Edit</button>
                  <button class="tip-btn del" data-act="delShop" data-arg="${esc(item.id)}" aria-label="Delete item">Delete</button>`
                : `<button class="tip-btn" data-act="openTip" data-arg="${esc(item.id)}">Buying tip ›</button>`}
              </div>
            </div>""",
"""            <div class="item-main" style="display:flex;align-items:center">
              <button class="item-open" data-act="openProduct" data-arg="${esc(item.id)}" aria-label="${esc(item.name)}: details and Ask AI">
                <span class="item-name" title="${esc(item.name)}"><span class="mq">${esc(item.name)}</span></span>
                <span class="item-meta">
                  ${item.prio > 0 ? '<span class="badge warn">Essential</span>' : ''}
                  ${item.custom ? `<span class="badge">${esc(item.cat)}</span>` : ''}
                  <span class="item-go">${shopChatCount(item.id) ? '<i class="dot" aria-hidden="true"></i>Chat' : item.custom ? 'Ask AI' : 'Tips &amp; Ask AI'} ›</span>
                </span>
              </button>
            </div>""")

JS = r"""
      // ---- Shop product chats (kept on this device, per product) ----
      const SHOP_CHAT_KEY = 'welcomingBaby_shopChat';
      let shopChats = (function () { try { const o = JSON.parse(localStorage.getItem(SHOP_CHAT_KEY) || '{}'); return o && typeof o === 'object' && !Array.isArray(o) ? o : {}; } catch (e) { return {}; } })();
      const shopChatOf = id => Array.isArray(shopChats[id]) ? shopChats[id].filter(m => m && (m.role === 'user' || m.role === 'ai') && typeof m.text === 'string') : [];
      const shopChatCount = id => shopChatOf(id).filter(m => m.role === 'user').length;
      function shopChatSave() {
        const ids = Object.keys(shopChats).filter(k => shopChatOf(k).length).slice(-40);
        shopChats = Object.fromEntries(ids.map(k => [k, shopChatOf(k).slice(-30)]));
        try { localStorage.setItem(SHOP_CHAT_KEY, JSON.stringify(shopChats)); } catch (e) {}
      }
      let pcBusy = '', pcPartial = '';
      const SHOP_ICO = { Sleep: '🛏️', Feeding: '🍼', Diapering: '🧷', Clothing: '👕', Bath: '🛁', Health: '🩺', Travel: '🚗', Home: '🏠', Mum: '💗', Play: '🧸', Custom: '🛍️' };
      function pcChips(it) {
        return ['Which type or model should I buy?', 'How many do I need, and when?', 'What features matter, and what to avoid?', `Is a premium one worth it in ${getReg().short}?`, 'Safety checks and standards to look for', 'Cheaper alternatives or things I already have?'];
      }
      function pcMsgsHtml(id) {
        const msgs = shopChatOf(id);
        let h = msgs.map(m => m.role === 'user' ? `<div class="pc-msg user">${esc(m.text)}</div>` : `<div class="pc-msg ai md ${m.err ? 'err' : ''}">${formatMd(m.text)}${m.model && !m.err ? `<div class="pc-model">${esc(m.model)}</div>` : ''}</div>`).join('');
        if (pcBusy === id) h += `<div class="pc-msg ai md" id="pcThinking">${pcPartial ? formatMd(pcPartial) : '<span class="typing" aria-label="Thinking"><i></i><i></i><i></i></span>'}</div>`;
        return h;
      }
      function pcRender(id, scroll) {
        const box = $('pcMsgs'); if (!box || box.dataset.id !== id) return;
        box.innerHTML = pcMsgsHtml(id);
        const has = shopChatOf(id).length;
        const ch = $('pcChips'); if (ch) ch.style.display = pcBusy ? 'none' : '';
        const em = $('pcEmpty'); if (em) em.style.display = has || pcBusy ? 'none' : '';
        const cl = $('pcClear'); if (cl) cl.style.display = has && !pcBusy ? '' : 'none';
        const sb = $('pcSend'); if (sb) sb.disabled = !!pcBusy;
        if (scroll) { const last = box.lastElementChild; if (last) last.scrollIntoView({ block: 'nearest', behavior: 'smooth' }); }
      }
      function productSys(it) {
        const reg = getReg();
        return `You are a calm, practical baby-gear advisor helping a parent decide about one product on their shopping list. ${contextLine()} Product: "${it.name}" (category ${it.cat}${it.prio > 0 ? ', marked essential' : ''}; their status: ${({ buy: 'to buy', have: 'already have', skip: 'skipped' })[stOf(it.id)]}).${it.tip ? ' Guide tip: ' + it.tip : ''}${it.need ? ' Baby-specific or not: ' + it.need : ''} Give specific, useful buying advice for ${reg.name}: types and features to compare, how many to get and when, price bands in local currency as rough ranges, safety standards and recalls to check, what to avoid, and good substitutes. Follow ${reg.authority} and WHO safe-sleep and safety guidance. Don't name or push specific brands unless the user asks; if asked, mention a few well-known options neutrally and say to check current reviews and prices. Use short bullet points and plain words. If a question is about a health concern rather than the product, say to check with their doctor. Stay on this product unless the user changes topic.`;
      }
      document.addEventListener('keydown', e => {
        if (e.target && e.target.id === 'pcInp' && e.key === 'Enter' && !e.shiftKey && !e.isComposing) { e.preventDefault(); const f = e.target.closest('form'); if (f) run('pcSend', f); }
      });
      document.addEventListener('input', e => { if (e.target && e.target.id === 'pcInp') { e.target.style.height = 'auto'; e.target.style.height = Math.min(120, e.target.scrollHeight) + 'px'; } });
      async function productAsk(id, q) {
        const it = getShopItems().find(i => i.id === id);
        q = String(q || '').trim().slice(0, 1000);
        if (!it || !q || pcBusy) return;
        const list = shopChatOf(id).filter(m => !m.err);
        list.push({ role: 'user', text: q });
        shopChats[id] = list; shopChatSave();
        pcBusy = id; pcPartial = '';
        const inp = $('pcInp'); if (inp) { inp.value = ''; inp.style.height = ''; }
        pcRender(id, true);
        try {
          const history = list.slice(-12).map(m => ({ role: m.role === 'ai' ? 'model' : 'user', parts: [{ text: m.text }] }));
          const res = await callGemini(q, t => { pcPartial = splitFollowups(t).text; const el = $('pcThinking'); if (el) el.innerHTML = formatMd(pcPartial); }, { history, sys: productSys(it) });
          list.push({ role: 'ai', text: splitFollowups(res.text).text.slice(0, 8000), model: res.model });
        } catch (err) {
          list.push({ role: 'ai', text: aiErrorText(err), err: true });
        } finally {
          shopChats[id] = list.slice(-30); shopChatSave();
          pcBusy = ''; pcPartial = '';
          pcRender(id, true);
          if (state.tab === 'shop') renderShopList();
        }
      }
"""
anchor = "      function itemRowHtml(item, i) {"
rep(anchor, JS + anchor)

# callGemini: optional own history and system prompt
rep("      async function callGemini(question, onChunk) {", "      async function callGemini(question, onChunk, opts) {")
rep("        const payload = JSON.stringify({ contents: history, systemInstruction", "        let payload = JSON.stringify({ contents: history, systemInstruction")
n = s.index("        let payload = JSON.stringify({ contents: history, systemInstruction")
e = s.index("\n", n)
s = s[:e] + "\n        if (opts && opts.history && opts.sys) payload = JSON.stringify({ contents: opts.history, systemInstruction: { parts: [{ text: opts.sys }] }, generationConfig: { temperature: 0.5, maxOutputTokens: deep ? 2048 : 1100 } });" + s[e:]

# Product sheet
rep("""        tip(id) {
          const it = getShopItems().find(i => i.id === id);""",
"""        product(id) {
          const it = getShopItems().find(i => i.id === id);
          if (!it) return ['Product', '<div class="callout">Item not found.</div>'];
          const ai = aiReady();
          const has = shopChatOf(id).length;
          return [it.custom ? 'Your item' : 'Product', `
            <div class="stack" style="gap:12px">
              <div class="pd-head"><div class="pd-ico" aria-hidden="true">${SHOP_ICO[it.cat] || '🛍️'}</div>
                <div style="min-width:0"><div class="pd-name">${esc(it.name)}</div>
                <div class="pd-badges"><span class="badge">${esc(it.cat)}</span>${it.prio > 0 ? '<span class="badge warn">Essential</span>' : ''}${typeof it.phase === 'number' && PHASES[it.phase] ? `<span class="badge">${esc(PHASES[it.phase].title)}</span>` : ''}</div></div></div>
              <div id="tipTri">${triHtml(it.id)}</div>
              ${it.tip ? `<div class="callout"><strong>💡 Buying tip</strong><br>${esc(it.tip)}</div>` : ''}
              ${it.need ? `<div class="callout ok"><strong>Do I need a baby-specific one?</strong> ${esc(it.need)}</div>` : ''}
              ${it.custom ? `<div class="row-wrap"><button class="btn btn-soft" data-act="editItem" data-arg="${esc(it.id)}">✏️ Edit</button><button class="btn btn-soft rep-del" data-act="delShop" data-arg="${esc(it.id)}">🗑️ Delete</button></div>` : ''}
              <div class="pc-wrap">
                <div class="row-between"><div class="sec-title" style="font-size:1rem">💬 Ask AI about this</div><button class="pc-clear" id="pcClear" data-act="pcClear" data-arg="${esc(id)}" style="${has ? '' : 'display:none'}">Clear chat</button></div>
                <div class="pc-empty" id="pcEmpty" style="${has ? 'display:none' : ''}">${ai ? 'Ask anything about this item: which type to pick, how many, safety, price or alternatives. Gemini knows your due date and region.' : 'Add your free Gemini key in ⚙️ Settings to chat about this item.'}</div>
                <div class="pc-msgs" id="pcMsgs" data-id="${esc(id)}" aria-live="polite">${pcMsgsHtml(id)}</div>
                <div class="pc-dock">
                  <div class="pc-chips" id="pcChips" role="group" aria-label="Suggested questions">${pcChips(it).map((c, i) => `<button class="pc-chip" data-act="pcChip" data-arg="${esc(id)}|${i}">${esc(c)}</button>`).join('')}</div>
                  <form class="pc-form" data-submit="pcSend" data-arg="${esc(id)}">
                    <textarea id="pcInp" rows="1" maxlength="1000" placeholder="Ask anything about this item…" aria-label="Ask AI about ${esc(it.name)}" enterkeyhint="send"></textarea>
                    <button class="pc-send" id="pcSend" type="submit" aria-label="Send" ${pcBusy ? 'disabled' : ''}>➤</button>
                  </form>
                </div>
              </div>
            </div>`];
        },
        tip(id) {
          const it = getShopItems().find(i => i.id === id);""")

rep("""        if (modalType === 'tip') {""", """        if (modalType === 'tip' || modalType === 'product') {""")
rep("""        openTip(id) { openModal('tip', id); },""",
"""        openTip(id) { openModal('product', id); },
        openProduct(id) { openModal('product', id); },
        pcChip(arg) { const [id, i] = String(arg || '').split('|'); const it = getShopItems().find(x => x.id === id); if (!it) return; const q = pcChips(it)[+i]; if (q) productAsk(id, q); },
        pcSend(f) { const id = f && f.getAttribute('data-arg'); const inp = $('pcInp'); if (id && inp) productAsk(id, inp.value); },
        pcClear(id) { delete shopChats[id]; shopChatSave(); pcRender(id); if (state.tab === 'shop') renderShopList(); },""")

rep("""          lastDeleted = { item, idx, st };
          save(); rerender();""", """          lastDeleted = { item, idx, st };
          if (modalType === 'product') closeModal();
          save(); rerender();""")
open(p, 'w', encoding='utf-8').write(s)
print('patched shop ai')
