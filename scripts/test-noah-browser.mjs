/** Disposable browser regression suite. No signed-in profile, production writes, or real AI requests.
 * npm run test:browser
 * NOAH_TEST_BASE_URL=http://127.0.0.1:8765 npm run test:browser
 * NOAH_TEST_BROWSER=chromium npm run test:browser (Windows defaults to installed Microsoft Edge; other systems use Chromium)
 *
 * Rewritten for the current /noah/ chat workspace (post-642bb22), the floating
 * widget, the Jobs Suite at /jobs/, and homepage Jobs/Noah navigation.
 * Pages load many assets from https://interstitiumlabs.dev; this suite maps
 * those requests onto the local docs/ tree so the checkout under test is what runs.
 */
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { readFile, writeFile, mkdir, stat } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { chromium } from 'playwright';
import AxeBuilder from '@axe-core/playwright';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const docs = path.join(root, 'docs');
const evidence = path.join(root, 'test-results');
const shots = path.join(root, 'deploy-shots');
await Promise.all([mkdir(evidence, { recursive: true }), mkdir(shots, { recursive: true })]);
const results = { startedAt: new Date().toISOString(), scope: 'Disposable automated desktop browser and emulated viewports. No physical-device or universal-browser claim.',
  checks: [], screenshots: [], accessibility: [], pageErrors: [], consoleErrors: [] };
let server, browser, context, baseURL;
const MIME = {
  '.html': 'text/html; charset=utf-8', '.js': 'application/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8', '.svg': 'image/svg+xml', '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg',
  '.glb': 'model/gltf-binary', '.woff2': 'font/woff2', '.ico': 'image/x-icon', '.webp': 'image/webp', '.mp4': 'video/mp4',
  '.webmanifest': 'application/manifest+json', '.txt': 'text/plain; charset=utf-8', '.map': 'application/json'
};

const JOB_FIXTURES = [
  {
    id: 'qa-devops-1', title: 'QA Junior DevOps Fixture', company: 'QA browser fixture', location: 'Worldwide',
    url: 'https://careers.example.com/qa-devops', source_label: 'QA fixture board', posted_at: '2026-12-01T00:00:00.000Z',
    remote: true, description: 'QA fixture requirements: Python, Docker, Kubernetes, Linux. Eligibility must be confirmed.',
    signals: { level: 'junior', salary: { min: 70000, max: 90000 } }
  },
  {
    id: 'qa-support-2', title: 'QA Support Fixture <img src=x onerror="window.qaJobInjected=true">', company: 'QA browser fixture',
    location: 'Remote', url: 'https://careers.example.com/qa-support', source_label: 'QA fixture board',
    posted_at: '2026-12-02T00:00:00.000Z', remote: true,
    description: 'QA fixture requirements: Windows and PowerShell. IT support requested. <script>window.qaJobInjected=true</script>',
    signals: { level: 'junior' }
  }
];

async function staticServer() {
  const headerFile = (await readFile(path.join(docs, '_headers'), 'utf8')).replaceAll('\r\n', '\n');
  const defaultBlock = headerFile.split('\n/*\n')[1]?.split('\n\n')[0];
  assert.ok(defaultBlock, 'Expected the real site-wide security header block');
  const securityHeaders = Object.fromEntries(defaultBlock.split('\n').filter(line => /^  [\w-]+:/.test(line)).map(line => {
    const split = line.trim().indexOf(':'); return [line.trim().slice(0, split), line.trim().slice(split + 1).trim()];
  }));
  // docs/_headers still pins script-src to one homepage hash. Current /noah/,
  // /about/, /jobs/ and / ship additional inline scripts, and the live host
  // currently responds with a different CSP that includes 'unsafe-inline'.
  // Applying the file CSP here would prevent the suite from exercising those
  // pages at all. Other headers from the same block are applied.
  const { 'Content-Security-Policy': intendedCsp, ...appliedHeaders } = securityHeaders;
  results.securityHeaders = securityHeaders;
  results.appliedHeaders = appliedHeaders;
  results.cspNote = {
    intendedFromHeadersFile: intendedCsp,
    appliedInSuite: false,
    reason: 'docs/_headers script-src hash does not cover the current /noah/ inline chat script; live Cloudflare CSP currently differs and allows unsafe-inline.'
  };
  server = createServer(async (request, response) => {
    try {
      const pathname = decodeURIComponent(new URL(request.url, 'http://localhost').pathname);
      if (pathname.startsWith('/api/')) {
        response.writeHead(404, { ...appliedHeaders, 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store' });
        response.end(JSON.stringify({ ok: false, error: 'not_found' }));
        return;
      }
      let target = path.resolve(docs, '.' + pathname);
      if (target !== docs && !target.startsWith(docs + path.sep)) { response.writeHead(403); response.end(); return; }
      if ((await stat(target)).isDirectory()) target = path.join(target, 'index.html');
      const body = await readFile(target);
      response.writeHead(200, { ...appliedHeaders, 'Content-Type': MIME[path.extname(target)] || 'application/octet-stream', 'Cache-Control': 'no-store' });
      response.end(body);
    } catch (_) { response.writeHead(404, { 'Content-Type': 'text/plain' }); response.end('Not found'); }
  });
  await new Promise(resolve => server.listen(0, '127.0.0.1', resolve));
  return 'http://127.0.0.1:' + server.address().port;
}
async function check(name, run) {
  const start = performance.now();
  try { const detail = await run(); results.checks.push({ name, passed: true, durationMs: Math.round(performance.now() - start), detail }); console.log('PASS ' + name); }
  catch (error) { results.checks.push({ name, passed: false, durationMs: Math.round(performance.now() - start), error: error.message }); console.error('FAIL ' + name + ': ' + error.message); }
}
async function mapProductionAssets(targetContext) {
  await targetContext.route('https://interstitiumlabs.dev/**', async route => {
    const url = new URL(route.request().url());
    try {
      const local = await fetch(baseURL + url.pathname + url.search);
      const body = Buffer.from(await local.arrayBuffer());
      await route.fulfill({
        status: local.status,
        headers: { 'content-type': local.headers.get('content-type') || 'application/octet-stream', 'cache-control': 'no-store' },
        body
      });
    } catch (_) { await route.abort('failed'); }
  });
}
async function visitNoah(page, pathname = '/noah/') {
  await page.goto(baseURL + pathname, { waitUntil: 'networkidle' });
  await page.waitForFunction(() => window.IL?.noahAI?.session && document.getElementById('composerInput') && document.getElementById('threadInner') && document.querySelector('.ilv-tabs [data-view="chat"]'));
}
async function sendNoah(page, text) {
  await page.locator('#composerInput').fill(text);
  await page.locator('#sendBtn').click();
  await page.waitForFunction(() => !document.getElementById('typingRow') && document.getElementById('noahStatusText')?.textContent === 'Ready');
}
async function snapshot(page) { return page.evaluate(() => window.IL.noahAI.session.snapshot()); }
async function threads(page) { return page.evaluate(() => JSON.parse(localStorage.getItem('il-noah-threads-v1') || '{"threads":[]}')); }
async function audit(page, view) {
  const report = await new AxeBuilder({ page }).withTags(['wcag2a', 'wcag2aa', 'wcag21aa']).analyze();
  const violations = report.violations.map(v => ({ id: v.id, impact: v.impact, description: v.description, help: v.help,
    nodes: v.nodes.map(n => ({ target: n.target, html: n.html, summary: n.failureSummary })) }));
  results.accessibility.push({ view, violations, incomplete: report.incomplete.map(v => ({ id: v.id, nodes: v.nodes.length })), passedRules: report.passes.length });
  assert.deepEqual(violations, [], 'axe violations: ' + violations.map(v => v.id + ' (' + v.nodes.length + ')').join(', '));
  return { violations: 0, passedRules: report.passes.length, incompleteRules: report.incomplete.length };
}
function overflowOf(page) {
  return page.evaluate(() => ({ width: window.innerWidth, documentWidth: document.documentElement.scrollWidth, bodyWidth: document.body.scrollWidth }));
}
async function dismissOnboarding(page) {
  const overlay = page.locator('#noah-onboarding');
  try { await overlay.waitFor({ state: 'visible', timeout: 2500 }); }
  catch (_) { return false; }
  await overlay.locator('.noah-ob-skip').click();
  await overlay.waitFor({ state: 'hidden' });
  return true;
}

try {
  const noahHtml = await readFile(path.join(docs, 'noah', 'index.html'), 'utf8');
  assert.ok(noahHtml.includes('id="composerInput"') && noahHtml.includes('/assets/noah-ai.js'), 'Current /noah/ chat workspace markup is missing');
  assert.equal(noahHtml.includes('data-view='), false, 'Suite must target the current chat workspace, not the retired data-view DOM');

  baseURL = (process.env.NOAH_TEST_BASE_URL || await staticServer()).replace(/\/$/, '');
  results.baseURL = baseURL;
  results.channel = process.env.NOAH_TEST_BROWSER || (process.platform === 'win32' ? 'msedge' : 'chromium');
  browser = await chromium.launch({ headless: true, channel: results.channel === 'chromium' ? undefined : results.channel,
    args: ['--enable-unsafe-swiftshader', '--use-angle=swiftshader'] });
  results.browserVersion = browser.version();
  context = await browser.newContext({ viewport: { width: 1920, height: 1080 }, acceptDownloads: true, reducedMotion: 'reduce' });
  const requests = [];
  await mapProductionAssets(context);
  await context.route('**/api/noah', async route => {
    const body = route.request().postDataJSON(); requests.push(body);
    await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ reply: 'Mocked remote answer for the consent regression test.' }) });
  });
  await context.route('**/api/noah-stats', route => route.fulfill({ status: 204, body: '' }));
  await context.route('**/api/me', route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ ok: false }) }));
  await context.route('**/api/jobs/sources', route => route.fulfill({
    status: 200, contentType: 'application/json',
    body: JSON.stringify({ sources: [{ id: 'qa-fixture', label: 'QA fixture board', status: 'live' }] })
  }));
  await context.route('**/api/jobs/search**', route => route.fulfill({
    status: 200, contentType: 'application/json',
    body: JSON.stringify({ jobs: JOB_FIXTURES, page: 1, limit: 25, total: JOB_FIXTURES.length, sources: [{ id: 'qa-fixture', status: 'ok' }] })
  }));
  await context.route('**/api/goals**', route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ ok: true, goals: [] }) }));
  await context.route('**/api/analytics/ingest', route => route.fulfill({ status: 204, body: '' }));
  await context.route('**/api/noah/connectors', route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ ok: true, connectors: [] }) }));
  await context.route('**/api/noah/models', route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ ok: true, models: [] }) }));
  await context.route('**/api/ai/models', route => route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ ok: true, models: [] }) }));
  // No telemetry or external network calls from this test context.
  await context.route(/^https?:\/\/(?!127\.0\.0\.1|localhost|interstitiumlabs\.dev)/, route => route.abort('blockedbyclient'));
  const page = await context.newPage();
  page.on('pageerror', error => results.pageErrors.push(error.message));
  page.on('console', message => { if (message.type() === 'error') results.consoleErrors.push(message.text()); });
  await visitNoah(page, '/noah/?token=qa-url-secret#private-fragment');

  await check('Current /noah/ chat workspace boots with Chat, Feed, Ideas, Goals and Library views', async () => {
    const boot = await page.evaluate(() => ({
      title: document.title, heading: document.querySelector('.head-id h1')?.textContent,
      welcome: document.querySelector('.welcome h2')?.textContent,
      chips: Array.from(document.querySelectorAll('.chip'), chip => chip.textContent),
      composer: document.getElementById('composerInput')?.getAttribute('aria-label'),
      sendDisabled: document.getElementById('sendBtn')?.disabled,
      launcher: Boolean(document.getElementById('noah-launcher')),
      views: Array.from(document.querySelectorAll('.ilv-tabs [data-view]'), button => button.getAttribute('data-view')),
      retiredWorkspaceViews: ['conversation', 'workflows', 'memory'].filter(name => document.querySelector('[data-view="' + name + '"]')),
      muse: document.body.hasAttribute('data-il-muse'),
      video: document.querySelector('#avatarSlot video')?.getAttribute('src') || ''
    }));
    assert.equal(boot.heading, 'Noah AI');
    assert.equal(boot.welcome, 'Talk with Noah.');
    assert.deepEqual(boot.chips, ['Explain how VPN tunnels work', 'Quiz me on subnetting', 'Show a Kerberos anatomy', 'Help me plan for the ThreatLocker interview']);
    assert.equal(boot.composer, 'Message Noah');
    assert.equal(boot.sendDisabled, true);
    assert.equal(boot.launcher, false);
    assert.deepEqual(boot.views, ['chat', 'feed', 'ideas', 'goals', 'library']);
    assert.deepEqual(boot.retiredWorkspaceViews, []);
    assert.equal(boot.muse, true);
    assert.match(boot.video, /noah-avatar-animated\.mp4/);
    assert.equal(await page.locator('#newChatBtn').isVisible(), true);
    assert.equal(await page.locator('#threadSearch').isVisible(), true);
    return boot;
  });

  await check('Feed, Ideas, Goals and Library views open from the current /noah/ tab bar', async () => {
    const opened = [];
    for (const name of ['feed', 'ideas', 'goals', 'library']) {
      await page.locator('.ilv-tabs [data-view="' + name + '"]').click();
      await page.locator('#ilv-view-' + name).waitFor({ state: 'visible' });
      const text = (await page.locator('#ilv-view-' + name).innerText()).trim();
      assert.ok(text.length > 0, name + ' view rendered empty');
      assert.equal(await page.locator('#composerInput').isVisible(), false);
      opened.push({ name, chars: text.length });
    }
    await page.locator('.ilv-tabs [data-view="chat"]').click();
    await page.locator('#composerInput').waitFor({ state: 'visible' });
    return { opened, returnedToChat: true };
  });

  await check('Local conversation persists with device provenance and sends no remote request', async () => {
    const count = requests.length; await sendNoah(page, 'hello'); const saved = await snapshot(page);
    const stored = await threads(page);
    assert.equal(requests.length, count); assert.equal(saved.conversation.length, 2); assert.equal(saved.conversation[1].engine, 'device');
    assert.ok(saved.conversation[1].notice.includes('on-device')); assert.equal(saved.conversation[0].context.path, '/noah/');
    assert.equal(JSON.stringify(saved).includes('qa-url-secret'), false); assert.equal(JSON.stringify(saved).includes('private-fragment'), false);
    assert.equal(stored.threads[0].messages.length, 2);
    assert.match(await page.locator('.msg.noah .bubble').innerText(), /answering on-device/);
    await page.reload({ waitUntil: 'networkidle' });
    await page.waitForFunction(() => document.querySelectorAll('.msg').length === 2);
    assert.equal(await page.locator('.msg').count(), 2);
    assert.match(await page.locator('.msg.noah .bubble').innerText(), /answering on-device/);
    return { savedMessages: 2, remoteRequests: 0, queryAndHashExcluded: true, threadSurvivedReload: true };
  });

  await check('Reply formatter keeps source links clickable and treats unsafe URLs and HTML as text', async () => {
    const detail = await page.evaluate(() => {
      const host = document.createElement('div');
      window.IL.noahAI.renderReply(host, '**Sources**\n\n- [Site lab](/topics/cloud-devops/)\n- [Official docs](https://example.com/guide)\n- [Bad script](javascript:alert(1))\n- [Bad data](data:text/html,test)\n- [Bad relative](//example.com/private)\n- [Bad credentials](https://user:password@example.com/)\n<img src=x onerror="window.qaInjected=true"><script>window.qaInjected=true</script>');
      return { hrefs: Array.from(host.querySelectorAll('a'), a => a.href), linkNames: Array.from(host.querySelectorAll('a'), a => a.textContent),
        dangerousElements: host.querySelectorAll('img,script,iframe,object').length, handlers: host.querySelectorAll('[onerror],[onclick],[onload]').length,
        visibleUnsafeText: host.textContent.includes('javascript:alert(1)') && host.textContent.includes('<img'), bold: host.querySelector('strong')?.textContent,
        injected: window.qaInjected === true };
    });
    assert.deepEqual(detail.linkNames, ['Site lab', 'Official docs']); assert.equal(detail.hrefs[0], baseURL + '/topics/cloud-devops/');
    assert.equal(detail.hrefs[1], 'https://example.com/guide'); assert.equal(detail.dangerousElements, 0); assert.equal(detail.handlers, 0);
    assert.equal(detail.visibleUnsafeText, true); assert.equal(detail.bold, 'Sources'); assert.equal(detail.injected, false);
    await sendNoah(page, 'What should I learn first?');
    assert.ok(await page.locator('.msg.noah a[href$="/topics/cloud-devops/"]').count() > 0);
    const startLink = await page.locator('.msg.noah a[href$="/topics/cloud-devops/"]').last().getAttribute('href');
    const startPage = await fetch(startLink); assert.equal(startPage.status, 200);
    return detail;
  });

  await check('Chat threads can be created, searched, deleted, and restored after reload', async () => {
    await page.locator('#newChatBtn').click();
    await page.waitForFunction(() => document.querySelector('.welcome h2')?.textContent === 'Talk with Noah.');
    await sendNoah(page, 'Quiz me on subnetting');
    const afterSend = await threads(page);
    assert.ok(afterSend.threads.length >= 2);
    assert.match(afterSend.threads[0].title, /Quiz me on subnetting/);
    await page.locator('#threadSearch').fill('subnetting');
    assert.equal(await page.locator('.thread-item').count(), 1);
    await page.locator('#threadSearch').fill('no-such-chat-title');
    assert.match(await page.locator('#threadList').innerText(), /No chats match/);
    await page.locator('#threadSearch').fill('');
    const beforeDelete = await page.locator('.thread-item').count();
    await page.locator('.thread-item').first().locator('.t-del').click();
    await page.waitForFunction(count => document.querySelectorAll('.thread-item').length === count - 1, beforeDelete);
    await page.reload({ waitUntil: 'networkidle' });
    await page.waitForFunction(() => window.IL?.noahAI?.session);
    const restored = await threads(page);
    assert.equal(restored.threads.length, beforeDelete - 1);
    return { created: true, searchFiltered: true, deleted: true, remainingAfterReload: restored.threads.length };
  });

  await check('Systems anatomy demo renders an on-device canvas from the current workspace control', async () => {
    await page.locator('#vizDemoBtn').click();
    await page.locator('.viz-wrap canvas').waitFor({ state: 'visible' });
    const viz = await page.evaluate(() => {
      const canvas = document.querySelector('.viz-wrap canvas');
      return { width: canvas.width, height: canvas.height, caption: document.querySelector('.viz-cap')?.textContent || '',
        label: canvas.getAttribute('aria-label') };
    });
    assert.ok(viz.width > 0 && viz.height > 0); assert.match(viz.caption, /anatomy/); assert.equal(viz.label, 'anatomy visualization');
    return viz;
  });

  await check('Unknown questions use the remote endpoint without saved history, notes, or URL secrets by default', async () => {
    await sendNoah(page, 'zyxwvutestunknown'); const body = requests.at(-1); assert.ok(body);
    assert.deepEqual(body.messages, [{ role: 'user', content: 'zyxwvutestunknown' }]);
    assert.deepEqual(body.context, { source: 'device', trust: 'untrusted-reference' });
    assert.equal(JSON.stringify(body).includes('qa-url-secret'), false); assert.equal(JSON.stringify(body).includes('private-fragment'), false);
    const assistant = (await snapshot(page)).conversation.at(-1); assert.equal(assistant.engine, 'remote');
    assert.match(await page.locator('.msg.noah .bubble').last().innerText(), /Mocked remote answer/);
    return { exactMessageCount: body.messages.length, referenceTrust: body.context.trust, savedRemoteProvenance: true };
  });

  await check('Name notes stay on device, export stays allowlisted, and clearAll drops conversation without touching unrelated storage', async () => {
    await page.evaluate(() => localStorage.setItem('qa-unrelated', 'qa-unrelated-secret'));
    await sendNoah(page, 'My name is Ada Lovelace');
    const named = await snapshot(page);
    assert.ok(named.memories.some(memory => memory.kind === 'note' && /Ada Lovelace/.test(memory.text)));
    const exported = JSON.parse(await page.evaluate(() => window.IL.noahAI.session.exportData()));
    assert.equal(exported.scope, 'device'); assert.equal(exported.cloudSync, false);
    assert.equal(JSON.stringify(exported).includes('qa-unrelated-secret'), false);
    await page.evaluate(() => window.IL.noahAI.session.clearAll());
    await page.reload({ waitUntil: 'networkidle' });
    const reset = await snapshot(page);
    assert.equal(reset.conversation.length, 0); assert.equal(reset.memories.length, 0);
    assert.equal(reset.preferences.shareMemoryWithRemote, false);
    assert.equal(await page.evaluate(() => localStorage.getItem('qa-unrelated')), 'qa-unrelated-secret');
    return { nameNoteSaved: true, exportAllowlisted: true, resetPreservesUnrelatedStorage: true };
  });

  await check('Accessibility: current /noah/ chat workspace (WCAG 2 A/AA and 2.1 AA)', async () => audit(page, 'noah-workspace'));

  const sizes = [{ width: 360, height: 800 }, { width: 768, height: 1024 }, { width: 1920, height: 1080 }, { width: 5120, height: 1440 }];
  for (const size of sizes) {
    await check('Responsive /noah/ layout without horizontal overflow: ' + size.width + '×' + size.height, async () => {
      await page.setViewportSize(size);
      const dimensions = await overflowOf(page);
      assert.ok(dimensions.documentWidth <= dimensions.width + 1 && dimensions.bodyWidth <= dimensions.width + 1, JSON.stringify(dimensions));
      return dimensions;
    });
  }
  await check('200% zoom equivalent: 960×540 CSS viewport and doubled text', async () => {
    await page.setViewportSize({ width: 960, height: 540 });
    const width = await page.evaluate(() => document.documentElement.scrollWidth); assert.ok(width <= 961);
    const textCases = [{ size: '200%', family: '' }, { size: '32px', family: 'sans-serif' }, { size: '32px', family: 'monospace' }];
    const enlargedText = [];
    try {
      for (const textCase of textCases) {
        await page.evaluate(value => { document.documentElement.style.fontSize = value.size; document.documentElement.style.fontFamily = value.family; }, textCase);
        const dimensions = await page.evaluate(() => {
          const width = innerWidth, overflow = Array.from(document.querySelectorAll('body *')).map(element => {
            const rect = element.getBoundingClientRect();
            return { tag: element.tagName, id: element.id, class: typeof element.className === 'string' ? element.className : '',
              left: Math.round(rect.left), right: Math.round(rect.right), width: Math.round(rect.width) };
          }).filter(value => value.width > 0 && value.right > width + 1).slice(0, 12);
          return { width, documentWidth: document.documentElement.scrollWidth, rootFont: getComputedStyle(document.documentElement).fontSize, overflow };
        });
        enlargedText.push({ ...textCase, ...dimensions });
        assert.ok(dimensions.documentWidth <= 961, JSON.stringify(enlargedText.at(-1)));
      }
    } finally { await page.evaluate(() => { document.documentElement.style.fontSize = ''; document.documentElement.style.fontFamily = ''; }); }
    return { cssZoomEquivalent: { width, cssViewport: '960×540' }, enlargedText, textScale: '200% and 32px (200% of a 16px baseline)', physicalBrowserZoom: 'not directly measured' };
  });

  await check('Keyboard navigation, IME-safe Enter, and skip link on the current composer', async () => {
    await page.setViewportSize({ width: 1920, height: 1080 });
    await page.locator('.skip').focus();
    assert.equal(await page.evaluate(() => document.activeElement.className), 'skip');
    await page.keyboard.press('Enter');
    assert.equal(await page.evaluate(() => document.activeElement.id), 'thread');
    await page.locator('#composerInput').fill('日本語');
    await page.locator('#composerInput').dispatchEvent('keydown', { key: 'Enter', isComposing: true });
    assert.equal(await page.locator('#composerInput').inputValue(), '日本語');
    const storedThreads = await threads(page);
    const before = storedThreads.threads.find(thread => thread.id === storedThreads.activeId)?.messages.length || 0;
    await page.locator('#composerInput').fill('');
    await page.locator('#newChatBtn').focus();
    await page.keyboard.press('Enter');
    await page.waitForFunction(() => document.querySelector('.welcome h2')?.textContent === 'Talk with Noah.');
    return { skipLinkMovesFocus: true, imeEnterDidNotSubmit: true, previousThreadMessages: before, newChatFromKeyboard: true };
  });

  await check('Existing floating widget lazy-loads shared memory, stays hidden until opened and closes accessibly', async () => {
    const widget = await context.newPage();
    try {
      await widget.goto(baseURL + '/about/', { waitUntil: 'networkidle' }); await widget.waitForFunction(() => window.IL?.noahAI?.session && document.getElementById('noah-launcher'));
      await dismissOnboarding(widget);
      const launcher = widget.locator('#noah-launcher'), panel = widget.locator('#noah-panel');
      assert.equal(await panel.isVisible(), false); assert.equal(await launcher.getAttribute('aria-expanded'), 'false');
      await launcher.click(); await panel.waitFor({ state: 'visible' }); assert.equal(await launcher.getAttribute('aria-expanded'), 'true');
      await widget.locator('#noah-input').fill('日本語'); await widget.locator('#noah-input').dispatchEvent('keydown', { key: 'Enter', isComposing: true });
      assert.equal(await widget.locator('#noah-input').inputValue(), '日本語');
      await widget.keyboard.press('Escape'); await panel.waitFor({ state: 'hidden' });
      assert.equal(await widget.evaluate(() => document.activeElement.id), 'noah-launcher');
      const widgetAudit = await new AxeBuilder({ page: widget }).include('#noah-launcher').withTags(['wcag2a', 'wcag2aa', 'wcag21aa']).analyze();
      assert.equal(widgetAudit.violations.length, 0);
      return { sharedSessionLoaded: true, hiddenPanelIsNotVisible: true, imeSafe: true, escapeRestoresFocus: true };
    } finally { await widget.close(); }
  });

  await check('Two-tab Noah deletion clears the floating widget immediately and drops a late private reply', async () => {
    const widget = await context.newPage(), peer = await context.newPage();
    let release, arrived;
    const gate = new Promise(resolve => { release = resolve; }), intercepted = new Promise(resolve => { arrived = resolve; });
    const privateQuestion = 'qaWidgetDeleteSentinelZyxwvu', lateAnswer = 'qaLateWidgetAnswerSentinelZyxwvu';
    const handler = async route => { arrived(); await gate; await route.fulfill({ status: 200, contentType: 'application/json', body: JSON.stringify({ reply: lateAnswer }) }); };
    try {
      await widget.goto(baseURL + '/about/', { waitUntil: 'networkidle' }); await widget.waitForFunction(() => window.IL?.noahAI?.session && document.getElementById('noah-launcher'));
      await dismissOnboarding(widget);
      await visitNoah(peer); await peer.evaluate(() => window.IL.noahAI.session.clearAll());
      await widget.route('**/api/noah', handler); await widget.locator('#noah-launcher').click();
      await widget.locator('#noah-input').fill(privateQuestion); await widget.locator('#noah-send').click(); await intercepted;
      assert.match(await widget.locator('#noah-msgs').innerText(), new RegExp(privateQuestion));
      await peer.evaluate(() => window.IL.noahAI.session.clearAll());
      await widget.waitForFunction(text => !document.getElementById('noah-msgs').textContent.includes(text), privateQuestion);
      assert.equal((await widget.evaluate(() => window.IL.noahAI.session.snapshot())).conversation.length, 0);
      release(); await widget.waitForFunction(() => !document.getElementById('noah-send').disabled);
      const text = await widget.locator('#noah-msgs').innerText();
      assert.equal(text.includes(privateQuestion), false); assert.equal(text.includes(lateAnswer), false);
      assert.equal((await widget.evaluate(() => window.IL.noahAI.session.snapshot())).conversation.length, 0);
      await widget.unroute('**/api/noah', handler); await widget.locator('#noah-input').fill('hello'); await widget.locator('#noah-send').click();
      await widget.waitForFunction(() => !document.getElementById('noah-send').disabled);
      assert.equal(await widget.locator('.noah-msg').count(), 2);
      assert.equal((await widget.evaluate(() => window.IL.noahAI.session.snapshot())).conversation.length, 2);
      return { deletedQuestionVisible: false, lateAnswerVisible: false, savedAfterDeletion: 0, subsequentConversationMessages: 2, duplicateAssistantMessages: 0 };
    } finally { release(); await widget.unroute('**/api/noah', handler); await widget.close(); await peer.close(); }
  });

  await check('Captures desktop, ultrawide and mobile /noah/ screenshots', async () => {
    await sendNoah(page, 'What should I learn first?');
    for (const size of [{ width: 1920, height: 1080, name: 'noah-1920.png' }, { width: 5120, height: 1440, name: 'noah-5120.png' }, { width: 360, height: 800, name: 'noah-mobile.png' }]) {
      await page.setViewportSize({ width: size.width, height: size.height });
      await page.evaluate(() => { if (document.activeElement instanceof HTMLElement) document.activeElement.blur(); });
      await page.screenshot({ path: path.join(shots, size.name), fullPage: true });
      results.screenshots.push({ path: path.relative(root, path.join(shots, size.name)).replaceAll('\\', '/'), cssWidth: size.width, cssHeight: size.height, fullPage: true });
    }
    return { count: results.screenshots.length };
  });

  const jobs = await context.newPage();
  jobs.on('pageerror', error => results.pageErrors.push('Jobs: ' + error.message));
  const jobsRequests = [];
  jobs.on('request', request => jobsRequests.push(request.url()));
  await check('Jobs Suite boots unsigned, lists fixture sources, and keeps coach links on /noah/', async () => {
    await jobs.goto(baseURL + '/jobs/', { waitUntil: 'networkidle' });
    await jobs.waitForFunction(() => document.getElementById('acct-state') && document.getElementById('search-form'));
    await dismissOnboarding(jobs);
    assert.match(await jobs.locator('#acct-state').innerText(), /Not signed in|on this device|Session check unavailable/);
    assert.equal(await jobs.locator('body').getAttribute('data-jobs-suite'), '');
    assert.equal(await jobs.locator('.jl-coach a[href="/noah/"]').count() > 0, true);
    await jobs.waitForFunction(() => document.getElementById('source-status')?.textContent.includes('QA fixture board'));
    assert.match(await jobs.locator('#source-status').innerText(), /QA fixture board/);
    assert.equal(await jobs.locator('#jobs-workspace').count(), 0);
    return { unsigned: true, fixtureSources: true, retiredWorkspaceAbsent: true };
  });

  await check('Jobs search renders escaped fixture cards, tracks on device, and never executes listing markup', async () => {
    await jobs.locator('#q').fill('devops');
    await jobs.locator('#search-form').evaluate(form => form.requestSubmit());
    await jobs.locator('.jl-job').first().waitFor({ state: 'visible' });
    assert.equal(await jobs.locator('.jl-job').count(), JOB_FIXTURES.length);
    assert.match(await jobs.locator('#search-status').innerText(), /canonical listings/);
    const support = jobs.locator('.jl-job').filter({ hasText: 'QA Support Fixture' });
    assert.equal(await support.locator('img,script').count(), 0);
    assert.equal(await jobs.evaluate(() => window.qaJobInjected === true), false);
    assert.match(await support.locator('h3').innerText(), /QA Support Fixture/);
    await jobs.locator('.jl-job').first().getByRole('button', { name: '+ Track' }).click();
    await jobs.locator('.jl-tabs [data-tab="tracker"]').click();
    await jobs.locator('#tracker-table').waitFor({ state: 'visible' });
    assert.match(await jobs.locator('#tracker-body').innerText(), /QA Junior DevOps Fixture/);
    const stored = await jobs.evaluate(() => JSON.parse(localStorage.getItem('il-jobs-tracker') || '[]'));
    assert.equal(stored.length, 1); assert.equal(stored[0].job_title, 'QA Junior DevOps Fixture');
    await jobs.reload({ waitUntil: 'networkidle' });
    await jobs.locator('.jl-tabs [data-tab="tracker"]').click();
    assert.match(await jobs.locator('#tracker-body').innerText(), /QA Junior DevOps Fixture/);
    return { fixtureListings: JOB_FIXTURES.length, markupEscaped: true, trackedOnDevice: true, trackerSurvivedReload: true };
  });

  await check('Job Profile saves on this device and survives reload without an account', async () => {
    await jobs.locator('.jl-tabs [data-tab="profile"]').click();
    await jobs.locator('#pf-name').fill('Ada Lovelace');
    await jobs.locator('#pf-skills').fill('Python, PowerShell');
    await jobs.locator('#profile-form button[type=submit]').click();
    assert.match(await jobs.locator('#profile-status').innerText(), /saved on this device/i);
    await jobs.reload({ waitUntil: 'networkidle' });
    await jobs.locator('.jl-tabs [data-tab="profile"]').click();
    assert.equal(await jobs.locator('#pf-name').inputValue(), 'Ada Lovelace');
    assert.equal(await jobs.locator('#pf-skills').inputValue(), 'Python, PowerShell');
    const profile = await jobs.evaluate(() => JSON.parse(localStorage.getItem('il-jobs-profile') || 'null'));
    assert.equal(profile.name, 'Ada Lovelace');
    return { savedLocally: true, survivedReload: true };
  });

  await check('Jobs desktop and mobile accessibility plus responsive 360/768/1920/5120 layouts', async () => {
    await jobs.locator('.jl-tabs [data-tab="search"]').click();
    const detail = [];
    for (const size of sizes) {
      await jobs.setViewportSize(size);
      const dimensions = await overflowOf(jobs);
      assert.ok(dimensions.documentWidth <= dimensions.width + 1 && dimensions.bodyWidth <= dimensions.width + 1, JSON.stringify(dimensions)); detail.push(dimensions);
      if (size.width === 360 || size.width === 1920) {
        const jobsAudit = await audit(jobs, 'jobs-' + size.width);
        detail.push(jobsAudit);
        await jobs.evaluate(() => { if (document.activeElement instanceof HTMLElement) document.activeElement.blur(); });
        const name = size.width === 360 ? 'jobs-mobile.png' : 'jobs-1920.png'; await jobs.screenshot({ path: path.join(shots, name), fullPage: true });
        results.screenshots.push({ path: path.relative(root, path.join(shots, name)).replaceAll('\\', '/'), cssWidth: size.width, cssHeight: size.height, fullPage: true });
      }
    }
    return { dimensions: detail, auditedWidths: [360, 1920] };
  });

  await check('Homepage Jobs and Noah navigation remains reachable within 360/1024/1280/1920 layouts', async () => {
    const home = await context.newPage(), detail = [];
    try {
      await home.goto(baseURL + '/', { waitUntil: 'networkidle' });
      const skippedOnboarding = await dismissOnboarding(home);
      results.onboardingSkippedOnHomepage = skippedOnboarding;
      for (const width of [360, 1024, 1280, 1920]) {
        await home.setViewportSize({ width, height: 900 });
        const dimensions = await home.locator('.il-pillnav').evaluate(nav => {
          const rect = nav.getBoundingClientRect(); return { width: innerWidth, left: rect.left, right: rect.right, documentWidth: document.documentElement.scrollWidth };
        });
        assert.ok(dimensions.left >= -1 && dimensions.right <= width + 1, JSON.stringify(dimensions)); detail.push(dimensions);
        const desktop = home.locator('.il-pillnav__links a[href="/jobs/"]');
        if (await desktop.isVisible()) {
          assert.equal(await home.locator('.il-pillnav__links a[href="/noah/"]').isVisible(), true);
        } else {
          const menu = home.locator('.il-menu'); await menu.locator('summary').click();
          assert.equal(await menu.locator('a[href="/jobs/"]').isVisible(), true); assert.equal(await menu.locator('a[href="/noah/"]').isVisible(), true);
          const sheet = await menu.locator('.il-menu__sheet').boundingBox(); assert.ok(sheet.x >= -1 && sheet.x + sheet.width <= width + 1);
          await menu.locator('summary').click();
        }
      }
      await home.setViewportSize({ width: 1920, height: 1080 });
      await Promise.all([
        home.waitForURL(url => new URL(url).pathname === '/jobs/'),
        home.locator('.il-pillnav__links a[href="/jobs/"]').click()
      ]);
      await home.locator('body[data-jobs-suite]').waitFor({ state: 'attached' });
      await home.locator('#search-form').waitFor({ state: 'visible' });
      assert.equal(new URL(home.url()).pathname, '/jobs/');
      return { bounds: detail, jobsReachedByNavigation: true };
    } finally { await home.close(); }
  });
  await jobs.close();
  await check('No uncaught workspace JavaScript errors', async () => { assert.deepEqual(results.pageErrors, []); return { errors: 0 }; });
} catch (error) {
  results.fatal = error.stack || error.message;
  console.error(error.stack || error.message);
} finally {
  if (context) await context.close(); if (browser) await browser.close(); if (server) await new Promise(resolve => server.close(resolve));
  results.finishedAt = new Date().toISOString(); results.passed = !results.fatal && results.checks.every(c => c.passed);
  results.total = results.checks.length; results.passCount = results.checks.filter(c => c.passed).length;
  await writeFile(path.join(evidence, 'noah-browser.json'), JSON.stringify(results, null, 2) + '\n');
  console.log(`${results.passCount}/${results.total} browser checks passed. Evidence: test-results/noah-browser.json`);
  if (!results.passed) process.exitCode = 1;
}
