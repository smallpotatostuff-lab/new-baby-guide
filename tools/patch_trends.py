#!/usr/bin/env python3
"""Trends view at the top of Records: one line chart per indicator across all
read reports, with a filter (Hb, TSH, T3, T4 ...). Matches the same test across
labs by name, converts units, judges each reading by its own lab's range, and
asks Gemini once to map unusual test names."""
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()

def rep(old, new, count=1):
    global s
    n = s.count(old)
    if n != count:
        raise SystemExit(f'expected {count} got {n}: {old[:90]!r}')
    s = s.replace(old, new)

CSS = r"""
    /* ---- Trends ---- */
    .rec-switch { margin-bottom: 2px; }
    .rec-switch .seg-btn { font-size: 0.9rem; }
    .tr-head .sec-sub { margin-top: 2px; }
    .tr-find { display: flex; gap: 8px; align-items: center; }
    .tr-find .input { flex: 1; }
    .tr-chips { padding-bottom: 2px; }
    .tr-chips .chip .n { margin-left: 6px; font-size: 0.72rem; opacity: .75; font-weight: 700; }
    .tr-group { font-size: var(--fs-xs); font-weight: 800; letter-spacing: .06em; text-transform: uppercase; color: var(--text-2); margin: 10px 2px 0; }
    .tr-card { background: var(--surface); border: 1px solid var(--border); border-radius: var(--r-md); padding: 14px 14px 10px; box-shadow: var(--shadow); }
    .tr-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; }
    .tr-name { font-weight: 800; font-size: 1rem; line-height: 1.25; color: var(--text); }
    .tr-alias { font-size: var(--fs-xs); color: var(--text-2); margin-top: 2px; }
    .tr-now { text-align: right; white-space: nowrap; }
    .tr-now b { font-size: 1.35rem; font-weight: 800; color: var(--text); font-variant-numeric: tabular-nums; }
    .tr-now small { font-size: var(--fs-xs); color: var(--text-2); margin-left: 3px; }
    .tr-now .tr-delta { display: block; font-size: var(--fs-xs); color: var(--text-2); margin-top: 1px; }
    .tr-stat { display: inline-flex; align-items: center; gap: 4px; font-size: 0.72rem; font-weight: 800; padding: 2px 8px; border-radius: var(--r-pill); margin-top: 4px; }
    .tr-stat.ok { background: var(--ok-soft); color: var(--ok); }
    .tr-stat.low, .tr-stat.high { background: var(--red-bg); color: var(--red-text); }
    .tr-stat.na { background: var(--surface-2); color: var(--text-2); }
    .tr-plot { position: relative; margin-top: 8px; touch-action: pan-y; }
    .tr-plot svg { display: block; width: 100%; height: auto; overflow: visible; }
    .tr-plot .grid { stroke: var(--border); stroke-width: 1; }
    .tr-plot .axis { fill: var(--text-2); font-size: 10.5px; font-family: var(--font); font-variant-numeric: tabular-nums; }
    .tr-plot .band { fill: var(--ok); opacity: .13; }
    .tr-plot .band-edge { stroke: var(--ok); stroke-opacity: .45; stroke-width: 1; stroke-dasharray: 3 3; }
    .tr-plot .line { fill: none; stroke: var(--accent); stroke-width: 2; stroke-linejoin: round; stroke-linecap: round; }
    .tr-plot .pt { fill: var(--accent); stroke: var(--surface); stroke-width: 2; }
    .tr-plot .pt.out { fill: var(--red-text); }
    .tr-plot .cross { stroke: var(--text-2); stroke-width: 1; stroke-dasharray: 2 3; opacity: 0; }
    .tr-plot.hover .cross { opacity: .8; }
    .tr-plot .sel { fill: none; stroke: var(--text); stroke-width: 2; opacity: 0; }
    .tr-plot.hover .sel { opacity: 1; }
    .tr-tip { position: absolute; top: 0; background: var(--chrome); color: #fff; border-radius: 10px; padding: 7px 10px; font-size: 0.78rem; line-height: 1.35; pointer-events: none; opacity: 0; transition: opacity .12s ease; box-shadow: 0 6px 18px rgba(0,0,0,.2); min-width: 120px; max-width: 220px; z-index: 2; }
    html.dark .tr-tip { background: #3A3F48; }
    .tr-plot.hover .tr-tip { opacity: 1; }
    .tr-tip b { font-size: 0.95rem; font-variant-numeric: tabular-nums; }
    .tr-tip .tt-s { opacity: .8; font-size: 0.72rem; }
    .tr-legend { display: flex; flex-wrap: wrap; gap: 4px 12px; font-size: var(--fs-xs); color: var(--text-2); margin-top: 6px; }
    .tr-legend span { display: inline-flex; align-items: center; gap: 5px; }
    .tr-legend svg { width: 12px; height: 12px; }
    .tr-legend .lg-band { width: 14px; height: 9px; border-radius: 2px; background: var(--ok); opacity: .3; display: inline-block; }
    .tr-note { font-size: var(--fs-xs); color: var(--text-2); margin-top: 6px; }
    .tr-foot { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-top: 4px; }
    .tr-foot .btn { min-height: 36px; padding: 0 10px; font-size: var(--fs-sm); }
    .tr-table { width: 100%; border-collapse: collapse; font-size: var(--fs-sm); margin-top: 6px; }
    .tr-table th { text-align: left; font-size: var(--fs-xs); color: var(--text-2); font-weight: 700; padding: 6px 4px; border-bottom: 1px solid var(--border); }
    .tr-table td { padding: 7px 4px; border-bottom: 1px solid var(--border); vertical-align: top; font-variant-numeric: tabular-nums; }
    .tr-table td button { all: unset; cursor: pointer; color: var(--accent); font-weight: 700; }
    .tr-table .out { color: var(--red-text); font-weight: 800; }
    .tr-empty { text-align: center; padding: 28px 12px; color: var(--text-2); }
    .tr-empty b { display: block; font-size: 1.6rem; margin-bottom: 6px; }
    .tr-single { display: flex; align-items: baseline; gap: 8px; font-size: var(--fs-sm); color: var(--text-2); margin-top: 6px; }
    @media (prefers-reduced-motion: no-preference) { .tr-plot .line { stroke-dasharray: var(--len, 0); stroke-dashoffset: var(--len, 0); animation: trDraw .7s var(--ease-out, ease-out) forwards; } }
    @keyframes trDraw { to { stroke-dashoffset: 0; } }
    @media (forced-colors: active) { .tr-plot .line { stroke: CanvasText; } .tr-plot .pt { fill: CanvasText; } }
"""
rep("  </style>", CSS + "  </style>", 1)

JS = r"""
      // ==================== TRENDS: one line chart per indicator across labs ====================
      const Trends = (function () {
        // id, label, aliases shown, group, match, exclude, base unit, unit conversions [regex, factor or fn]
        const G = { cbc: 'Blood count', thy: 'Thyroid', sug: 'Sugar', iron: 'Iron & vitamins', kid: 'Kidney & liver', min: 'Minerals & salts', inf: 'Inflammation', oth: 'Other' };
        const per = (re, f) => [re, f];
        const DEF = [
          ['hb', 'Haemoglobin', 'Hb, HGB', 'cbc', /\b(h(a)?emoglobin|hb|hgb)\b/i, /a1c|glyc|hba2|hb\s*a\s*2|\bhba\b|\bhb\s*a\b|hb\s*a0|hb\s*f\b|fetal|variant|electro|mch|plasma\s*free|urine/i, 'g/dL', [per(/^g\/l$/i, 0.1), per(/^mmol\/l$/i, 1.611)]],
          ['hba2', 'HbA2', 'Haemoglobin A2', 'cbc', /hb\s*a\s*2|haemoglobin\s*a2|hemoglobin\s*a2/i, null, '%', []],
          ['hbf', 'HbF (fetal haemoglobin)', 'HbF', 'cbc', /hb\s*f\b|fetal\s*h/i, null, '%', []],
          ['hba', 'HbA', 'Haemoglobin A (HPLC)', 'cbc', /\bhb\s*a\s*(0|\b)(?!\s*1c|\s*2)|haemoglobin\s*a\b(?!\s*1c|\s*2)|hemoglobin\s*a\b(?!\s*1c|\s*2)/i, /a1c|a2|glyc/i, '%', []],
          ['rbc', 'RBC count', 'Red blood cells', 'cbc', /\brbc\b|red\s*(blood\s*)?cell\s*count|red\s*blood\s*cells|erythrocyte\s*count|total\s*rbc/i, /morph|distribution|rdw|urine|stool/i, 'million/µL', [per(/^10\^?12\/l$|^x?10\^?6\/(µ|u)l$|^mill(ion)?\/?(cumm|cmm|mm3|µl|ul)$/i, 1)]],
          ['pcv', 'Haematocrit (PCV)', 'HCT, PCV', 'cbc', /\b(pcv|hct|ha?ematocrit|packed\s*cell)/i, null, '%', [per(/^l\/l$/i, 100)]],
          ['mcv', 'MCV', 'Mean cell volume', 'cbc', /\bmcv\b|mean\s*(corpuscular|cell)\s*volume/i, null, 'fL', [per(/^(fl|fl\.|cu\.?\s*micron|µm3|um3)$/i, 1)]],
          ['mch', 'MCH', 'Mean cell haemoglobin', 'cbc', /\bmch\b|mean\s*(corpuscular|cell)\s*ha?emoglobin(?!\s*conc)/i, /mchc|conc/i, 'pg', []],
          ['mchc', 'MCHC', 'Mean cell Hb concentration', 'cbc', /\bmchc\b|ha?emoglobin\s*conc/i, null, 'g/dL', [per(/^g\/l$/i, 0.1), per(/^%$/, 1)]],
          ['rdw', 'RDW', 'Red cell distribution width', 'cbc', /\brdw\b(?!\s*-?\s*sd)|red\s*cell\s*distribution\s*width(?!\s*-?\s*sd)/i, /\bsd\b/i, '%', []],
          ['wbc', 'White blood cells (TLC)', 'WBC, TLC', 'cbc', /\b(wbc|tlc)\b|total\s*(leu[ck]ocyte|wbc)\s*count|white\s*blood\s*cell|leu[ck]ocyte\s*count|total\s*count/i, /urine|stool|differential|%/i, '×10³/µL', [per(/^(10\^?9\/l|x?10\^?3\/(µ|u)l|thou\/?(µ|u)l|k\/(µ|u)l|10³\/µl)$/i, 1)]],
          ['plt', 'Platelets', 'PLT', 'cbc', /platelet\s*count|\bplatelets?\b|\bplt\b|thrombocyte/i, /mpv|volume|pdw|pct|plateletcrit|distribution|large/i, '×10³/µL', [per(/^(10\^?9\/l|x?10\^?3\/(µ|u)l|thou\/?(µ|u)l|k\/(µ|u)l|10³\/µl)$/i, 1), per(/^lakhs?(\/?(cumm|cmm|mm3|µl|ul))?$/i, 100)]],
          ['neut', 'Neutrophils', '%', 'cbc', /neutrophil|polymorph|\bpmn\b/i, /absolute|abs\b|anc/i, '%', []],
          ['lymph', 'Lymphocytes', '%', 'cbc', /lymphocyte/i, /absolute|abs\b|alc\b|atypical/i, '%', []],
          ['eos', 'Eosinophils', '%', 'cbc', /eosinophil/i, /absolute|abs\b|aec/i, '%', []],
          ['mono', 'Monocytes', '%', 'cbc', /monocyte/i, /absolute|abs\b/i, '%', []],
          ['esr', 'ESR', 'Erythrocyte sedimentation rate', 'inf', /\besr\b|sedimentation/i, null, 'mm/hr', [per(/^mm(\/|\s*in\s*)(1\s*)?(hr|hour|h)\.?$|^mm\/1st\s*hr$/i, 1)]],
          ['crp', 'CRP', 'C-reactive protein', 'inf', /\bcrp\b|c[\s-]*reactive/i, null, 'mg/L', [per(/^mg\/dl$/i, 10)]],
          ['tsh', 'TSH', 'Thyroid stimulating hormone', 'thy', /\btsh\b|thyroid\s*stimulating|thyrotropin/i, /receptor|antibod|trab/i, 'µIU/mL', [per(/^(µ|u|micro)\s*iu\/ml$|^m?iu\/l$|^miu\/l$|^uiu\/ml$|^µu\/ml$|^uu\/ml$/i, 1)]],
          ['ft4', 'Free T4', 'FT4, free thyroxine', 'thy', /free\s*t\s*4|\bft\s*4\b|free\s*thyroxine/i, null, 'ng/dL', [per(/^pmol\/l$/i, 1 / 12.87)]],
          ['t4', 'T4 (total)', 'Thyroxine', 'thy', /\bt\s*4\b|thyroxine/i, /free|\bft/i, 'µg/dL', [per(/^(µ|u|mc|micro)g\/dl$/i, 1), per(/^nmol\/l$/i, 1 / 12.87)]],
          ['ft3', 'Free T3', 'FT3', 'thy', /free\s*t\s*3|\bft\s*3\b|free\s*tri/i, null, 'pg/mL', [per(/^pmol\/l$/i, 1 / 1.536)]],
          ['t3', 'T3 (total)', 'Triiodothyronine', 'thy', /\bt\s*3\b|tri\s*-?\s*iodothyronine/i, /free|\bft|reverse|\brt3/i, 'ng/dL', [per(/^ng\/ml$/i, 100), per(/^nmol\/l$/i, 65.1)]],
          ['tpo', 'Anti-TPO antibodies', 'Thyroid peroxidase antibodies', 'thy', /tpo|thyroid\s*peroxidase|microsomal/i, null, 'IU/mL', [per(/^(k?iu\/ml|u\/ml|iu\/l)$/i, 1)]],
          ['hba1c', 'HbA1c', 'Glycated haemoglobin', 'sug', /a1c|glycated|glycosylated|glyco\s*hb/i, /average|eag|mean\s*blood/i, '%', [per(/^mmol\/mol$/i, v => v / 10.929 + 2.15)]],
          ['fbs', 'Fasting glucose', 'FBS, FPG', 'sug', /fasting|\bf\.?b\.?s\b|\bfpg\b|\bfbg\b|glucose\s*\(?\s*f\b/i, /insulin|urine/i, 'mg/dL', [per(/^mmol\/l$/i, 18)]],
          ['ppbs', 'Glucose after meal (PP)', 'PPBS, 2-hour', 'sug', /post\s*-?\s*prandial|\bpp\s*(bs|bg|blood|sugar|glucose)?\b|\bppbs\b|2\s*-?\s*h(ou)?r|after\s*(meal|food)/i, /insulin|urine/i, 'mg/dL', [per(/^mmol\/l$/i, 18)]],
          ['ogtt0', 'OGTT fasting', 'Glucose tolerance 0 h', 'sug', /ogtt|gtt|glucose\s*tolerance|glucose\s*challenge|\bgct\b/i, /1\s*h|2\s*h|60|120|one|two/i, 'mg/dL', [per(/^mmol\/l$/i, 18)]],
          ['ogtt1', 'OGTT 1 hour', 'Glucose tolerance 1 h', 'sug', /(ogtt|gtt|glucose\s*tolerance|glucose\s*challenge|\bgct\b).*(1\s*h|60|one)|(1\s*h|60\s*min|one\s*hour).*(glucose|ogtt|gtt)/i, null, 'mg/dL', [per(/^mmol\/l$/i, 18)]],
          ['ogtt2', 'OGTT 2 hours', 'Glucose tolerance 2 h', 'sug', /(ogtt|gtt|glucose\s*tolerance).*(2\s*h|120|two)|(2\s*h|120\s*min|two\s*hour).*(ogtt|gtt)/i, null, 'mg/dL', [per(/^mmol\/l$/i, 18)]],
          ['rbs', 'Random glucose', 'RBS', 'sug', /random|\brbs\b|\brbg\b/i, /urine/i, 'mg/dL', [per(/^mmol\/l$/i, 18)]],
          ['ferritin', 'Ferritin', '', 'iron', /ferritin/i, null, 'ng/mL', [per(/^(µ|u|mc)g\/l$/i, 1)]],
          ['iron', 'Serum iron', 'Iron', 'iron', /\b(serum\s*)?iron\b|\bfe\b/i, /binding|tibc|uibc|saturation|ferritin|transferrin/i, 'µg/dL', [per(/^(µ|u|mc)g\/dl$/i, 1), per(/^(µ|u)mol\/l$/i, 5.585)]],
          ['tibc', 'TIBC', 'Total iron binding capacity', 'iron', /tibc|total\s*iron\s*binding/i, null, 'µg/dL', [per(/^(µ|u|mc)g\/dl$/i, 1), per(/^(µ|u)mol\/l$/i, 5.585)]],
          ['tsat', 'Transferrin saturation', '', 'iron', /saturation|tsat/i, null, '%', []],
          ['vitd', 'Vitamin D (25-OH)', 'Vit D', 'iron', /vitamin\s*d|vit\.?\s*d|25\s*-?\s*\(?oh\)?|25\s*-?\s*hydroxy|calcidiol|cholecalciferol/i, null, 'ng/mL', [per(/^nmol\/l$/i, 1 / 2.496)]],
          ['b12', 'Vitamin B12', 'Cobalamin', 'iron', /b\s*-?\s*12|cobalamin|cyanocobalamin/i, null, 'pg/mL', [per(/^pmol\/l$/i, 1.355)]],
          ['folate', 'Folate', 'Folic acid', 'iron', /folate|folic/i, null, 'ng/mL', [per(/^nmol\/l$/i, 1 / 2.266)]],
          ['ca', 'Calcium', '', 'min', /calcium|\bca\b/i, /ionised|ionized|urine|channel/i, 'mg/dL', [per(/^mmol\/l$/i, 4.008)]],
          ['na', 'Sodium', 'Na', 'min', /sodium|\bna\+?\b/i, /urine/i, 'mmol/L', [per(/^meq\/l$/i, 1)]],
          ['k', 'Potassium', 'K', 'min', /potassium|\bk\+?\b/i, /urine/i, 'mmol/L', [per(/^meq\/l$/i, 1)]],
          ['mg', 'Magnesium', '', 'min', /magnesium/i, null, 'mg/dL', [per(/^mmol\/l$/i, 2.43)]],
          ['creat', 'Creatinine', '', 'kid', /creatinine/i, /urine|clearance|ratio|egfr/i, 'mg/dL', [per(/^(µ|u)mol\/l$/i, 1 / 88.4)]],
          ['urea', 'Urea', 'BUN', 'kid', /\burea\b|\bbun\b|blood\s*urea/i, /urine|ratio/i, 'mg/dL', [per(/^mmol\/l$/i, 6.006)]],
          ['uric', 'Uric acid', '', 'kid', /uric\s*acid/i, /urine/i, 'mg/dL', [per(/^(µ|u)mol\/l$/i, 1 / 59.48)]],
          ['bili', 'Bilirubin (total)', '', 'kid', /bilirubin/i, /direct|indirect|conjugated|unconjugated|urine/i, 'mg/dL', [per(/^(µ|u)mol\/l$/i, 1 / 17.1)]],
          ['bilid', 'Bilirubin (direct)', '', 'kid', /bilirubin.*(direct|conjugated)/i, /indirect|unconjugated/i, 'mg/dL', [per(/^(µ|u)mol\/l$/i, 1 / 17.1)]],
          ['alt', 'ALT (SGPT)', 'SGPT', 'kid', /\balt\b|sgpt|alanine/i, null, 'U/L', [per(/^iu\/l$/i, 1)]],
          ['ast', 'AST (SGOT)', 'SGOT', 'kid', /\bast\b|sgot|aspartate/i, null, 'U/L', [per(/^iu\/l$/i, 1)]],
          ['alp', 'Alkaline phosphatase', 'ALP', 'kid', /alkaline\s*phosph|\balp\b/i, null, 'U/L', [per(/^iu\/l$/i, 1)]],
          ['alb', 'Albumin', '', 'kid', /albumin/i, /urine|micro|globulin\s*ratio|a\/g|creatinine/i, 'g/dL', [per(/^g\/l$/i, 0.1)]],
          ['prot', 'Total protein', '', 'kid', /total\s*protein|serum\s*protein/i, /urine/i, 'g/dL', [per(/^g\/l$/i, 0.1)]],
          ['chol', 'Cholesterol (total)', '', 'oth', /total\s*cholesterol|^cholesterol|cholesterol\s*,?\s*total|serum\s*cholesterol/i, /hdl|ldl|vldl|ratio/i, 'mg/dL', [per(/^mmol\/l$/i, 38.67)]],
          ['tg', 'Triglycerides', '', 'oth', /triglycer/i, null, 'mg/dL', [per(/^mmol\/l$/i, 88.57)]],
          ['hdl', 'HDL cholesterol', '', 'oth', /\bhdl\b/i, /ratio/i, 'mg/dL', [per(/^mmol\/l$/i, 38.67)]],
          ['ldl', 'LDL cholesterol', '', 'oth', /\bldl\b/i, /ratio|vldl/i, 'mg/dL', [per(/^mmol\/l$/i, 38.67)]],
          ['bhcg', 'Beta hCG', 'hCG', 'oth', /hcg|chorionic/i, null, 'mIU/mL', [per(/^(m?iu\/ml|iu\/l)$/i, 1)]],
          ['bpsys', 'Blood pressure (top)', 'Systolic', 'oth', /systolic/i, null, 'mmHg', []],
          ['bpdia', 'Blood pressure (bottom)', 'Diastolic', 'oth', /diastolic/i, null, 'mmHg', []],
          ['wt', 'Weight', '', 'oth', /^weight|body\s*weight/i, /fetal|foetal|baby|efw|birth/i, 'kg', [per(/^(lb|lbs)$/i, 0.4536)]]
        ];
        const BY = {}; DEF.forEach(d => { BY[d[0]] = d; });
        const normUnit = u => String(u || '').trim().replace(/\s+/g, '').replace(/μ/g, 'µ').replace(/\*/g, 'x').replace(/cu\.?mm|c\.mm|mm³/gi, 'cumm').replace(/\.$/, '').toLowerCase();
        const cleanName = n => String(n || '').replace(/\s*\([^)]*method[^)]*\)/ig, '').replace(/\b(serum|s\.|plasma|blood|level|levels|test|value|result)\b/ig, ' ').replace(/[^\w%+\- ]+/g, ' ').replace(/\s+/g, ' ').trim();
        let aliases = {};
        try { aliases = JSON.parse(localStorage.getItem('welcomingBaby_trendAlias') || '{}') || {}; } catch (e) { aliases = {}; }
        const saveAliases = () => { try { localStorage.setItem('welcomingBaby_trendAlias', JSON.stringify(aliases)); } catch (e) {} };
        // Which indicator a printed test name belongs to
        function classify(name, unit) {
          const raw = String(name || '');
          const u = normUnit(unit);
          const a = aliases[raw.toLowerCase()];
          if (a && BY[a]) return a;
          // the order matters: specific before general
          const order = ['hba1c', 'hba2', 'hbf', 'mchc', 'mch', 'ft4', 'ft3', 'tpo', 'ogtt1', 'ogtt2', 'ogtt0', 'tibc', 'tsat', 'ferritin', 'bilid'];
          const ids = order.concat(DEF.map(d => d[0]).filter(id => order.indexOf(id) < 0));
          for (const id of ids) {
            const d = BY[id];
            if (!d[4].test(raw) || (d[5] && d[5].test(raw))) continue;
            if (id === 'hb' && u === '%') return 'hba';           // HPLC "Hb A 97 %" is not the blood Hb level
            if ((id === 'neut' || id === 'lymph' || id === 'eos' || id === 'mono') && u && u !== '%') return id + '_abs';
            if (id === 'hba' && u && u !== '%') return 'hb';
            return id;
          }
          if (a) return a;
          const c = cleanName(raw).toLowerCase();
          return c ? 'x:' + c : '';
        }
        function meta(id) {
          if (BY[id]) return { label: BY[id][1], alias: BY[id][2], group: BY[id][3], base: BY[id][6] };
          if (/_abs$/.test(id)) { const b = BY[id.replace(/_abs$/, '')]; return { label: b[1] + ' (absolute)', alias: '', group: 'cbc', base: '' }; }
          return { label: '', alias: '', group: 'oth', base: '' };
        }
        // number from a printed value: "11.2", "1,50,000", "< 0.01", "11.2 L"
        function num(v) {
          const t = String(v == null ? '' : v).replace(/,/g, '').replace(/\s+/g, ' ');
          const m = t.match(/([<>≤≥]=?)?\s*(-?\d+(?:\.\d+)?)/);
          if (!m) return null;
          if (/\d\s*\/\s*\d/.test(t) && !/^\s*[\d.]+\s*$/.test(t)) return null; // "120/80" handled elsewhere
          return { v: parseFloat(m[2]), q: m[1] ? m[1].replace('=', '') : '' };
        }
        function convert(id, value, unit) {
          const d = BY[id.replace(/_abs$/, '')];
          const u = normUnit(unit);
          if (!d || /_abs$/.test(id)) return { v: value, unit: unit || '', ok: true, f: 1 };
          const base = normUnit(d[6]);
          if (!u || u === base || u.replace('µ', 'u') === base.replace('µ', 'u') || u.replace('mc', 'µ') === base) return { v: value, unit: d[6], ok: true, f: 1 };
          for (const [re, f] of d[7]) if (re.test(u)) return { v: typeof f === 'function' ? f(value) : value * f, unit: d[6], ok: true, f };
          // counts printed in plain units: 150000 /cumm -> 150 x10^3/µL
          if ((id === 'plt' || id === 'wbc') && /^(\/?(cumm|cmm|µl|ul|mm3)|cells\/(cumm|µl|ul))$/.test(u)) return { v: value / 1000, unit: d[6], ok: true, f: 0.001 };
          if (id === 'rbc' && /^(\/?(cumm|cmm|µl|ul|mm3))$/.test(u) && value > 1000) return { v: value / 1e6, unit: d[6], ok: true, f: 1e-6 };
          return { v: value, unit: unit, ok: false, f: 1 };
        }
        // Platelet and WBC counts without units: guess the scale from the size of the number
        function scaleGuess(id, v) {
          if (id === 'plt') { if (v > 5000) return v / 1000; if (v < 10) return v * 100; }
          if (id === 'wbc' && v > 500) return v / 1000;
          if (id === 'rbc' && v > 1000) return v / 1e6;
          return v;
        }
        function range(r, f) {
          const t = String(r || '').replace(/,/g, '').toLowerCase();
          if (!t) return null;
          const conv = x => typeof f === 'function' ? f(x) : x * f;
          let m = t.match(/(-?\d+(?:\.\d+)?)\s*(?:-|–|—|to)\s*(-?\d+(?:\.\d+)?)/);
          if (m) return { lo: conv(+m[1]), hi: conv(+m[2]) };
          m = t.match(/(?:<|≤|up\s*to|upto|less\s*than|below)\s*=?\s*(-?\d+(?:\.\d+)?)/);
          if (m) return { lo: null, hi: conv(+m[1]) };
          m = t.match(/(?:>|≥|more\s*than|above|greater\s*than)\s*=?\s*(-?\d+(?:\.\d+)?)/);
          if (m) return { lo: conv(+m[1]), hi: null };
          return null;
        }
        const labOf = r => (String(r.provider || '').trim() || 'Unknown lab').replace(/\s+/g, ' ').slice(0, 40);
        // Build every series from the read reports
        function build() {
          const series = {};
          const unmapped = new Set();
          state.reports.forEach(r => {
            if (!r.tests || !r.tests.length) return;
            r.tests.forEach(t => {
              let name = String(t.name || '').trim();
              if (!name) return;
              let vals = [[name, t.value, t.unit, t.range]];
              const bp = String(t.value || '').match(/^\s*(\d{2,3})\s*\/\s*(\d{2,3})\s*$/);
              if (bp && /\b(bp|blood\s*pressure)\b/i.test(name)) vals = [['Systolic', bp[1], 'mmHg', ''], ['Diastolic', bp[2], 'mmHg', '']];
              for (const [nm, val, un, rg] of vals) {
                const id = classify(nm, un);
                if (!id) continue;
                if (id.indexOf('x:') === 0) unmapped.add(nm);
                const n = num(val);
                let c = n ? convert(id, n.v, un) : null;
                let unitKey = '';
                if (c && !c.ok) unitKey = normUnit(un);
                if (c && !normUnit(un) && (id === 'plt' || id === 'wbc' || id === 'rbc')) c.v = scaleGuess(id, c.v);
                const key = id + (unitKey ? '|' + unitKey : '');
                const m = meta(id);
                const S = series[key] || (series[key] = { key, id, label: (m.label || nm) + (unitKey ? ` (${un})` : ''), alias: m.alias, group: m.group, unit: c ? (c.ok ? (m.base || c.unit || un || '') : un) : (un || ''), names: new Set(), pts: [], text: [] });
                S.names.add(nm);
                const rgv = c ? range(rg, c.ok ? c.f : 1) : null;
                let flag = '';
                if (c && rgv) flag = (rgv.lo != null && c.v < rgv.lo - 1e-9) ? 'low' : (rgv.hi != null && c.v > rgv.hi + 1e-9) ? 'high' : 'ok';
                else if (t.flag) flag = t.flag === 'abnormal' ? 'high' : t.flag;
                const p = { rid: r.id, date: r.date || '', lab: labOf(r), title: r.title, raw: String(val || ''), rawUnit: un || '', v: c ? +c.v.toFixed(4) : null, q: n ? n.q : '', lo: rgv ? rgv.lo : null, hi: rgv ? rgv.hi : null, range: rg || '', flag, name: nm };
                if (p.v == null) S.text.push(p); else S.pts.push(p);
              }
            });
          });
          const list = Object.values(series).filter(S => S.pts.length || S.text.length);
          list.forEach(S => {
            S.pts.sort((a, b) => (a.date || '9999').localeCompare(b.date || '9999'));
            // the same reading copied twice (same date and value) counts once
            const seen = new Set(); S.pts = S.pts.filter(p => { const k = p.date + '|' + p.v + '|' + p.lab; if (seen.has(k)) return false; seen.add(k); return true; });
            S.dated = S.pts.filter(p => p.date);
            S.labs = Array.from(new Set(S.pts.map(p => p.lab)));
            S.aliasNames = Array.from(S.names).slice(0, 4);
          });
          const gOrder = Object.keys(G);
          const dOrder = id => { const i = DEF.findIndex(d => d[0] === id.replace(/_abs$/, '')); return i < 0 ? 999 : i; };
          list.sort((a, b) => gOrder.indexOf(a.group) - gOrder.indexOf(b.group) || dOrder(a.id) - dOrder(b.id) || b.dated.length - a.dated.length || a.label.localeCompare(b.label));
          return { list, unmapped: Array.from(unmapped) };
        }
        // Ask Gemini once to place unusual test names (cached on the device)
        let mapping = false;
        async function smartMap(names) {
          const todo = names.filter(n => !(n.toLowerCase() in aliases)).slice(0, 80);
          if (!todo.length || mapping || !aiReady() || navigator.onLine === false) return false;
          mapping = true;
          try {
            const ids = DEF.map(d => `${d[0]} = ${d[1]}${d[2] ? ' (' + d[2] + ')' : ''}`).join('\n');
            const sys = 'You match lab test names printed by different labs to a fixed list of indicators. Labs word the same test differently, abbreviate it, or add the method or specimen. Only match when it is truly the same measurement (for example "HbA1c" is never "Haemoglobin", "Free T4" is never "T4 (total)", a percentage of haemoglobin variants from HPLC is never the haemoglobin level, urine tests never match blood tests). Return ONLY a JSON object mapping each input name exactly as given to an id from the list, or to "" if none fits.';
            const res = await geminiOnce([{ text: 'Indicators:\n' + ids + '\n\nTest names:\n' + JSON.stringify(todo) }], sys, true);
            const o = parseJsonLoose(res.text) || {};
            todo.forEach(n => { const v = typeof o[n] === 'string' ? o[n].trim() : ''; aliases[n.toLowerCase()] = BY[v] ? v : ''; });
            saveAliases();
            return true;
          } catch (e) { return false; } finally { mapping = false; }
        }
        return { build, smartMap, classify, convert, range, num, G, BY, normUnit };
      })();

      let trView = (function () { try { return localStorage.getItem('welcomingBaby_recView') === 'trends' ? 'trends' : 'archive'; } catch (e) { return 'archive'; } })();
      let trSel = (function () { try { const a = JSON.parse(localStorage.getItem('welcomingBaby_trendSel') || '[]'); return Array.isArray(a) ? a.filter(x => typeof x === 'string').slice(0, 30) : []; } catch (e) { return []; } })();
      let trQuery = '', trTables = new Set(), trCache = null, trCacheKey = '';
      const trSave = () => { try { localStorage.setItem('welcomingBaby_recView', trView); localStorage.setItem('welcomingBaby_trendSel', JSON.stringify(trSel)); } catch (e) {} };
      function trData() {
        const k = state.reports.length + '|' + state.reports.reduce((n, r) => n + (r.tests ? r.tests.length : 0), 0) + '|' + state.reports.map(r => r.id + r.date + (r.model || '') + (r.provider || '')).join('').length + '|' + JSON.stringify(localStorage.getItem('welcomingBaby_trendAlias') || '').length;
        if (k !== trCacheKey || !trCache) { trCache = Trends.build(); trCacheKey = k; }
        return trCache;
      }
      const LAB_SHAPES = ['circle', 'square', 'diamond', 'triangle'];
      function shapeSvg(shape, x, y, r, cls, extra) {
        if (shape === 'square') return `<rect class="${cls}" x="${(x - r * 0.9).toFixed(1)}" y="${(y - r * 0.9).toFixed(1)}" width="${(r * 1.8).toFixed(1)}" height="${(r * 1.8).toFixed(1)}" rx="1.5" ${extra || ''}/>`;
        if (shape === 'diamond') return `<path class="${cls}" d="M${x.toFixed(1)} ${(y - r * 1.2).toFixed(1)}L${(x + r * 1.2).toFixed(1)} ${y.toFixed(1)}L${x.toFixed(1)} ${(y + r * 1.2).toFixed(1)}L${(x - r * 1.2).toFixed(1)} ${y.toFixed(1)}Z" ${extra || ''}/>`;
        if (shape === 'triangle') return `<path class="${cls}" d="M${x.toFixed(1)} ${(y - r * 1.2).toFixed(1)}L${(x + r * 1.15).toFixed(1)} ${(y + r * 0.9).toFixed(1)}L${(x - r * 1.15).toFixed(1)} ${(y + r * 0.9).toFixed(1)}Z" ${extra || ''}/>`;
        return `<circle class="${cls}" cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="${r}" ${extra || ''}/>`;
      }
      const trRange = (p, S) => { const cv = Trends.normUnit(p.rawUnit) && Trends.normUnit(p.rawUnit) !== Trends.normUnit(S.unit); if (!cv || (p.lo == null && p.hi == null)) return p.range || ''; return (p.lo != null && p.hi != null ? fmtNum(p.lo) + '–' + fmtNum(p.hi) : p.lo != null ? '> ' + fmtNum(p.lo) : '< ' + fmtNum(p.hi)); };
      const fmtNum = v => { const a = Math.abs(v); return (a >= 100 ? Math.round(v) : a >= 10 ? +v.toFixed(1) : +v.toFixed(2)).toLocaleString('en-IN'); };
      function niceTicks(lo, hi, n) {
        const span = hi - lo || Math.abs(hi) || 1;
        const step0 = span / n, mag = Math.pow(10, Math.floor(Math.log10(step0))), e = step0 / mag;
        const step = (e >= 5 ? 10 : e >= 2 ? 5 : e >= 1 ? 2 : 1) * mag;
        const a = Math.floor(lo / step) * step, b = Math.ceil(hi / step) * step;
        const out = []; for (let v = a; v <= b + step / 2; v += step) out.push(+v.toFixed(10));
        return out;
      }
      function trChart(S) {
        const P = S.dated;
        const W = 340, H = 168, L = 38, R = 14, T = 14, B = 26;
        const t = d => { const p = parseYMD(d); return p ? p.t : 0; };
        const xs = P.map(p => t(p.date));
        let x0 = Math.min(...xs), x1 = Math.max(...xs);
        if (x1 - x0 < 864e5 * 20) { x0 -= 864e5 * 10; x1 += 864e5 * 10; }
        const last = P[P.length - 1];
        const band = last && (last.lo != null || last.hi != null) ? { lo: last.lo, hi: last.hi, lab: last.lab } : null;
        const dv = P.map(p => p.v);
        let y0 = Math.min(...dv), y1 = Math.max(...dv);
        const span0 = Math.max(y1 - y0, Math.abs(y1) * 0.15, 1e-6);
        if (band) { if (band.lo != null && band.lo < y0 && y0 - band.lo <= span0 * 1.2) y0 = band.lo; if (band.hi != null && band.hi > y1 && band.hi - y1 <= span0 * 1.2) y1 = band.hi; }
        const pad = (y1 - y0) * 0.12 || Math.abs(y1) * 0.1 || 1;
        y0 -= pad; y1 += pad;
        if (Math.min(...P.map(p => p.v)) >= 0 && y0 < 0) y0 = 0;
        const ticks = niceTicks(y0, y1, 3); y0 = ticks[0]; y1 = ticks[ticks.length - 1];
        const X = v => L + (W - L - R) * ((v - x0) / ((x1 - x0) || 1));
        const Y = v => T + (H - T - B) * (1 - (v - y0) / ((y1 - y0) || 1));
        const shapeOf = lab => LAB_SHAPES[Math.max(0, S.labs.indexOf(lab)) % 4];
        let svg = `<svg viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(S.label)}: ${P.length} readings from ${esc(fmtDay(P[0].date))} to ${esc(fmtDay(last.date))}, latest ${esc(fmtNum(last.v))} ${esc(S.unit)}">`;
        ticks.forEach(v => { const y = Y(v).toFixed(1); svg += `<line class="grid" x1="${L}" x2="${W - R}" y1="${y}" y2="${y}"/><text class="axis" x="${L - 6}" y="${(+y + 3.5).toFixed(1)}" text-anchor="end">${esc(fmtNum(v))}</text>`; });
        if (band) {
          const top = band.hi != null ? Y(Math.min(band.hi, y1)) : T, bot = band.lo != null ? Y(Math.max(band.lo, y0)) : H - B;
          if (bot > top) svg += `<rect class="band" x="${L}" y="${top.toFixed(1)}" width="${W - L - R}" height="${(bot - top).toFixed(1)}"/>`;
          if (band.hi != null && band.hi <= y1) svg += `<line class="band-edge" x1="${L}" x2="${W - R}" y1="${Y(band.hi).toFixed(1)}" y2="${Y(band.hi).toFixed(1)}"/>`;
          if (band.lo != null && band.lo >= y0) svg += `<line class="band-edge" x1="${L}" x2="${W - R}" y1="${Y(band.lo).toFixed(1)}" y2="${Y(band.lo).toFixed(1)}"/>`;
        }
        // x labels: first, last, and a middle one when there is room
        const xl = [P[0]]; if (P.length > 2) xl.push(P[Math.floor((P.length - 1) / 2)]); if (P.length > 1) xl.push(last);
        let lastX = -99;
        xl.forEach((p, i) => { const x = X(t(p.date)); if (x - lastX < 62 && i) return; lastX = x; const anchor = i === 0 && x < L + 30 ? 'start' : i === xl.length - 1 && x > W - R - 30 ? 'end' : 'middle'; svg += `<text class="axis" x="${x.toFixed(1)}" y="${H - 6}" text-anchor="${anchor}">${esc(fmtDay(p.date).replace(/ 20(\d\d)$/, " '$1"))}</text>`; });
        let len = 0;
        if (P.length > 1) {
          const d = P.map((p, i) => (i ? 'L' : 'M') + X(t(p.date)).toFixed(1) + ' ' + Y(p.v).toFixed(1)).join('');
          for (let i = 1; i < P.length; i++) len += Math.hypot(X(t(P[i].date)) - X(t(P[i - 1].date)), Y(P[i].v) - Y(P[i - 1].v));
          svg += `<path class="line" d="${d}" style="--len:${Math.ceil(len)}"/>`;
        }
        svg += `<line class="cross" x1="0" x2="0" y1="${T}" y2="${H - B}"/>`;
        P.forEach(p => { svg += shapeSvg(shapeOf(p.lab), X(t(p.date)), Y(p.v), 4.5, 'pt' + (p.flag === 'low' || p.flag === 'high' ? ' out' : '')); });
        svg += `<circle class="sel" r="8" cx="-20" cy="-20"/>`;
        svg += `</svg>`;
        const pts = P.map(p => ({ x: X(t(p.date)) / W, y: Y(p.v) / H, d: fmtDay(p.date), v: (p.q || '') + fmtNum(p.v), u: S.unit, lab: p.lab, f: p.flag, rg: trRange(p, S), raw: p.raw + (p.rawUnit ? ' ' + p.rawUnit : ''), conv: Trends.normUnit(p.rawUnit) && Trends.normUnit(p.rawUnit) !== Trends.normUnit(S.unit) }));
        return `<div class="tr-plot" data-pts='${esc(JSON.stringify(pts))}'>${svg}<div class="tr-tip" aria-hidden="true"></div></div>`;
      }
      function trCard(S) {
        const P = S.dated, last = S.pts[S.pts.length - 1], prev = P.length > 1 ? P[P.length - 2] : null;
        const st = last ? (last.flag === 'low' ? ['low', '↓ Low'] : last.flag === 'high' ? ['high', '↑ High'] : last.flag === 'ok' ? ['ok', '✓ In range'] : ['na', 'No range']) : ['na', ''];
        const delta = prev && last && last.date ? `${last.v >= prev.v ? '▲' : '▼'} ${fmtNum(Math.abs(last.v - prev.v))} since ${fmtDay(prev.date)}` : '';
        const ranges = new Set(S.pts.filter(p => p.lo != null || p.hi != null).map(p => `${p.lo}|${p.hi}`));
        const labs = S.labs.length;
        const converted = S.pts.some(p => Trends.normUnit(p.rawUnit) && Trends.normUnit(p.rawUnit) !== Trends.normUnit(S.unit));
        const notes = [];
        if (labs > 1) notes.push(`From ${labs} labs, matched by test name${converted ? ' and converted to one unit' : ''}.`);
        else if (converted) notes.push('Some readings were converted to one unit.');
        if (ranges.size > 1) notes.push('Each reading is judged by its own lab\'s range; the band is the latest lab\'s.');
        const undated = S.pts.length - P.length;
        if (undated) notes.push(`${undated} reading${undated > 1 ? 's' : ''} without a date ${undated > 1 ? 'are' : 'is'} in the table only.`);
        if (S.text.length) notes.push(`${S.text.length} result${S.text.length > 1 ? 's' : ''} in words (like "Negative") ${S.text.length > 1 ? 'are' : 'is'} in the table.`);
        const legend = (labs > 1 || P.some(p => p.lo != null || p.hi != null)) ? `<div class="tr-legend">${labs > 1 ? S.labs.map((lab, i) => `<span><svg viewBox="-6 -6 12 12" aria-hidden="true">${shapeSvg(LAB_SHAPES[i % 4], 0, 0, 4, 'pt', 'style="fill:var(--accent);stroke:none"')}</svg>${esc(lab)}</span>`).join('') : ''}${P.some(p => p.lo != null || p.hi != null) ? '<span><i class="lg-band" aria-hidden="true"></i>Normal range</span>' : ''}${P.some(p => p.flag === 'low' || p.flag === 'high') ? '<span><svg viewBox="-6 -6 12 12" aria-hidden="true"><circle r="4" style="fill:var(--red-text)"/></svg>Outside range</span>' : ''}</div>` : '';
        const open = trTables.has(S.key) || !P.length;
        const rows = S.pts.slice().reverse().concat(S.text);
        const table = `<table class="tr-table"><thead><tr><th>Date</th><th>Result</th><th>Lab range</th><th>Lab</th></tr></thead><tbody>${rows.map(p => `<tr><td>${esc(p.date ? fmtDay(p.date) : 'No date')}</td><td class="${p.flag === 'low' || p.flag === 'high' ? 'out' : ''}">${p.v != null ? esc((p.q || '') + fmtNum(p.v) + ' ' + S.unit) : esc(p.raw)}${p.flag === 'low' ? ' ↓' : p.flag === 'high' ? ' ↑' : ''}${p.v != null && Trends.normUnit(p.rawUnit) && Trends.normUnit(p.rawUnit) !== Trends.normUnit(S.unit) ? `<div class="src">printed ${esc(p.raw + ' ' + p.rawUnit)}</div>` : ''}</td><td>${esc(trRange(p, S) || '–')}</td><td><button data-act="repOpen" data-arg="${esc(p.rid)}">${esc(p.lab)}</button></td></tr>`).join('')}</tbody></table>`;
        return `<div class="tr-card" data-key="${esc(S.key)}">
          <div class="tr-top"><div><div class="tr-name">${esc(S.label)}</div><div class="tr-alias">${esc(trAlias(S))}</div></div>
            ${last ? `<div class="tr-now"><b>${esc((last.q || '') + fmtNum(last.v))}</b><small>${esc(S.unit)}</small>${delta ? `<span class="tr-delta">${esc(delta)}</span>` : ''}<span class="tr-stat ${st[0]}">${st[1]}</span></div>` : ''}</div>
          ${P.length >= 2 ? trChart(S) : P.length === 1 ? `<div class="tr-single">Only one reading so far (${esc(fmtDay(P[0].date))}). The line appears with the next report.</div>` : ''}
          ${P.length >= 2 ? legend : ''}
          ${notes.length ? `<div class="tr-note">${esc(notes.join(' '))}</div>` : ''}
          ${open ? table : ''}
          <div class="tr-foot">${P.length ? `<button class="btn btn-ghost" data-act="trTable" data-arg="${esc(S.key)}" aria-expanded="${open}">${open ? 'Hide values' : `Show all ${S.pts.length + S.text.length} values`}</button>` : '<span></span>'}<button class="btn btn-ghost" data-act="trAsk" data-arg="${esc(S.key)}">💬 Ask AI</button></div>
        </div>`;
      }
      function trAlias(S) {
        const seen = new Set([S.label.toLowerCase()]);
        const printed = S.aliasNames.filter(n => { const k = n.toLowerCase().replace(/[^a-z0-9]/g, ''); if (seen.has(k)) return false; seen.add(k); return true; });
        const lab = S.labs.length > 1 && printed.length > 1 ? 'Printed as ' + printed.slice(0, 3).join(', ') : '';
        return lab || S.alias || '';
      }
      const trChipName = S => { const l = S.label.replace(/ \(.*\)$/, '').replace(/^Haemoglobin$/, 'Hb'); return l.length > 12 && S.alias ? S.alias.split(/,\s*/)[0] : l; };
      function trChipsHtml(list) {
        list = list.slice().sort((a, b) => b.dated.length - a.dated.length || list.indexOf(a) - list.indexOf(b));
        const all = !trSel.length;
        return `<div class="h-scroll tr-chips" role="group" aria-label="Choose indicators">
          <button class="chip ${all ? 'active' : ''}" data-act="trPick" data-arg="" aria-pressed="${all}">All<span class="n">${list.length}</span></button>
          ${list.map(S => { const on = trSel.indexOf(S.key) >= 0; return `<button class="chip ${on ? 'active' : ''}" data-act="trPick" data-arg="${esc(S.key)}" aria-pressed="${on}">${esc(trChipName(S))}<span class="n">${S.pts.length + S.text.length}</span></button>`; }).join('')}
        </div>`;
      }
      function trListHtml() {
        const { list } = trData();
        const q = trQuery.trim().toLowerCase();
        let shown = trSel.length ? list.filter(S => trSel.indexOf(S.key) >= 0) : list;
        if (q) shown = list.filter(S => [S.label, S.alias, S.id].concat(S.aliasNames).join(' ').toLowerCase().indexOf(q) >= 0 || (q === 'hb' && S.id === 'hb') || (q === 'sugar' && S.group === 'sug') || (q === 'thyroid' && S.group === 'thy'));
        if (!shown.length) return `<div class="tr-empty"><b>🔎</b>No indicator matches “${esc(trQuery)}”. Try Hb, TSH, T3, T4, sugar or thyroid.</div>`;
        let html = '', g = '';
        shown.forEach(S => { if (S.group !== g) { g = S.group; html += `<div class="tr-group">${esc(Trends.G[g] || 'Other')}</div>`; } html += trCard(S); });
        return html;
      }
      function viewTrends() {
        const { list, unmapped } = trData();
        const read = state.reports.filter(r => r.tests && r.tests.length).length;
        const pend = Reader.count();
        if (unmapped.length && aiReady()) Trends.smartMap(unmapped).then(ch => { if (ch && trView === 'trends' && state.tab === 'records') { trCache = null; renderView(); } });
        if (!list.length) return `<div class="card"><div class="tr-empty"><b>📈</b>No test values yet.<br>Once Gemini reads your lab reports, each test (Hb, TSH, T3, T4, sugar…) gets its own trend line here.${pend ? `<br><br>${pend} document${pend > 1 ? 's are' : ' is'} still being read.` : ''}</div></div>`;
        return `<div class="card stack">
            <div class="tr-head"><div class="sec-title">📈 Health trends</div><div class="sec-sub">${list.length} indicator${list.length > 1 ? 's' : ''} from ${read} report${read > 1 ? 's' : ''}. Tap a point to see the reading.${pend ? ` ${pend} more document${pend > 1 ? 's' : ''} still being read.` : ''}</div></div>
            <div class="tr-find"><input class="input" type="search" data-input="trSearch" value="${esc(trQuery)}" maxlength="40" placeholder="🔍 Find a test: Hb, TSH, T3, T4…" aria-label="Find a test" enterkeyhint="search" autocomplete="off" /></div>
            <div id="trChips">${trChipsHtml(list)}</div>
          </div>
          <div id="trList" class="stack">${trListHtml()}</div>
          <div class="src" style="text-align:center">Values are copied from your reports by AI and can be misread. Ranges come from each lab. Check the original and talk to your doctor.</div>`;
      }
      function renderTrList() { const el = $('trList'); if (el) el.innerHTML = trListHtml(); const c = $('trChips'); if (c) c.innerHTML = trChipsHtml(trData().list); }
      document.addEventListener('input', e => {
        const el = e.target.closest('[data-input="trSearch"]');
        if (!el) return;
        trQuery = el.value.slice(0, 40);
        renderTrList();
      });
      // Crosshair + tooltip: nearest reading to the finger or pointer
      (function () {
        let active = null;
        function show(plot, clientX) {
          let pts; try { pts = JSON.parse(plot.dataset.pts || '[]'); } catch (e) { pts = []; }
          if (!pts.length) return;
          const box = plot.getBoundingClientRect();
          const fx = (clientX - box.left) / box.width;
          let best = pts[0]; pts.forEach(p => { if (Math.abs(p.x - fx) < Math.abs(best.x - fx)) best = p; });
          const svg = plot.querySelector('svg'), vb = svg.viewBox.baseVal;
          const cx = best.x * vb.width, cy = best.y * vb.height;
          const cr = plot.querySelector('.cross'); if (cr) { cr.setAttribute('x1', cx); cr.setAttribute('x2', cx); }
          const sel = plot.querySelector('.sel'); if (sel) { sel.setAttribute('cx', cx); sel.setAttribute('cy', cy); }
          const tip = plot.querySelector('.tr-tip');
          tip.innerHTML = `<div class="tt-s">${esc(best.d)}</div><b>${esc(best.v)}</b> ${esc(best.u)}${best.f === 'low' ? ' · ↓ Low' : best.f === 'high' ? ' · ↑ High' : best.f === 'ok' ? ' · in range' : ''}<div class="tt-s">${esc(best.lab)}${best.rg ? ' · range ' + esc(best.rg) : ''}</div>${best.conv ? `<div class="tt-s">printed ${esc(best.raw)}</div>` : ''}`;
          const w = box.width, h = box.height, tw = tip.offsetWidth || 150, th = tip.offsetHeight || 70;
          const px = best.x * w, py = best.y * h;
          let left = best.x > 0.5 ? px - tw - 14 : px + 14;
          left = Math.max(0, Math.min(w - tw, left));
          tip.style.left = left + 'px';
          tip.style.top = Math.max(-8, Math.min(h - th - 20, py - th / 2)) + 'px';
          plot.classList.add('hover'); active = plot;
        }
        const hide = () => { if (active) active.classList.remove('hover'); active = null; };
        document.addEventListener('pointermove', e => { const plot = e.target.closest && e.target.closest('.tr-plot'); if (plot) show(plot, e.clientX); else if (active && e.pointerType === 'mouse') hide(); });
        document.addEventListener('pointerdown', e => { const plot = e.target.closest && e.target.closest('.tr-plot'); if (plot) show(plot, e.clientX); else hide(); });
        document.addEventListener('scroll', hide, { passive: true });
      })();
"""
anchor = "      function viewRecords() {"
rep(anchor, JS + anchor)

rep("""      function viewRecords() {
        return `<div id="reportsSec">` + viewReports() + `</div>`;
      }""",
"""      function viewRecords() {
        const hasTests = state.reports.some(r => r.tests && r.tests.length);
        const sw = state.reports.length ? `<div class="seg seg-full rec-switch" role="tablist" aria-label="Records view">
            <button class="seg-btn ${trView !== 'trends' ? 'active' : ''}" role="tab" aria-selected="${trView !== 'trends'}" data-act="recView" data-arg="archive">🗂️ Archive</button>
            <button class="seg-btn ${trView === 'trends' ? 'active' : ''}" role="tab" aria-selected="${trView === 'trends'}" data-act="recView" data-arg="trends">📈 Trends${hasTests ? '' : ''}</button>
          </div>` : '';
        return `<div id="reportsSec" class="stack">` + sw + (trView === 'trends' && state.reports.length ? `<div class="rep-wrap stack">${viewTrends()}</div>` : viewReports()) + `</div>`;
      }""")

rep("""        async repReadNow(id) {""",
"""        recView(v) { trView = v === 'trends' ? 'trends' : 'archive'; trSave(); renderView(); scrollTopNow(); },
        trPick(k) {
          k = String(k || '');
          if (!k) trSel = [];
          else { const i = trSel.indexOf(k); if (i >= 0) trSel.splice(i, 1); else trSel.push(k); }
          trQuery = ''; const inp = document.querySelector('[data-input="trSearch"]'); if (inp) inp.value = '';
          trSave(); renderTrList();
        },
        trTable(k) { k = String(k || ''); if (trTables.has(k)) trTables.delete(k); else trTables.add(k); renderTrList(); },
        trAsk(k) {
          const S = trData().list.find(x => x.key === k); if (!S) return;
          state.tab = 'ai'; state.aiView = 'chat'; save(); rerender(); scrollTopNow();
          const inp = $('aiInp');
          if (inp) { inp.value = `How has my ${S.label} changed across my reports, and is there anything to ask the doctor?`; inp.focus({ preventScroll: true }); }
        },
        async repReadNow(id) {""")

# Ask AI gets the same cross-lab matched series for the indicator asked about
rep("""        const facts = aiFactsNext || [];""",
"""        const facts = aiFactsNext || [];
        let trendBlock = '';
        try {
          const ql = question.toLowerCase();
          const hits = trData().list.filter(S => S.dated.length && [S.label].concat(String(S.alias || '').split(/,\\s*/), S.aliasNames).some(n => { const w = String(n || '').toLowerCase().replace(/\\s*\\(.*\\)$/, '').trim(); return w.length >= 2 && new RegExp('(^|[^a-z0-9])' + w.replace(/[.*+?^${}()|[\\]\\\\]/g, '\\\\$&') + '([^a-z0-9]|$)').test(ql); })).slice(0, 4);
          if (hits.length) trendBlock = '\\n\\nTRENDS matched across labs by the app (one unit per indicator; each reading judged by its own lab range):\\n' + hits.map(S => `${S.label} (${S.unit}): ` + S.dated.map(p => `${p.date} ${p.q || ''}${p.v}${p.flag && p.flag !== 'ok' ? ' ' + p.flag : ''} [${p.lab}${p.lo != null || p.hi != null ? ', ref ' + (p.lo != null && p.hi != null ? fmtNum(p.lo) + '-' + fmtNum(p.hi) : p.lo != null ? '>' + fmtNum(p.lo) : '<' + fmtNum(p.hi)) : p.range ? ', ref ' + p.range : ''}]`).join('; ')).join('\\n');
        } catch (e) {}""")
rep("""systemInstruction: { parts: [{ text: sysFull + factBlock + (arch""", """systemInstruction: { parts: [{ text: sysFull + factBlock + trendBlock + (arch""")

open(p, 'w', encoding='utf-8').write(s)
print('patched trends')
