#!/usr/bin/env python3
"""Bottom tabs become a floating pill bar with a sliding active pill."""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count: raise SystemExit(f'expected {count} got {n}: {old[:80]!r}')
    s = s.replace(old, new)

CSS = r"""
    /* ---- Floating pill tab bar ---- */
    :root { --nav-h: 64px; --nav-gap: 12px; --nav-clear: calc(var(--nav-h) + var(--nav-gap) + 10px + env(safe-area-inset-bottom, 0px)); }
    .bottom-nav {
      left: max(12px, env(safe-area-inset-left, 0px)); right: max(12px, env(safe-area-inset-right, 0px));
      bottom: calc(var(--nav-gap) + env(safe-area-inset-bottom, 0px));
      height: var(--nav-h); padding: 6px; margin: 0 auto; max-width: 520px;
      border-radius: 999px; border: 1px solid rgba(255,255,255,0.6);
      background: rgba(255,255,255,0.78);
      -webkit-backdrop-filter: saturate(1.6) blur(18px); backdrop-filter: saturate(1.6) blur(18px);
      box-shadow: 0 10px 30px rgba(43,42,51,0.14), 0 2px 6px rgba(43,42,51,0.06), inset 0 1px 0 rgba(255,255,255,0.7);
      display: block; isolation: isolate;
    }
    html.dark .bottom-nav { background: rgba(32,35,41,0.78); border-color: rgba(255,255,255,0.08); box-shadow: 0 12px 34px rgba(0,0,0,0.45), inset 0 1px 0 rgba(255,255,255,0.05); }
    @supports not ((backdrop-filter: blur(1px)) or (-webkit-backdrop-filter: blur(1px))) { .bottom-nav { background: var(--surface); } }
    .bnav-items { position: relative; display: grid; grid-template-columns: repeat(5, 1fr); height: 100%; z-index: 1; }
    .bnav-ind {
      position: absolute; top: 6px; bottom: 6px; left: 6px; width: calc((100% - 12px) / 5);
      border-radius: 999px; background: var(--accent-soft);
      box-shadow: inset 0 0 0 1px color-mix(in srgb, var(--accent) 14%, transparent);
      transform: translateX(calc(var(--i, 0) * 100%)); transition: transform .38s cubic-bezier(.3,1.35,.5,1);
      z-index: 0; pointer-events: none;
    }
    .bottom-nav .bnav-btn { min-height: 0; height: 100%; border-radius: 999px; gap: 1px; font-size: 0.66rem; font-weight: 700; letter-spacing: .01em; color: var(--text-2); background: transparent; }
    .bottom-nav .bnav-btn.active { color: var(--accent); }
    html.dark .bottom-nav .bnav-btn.active { color: var(--accent-hover); }
    .bottom-nav .bnav-ico { font-size: 1.28rem; }
    .bottom-nav .bnav-btn:not(.active) .bnav-ico { filter: saturate(.75); opacity: .9; }
    .bottom-nav .bnav-dot { top: 2px; right: calc(50% - 20px); box-shadow: 0 0 0 2px var(--surface); }
    .bottom-nav .bnav-btn:focus-visible { outline: 2px solid var(--accent); outline-offset: -2px; }
    @media (prefers-reduced-motion: reduce) { .bnav-ind { transition: none; } }
    @media (forced-colors: active) { .bnav-ind { background: Highlight; } .bottom-nav .bnav-btn.active { color: HighlightText; } }
    .main-col { padding-bottom: calc(var(--nav-clear) + 12px); }
    body.has-mini .main-col { padding-bottom: calc(var(--nav-clear) + 88px); }
    .mini-player { bottom: calc(var(--nav-clear) - 2px); }
    .ai-dock { bottom: calc(var(--nav-clear) - 4px); }
    @media (min-width: 768px) { .bottom-nav { display: none; } .main-col { padding-bottom: 32px; } body.has-mini .main-col { padding-bottom: 110px; } .mini-player { bottom: 16px; } .ai-dock { bottom: 12px; } }
"""
rep("  </style>", CSS + "  </style>")
rep("""        if (bnav) bnav.innerHTML = NAV.map(n => `""", """        if (bnav && !$('bnavItems')) bnav.innerHTML = '<span class="bnav-ind" id="bnavInd" aria-hidden="true"></span><div class="bnav-items" id="bnavItems"></div>';
        const bIdx = Math.max(0, NAV.findIndex(n => n.id === state.tab));
        const bInd = $('bnavInd'); if (bInd) { bInd.style.setProperty('--i', bIdx); bInd.style.opacity = NAV.some(n => n.id === state.tab) ? '1' : '0'; }
        const bItems = $('bnavItems');
        if (bItems) bItems.innerHTML = NAV.map(n => `""")
open(p, 'w', encoding='utf-8').write(s)
print('patched pill nav')
