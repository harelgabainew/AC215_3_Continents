import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';
import { readFileSync, writeFileSync } from 'node:fs';
const root = fileURLToPath(new URL('../../../../../', import.meta.url));
const output = fileURLToPath(new URL('./', import.meta.url));
const read = path => JSON.parse(readFileSync(resolve(root, path), 'utf8'));
const data = {
  claim: read('docs/milestones/ms4/evidence/phase1-2026-11-30/live-claim-response.json'),
  partial: read('tests/fixtures/jev/responses.json')['ARG-019'],
  job: read('docs/milestones/ms4/evidence/discussion-live-integration-2026-11-21/browser-live-final-synth001-corrected/latest-job.json'),
  snapshots: {}, captures: {},
};
for (const screen of ['claim', 'partial', 'discussion', 'perspectives']) {
  const snapshot = JSON.parse(readFileSync(resolve(output, `captures/${screen}.json`), 'utf8'));
  if (!data.css) data.css = snapshot.css.replace(/url\("\/fonts\/([^"/]+)"\)/g, (_, name) =>
    `url("data:font/woff2;base64,${readFileSync(resolve(root, 'apps/web/public/fonts', name)).toString('base64')}")`);
  data.snapshots[screen] = { html: snapshot.html, bodyClass: snapshot.bodyClass };
  for (const device of ['desktop', 'mobile']) {
    data.captures[`${screen}-${device}`] = 'data:image/png;base64,' + readFileSync(resolve(output,
      `../phase2-review-2026-11-30/captures/before-${screen}-${device}.png`)).toString('base64');
  }
}
const claimPerspectives = JSON.parse(readFileSync(resolve(output, 'captures/claim-perspectives.json'), 'utf8'));
data.snapshots['claim-perspectives'] = { html: claimPerspectives.html, bodyClass: claimPerspectives.bodyClass };
for (const device of ['desktop', 'mobile']) data.captures[`claim-perspectives-${device}`] = 'data:image/png;base64,' +
  readFileSync(resolve(output, 'captures/before-claim-perspectives-desktop.png')).toString('base64');
const template = readFileSync(resolve(output, 'preview-template.html'), 'utf8');
const script = readFileSync(resolve(output, 'preview.js'), 'utf8');
const font = readFileSync(resolve(root, 'apps/web/public/fonts/geist-98bbbccb.woff2')).toString('base64');
const license = readFileSync(resolve(root, 'apps/web/public/fonts/OFL-geist.txt'), 'utf8').replaceAll('--', '—');
const html = template.replace('/*FONT_DATA*/', font)
  .replace('/*EMBEDDED_DATA*/', JSON.stringify(data).replaceAll('<', '\\u003c'))
  .replace('/*PREVIEW_SCRIPT*/', script).replace('FONT_LICENSE', license);
writeFileSync(resolve(output, 'phase2-review.html'), html);
console.log(`Built revised self-contained preview (${(Buffer.byteLength(html) / 1024 / 1024).toFixed(2)} MB). Production app unchanged.`);
