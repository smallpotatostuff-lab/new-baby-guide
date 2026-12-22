"""Reports: separate the archive by document type (prescriptions, bills, lab reports, scans...).
Type chips with counts filter to one type; with "All types" the log is shown in sections per type.
Usage: python3 -I patch_types.py <file.html>"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
def rep(old, new):
    global s
    n = s.count(old)
    if n != 1: sys.exit(f'ANCHOR x{n}: {old[:90]!r}')
    s = s.replace(old, new)

CSS = """
    /* ==================== Reports: sections by type ==================== */
    .rep-kinds { padding: 2px 0; }
    .rep-kinds .chip .n { margin-left: 6px; font-size: 0.72rem; font-weight: 800; opacity: .75; }
    .rep-sec { border: 0; margin: 0; padding: 0; }
    .rep-sec > summary { list-style: none; cursor: pointer; display: flex; align-items: center; justify-content: space-between; gap: 8px; padding: 8px 2px; font-weight: 800; font-size: 0.86rem; color: var(--text); border-bottom: 1px solid var(--border); }
    .rep-sec > summary::-webkit-details-marker { display: none; }
    .rep-sec > summary .chev { transition: transform .2s ease; }
    .rep-sec[open] > summary .chev { transform: rotate(90deg); }
    .rep-sec-body { display: flex; flex-direction: column; gap: 8px; padding-top: 8px; }
    .rep-sec-sum { font-size: 0.74rem; color: var(--text-2); font-weight: 600; margin-left: auto; margin-right: 6px; white-space: nowrap; }
"""
i = s.index('  </style>'); s = s[:i] + CSS + s[i:]

rep("""      let repDraft = null, repBusy = '', repFilter = 'all',""",
    """      const REP_PLURAL = { report: 'Lab reports', scan: 'Scans', prescription: 'Prescriptions', vaccine: 'Vaccinations', discharge: 'Discharge summaries', bill: 'Bills', receipt: 'Receipts', insurance: 'Insurance', other: 'Other' };
      let repKind = 'all', repClosed = {};
      let repDraft = null, repBusy = '', repFilter = 'all',""")

rep("""      function repMatches(r, q) {
        if (repFilter === 'med'""", """      function repMatches(r, q) {
        if (repKind !== 'all' && r.kind !== repKind) return false;
        if (repFilter === 'med'""")

rep("""      function repListHtml() {
        const list = sortedReports().filter(r => repMatches(r, repQuery));
        if (!state.reports.length) return '';
        return list.length ? list.map(repRowHtml).join('') : '<div class="ai-empty">Nothing matches. Try another word or filter.</div>';
      }""", """      function repListHtml() {
        const list = sortedReports().filter(r => repMatches(r, repQuery));
        if (!state.reports.length) return '';
        if (!list.length) return '<div class="ai-empty">Nothing matches. Try another word or filter.</div>';
        // "All types": one section per document type, in a fixed order, so prescriptions, bills, reports and scans sit apart.
        if (repKind !== 'all') return list.map(repRowHtml).join('');
        return Object.keys(REP_KINDS).map(k => {
          const rows = list.filter(r => r.kind === k);
          if (!rows.length) return '';
          const money = REP_KINDS[k].grp === 'money' ? rows.reduce((a, r) => a + (r.amount != null && (!r.currency || r.currency === (REP_CUR[state.region] || r.currency)) ? r.amount : 0), 0) : 0;
          const cur = REP_CUR[state.region] || (rows.find(r => r.currency) || {}).currency || '';
          return `<details class="rep-sec" data-kind="${k}" ${repClosed[k] && !repQuery ? '' : 'open'}>
            <summary data-act="repSecToggle" data-arg="${k}"><span>${REP_KINDS[k].ico} ${esc(REP_PLURAL[k] || REP_KINDS[k].lbl)} <span class="badge">${rows.length}</span></span>${money ? `<span class="rep-sec-sum">${esc(fmtMoney(money, cur))}</span>` : ''}<span class="chev" aria-hidden="true">›</span></summary>
            <div class="rep-sec-body">${rows.map(repRowHtml).join('')}</div>
          </details>`;
        }).join('');
      }
      function repKindChips() {
        const counts = {};
        state.reports.forEach(r => { counts[r.kind] = (counts[r.kind] || 0) + 1; });
        const kinds = Object.keys(REP_KINDS).filter(k => counts[k]);
        if (repKind !== 'all' && !counts[repKind]) repKind = 'all';
        if (kinds.length < 2 && repKind === 'all') return '';
        return `<div class="h-scroll rep-kinds" role="group" aria-label="Document type">
          <button class="chip ${repKind === 'all' ? 'active' : ''}" data-act="repKind" data-arg="all" aria-pressed="${repKind === 'all'}">All types<span class="n">${state.reports.length}</span></button>
          ${kinds.map(k => `<button class="chip ${repKind === k ? 'active' : ''}" data-act="repKind" data-arg="${k}" aria-pressed="${repKind === k}">${REP_KINDS[k].ico} ${esc(REP_PLURAL[k] || REP_KINDS[k].lbl)}<span class="n">${counts[k]}</span></button>`).join('')}
        </div>`;
      }""")

rep("""            <input class="input" type="search" data-input="repSearch" value="${esc(repQuery)}\"""",
    """            ${repKindChips()}
            <input class="input" type="search" data-input="repSearch" value="${esc(repQuery)}\"""")

rep("""        repFilter(v) { repFilter = oneOf(v, ['all', 'med', 'money', 'todo'], 'all'); renderView(); },""",
    """        repFilter(v) { repFilter = oneOf(v, ['all', 'med', 'money', 'todo'], 'all'); renderView(); },
        repKind(v) { repKind = v === 'all' || Object.prototype.hasOwnProperty.call(REP_KINDS, v) ? v : 'all'; renderView(); },
        repSecToggle(k, el, ev) {
          // keep the native <details> toggle, just remember the choice for the next render
          if (ev) ev.preventDefault();
          const d = el && el.closest('details');
          if (!d) return;
          d.open = !d.open;
          repClosed[k] = !d.open;
        },""")

open(p, 'w', encoding='utf-8').write(s)
print('types patched')
