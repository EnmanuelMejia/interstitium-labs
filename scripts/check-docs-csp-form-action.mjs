#!/usr/bin/env node
/**
 * Fail when a docs HTML page (or docs/_headers) allows payment origins in
 * CSP form-action without a real form that posts to those origins.
 *
 * Payment Links and hosted checkout redirects are navigations, not form
 * submissions, so they do not justify Stripe/PayPal in form-action.
 *
 * Usage:
 *   node scripts/check-docs-csp-form-action.mjs
 *   node scripts/check-docs-csp-form-action.mjs --json
 */
import { readdirSync, readFileSync, statSync, existsSync } from 'node:fs';
import { join, relative, dirname, resolve, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const ROOT = fileURLToPath(new URL('..', import.meta.url));
const DOCS = join(ROOT, 'docs');

const PAYMENT_HOST_RE =
  /(^|\.)((stripe|paypal|paypalobjects|braintree|braintreegateway|nowpayments)\.(com|io|net))$/i;

const CSP_META_RE =
  /<meta\b[^>]*http-equiv\s*=\s*["']Content-Security-Policy["'][^>]*>/gi;
const FORM_TAG_RE = /<form\b([^>]*)>/gi;
const FORMACTION_RE = /\bformaction\s*=\s*(["'])(.*?)\1/gi;
const SCRIPT_SRC_RE = /<script\b[^>]*\bsrc\s*=\s*(["'])(.*?)\1/gi;
const ATTR_RE = (name) => new RegExp('\\b' + name + '\\s*=\\s*(["\'])(.*?)\\1', 'i');

function walkHtml(dir, out = []) {
  for (const name of readdirSync(dir)) {
    const full = join(dir, name);
    const st = statSync(full);
    if (st.isDirectory()) walkHtml(full, out);
    else if (name.endsWith('.html')) out.push(full);
  }
  return out;
}

function hostnameOf(value) {
  if (!value) return '';
  const raw = String(value).trim();
  if (!raw || raw.startsWith('#')) return '';
  // Non-network schemes have no host. Include data: and vbscript: so the
  // scheme check stays complete.
  if (/^(?:mailto|tel|javascript|data|blob|vbscript):/i.test(raw)) return '';
  try {
    if (/^https?:\/\//i.test(raw)) return new URL(raw).hostname.toLowerCase();
    if (raw.startsWith('//')) return new URL('https:' + raw).hostname.toLowerCase();
  } catch {
    return '';
  }
  return '';
}

export function isPaymentOrigin(value) {
  const host = hostnameOf(value) || String(value || '')
    .trim()
    .replace(/^https?:\/\//i, '')
    .split('/')[0]
    .split(':')[0]
    .toLowerCase();
  return Boolean(host) && PAYMENT_HOST_RE.test(host);
}

export function formActionDirective(csp) {
  if (!csp) return null;
  for (const part of String(csp).split(';')) {
    const trimmed = part.trim();
    if (!trimmed) continue;
    const space = trimmed.search(/\s/);
    const name = (space === -1 ? trimmed : trimmed.slice(0, space)).toLowerCase();
    if (name === 'form-action') {
      return space === -1 ? '' : trimmed.slice(space).trim();
    }
  }
  return null;
}

export function paymentTokens(formActionValue) {
  if (formActionValue == null) return [];
  return String(formActionValue)
    .split(/\s+/)
    .filter(Boolean)
    .filter((token) => token !== "'self'" && token !== "'none'" && isPaymentOrigin(token));
}

function extractCspMetas(html) {
  const metas = [];
  const re = new RegExp(CSP_META_RE.source, 'gi');
  let match;
  while ((match = re.exec(html))) {
    const tag = match[0];
    const content = tag.match(/\bcontent\s*=\s*(["'])([\s\S]*?)\1/i);
    metas.push(content ? content[2] : '');
  }
  return metas;
}

function headerFormActions(headersText) {
  const values = [];
  for (const raw of String(headersText).split(/\r?\n/)) {
    const line = raw.trim();
    if (!/^Content-Security-Policy:/i.test(line)) continue;
    const csp = line.slice(line.indexOf(':') + 1).trim();
    values.push(formActionDirective(csp));
  }
  return values;
}

function localScriptPath(pageFile, src) {
  if (!src || /^(https?:)?\/\//i.test(src) || src.startsWith('data:')) {
    try {
      if (/^https?:\/\/(www\.)?interstitiumlabs\.dev\//i.test(src)) {
        const url = new URL(src);
        return join(DOCS, url.pathname.replace(/^\//, ''));
      }
    } catch {
      return null;
    }
    return null;
  }
  if (src.startsWith('/')) return join(DOCS, src.slice(1).split('?')[0]);
  return resolve(dirname(pageFile), src.split('?')[0]);
}

function collectPaymentFormTargets(html, pageFile) {
  const targets = [];
  const formRe = new RegExp(FORM_TAG_RE.source, 'gi');
  let match;
  while ((match = formRe.exec(html))) {
    const action = match[1].match(ATTR_RE('action'));
    if (action && isPaymentOrigin(action[2])) targets.push(action[2]);
  }
  const formactionRe = new RegExp(FORMACTION_RE.source, 'gi');
  while ((match = formactionRe.exec(html))) {
    if (isPaymentOrigin(match[2])) targets.push(match[2]);
  }

  const scripts = [html];
  const srcRe = new RegExp(SCRIPT_SRC_RE.source, 'gi');
  while ((match = srcRe.exec(html))) {
    const file = localScriptPath(pageFile, match[2]);
    if (file && file.startsWith(DOCS + sep) && existsSync(file) && statSync(file).isFile()) {
      scripts.push(readFileSync(file, 'utf8'));
    }
  }

  const jsActionRe =
    /(?:\.action\s*=\s*|action\s*[:=]\s*|formaction\s*[:=]\s*)(["'`])(https?:\/\/[^"'`]+)\1/gi;
  for (const source of scripts) {
    const re = new RegExp(jsActionRe.source, 'gi');
    while ((match = re.exec(source))) {
      if (isPaymentOrigin(match[2])) targets.push(match[2]);
    }
  }
  return [...new Set(targets)];
}

export function checkDocsCspFormAction() {
  const pages = walkHtml(DOCS).sort();
  const headersPath = join(DOCS, '_headers');
  const headersText = existsSync(headersPath) ? readFileSync(headersPath, 'utf8') : '';
  const headerActions = headerFormActions(headersText);
  const headerPayment = [...new Set(headerActions.flatMap(paymentTokens))];

  const violations = [];
  const inventoried = [];
  let pagesWithPaymentForm = 0;

  for (const file of pages) {
    const rel = relative(ROOT, file).split(sep).join('/');
    const html = readFileSync(file, 'utf8');
    const metas = extractCspMetas(html);
    const metaActions = metas.map(formActionDirective);
    const metaPayment = [...new Set(metaActions.flatMap(paymentTokens))];
    const paymentForms = collectPaymentFormTargets(html, file);
    if (paymentForms.length) pagesWithPaymentForm += 1;

    const declaredPayment = [...new Set([...metaPayment, ...headerPayment])];
    if (declaredPayment.length) {
      inventoried.push({
        page: rel,
        metaPayment,
        headerPayment,
        paymentForms,
      });
    }

    if (paymentForms.length) continue;

    if (metaPayment.length) {
      violations.push({
        page: rel,
        source: 'meta',
        origins: metaPayment,
        reason: 'CSP meta form-action allows payment origins without a payment form',
      });
    }
  }

  if (headerPayment.length && pagesWithPaymentForm === 0) {
    violations.push({
      page: 'docs/_headers',
      source: 'headers',
      origins: headerPayment,
      reason: 'site-wide form-action allows payment origins but no docs page has a payment form',
    });
  }

  return {
    pages: pages.length,
    pagesWithCspMeta: pages.filter((file) => extractCspMetas(readFileSync(file, 'utf8')).length).length,
    pagesWithPaymentForm,
    inventoried: inventoried.length,
    headerPayment,
    violations,
  };
}

const isMain = process.argv[1] && fileURLToPath(import.meta.url) === process.argv[1];
if (isMain) {
  const report = checkDocsCspFormAction();
  if (process.argv.includes('--json')) {
    process.stdout.write(JSON.stringify(report, null, 2) + '\n');
  } else {
    console.log(`pages ${report.pages}`);
    console.log(`csp meta ${report.pagesWithCspMeta}`);
    console.log(`payment forms ${report.pagesWithPaymentForm}`);
    console.log(`violations ${report.violations.length}`);
    for (const item of report.violations) {
      console.log(`${item.page}: ${item.reason} (${item.origins.join(' ')})`);
    }
  }
  process.exit(report.violations.length ? 1 : 0);
}
