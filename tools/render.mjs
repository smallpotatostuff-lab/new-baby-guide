import { chromium } from '/opt/node22/lib/node_modules/playwright/index.mjs';
import fs from 'fs';
const svg = fs.readFileSync('/root/icon/baby.svg', 'utf8');
const b = await chromium.launch(); const p = await b.newPage({ viewport: { width: 1024, height: 1024 } });
// variants: full (any), maskable (baby scaled into safe zone), foreground (transparent bg, safe zone)
const variants = {
  full: svg.replace('translate(512 548)', 'translate(512 560) scale(1.08)'),
  maskable: svg.replace('translate(512 548)', 'translate(512 560) scale(0.80)'),
  foreground: svg.replace('<rect id="bgrect" width="1024" height="1024" fill="url(#bg)"/>', '').replace('translate(512 548)', 'translate(512 545) scale(0.64)'),
};
for (const [k, v] of Object.entries(variants)) {
  await p.setContent(`<html><body style="margin:0;background:transparent">${v}</body></html>`);
  await p.locator('svg').screenshot({ path: `/root/icon/${k}-1024.png`, omitBackground: true });
}
await b.close(); console.log('ok');
