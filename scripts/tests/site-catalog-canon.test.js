'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

const root = path.resolve(__dirname, '../..');

async function loadChecker() {
  return import(pathToFileURL(path.join(root, 'scripts/check-docs-catalog-canon.mjs')).href);
}

test('docs HTML and learner indexes do not advertise retired catalog totals', async () => {
  const { checkDocsCatalogCanon } = await loadChecker();
  const report = checkDocsCatalogCanon();
  assert.equal(report.files > 0, true);
  assert.deepEqual(
    report.stale,
    [],
    report.stale.map((item) => item.file + ' ' + item.pattern).join('\n'),
  );
});

test('university social cards use the 685/37/722 canon', async () => {
  const { checkDocsCatalogCanon } = await loadChecker();
  const report = checkDocsCatalogCanon();
  assert.equal(report.universitySocialPages, 10);
  assert.deepEqual(
    report.social,
    [],
    report.social.map((item) => item.file + ' ' + item.field).join('\n'),
  );

  const home = fs.readFileSync(path.join(root, 'docs/index.html'), 'utf8');
  assert.match(home, /685 programs and 37 courses — 722 offerings/);
});
