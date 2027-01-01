#!/usr/bin/env node
/**
 * Fail when learner-facing docs still advertise retired catalog totals.
 *
 * Canon: 685 programs and 37 courses — 722 offerings.
 *
 * Usage:
 *   node scripts/check-docs-catalog-canon.mjs
 *   node scripts/check-docs-catalog-canon.mjs --json
 */
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = fileURLToPath(new URL('..', import.meta.url));
const DOCS = join(ROOT, 'docs');

export const STALE_CATALOG_PATTERNS = [
  { id: '134-learning-paths', re: /134 learning paths/i },
  { id: '134-paths', re: /\b134 paths\b/i },
  { id: '646-modules', re: /646 modules/i },
  { id: '93-courses', re: /\b93 courses\b/i },
  { id: '164-learning-paths', re: /164 learning paths/i },
  { id: '257-total', re: /\b257 total\b/i },
  { id: '86-courses', re: /\b86 courses\b/i },
];

const UNIVERSITY_SOCIAL_PAGES = [
  'university/index.html',
  'university/about.html',
  'university/academy.html',
  'university/assess.html',
  'university/courses.html',
  'university/enroll.html',
  'university/honesty.html',
  'university/learn.html',
  'university/path.html',
  'university/paths.html',
];

const CANON_OG =
  'A knowledge operating system. 685 programs and 37 courses — 722 offerings. Adaptive mastery. A plant, not a video LMS.';
const CANON_TWITTER =
  '685 programs and 37 courses — 722 offerings. Structured sittings, adaptive math, Socratic AI tutor.';

function walkHtml(dir, out = []) {
  for (const name of readdirSync(dir)) {
    const full = join(dir, name);
    const st = statSync(full);
    if (st.isDirectory()) walkHtml(full, out);
    else if (name.endsWith('.html')) out.push(full);
  }
  return out;
}

function extraLearnerFiles() {
  return [
    join(DOCS, 'assets/search-index.json'),
    join(DOCS, 'sitemap.xml'),
    join(ROOT, 'README.md'),
  ].filter((file) => {
    try {
      return statSync(file).isFile();
    } catch {
      return false;
    }
  });
}

export function checkDocsCatalogCanon() {
  const files = [...walkHtml(DOCS), ...extraLearnerFiles()];
  const stale = [];

  for (const file of files) {
    const text = readFileSync(file, 'utf8');
    const rel = relative(ROOT, file).split(sep).join('/');
    for (const pattern of STALE_CATALOG_PATTERNS) {
      if (pattern.re.test(text)) {
        stale.push({ file: rel, pattern: pattern.id });
      }
    }
  }

  const social = [];
  for (const rel of UNIVERSITY_SOCIAL_PAGES) {
    const text = readFileSync(join(DOCS, rel), 'utf8');
    const og = text.match(/property="og:description" content="([^"]*)"/);
    const twitter = text.match(/name="twitter:description" content="([^"]*)"/);
    if (!og || og[1] !== CANON_OG) {
      social.push({ file: 'docs/' + rel, field: 'og:description', value: og ? og[1] : null });
    }
    if (!twitter || twitter[1] !== CANON_TWITTER) {
      social.push({
        file: 'docs/' + rel,
        field: 'twitter:description',
        value: twitter ? twitter[1] : null,
      });
    }
  }

  return {
    files: files.length,
    universitySocialPages: UNIVERSITY_SOCIAL_PAGES.length,
    stale,
    social,
  };
}

const isMain = process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1];
if (isMain) {
  const report = checkDocsCatalogCanon();
  if (process.argv.includes('--json')) {
    process.stdout.write(JSON.stringify(report, null, 2) + '\n');
  } else {
    console.log(`files ${report.files}`);
    console.log(`university social pages ${report.universitySocialPages}`);
    console.log(`stale ${report.stale.length}`);
    console.log(`social mismatches ${report.social.length}`);
    for (const item of report.stale) {
      console.log(`${item.file}: stale catalog phrase ${item.pattern}`);
    }
    for (const item of report.social) {
      console.log(`${item.file}: ${item.field} is ${JSON.stringify(item.value)}`);
    }
  }
  process.exit(report.stale.length || report.social.length ? 1 : 0);
}
