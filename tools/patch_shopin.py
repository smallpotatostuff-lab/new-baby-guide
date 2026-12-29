#!/usr/bin/env python3
"""Shop list for an Indian home (diapers vs cloth nappies, towels, sweaters,
thermals ...) and 'Your choice' notes on each item, filled from its AI chat."""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count: raise SystemExit(f'expected {count} got {n}: {old[:80]!r}')
    s = s.replace(old, new)

# 1) Diapers on their own line (status kept: same id)
i = s.index("{ id: 's_diaper'"); j = s.index("}", i) + 1
s = s[:i] + r"""{ id: 's_diaper', phase: 0, cat: 'Newborn', prio: 3, name: 'Disposable diapers: newborn size, tape style', tip: 'Tape style for the first months: it opens flat, is easy to change while the baby lies down and sits below the cord stump. Move to pant style once the baby rolls and wriggles (often around 5–7 months). Newborns use 8–12 a day and outgrow NB size in 2–4 weeks, so buy one or two small packs of two brands, then size up when you see red marks or leaks.', need: 'Yes, baby diapers. Any reputable brand works; pick by fit and how your baby\'s skin reacts.' }""" + s[j:]

NEW = r"""
        { id: 's_nappy', phase: 0, cat: 'Newborn', prio: 0, name: 'Cloth nappies / langots (cotton or muslin) + 2–4 covers', nameIn: 'Cloth nappies / langots (cotton or muslin) + 2–4 covers', tip: 'Great for daytime at home and nappy-free air time, and gentle on skin. Keep 20–30 soft cotton langots or prefolds and a few waterproof covers. Change as soon as wet, wash in hot water with a mild detergent, and dry in the sun.', need: 'Plain soft cotton works; special cloth-nappy brands are optional.' },
        { id: 's_wipes', phase: 0, cat: 'Newborn', prio: 0, name: 'Cotton pads or water wipes + nappy rash cream (zinc)', tip: 'In the first weeks, cotton and warm water are gentlest. Choose fragrance-free, alcohol-free wipes later. A plain zinc oxide or petroleum barrier cream at each change prevents most rash.', need: 'No: any fragrance-free product works.' },
        { id: 's_drysheet', phase: 0, cat: 'Sleep', prio: 0, name: 'Waterproof dry sheets / mattress protectors (3–4)', tip: 'Quick-dry sheets under the baby save the mattress during nappy changes and leaks. Use them flat and tucked in, never loose near the face.', need: 'Any breathable waterproof sheet works; avoid plain plastic sheets on top.' },
        { id: 's_towel', phase: 0, cat: 'Bath', prio: 0, name: 'Soft cotton baby towels (3–4), incl. a hooded one', tip: 'Thin cotton or muslin towels dry fast and stay soft; a hooded towel keeps the head warm after a bath. Wash before first use and keep them separate from adult towels.', need: 'Any soft, thin cotton towel works.' },
        { id: 's_tub', phase: 0, cat: 'Bath', prio: 0, name: 'Baby bath tub or bath seat + mug', tip: 'A small tub with a non-slip base, or a bucket-and-mug bath, works well. Test water with your elbow (warm, not hot) and never leave the baby alone, even for a second.', need: 'No: a clean basin or tub works.' },
        { id: 's_sweater', phase: 0, cat: 'Newborn', prio: 0, name: 'Sweaters, caps, mittens & socks (soft knit)', tip: 'Babies need one more layer than adults. Pick soft cotton-knit or baby wool with front buttons, and a couple of caps and booties for outings and cool nights. Remove the cap indoors and while sleeping so the baby doesn\'t overheat.', need: 'Any soft knitwear works; hand-knitted is fine if it has no loose threads or long ties.' },
        { id: 's_thermal', phase: 0, cat: 'Newborn', prio: 0, name: 'Thermal inners (cotton-rich) for cold months', tip: 'A thin thermal vest and leggings under a sleepsuit keep the baby warm without bulk. Check the neck or tummy: warm is right, sweaty means too many layers.', need: 'Any soft, cotton-rich thermal works.' },
        { id: 's_mulmul', phase: 0, cat: 'Newborn', prio: 0, name: 'Mulmul (muslin) cloths, 6–8', tip: 'Big soft muslin squares work as swaddles, burp cloths, feeding covers and light wraps. Wash before use.', need: 'Plain muslin from any shop works.' },
        { id: 's_oil', reg: 'india', phase: 0, cat: 'Bath', prio: 0, name: 'Baby massage oil (plain, patch-tested)', tip: 'Massage is a lovely routine. Use a plain oil such as coconut or sunflower, patch-test first, and avoid putting oil in the nose, ears or eyes. Mustard oil can irritate newborn skin, so ask your paediatrician first.', need: 'No: plain coconut or sunflower oil works.' },
        { id: 's_net', reg: 'india', phase: 0, cat: 'Home', prio: 0, name: 'Mosquito net for cot or pram', tip: 'Dengue and malaria are a risk most of the year. A fitted net is the safest protection; don\'t use repellents, coils or vaporisers near young babies without asking your doctor.', need: 'Any fitted net works.' },
        { id: 's_carrier', phase: 1, cat: 'Travel', prio: 0, name: 'Ergonomic baby carrier or sling', tip: 'Choose one that keeps the baby\'s hips in an M position and face visible and kissable. Try it on with the baby before buying.', need: 'Yes, a proper carrier; check the weight range.' },
        { id: 's_pram', phase: 1, cat: 'Travel', prio: 0, name: 'Pram or stroller (lie-flat for newborns)', tip: 'Newborns need a lie-flat seat or carrycot. Check brakes, a 5-point harness, a sun canopy and that it folds to fit your car boot or lift.', need: 'Optional: many families manage with a carrier at first.' }"""
k = s.index('];', s.index('const SHOP_BASE'))
prev = s.rfind('}', 0, k) + 1
s = s[:prev] + ',' + NEW + s[prev:k].rstrip(',') + s[k:] if s[prev:k].strip() == '' else (_ for _ in ()).throw(SystemExit('shop base end'))

# Region-specific items, Indian naming, no duplicate net in monsoon
rep("""        return SHOP_BASE.concat([seasonalItem()], custom);""",
"""        const ind = state.region === 'india';
        const base = SHOP_BASE.filter(i => !i.reg || i.reg === state.region).map(i => (ind && i.id === 's_clothes') ? Object.assign({}, i, { name: 'Cotton jhablas/vests, onesies & sleepsuits (0–3M)' }) : i);
        const sea = seasonalItem();
        return base.concat(ind && /net/i.test(sea.name) ? [] : [sea], custom);""")

# 2) Your choice per item
rep("      let pcBusy = '', pcPartial = '';",
"""      let shopPicks = (function () { try { const o = JSON.parse(localStorage.getItem('welcomingBaby_shopPick') || '{}'); return o && typeof o === 'object' && !Array.isArray(o) ? o : {}; } catch (e) { return {}; } })();
      const pickOf = id => typeof shopPicks[id] === 'string' ? shopPicks[id] : '';
      function setPick(id, t) { t = String(t || '').replace(/\\s+/g, ' ').trim().slice(0, 140); if (t) shopPicks[id] = t; else delete shopPicks[id]; try { localStorage.setItem('welcomingBaby_shopPick', JSON.stringify(shopPicks)); } catch (e) {} }
      let pcBusy = '', pcPartial = '';""")
rep("""      async function productAsk(id, q) {""",
"""      let pickBusy = '';
      async function pickFromChat(id) {
        const it = getShopItems().find(i => i.id === id);
        const msgs = shopChatOf(id).filter(m => !m.err);
        if (!it || !msgs.some(m => m.role === 'ai') || pickBusy) return;
        pickBusy = id; const b = $('pcPickBtn'); if (b) { b.disabled = true; b.textContent = 'Summing up…'; }
        try {
          const conv = msgs.slice(-14).map(m => (m.role === 'user' ? 'Parent: ' : 'Advisor: ') + m.text).join('\\n\\n').slice(-9000);
          const res = await geminiOnce([{ text: `Item on the list: "${it.name}". Current note: "${pickOf(id)}".\\n\\nConversation:\\n${conv}` }], 'From this conversation, write the parent\\'s shopping decision for this item as one short line for their list, at most 90 characters: type or style, size, quantity and brand only if discussed, e.g. "Tape style, NB size, 2 packs of 24 (try two brands)". Prefer what the parent chose or agreed to; otherwise the advisor\\'s main recommendation. No full sentences, no advice. Return ONLY JSON: {"pick": "..."}', true);
          const o = parseJsonLoose(res.text) || {};
          const t = String(o.pick || '').trim();
          if (!t) throw new Error('empty');
          const old = pickOf(id);
          setPick(id, t);
          const inp = $('pickInp'); if (inp) inp.value = pickOf(id);
          if (state.tab === 'shop') renderShopList();
          toast('Saved to your list', 'Undo', () => { setPick(id, old); const i2 = $('pickInp'); if (i2) i2.value = old; if (state.tab === 'shop') renderShopList(); });
        } catch (e) {
          toast(e && e.kind ? aiErrorText(e).split('.')[0] : 'Couldn\\'t sum it up. Type your choice instead');
        } finally {
          pickBusy = ''; const b2 = $('pcPickBtn'); if (b2) { b2.disabled = false; b2.textContent = '✨ Fill from chat'; }
        }
      }
      async function productAsk(id, q) {""")
# chat answer gets a save chip; pick button visibility
rep("""${m.model && !m.err ? `<div class="pc-model">${esc(m.model)}</div>` : ''}</div>`).join('');""",
"""${m.model && !m.err ? `<div class="pc-model">${esc(m.model)}</div>` : ''}</div>`).join('');
        const lastAi = msgs.length && msgs[msgs.length - 1].role === 'ai' && !msgs[msgs.length - 1].err;
        if (lastAi && pcBusy !== id) h += `<button class="pc-save" data-act="pcPick" data-arg="${esc(id)}">📝 Save this to my list</button>`;""")
rep("""        const sb = $('pcSend'); if (sb) sb.disabled = !!pcBusy;""",
"""        const sb = $('pcSend'); if (sb) sb.disabled = !!pcBusy;
        const pb = $('pcPickBtn'); if (pb) pb.style.display = shopChatOf(id).some(m => m.role === 'ai' && !m.err) ? '' : 'none';""")
# Sheet: Your choice card
rep("""              ${it.custom ? `<div class="row-wrap"><button class="btn btn-soft" data-act="editItem\"""",
"""              <form class="pick-card" data-submit="pickSave" data-arg="${esc(it.id)}">
                <label class="pick-lbl" for="pickInp">📝 My choice <span class="src">shows on your list</span></label>
                <div class="pick-row"><input id="pickInp" class="input" maxlength="140" value="${esc(pickOf(it.id))}" placeholder="${esc(it.id === 's_diaper' ? 'e.g. Tape style, NB size, 2 packs' : 'e.g. type, size, how many, brand')}" /><button class="btn btn-primary" type="submit">Save</button></div>
                <button type="button" class="btn btn-ghost pick-fill" id="pcPickBtn" data-act="pcPick" data-arg="${esc(it.id)}" style="${shopChatOf(it.id).some(m => m.role === 'ai' && !m.err) ? '' : 'display:none'}">✨ Fill from chat</button>
              </form>
              ${it.custom ? `<div class="row-wrap"><button class="btn btn-soft" data-act="editItem\"""")
rep("""        pcSend(f) {""",
"""        pcPick(id) { pickFromChat(String(id || '')); },
        pickSave(f) { const id = f && f.getAttribute('data-arg'); const inp = $('pickInp'); if (!id || !inp) return; setPick(id, inp.value); inp.blur(); if (state.tab === 'shop') renderShopList(); toast(pickOf(id) ? 'Saved to your list' : 'Choice cleared'); },
        pcSend(f) {""")
# Row: show the choice
rep("""                <span class="item-name" title="${esc(item.name)}"><span class="mq">${esc(item.name)}</span></span>""",
"""                <span class="item-name" title="${esc(item.name)}"><span class="mq">${esc(item.name)}</span></span>
                ${pickOf(item.id) ? `<span class="item-pick">📝 ${esc(pickOf(item.id))}</span>` : ''}""")
# search includes the choice
rep("""          if (q && !(i.name.toLowerCase().includes(q) ||""", """          if (q && !(i.name.toLowerCase().includes(q) || pickOf(i.id).toLowerCase().includes(q) ||""")

CSS = r"""
    .tri .tri-btn.on-have { color: #fff !important; } html.dark .tri .tri-btn.on-have { color: #08241A !important; }
    .item-pick { display: block; font-size: 0.78rem; font-weight: 600; color: var(--accent); margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
    html.dark .item-pick { color: var(--accent-hover); }
    .pick-card { display: flex; flex-direction: column; gap: 6px; background: var(--accent-soft); border-radius: var(--r-md); padding: 12px; }
    .pick-lbl { font-weight: 800; font-size: 0.9rem; color: var(--text); display: flex; justify-content: space-between; align-items: baseline; gap: 8px; }
    .pick-row { display: flex; gap: 8px; } .pick-row .input { flex: 1; min-width: 0; background: var(--surface); }
    .pick-fill { align-self: flex-start; min-height: 40px; padding: 0 8px; }
    .pc-save { align-self: flex-start; min-height: 36px; padding: 0 12px; border-radius: 999px; background: var(--accent-soft); color: var(--accent); font-weight: 700; font-size: 0.8rem; margin-top: -2px; }
    html.dark .pc-save { color: var(--accent-hover); }
"""
rep("  </style>", CSS + "  </style>")
open(p, 'w', encoding='utf-8').write(s)
print('patched shop india + picks')
