'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

const root = path.resolve(__dirname, '../..');
const docs = path.join(root, 'docs');

const RESTORED = [
  ['/learn/sequences/cissp/', 'docs/learn/sequences/cissp/index.html', 'CISSP'],
  ['/learn/sequences/security-plus-cysa/', 'docs/learn/sequences/security-plus-cysa/index.html', 'Security+'],
  ['/learn/deep-work/', 'docs/learn/deep-work/index.html', 'Deep Work'],
  ['/learn/study-protocol/', 'docs/learn/study-protocol/index.html', 'Study Protocol'],
];

test('restored study-guide pages exist and are not worker-redirected away', () => {
  const worker = fs.readFileSync(path.join(docs, '_worker.js'), 'utf8');
  const bundle = fs.readFileSync(path.join(docs, '_worker.bundle.js'), 'utf8');
  const redirects = fs.readFileSync(path.join(docs, '_redirects'), 'utf8');
  for (const [url, rel, needle] of RESTORED) {
    const file = path.join(root, rel);
    assert.equal(fs.existsSync(file), true, rel + ' should exist');
    const html = fs.readFileSync(file, 'utf8');
    assert.match(html, new RegExp(needle.replace('+', '\\+')));
    const key = url.replace(/\/$/, '');
    assert.equal(worker.includes('"' + key + '":'), false, '_worker.js still redirects ' + key);
    assert.equal(bundle.includes('"' + key + '":'), false, '_worker.bundle.js still redirects ' + key);
    const redirectRule = new RegExp('^' + key.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + '/?\\s', 'm');
    assert.equal(redirectRule.test(redirects), false, '_redirects still redirects ' + key);
  }
});

test('docs HTML internal links resolve to a file or a _redirects target', async () => {
  const mod = await import(pathToFileURL(path.join(root, 'scripts/check-docs-links.mjs')).href);
  const report = mod.checkDocsLinks();
  assert.equal(report.pages > 0, true);
  assert.equal(report.checked > 0, true);
  assert.deepEqual(
    report.broken,
    [],
    report.broken.map((item) => item.page + ' -> ' + item.href).join('\n'),
  );
});

test('learner links no longer point at the withdrawn evidence note', () => {
  const pages = [
    'docs/founders/index.html',
    'docs/evidence/resume/index.html',
    'docs/prep/drills/index.html',
    'docs/work/lps-enrollment-analysis/index.html',
    'docs/assets/search-index.json',
    'docs/sitemap.xml',
  ];
  for (const rel of pages) {
    const text = fs.readFileSync(path.join(root, rel), 'utf8');
    assert.equal(text.includes('/evidence/withdrawn-note/'), false, rel + ' still links to the removed note');
  }
  const lps = fs.readFileSync(path.join(docs, 'work/lps-enrollment-analysis/index.html'), 'utf8');
  assert.equal(lps.includes('offer letter'), false, 'LPS page still mentions an offer letter');
  assert.equal(lps.includes('Evidence &amp; offer letter'), false);
  assert.equal(fs.existsSync(path.join(docs, 'evidence/withdrawn-note/index.html')), false);
  assert.equal(fs.existsSync(path.join(docs, 'work/lps-enrollment-analysis/index.html')), true);
});
