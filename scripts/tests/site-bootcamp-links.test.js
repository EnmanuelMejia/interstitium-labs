'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const root = path.resolve(__dirname, '../..');
const docs = path.join(root, 'docs');

const RETIRED_BOOTCAMP_PATHS = [
  '/bootcamps/tl-infra-assessment-prep/',
  '/bootcamps/tl-interview/',
  '/bootcamps/threatlocker-assessment-prep/',
];

const COURSE_DESTINATIONS = {
  'il-24-threatlocker-assessment-prep-cbt': {
    json: 'docs/university/data/courses/il-24-threatlocker-assessment-prep-cbt.json',
    hours: 70,
    mockMinutes: 120,
    modules: 16,
  },
  'il-27-it-infrastructure-specialist-threatlocker-mastery': {
    json: 'docs/university/data/courses/il-27-it-infrastructure-specialist-threatlocker-mastery.json',
    hours: 252,
    mockMinutes: 480,
    modules: 56,
  },
};

function read(rel) {
  return fs.readFileSync(path.join(root, rel), 'utf8');
}

test('retired standalone bootcamp pages are absent from this tree', () => {
  for (const rel of [
    'docs/bootcamps/tl-infra-assessment-prep/index.html',
    'docs/bootcamps/tl-interview/index.html',
    'docs/bootcamps/threatlocker-assessment-prep/index.html',
  ]) {
    assert.equal(fs.existsSync(path.join(root, rel)), false, rel + ' should not exist');
  }
});

test('featured interview-prep links resolve to university courses that exist', () => {
  const pages = [
    'docs/index.html',
    'docs/bootcamp-catalog/index.html',
    'docs/university/index.html',
    'docs/assets/il-unified-nav.html',
    'docs/assets/il-search.js',
    'docs/assets/search-index.json',
  ];
  for (const rel of pages) {
    const text = read(rel);
    for (const retired of RETIRED_BOOTCAMP_PATHS) {
      assert.equal(text.includes(retired), false, rel + ' still links to ' + retired);
    }
    assert.equal(
      text.includes('learn.interstitiumlabs.dev/bootcamps/'),
      false,
      rel + ' still sends learners to the learn subdomain bootcamp path',
    );
  }

  const home = read('docs/index.html');
  assert.match(home, /\/university\/course\?course=il-24-threatlocker-assessment-prep-cbt/);
  assert.match(home, /\/university\/course\?course=il-27-it-infrastructure-specialist-threatlocker-mastery/);
  assert.equal(home.includes('117 scored scenarios'), false);
  assert.equal(home.includes('23 domains, 95 lessons'), false);
  assert.equal(home.includes('3-hour timed mock'), false);

  const catalog = read('docs/bootcamp-catalog/index.html');
  assert.match(catalog, /\/university\/course\?course=il-24-threatlocker-assessment-prep-cbt/);
  assert.match(catalog, /\/university\/course\?course=il-27-it-infrastructure-specialist-threatlocker-mastery/);
  assert.equal(catalog.includes('68 interactive'), false);
  assert.equal(catalog.includes('2,444'), false);
  assert.equal(catalog.includes('23 domains · 95 lessons'), false);

  assert.equal(fs.existsSync(path.join(docs, 'university/course.html')), true);
  for (const [slug, meta] of Object.entries(COURSE_DESTINATIONS)) {
    const course = JSON.parse(read(meta.json));
    assert.equal(course.courseId, slug);
    assert.equal(course.hours, meta.hours);
    assert.equal(course.mockMinutes, meta.mockMinutes);
    assert.equal(course.modules.length, meta.modules);
  }
});

test('worker and _redirects send retired bootcamp URLs to the matching courses', () => {
  const worker = read('docs/_worker.js');
  const bundle = read('docs/_worker.bundle.js');
  const redirects = read('docs/_redirects');
  const expected = [
    ['/bootcamps/threatlocker-assessment-prep', 'il-24-threatlocker-assessment-prep-cbt'],
    ['/bootcamps/tl-interview', 'il-24-threatlocker-assessment-prep-cbt'],
    ['/bootcamps/tl-infra-assessment-prep', 'il-27-it-infrastructure-specialist-threatlocker-mastery'],
  ];
  for (const [from, slug] of expected) {
    const dest = '/university/course?course=' + slug;
    assert.equal(worker.includes('"' + from + '": "' + dest + '"'), true, '_worker.js missing ' + from);
    assert.equal(bundle.includes('"' + from + '": "' + dest + '"'), true, '_worker.bundle.js missing ' + from);
    assert.equal(redirects.includes(from), true, '_redirects missing ' + from);
    assert.equal(redirects.includes(dest), true, '_redirects missing ' + dest);
  }
});
