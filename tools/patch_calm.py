"""Calm palette (sage, lavender, blush on warm cream; soft gradients) + Shop "Just the essentials" filter.
Usage: python3 -I patch_calm.py <file.html>"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count: sys.exit(f'ANCHOR x{n}: {old[:90]!r}')
    s = s.replace(old, new)

ACC = '#46746E'
CSS = """
    /* ==================== Calm palette: sage, lavender and blush on warm cream ==================== */
    :root {
      --bg: #F7F4F0; --surface: #FFFFFF; --surface-2: #F2EEEA; --border: #E7E1DA;
      --text: #2B2A33; --text-2: #67636F;
      --accent: #46746E; --accent-hover: #3B625D; --accent-soft: #E5F0ED;
      --ok: #3F7D62; --ok-soft: #E3F2EA; --ok-line: rgba(63,125,98,0.28);
      --amber-bg: #FBEBD3; --amber-text: #855018;
      --red-bg: #FBE4E6; --red-text: #B4233A;
      --hero: radial-gradient(120% 140% at 100% 0%, rgba(255,255,255,0.20) 0%, rgba(255,255,255,0) 55%), linear-gradient(135deg, #4A7C76 0%, #66709F 58%, #946780 100%);
      --hero-ink: #3E6A65;
      --chrome: #2B2A33;
      --calm-glow: radial-gradient(70% 45% at 100% 0%, rgba(233,196,205,0.38) 0%, rgba(233,196,205,0) 70%), radial-gradient(65% 45% at 0% 18%, rgba(190,198,234,0.34) 0%, rgba(190,198,234,0) 70%), radial-gradient(70% 50% at 50% 100%, rgba(186,220,209,0.30) 0%, rgba(186,220,209,0) 70%);
      --shadow: 0 1px 2px rgba(43,42,51,0.04), 0 6px 18px rgba(43,42,51,0.06);
    }
    html.dark {
      --bg: #131519; --surface: #1C1F24; --surface-2: #252930; --border: #323740;
      --text: #EEECE8; --text-2: #ADA9B4;
      --accent: #8EC3BB; --accent-hover: #A9D4CD; --accent-soft: #20332F;
      --ok: #7ACBA5; --ok-soft: #173229; --ok-line: rgba(122,203,165,0.3);
      --amber-bg: #3A2B12; --amber-text: #F5CC8A;
      --red-bg: #3E1A22; --red-text: #F4A3B1;
      --hero: radial-gradient(120% 140% at 100% 0%, rgba(255,255,255,0.08) 0%, rgba(255,255,255,0) 55%), linear-gradient(135deg, #24443F 0%, #34395A 58%, #4D3445 100%);
      --hero-ink: #24443F;
      --chrome: #252930;
      --calm-glow: radial-gradient(70% 45% at 100% 0%, rgba(162,117,144,0.16) 0%, rgba(162,117,144,0) 70%), radial-gradient(65% 45% at 0% 18%, rgba(108,118,166,0.16) 0%, rgba(108,118,166,0) 70%), radial-gradient(70% 50% at 50% 100%, rgba(78,126,120,0.14) 0%, rgba(78,126,120,0) 70%);
    }
    body { background: var(--calm-glow), var(--bg); background-attachment: fixed; }
    .hero { box-shadow: 0 10px 30px rgba(108,118,166,0.22); }
    .hero .hero-sub, .hero h1, .hero .hero-title { text-shadow: 0 1px 2px rgba(30,30,50,0.18); }
    .brand-icon { background: linear-gradient(135deg, #46746E, #8C86BE) !important; }
    .btn-primary { box-shadow: 0 4px 12px rgba(78,126,120,0.25); }
    html.dark .btn-primary { box-shadow: none; }
    .mp-play { background: var(--accent) !important; }
    html.dark .chip.active, html.dark .btn-primary, html.dark .msg.user { color: #10211E; }
    .ai-start .big-mic { box-shadow: 0 8px 24px rgba(78,126,120,0.35); }
    .ess-row { display: flex; align-items: center; gap: 8px; }
    .ess-chip { gap: 6px; }
    .ess-chip.active { background: var(--amber-bg) !important; color: var(--amber-text) !important; border-color: transparent !important; }
"""
i = s.index('  </style>'); s = s[:i] + CSS + s[i:]

rep('<meta name="theme-color" content="#3452E1" id="themeMeta" />', f'<meta name="theme-color" content="{ACC}" id="themeMeta" />')
rep("""if (meta) meta.content = isDark() ? '#0C0F1E' : '#3452E1';""", f"""if (meta) meta.content = isDark() ? '#131519' : '{ACC}';""")
rep("""background_color: '#F3F5FB', theme_color: '#3452E1',""", f"""background_color: '#F7F4F0', theme_color: '{ACC}',""")

# ---- Essentials filter ----
rep("""          shopCatFilter: 'all',""", """          shopCatFilter: 'all',
          shopEss: false,""")
rep("""        o.shopStatusFilter = oneOf(p.shopStatusFilter, ['all', 'buy', 'have', 'skip'], 'all');""",
    """        o.shopStatusFilter = oneOf(p.shopStatusFilter, ['all', 'buy', 'have', 'skip'], 'all');
        o.shopEss = p.shopEss === true;""")
rep("""          if (state.shopCatFilter !== 'all' && i.cat !== state.shopCatFilter) return false;""",
    """          if (state.shopCatFilter !== 'all' && i.cat !== state.shopCatFilter) return false;
          if (state.shopEss && !(i.prio > 0)) return false;""")
rep("""          <div class="h-scroll" role="group" aria-label="Filter by category">
            <button class="chip ${state.shopCatFilter === 'all' ? 'active' : ''}" data-act="shopFilter" data-arg="cat|all">All</button>""",
    """          <div class="ess-row"><button class="chip ess-chip ${state.shopEss ? 'active' : ''}" data-act="shopEss" aria-pressed="${state.shopEss}">⭐ Just the essentials <span class="badge">${getShopItems().filter(i => i.prio > 0).length}</span></button>${state.shopEss ? '<span class="src">The must-haves only. Tap again to see everything.</span>' : ''}</div>
          <div class="h-scroll" role="group" aria-label="Filter by category">
            <button class="chip ${state.shopCatFilter === 'all' ? 'active' : ''}" data-act="shopFilter" data-arg="cat|all">All</button>""")
rep("""          state.shopStatusFilter = 'all'; state.shopCatFilter = 'all'; state.shopSearch = '';
          save(); rerender(); toast('Added to Shop');""", """          state.shopStatusFilter = 'all'; state.shopCatFilter = 'all'; state.shopSearch = ''; state.shopEss = false;
          save(); rerender(); toast('Added to Shop');""")
rep("""        shopFilter(arg) {""", """        shopEss() { state.shopEss = !state.shopEss; save(); renderView(); },
        shopFilter(arg) {""")

open(p, 'w', encoding='utf-8').write(s)
print('calm patched')
