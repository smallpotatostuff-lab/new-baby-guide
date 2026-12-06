"""Smooth motion: view transitions on navigation, sheet slide-in/out, toast, press feedback, new chat bubbles.
Usage: python3 -I patch_motion.py <file.html>. Honors prefers-reduced-motion."""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
def rep(old, new):
    global s
    n = s.count(old)
    if n != 1: sys.exit(f'ANCHOR x{n}: {old[:80]!r}')
    s = s.replace(old, new)

CSS = """
    /* ==================== MOTION (soft, quick, never blocks a tap) ==================== */
    :root { --ease-out: cubic-bezier(.22, 1, .36, 1); }
    @keyframes viewIn { from { opacity: 0; transform: translateY(14px); } to { opacity: 1; transform: none; } }
    @keyframes viewInSide { from { opacity: 0; transform: translateX(var(--slide-from, 24px)); } to { opacity: 1; transform: none; } }
    @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
    @keyframes fadeOut { from { opacity: 1; } to { opacity: 0; } }
    @keyframes sheetUp { from { transform: translateY(100%); } to { transform: none; } }
    @keyframes sheetDown { from { transform: none; } to { transform: translateY(100%); } }
    @keyframes popIn { from { opacity: 0; transform: scale(.94); } to { opacity: 1; transform: none; } }
    @keyframes popOut { from { opacity: 1; transform: none; } to { opacity: 0; transform: scale(.96); } }
    @keyframes toastIn { from { opacity: 0; transform: translate(var(--tx, 0), -10px) scale(.97); } to { opacity: 1; transform: translate(var(--tx, 0), 0); } }
    @keyframes msgIn { from { opacity: 0; transform: translateY(10px) scale(.98); } to { opacity: 1; transform: none; } }
    @keyframes tick { 0% { transform: scale(1); } 40% { transform: scale(1.25); } 100% { transform: scale(1); } }

    #mainView.view-enter > * { animation: viewInSide .34s var(--ease-out) backwards; }
    #mainView.view-enter > *:nth-child(2) { animation-delay: .04s; }
    #mainView.view-enter > *:nth-child(3) { animation-delay: .08s; }
    #mainView.view-enter > *:nth-child(4) { animation-delay: .12s; }
    #mainView.view-enter > *:nth-child(n+5) { animation-delay: .15s; }
    #mainView.view-drill > * { animation: viewIn .3s var(--ease-out) backwards; }

    .modal-bd:not(.hidden) { animation: fadeIn .2s ease both; }
    .modal-bd:not(.hidden) .modal-sheet { animation: sheetUp .32s var(--ease-out) backwards; }
    .modal-bd.closing { animation: fadeOut .18s ease both !important; pointer-events: none; }
    .modal-bd.closing .modal-sheet { animation: sheetDown .2s ease-in both !important; }
    @media (min-width: 768px) {
      .modal-bd:not(.hidden) .modal-sheet { animation: popIn .24s var(--ease-out) backwards; }
      .modal-bd.closing .modal-sheet { animation: popOut .16s ease-in both !important; }
    }
    .toast:not(.hidden) { animation: toastIn .26s var(--ease-out) both; }
    @media (min-width: 0px) { .toast { --tx: -50%; } }

    .btn, .chip, .seg-btn, .bnav-btn, .icon-btn, .tip-btn, .pod-line, .nav-item, .card[data-act], [data-act].card {
      transition: transform .14s var(--ease-out), background-color .2s ease, color .2s ease, box-shadow .2s ease, border-color .2s ease, opacity .2s ease;
    }
    .btn:active:not(:disabled), .chip:active, .seg-btn:active, .icon-btn:active, .pod-line:active, [data-act].card:active { transform: scale(.97); }
    .bnav-btn:active .bnav-ico { transform: scale(.88); }
    .bnav-ico { transition: transform .22s var(--ease-out); }
    .bnav-btn.active .bnav-ico { animation: tick .35s var(--ease-out); }
    .chat-box .msg.msg-new { animation: msgIn .3s var(--ease-out) both; }
    #aiThinking { animation: msgIn .3s var(--ease-out) both; }
    input[type="checkbox"]:checked { animation: tick .28s var(--ease-out); }
    details > summary { transition: color .2s ease; }
    details[open] > *:not(summary) { animation: viewIn .25s var(--ease-out) both; }
    html { scroll-behavior: smooth; }

    @media (prefers-reduced-motion: reduce) {
      *, *::before, *::after { animation: none !important; transition: none !important; scroll-behavior: auto !important; }
    }
"""
# Append motion CSS at the end of the first <style> block
i = s.index('  </style>')
s = s[:i] + CSS + s[i:]
# The toast is centered with translateX(-50%) on all sizes (see .toast rule); keep --tx in sync
# (if a layout ever un-centers it, the animation still lands at the computed position).

# ---------- renderView: animate only when the screen actually changes ----------
rep("""        main.innerHTML = html;
        if (state.tab === 'shop') renderShopList();""",
"""        main.innerHTML = html;
        try {
          const key = state.tab + '|' + (state.homePhase === null || state.homePhase === undefined ? '' : state.homePhase) + '|' + (state.careTopic || '');
          const tabKey = state.tab;
          if (lastViewKey !== null && key !== lastViewKey) {
            const order = NAV.map(n => n.id);
            const dir = order.indexOf(tabKey) >= order.indexOf(lastTabKey) ? 1 : -1;
            main.classList.remove('view-enter', 'view-drill');
            void main.offsetWidth; // restart the animation
            if (tabKey !== lastTabKey) { main.style.setProperty('--slide-from', (dir * 28) + 'px'); main.classList.add('view-enter'); }
            else main.classList.add('view-drill');
            clearTimeout(viewAnimTimer);
            viewAnimTimer = setTimeout(() => main.classList.remove('view-enter', 'view-drill'), 700);
          }
          lastViewKey = key; lastTabKey = tabKey;
          if (state.tab === 'ai') {
            const n = state.aiChat.length;
            if (n > lastChatLen) { const msgs = main.querySelectorAll('#chatBox .msg'); const lastMsg = msgs[msgs.length - 1]; if (lastMsg && lastMsg.id !== 'aiThinking') lastMsg.classList.add('msg-new'); }
            lastChatLen = n;
          }
        } catch (e) {}
        if (state.tab === 'shop') renderShopList();""")
rep("""      function renderView() {
        const main = $('mainView');""",
"""      let lastViewKey = null, lastTabKey = null, lastChatLen = 0, viewAnimTimer = null;
      function renderView() {
        const main = $('mainView');""")

# ---------- Sheets close with a slide-down instead of vanishing ----------
rep("""        modalType = type;
        bd.classList.remove('hidden');""",
"""        modalType = type;
        clearTimeout(modalCloseTimer);
        bd.classList.remove('closing');
        bd.classList.remove('hidden');""")
rep("""        const bd = $('modalBd');
        bd.classList.add('hidden');
        bd.setAttribute('aria-hidden', 'true');
        modalType = null;""",
"""        const bd = $('modalBd');
        const reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
        bd.setAttribute('aria-hidden', 'true');
        modalType = null;
        if (reduce) bd.classList.add('hidden');
        else {
          bd.classList.add('closing');
          clearTimeout(modalCloseTimer);
          modalCloseTimer = setTimeout(() => { if (!modalType) { bd.classList.add('hidden'); bd.classList.remove('closing'); } }, 200);
        }""")
rep("""      function closeModal() {""", """      let modalCloseTimer = null;
      function closeModal() {""")

open(p, 'w', encoding='utf-8').write(s)
print('motion patched')
