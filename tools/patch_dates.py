"""Correct document dates and better archive answers.
- Gemini is told Indian/UK/AU documents print dates day-first (DD/MM/YYYY) and to prefer the sample/report date
- A date written in the file name wins over the date Gemini reads (it is the one you chose)
- Every auto-added document read before this fix is re-read once automatically (rv < 2)
- Chat gets an archive summary: total, read vs still being read, first and latest of each type
- The emergency reminder only appears when the message describes symptoms
Usage: python3 -I patch_dates.py <file.html>"""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count: sys.exit(f'ANCHOR x{n}: {old[:100]!r}')
    s = s.replace(old, new)

# read-version on records
rep("""          g: r.g === true
        };""", """          g: r.g === true,
          rv: intIn(r.rv, 0, 9, 0)
        };""")

# prompt: day-first dates
rep(""" "date": "YYYY-MM-DD" printed on the document: sample collection or report date for tests, scan date, visit date, or bill date ("" if not visible; never today's date unless printed),""",
    """ "date": "YYYY-MM-DD" printed on the document: sample collection or report date for tests, scan date, visit date, or bill date ("" if not visible; never today's date unless printed). ${state.region === 'us' ? 'US documents usually write dates month first (MM/DD/YYYY).' : 'Documents from this region write dates DAY FIRST: 07/01/2026 means 7 January 2026, and 05-06-26 means 5 June 2026. Month names (07-Jan-2026) are unambiguous; use them when present.'} Prefer the sample collection date for lab tests. Ignore print, upload or software dates.""")

# filename date wins
rep("""            kind: b.kind || guessKind(it.name, it.folder) || 'other', date: b.date || day,""",
    """            kind: b.kind || guessKind(it.name, it.folder) || 'other', date: guessDate(it.name) || b.date || day, rv: ai ? 2 : 0,""")
rep("""        if (o.date) r.date = o.date;""", """        const fnDate = guessDate(r.srcName || '');
        if (fnDate) r.date = fnDate; else if (o.date) r.date = o.date;
        r.rv = 2;""")

# one-time re-read of documents read with the old rules
rep("""      function fixUnreadGuesses() {
        let changed = false;""", """      function fixUnreadGuesses() {
        let changed = false;
        state.reports.forEach(r => {
          if (r.srcName && r.model && !r.pend && r.rv < 2) { r.pend = true; r.tries = 0; changed = true; }
        });""")

# archive summary for the chat
rep("""        const arch = state.reports.length ? repContextForAI(90000) : '';""",
    """        const arch = state.reports.length ? archSummary() + '\\n' + repContextForAI(90000) : '';""")
rep("""      let aiFactsNext = [];""", """      function archSummary() {
        const all = state.reports, pend = all.filter(r => r.pend).length;
        const kinds = {};
        all.forEach(r => { (kinds[r.kind] = kinds[r.kind] || []).push(r); });
        const lines = Object.keys(kinds).map(k => {
          const d = kinds[k].map(r => r.date).filter(Boolean).sort();
          const first = kinds[k].filter(r => r.date === d[0])[0], last = kinds[k].filter(r => r.date === d[d.length - 1])[0];
          return `${REP_PLURAL[k] || k}: ${kinds[k].length}` + (d.length ? ` (earliest ${d[0]} "${first.title}", latest ${d[d.length - 1]} "${last.title}"${d.length < kinds[k].length ? `, ${kinds[k].length - d.length} undated` : ''})` : ' (no dates)');
        });
        return `ARCHIVE SUMMARY (computed by the app, exact): ${all.length} documents in total; ${all.length - pend} read by Gemini${pend ? `, ${pend} still being read in the background` : ', all read'}.\\n${lines.join('\\n')}\\nUse this summary for questions about how many documents there are, whether they have been read, and which came first or last. Each entry below is one document, newest first.`;
      }
      let aiFactsNext = [];""")

# emergency reminder only when symptoms are described
rep("""If anything sounds like an emergency red flag (""", """Only if the user's own message describes worrying symptoms, and never for questions about their records, results, bills or the app: if it sounds like an emergency red flag (""")

open(p, 'w', encoding='utf-8').write(s)
print('dates patched')
