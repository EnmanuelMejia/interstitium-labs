'use strict';
const test = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { pathToFileURL } = require('node:url');

const root = path.resolve(__dirname, '../..');

async function loadChecker() {
  return import(pathToFileURL(path.join(root, 'scripts/check-docs-csp-form-action.mjs')).href);
}

test('docs pages without a payment form do not allow payment origins in form-action', async () => {
  const { checkDocsCspFormAction } = await loadChecker();
  const report = checkDocsCspFormAction();
  assert.equal(report.pages > 0, true);
  assert.equal(report.pagesWithPaymentForm, 0);
  assert.deepEqual(
    report.violations,
    [],
    report.violations.map((item) => item.page + ': ' + item.reason).join('\n'),
  );
});

test('site-wide _headers form-action stays on self while checkout has no payment form', () => {
  const headers = fs.readFileSync(path.join(root, 'docs/_headers'), 'utf8');
  const csp = headers.split('\n').find((line) => line.includes('Content-Security-Policy:'));
  assert.ok(csp, 'docs/_headers must declare Content-Security-Policy');
  assert.match(csp, /form-action 'self'/);
  assert.equal(/buy\.stripe\.com|www\.paypal\.com|checkout\.stripe\.com/.test(csp), false);
});

test('payment origin helper recognizes Stripe and PayPal form targets only', async () => {
  const { isPaymentOrigin, paymentTokens, formActionDirective } = await loadChecker();
  assert.equal(isPaymentOrigin('https://buy.stripe.com/live_abc'), true);
  assert.equal(isPaymentOrigin('https://www.paypal.com/ncp/payment/abc'), true);
  assert.equal(isPaymentOrigin('https://checkout.stripe.com/c/pay/cs_test'), true);
  assert.equal(isPaymentOrigin('/api/waitlist'), false);
  assert.equal(isPaymentOrigin('https://interstitiumlabs.dev/enroll/'), false);
  assert.equal(isPaymentOrigin('javascript:alert(1)'), false);
  assert.equal(isPaymentOrigin('data:text/html,https://buy.stripe.com'), false);
  assert.equal(isPaymentOrigin('vbscript:msgbox(1)'), false);
  assert.deepEqual(
    paymentTokens(formActionDirective("default-src 'self'; form-action 'self' https://buy.stripe.com https://www.paypal.com; object-src 'none'")),
    ['https://buy.stripe.com', 'https://www.paypal.com'],
  );
  assert.deepEqual(paymentTokens(formActionDirective("form-action 'self'")), []);
});
