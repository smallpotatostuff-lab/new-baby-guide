"""Single-line item names: ellipsis, gentle ping-pong marquee for long names while visible, tap to see the full name.
Usage: python3 -I patch_marquee.py <file.html>"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
def rep(old, new):
    global s
    n = s.count(old)
    if n != 1: sys.exit(f'ANCHOR x{n}: {old[:80]!r}')
    s = s.replace(old, new)

CSS = """
    /* ==================== ITEM NAMES: one line + marquee ==================== */
    .item-row .item-name { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; overflow-wrap: normal; word-break: normal; cursor: pointer; }
    .item-row .item-name > .mq { display: inline-block; will-change: transform; }
    .item-row .item-name.mq-on { text-overflow: clip; -webkit-mask-image: linear-gradient(90deg, #000 0, #000 calc(100% - 14px), transparent); mask-image: linear-gradient(90deg, #000 0, #000 calc(100% - 14px), transparent); }
    .item-row .item-name.mq-on > .mq { animation: itemMarquee var(--mq-dur, 8s) ease-in-out var(--mq-delay, 0s) infinite; }
    .item-row .item-name.expanded { white-space: normal; text-overflow: clip; -webkit-mask-image: none; mask-image: none; }
    .item-row .item-name.expanded > .mq { animation: none; display: inline; }
    @keyframes itemMarquee { 0%, 18% { transform: translateX(0); } 50%, 68% { transform: translateX(var(--mq-dist, 0)); } 100% { transform: translateX(0); } }
    .item-meta { flex-wrap: nowrap; overflow: hidden; }
    .item-meta .badge, .item-meta .tip-btn { white-space: nowrap; flex: 0 0 auto; }
    @media (prefers-reduced-motion: reduce) { .item-row .item-name.mq-on > .mq { animation: none !important; } .item-row .item-name.mq-on { text-overflow: ellipsis; -webkit-mask-image: none; mask-image: none; } }
"""
i = s.index('  </style>')
s = s[:i] + CSS + s[i:]

rep("""              <div class="item-name">${esc(item.name)}</div>""",
    """              <div class="item-name" title="${esc(item.name)}"><span class="mq">${esc(item.name)}</span></div>""")

# Measure after every render that can contain item rows
rep("""        if (state.tab === 'shop') renderShopList();
        if (state.tab === 'ai') { const box = $('chatBox');""",
    """        if (state.tab === 'shop') renderShopList(); else setupMarquees(main);
        if (state.tab === 'ai') { const box = $('chatBox');""")
rep("""        if (counts) counts.innerHTML = `<span class="badge warn">${c.buy} To Buy</span><span class="badge ok">${c.have} Have</span>`;
      }""",
    """        if (counts) counts.innerHTML = `<span class="badge warn">${c.buy} To Buy</span><span class="badge ok">${c.have} Have</span>`;
        setupMarquees(list);
      }

      // Long item names: keep rows one line tall, then slide the name back and forth while the row is on screen.
      let mqObserver = null;
      function setupMarquees(root) {
        try {
          if (!root) return;
          const names = root.querySelectorAll('.item-row .item-name');
          if (mqObserver && (root.id === 'mainView' || root.id === 'shopList')) mqObserver.disconnect();
          if (!names.length) return;
          if (!mqObserver && 'IntersectionObserver' in window) {
            mqObserver = new IntersectionObserver(entries => entries.forEach(en => en.target.classList.toggle('mq-on', en.isIntersecting && en.target.dataset.mq === '1')), { rootMargin: '40px 0px' });
          }
          requestAnimationFrame(() => {
            names.forEach((el, idx) => {
              const span = el.firstElementChild;
              if (!span || el.classList.contains('expanded')) return;
              const dist = span.scrollWidth - el.clientWidth;
              if (dist > 2) {
                el.dataset.mq = '1';
                el.style.setProperty('--mq-dist', -(dist + 10) + 'px');
                el.style.setProperty('--mq-dur', Math.min(16, Math.max(6, 4 + dist / 22)).toFixed(1) + 's');
                el.style.setProperty('--mq-delay', ((idx % 5) * 0.6).toFixed(1) + 's');
                if (mqObserver) mqObserver.observe(el); else el.classList.add('mq-on');
              } else {
                el.dataset.mq = '0'; el.classList.remove('mq-on');
                if (mqObserver) mqObserver.unobserve(el);
              }
            });
          });
        } catch (e) {}
      }
      // Tap a name to read it in full (and tap again to fold it back to one line).
      document.addEventListener('click', e => {
        const el = e.target.closest && e.target.closest('.item-row .item-name');
        if (!el) return;
        const open = el.classList.toggle('expanded');
        if (open) el.classList.remove('mq-on'); else setupMarquees(el.closest('.item-row').parentNode);
      });
      let mqResizeT = null;
      window.addEventListener('resize', () => { clearTimeout(mqResizeT); mqResizeT = setTimeout(() => setupMarquees($('mainView')), 200); });""")

open(p, 'w', encoding='utf-8').write(s)
print('marquee patched')
