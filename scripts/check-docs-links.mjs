#!/usr/bin/env node
/**
 * Crawl docs/ HTML and report internal href/src targets that do not resolve
 * to a file in the static tree.
 *
 * Resolution order:
 *   1. Exact file, directory index.html, or extensionless .html
 *   2. docs/_redirects destination, followed once
 *   3. Query-string routes whose HTML shell exists (/university/course, etc.)
 *
 * Ignored:
 *   - external URLs, mailto/tel/javascript/data/blob, and bare fragments
 *   - /api/* endpoints served by the Worker
 *   - /bootcamps/<slug>/ apps served by the cert-bootcamps Worker (not files
 *     in this tree). /bootcamps/ itself must redirect or resolve.
 *   - URL prefixes that are concatenated in page scripts
 *     (src=".../courses/" + code)
 *
 * Usage:
 *   node scripts/check-docs-links.mjs
 *   node scripts/check-docs-links.mjs --json
 */
import { readdirSync, readFileSync, statSync, existsSync } from 'node:fs';
import { join, relative, dirname, extname, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = fileURLToPath(new URL('..', import.meta.url));
const DOCS = join(ROOT, 'docs');
const HOSTS = new Set(['interstitiumlabs.dev', 'www.interstitiumlabs.dev']);

const ATTR_RE = /\b(?:href|src|poster|action)\s*=\s*(["'])(.*?)\1/gi;
const SRCSET_RE = /\bsrcset\s*=\s*(["'])(.*?)\1/gi;

function walkHtml(dir, out = []) {
  for (const name of readdirSync(dir)) {
    const full = join(dir, name);
    const st = statSync(full);
    if (st.isDirectory()) walkHtml(full, out);
    else if (name.endsWith('.html')) out.push(full);
  }
  return out;
}

function loadRedirects() {
  const file = join(DOCS, '_redirects');
  const map = new Map();
  if (!existsSync(file)) return map;
  for (const raw of readFileSync(file, 'utf8').split(/\r?\n/)) {
    const line = raw.trim();
    if (!line || line.startsWith('#')) continue;
    const parts = line.split(/\s+/);
    if (parts.length < 2) continue;
    map.set(normalizePath(parts[0]), parts[1]);
  }
  return map;
}

function normalizePath(path) {
  if (!path) return '/';
  let p = path.split('#')[0].split('?')[0];
  try { p = decodeURIComponent(p); } catch { /* keep raw */ }
  if (!p.startsWith('/')) p = '/' + p;
  if (p.length > 1 && p.endsWith('/')) p = p.slice(0, -1);
  return p || '/';
}

function fileFor(urlPath) {
  const path = normalizePath(urlPath);
  const rel = path === '/' ? '' : path.slice(1);
  const candidates = [];
  if (path === '/') candidates.push(join(DOCS, 'index.html'));
  else {
    candidates.push(join(DOCS, rel));
    candidates.push(join(DOCS, rel, 'index.html'));
    if (!extname(rel)) candidates.push(join(DOCS, rel + '.html'));
  }
  for (const candidate of candidates) {
    if (existsSync(candidate) && statSync(candidate).isFile()) return candidate;
  }
  return null;
}

function isIgnored(path) {
  if (path === '/api' || path.startsWith('/api/')) return true;
  // Individual bootcamp apps are served by a separate Worker, not docs/.
  if (path.startsWith('/bootcamps/')) return true;
  return false;
}

function resolveInternal(raw, pageFile) {
  const value = raw.trim();
  if (!value || value.startsWith('#') || /^(mailto|tel|javascript|data|blob):/i.test(value)) {
    return null;
  }
  let path;
  if (/^https?:\/\//i.test(value) || value.startsWith('//')) {
    let url;
    try { url = new URL(value.startsWith('//') ? 'https:' + value : value); }
    catch { return null; }
    if (!HOSTS.has(url.hostname.toLowerCase())) return null;
    path = url.pathname || '/';
  } else if (value.startsWith('/')) {
    path = value.split('#')[0].split('?')[0];
  } else {
    const pageUrl = '/' + relative(DOCS, pageFile).split(sep).join('/');
    const base = pageUrl.endsWith('.html') ? pageUrl.slice(0, pageUrl.lastIndexOf('/') + 1) : pageUrl;
    try {
      path = new URL(value, 'https://interstitiumlabs.dev' + base).pathname;
    } catch {
      return null;
    }
  }
  return normalizePath(path);
}

function resolves(path, redirects, seen = new Set()) {
  if (isIgnored(path)) return { ok: true, via: 'ignored' };
  if (fileFor(path)) return { ok: true, via: 'file' };
  const dest = redirects.get(path);
  if (dest && !seen.has(path)) {
    seen.add(path);
    const destPath = normalizePath(dest);
    const next = resolves(destPath, redirects, seen);
    if (next.ok) return { ok: true, via: 'redirect', dest: destPath };
  }
  return { ok: false };
}

export function checkDocsLinks() {
  const redirects = loadRedirects();
  const pages = walkHtml(DOCS);
  const broken = [];
  let checked = 0;

  for (const page of pages) {
    const html = readFileSync(page, 'utf8');
    const rel = relative(DOCS, page).split(sep).join('/');
    const found = [];

    for (const match of html.matchAll(ATTR_RE)) {
      const raw = match[2];
      const after = html.slice(match.index + match[0].length, match.index + match[0].length + 12);
      // Concatenated or script-built URLs are not complete static targets.
      if (/^\s*\+/.test(after) || /['"+]/.test(raw) || /\b(?:esc|ILProgress|courseURL)\b/.test(raw)) continue;
      found.push(raw);
    }
    for (const match of html.matchAll(SRCSET_RE)) {
      for (const part of match[2].split(',')) {
        const url = part.trim().split(/\s+/)[0];
        if (url) found.push(url);
      }
    }

    for (const raw of found) {
      const path = resolveInternal(raw, page);
      if (!path) continue;
      checked += 1;
      const result = resolves(path, redirects);
      if (!result.ok) broken.push({ page: rel, href: raw, path });
    }
  }

  return { pages: pages.length, checked, broken };
}

const isMain = process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1];
if (isMain) {
  const report = checkDocsLinks();
  if (process.argv.includes('--json')) {
    process.stdout.write(JSON.stringify(report, null, 2) + '\n');
  } else {
    console.log(`pages ${report.pages}`);
    console.log(`checked ${report.checked}`);
    console.log(`broken ${report.broken.length}`);
    for (const item of report.broken) {
      console.log(`${item.page} -> ${item.href} (${item.path})`);
    }
  }
  process.exit(report.broken.length ? 1 : 0);
}
