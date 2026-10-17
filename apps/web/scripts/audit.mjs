import { spawnSync } from 'node:child_process';

// Use npm's own executable path: works in both Windows and Linux npm scripts.
const result = spawnSync(
  process.execPath,
  [process.env.npm_execpath, 'audit', '--json'],
  {
    encoding: 'utf8',
    timeout: 120_000,
  },
);
if (result.error || ![0, 1].includes(result.status)) {
  throw new Error(
    `Dependency audit did not complete: ${result.error || result.stderr}`,
  );
}
const report = JSON.parse(result.stdout);
if (
  report.error ||
  report.auditReportVersion !== 2 ||
  !report.vulnerabilities
) {
  throw new Error('Dependency audit returned an invalid report.');
}

// No patched braces version exists. Only build-time globbing of repository files
// uses it; no Node packages ship in Nginx. Revisit by this date, or sooner if fixed.
const exception = {
  url: 'https://github.com/advisories/GHSA-vfj7-8cjw-p6xm',
  package: 'braces',
  expires: '2026-11-16',
};
const advisories = new Map();
for (const vulnerability of Object.values(report.vulnerabilities)) {
  for (const via of vulnerability.via) {
    if (typeof via === 'object') advisories.set(via.url, via);
  }
}
let failures = 0;
for (const advisory of advisories.values()) {
  const excepted =
    advisory.url === exception.url &&
    advisory.name === exception.package &&
    new Date() < new Date(`${exception.expires}T00:00:00Z`);
  console.log(
    `${advisory.severity}: ${advisory.name} - ${advisory.url}${excepted ? ` (build-only exception until ${exception.expires})` : ''}`,
  );
  if (['high', 'critical'].includes(advisory.severity) && !excepted) failures++;
}
if (failures)
  throw new Error(`${failures} high/critical advisories require review.`);
console.log(
  `Dependency audit complete: ${advisories.size} advisories, ${failures} unexcepted high/critical.`,
);
