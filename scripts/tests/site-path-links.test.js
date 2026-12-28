'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');

const root = path.resolve(__dirname, '../..');
const docs = path.join(root, 'docs');

const PATH_DESTINATIONS = {
  'adaptive-foundations': '/topics/om/',
  'adaptive-ops-math': '/topics/math/',
  'aws-cloud-ops': '/topics/cloud-devops/',
  'aws-cloud-practitioner-plus': '/topics/cloud-devops/',
  'data-analyst-to-ml': '/topics/data-eng/',
  'data-science-certs': '/topics/data-eng/',
  'devops-zero-to-hire': '/topics/cloud-devops/',
  'devsecops-mastery': '/topics/cybersecurity/',
  'enochian-programming': '/topics/esoteric/',
  'fde-training': '/topics/cybersecurity/',
  frontier: '/topics/',
  'fullstack-desk': '/topics/web-dev/',
  'iac-terraform-gitops': '/topics/cloud-devops/',
  'k8s-cka-exceed': '/topics/cloud-devops/',
  'kubernetes-sre': '/topics/cloud-devops/',
  'linux-lf-essentials': '/topics/linux-systems/',
  'linux-rhcsa-spine': '/topics/linux-systems/',
  'nvidia-ai': '/topics/ai-ml/',
  'platform-sre': '/topics/cloud-devops/',
  'python-systems': '/topics/programming/',
  roles: '/topics/',
  'secops-blue-team': '/topics/cybersecurity/',
  'vendor-map': '/topics/',
};

const LEARNER_PAGES = [
  'docs/paths/index.html',
  'docs/start/index.html',
  'docs/prep/index.html',
  'docs/prep/devops/index.html',
  'docs/prep/math/index.html',
  'docs/prep/drills/index.html',
  'docs/prep/drills/fullstack-desk/index.html',
  'docs/prep/drills/desk-interview/index.html',
  'docs/topics/cloud-devops/index.html',
  'docs/topics/cybersecurity/index.html',
  'docs/topics/ai-ml/index.html',
  'docs/about/index.html',
  'docs/founders/index.html',
  'docs/assets/il-paths.js',
  'docs/assets/noah-ai.js',
  'docs/assets/search-index.json',
  'docs/assets/noah-knowledge.json',
  'docs/progress/index.html',
];

function read(rel) {
  return fs.readFileSync(path.join(root, rel), 'utf8');
}

function topicFile(dest) {
  if (dest === '/topics/') return path.join(docs, 'topics/index.html');
  return path.join(docs, dest.replace(/^\//, ''), 'index.html');
}

test('retired path detail pages are absent and topic destinations exist', () => {
  assert.equal(fs.existsSync(path.join(docs, 'paths/index.html')), true);
  for (const [slug, dest] of Object.entries(PATH_DESTINATIONS)) {
    assert.equal(
      fs.existsSync(path.join(docs, 'paths', slug, 'index.html')),
      false,
      'docs/paths/' + slug + '/index.html should not exist',
    );
    assert.equal(fs.existsSync(topicFile(dest)), true, dest + ' should exist');
  }
  assert.equal(fs.existsSync(path.join(docs, 'paths/nvidia-ai/quest.html')), false);
});

test('learner-facing pages no longer link to retired /paths/<slug>/ URLs', () => {
  const retired = Object.keys(PATH_DESTINATIONS).map((slug) => '/paths/' + slug);
  for (const rel of LEARNER_PAGES) {
    const text = read(rel);
    for (const href of retired) {
      assert.equal(text.includes(href), false, rel + ' still links to ' + href);
    }
    assert.equal(text.includes('/paths/nvidia-ai/quest.html'), false, rel + ' still links to the retired NVIDIA quest page');
  }

  const hub = read('docs/paths/index.html');
  assert.match(hub, /href="\/topics\/cloud-devops\/"/);
  assert.match(hub, /href="\/topics\/cybersecurity\/"/);
  assert.match(hub, /href="\/topics\/web-dev\/"/);
  assert.match(hub, /rel="canonical" href="https:\/\/interstitiumlabs.dev\/paths\/"/);

  const pathsJs = read('docs/assets/il-paths.js');
  assert.equal(pathsJs.includes("'/paths/' +"), false);
  assert.match(pathsJs, /pathHref\(p\.id\)/);
  assert.match(pathsJs, /"devops-zero-to-hire": "\/topics\/cloud-devops\/"/);

  const noah = read('docs/assets/noah-ai.js');
  assert.match(noah, /\[DevOps Zero to Hire\]\(\/topics\/cloud-devops\/\)/);
});

test('worker and _redirects send retired path URLs to the matching topic hubs', () => {
  const worker = read('docs/_worker.js');
  const bundle = read('docs/_worker.bundle.js');
  const redirects = read('docs/_redirects');
  for (const [slug, dest] of Object.entries(PATH_DESTINATIONS)) {
    const from = '/paths/' + slug;
    assert.equal(worker.includes('"' + from + '": "' + dest + '"'), true, '_worker.js missing ' + from);
    assert.equal(bundle.includes('"' + from + '": "' + dest + '"'), true, '_worker.bundle.js missing ' + from);
    assert.equal(redirects.includes(from), true, '_redirects missing ' + from);
    assert.equal(redirects.includes(dest), true, '_redirects missing ' + dest);
  }
  assert.equal(worker.includes('"/paths/nvidia-ai/quest.html": "/topics/ai-ml/"'), true);
  assert.equal(bundle.includes('"/paths/nvidia-ai/quest.html": "/topics/ai-ml/"'), true);
  assert.equal(redirects.includes('/paths/nvidia-ai/quest.html'), true);
});

test('search index and sitemap no longer advertise retired path detail URLs', () => {
  const index = JSON.parse(read('docs/assets/search-index.json'));
  const sitemap = read('docs/sitemap.xml');
  assert.equal(sitemap.includes('https://interstitiumlabs.dev/paths/</loc>'), true);
  for (const slug of Object.keys(PATH_DESTINATIONS)) {
    const retired = '/paths/' + slug + '/';
    assert.equal(
      index.items.some((item) => item.u === retired),
      false,
      'search-index still lists ' + retired,
    );
    assert.equal(sitemap.includes('https://interstitiumlabs.dev' + retired), false, 'sitemap still lists ' + retired);
  }
  assert.equal(
    index.items.some((item) => item.u === '/paths/nvidia-ai/quest.html'),
    false,
  );
  const devops = index.items.find((item) => item.t === 'DevOps Zero → Hire');
  assert.equal(devops && devops.u, '/topics/cloud-devops/');
});
