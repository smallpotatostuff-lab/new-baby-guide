"""'Add your own item' row matches list item text (size/weight), fits on one line; iOS no zoom-on-focus.
Usage: python3 -I patch_addform.py <file.html>"""
import sys
p = sys.argv[1]; s = open(p, encoding='utf-8').read()
def rep(old, new):
    global s
    n = s.count(old)
    if n != 1: sys.exit(f'ANCHOR x{n}: {old[:80]!r}')
    s = s.replace(old, new)
rep('<form class="card stack" data-submit="addShop" style="gap:8px">', '<form class="card stack add-item-form" data-submit="addShop" style="gap:8px">')
CSS = """
    /* Add-your-own-item row: same type as item names, one tidy line */
    .add-item-form .row-wrap { flex-wrap: nowrap; gap: 6px; align-items: stretch; }
    .add-item-form .input, .add-item-form .select { font-size: 0.86rem; font-weight: 600; font-family: var(--font); color: var(--text); min-height: 44px; }
    .add-item-form .input::placeholder { font-weight: 500; color: var(--text-2); opacity: .8; }
    .add-item-form .row-wrap > .input { flex: 1 1 0; min-width: 0; }
    .add-item-form .select { flex: 0 0 auto !important; width: auto; max-width: 118px; padding-right: 24px; text-overflow: ellipsis; }
    .add-item-form .btn { flex: 0 0 auto; padding-left: 16px; padding-right: 16px; }
"""
i = s.index('  </style>'); s = s[:i] + CSS + s[i:]
# iOS zooms into any field under 16px on focus; stop that there only (pinch-zoom still works on iOS).
rep("""  <title>Welcoming a New Baby</title>""", """  <script>
    (function () { try { if (/iPhone|iPad|iPod/.test(navigator.userAgent) || (navigator.platform === 'MacIntel' && navigator.maxTouchPoints > 1)) { var m = document.querySelector('meta[name=viewport]'); if (m && m.content.indexOf('maximum-scale') < 0) m.content += ', maximum-scale=1'; } } catch (e) {} })();
  </script>
  <title>Welcoming a New Baby</title>""")
open(p, 'w', encoding='utf-8').write(s); print('addform patched')
