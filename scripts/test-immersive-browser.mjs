/** Immersive 3D browser check (2026-10-06; +4 CKA sims & shuffled options 2026-10-07; +6 CKA drills, keyed answers by index 2026-10-08; +remediation loop 2026-10-13; +WebXR entry 2026-10-14; +in-headset world HUD 2026-10-15; +in-scene CLI lab 2026-10-16; +Lab Muse coach, reduced-motion drills, verdict tones 2026-10-19; +Gateway API drill, ConfigMap/Secret CLI pack, CKA blueprint score 2026-10-21; +hands-on Troubleshooting paper 2026-10-28; +CKS track: new authored cks-pod-security.glb drill, CLI pack, timed CKS paper 2026-10-29; +CKS supply chain: new authored cks-supply-chain.glb drill, CLI pack, CKS paper at 6/6 domains 2026-11-02; +CKS runtime security: new authored cks-runtime-security.glb drill (Falco, AppArmor, immutable containers), CLI pack 2026-11-03; +CKS cluster setup: new authored cks-cluster-hardening.glb drill (CIS benchmark / kube-bench), CLI pack 2026-11-04; +CKS static analysis: new authored cks-static-analysis.glb drill (kubesec, KubeLinter, CI gate), CLI pack 2026-11-05; +CKS sandboxed runtimes: new authored cks-sandbox-runtime.glb drill (RuntimeClass, gVisor, containerd handler, overhead), CLI pack 2026-11-06; +hands-on CKS paper over the authored CKS scenes, CKS review queue 2026-11-09; +seeded CKS paper variants 2026-11-10; +multi-node CIS tasks (ssh node01) and seeded fault variants 2026-11-11; +CKS paper kubeconfig contexts, scene dimmed off-context 2026-11-13): authored .glb really renders, LOD1 skipped, sims change the scene.
 * npm run test:immersive:browser   — disposable headless Chromium, local static server, no network writes.
 */
import assert from 'node:assert/strict';
import { createServer } from 'node:http';
import { readFile, stat, mkdir } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
import { chromium } from 'playwright';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const docs = path.join(root, 'docs');
const shots = path.join(root, 'deploy-shots');
await mkdir(shots, { recursive: true });
const MIME = { '.html': 'text/html; charset=utf-8', '.js': 'application/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.json': 'application/json', '.svg': 'image/svg+xml', '.png': 'image/png', '.glb': 'model/gltf-binary' };
const server = createServer(async (req, res) => {
  try {
    let target = path.resolve(docs, '.' + decodeURIComponent(new URL(req.url, 'http://x').pathname));
    if (!target.startsWith(docs)) { res.writeHead(403); return res.end(); }
    if ((await stat(target)).isDirectory()) target = path.join(target, 'index.html');
    res.writeHead(200, { 'Content-Type': MIME[path.extname(target)] || 'application/octet-stream', 'Cache-Control': 'no-store' });
    res.end(await readFile(target));
  } catch { res.writeHead(404); res.end('nf'); }
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const base = 'http://127.0.0.1:' + server.address().port;
const browser = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 } });
await ctx.route(/^https?:\/\/(?!127\.0\.0\.1)/, r => r.abort());
let failed = 0;
async function check(name, fn) {
  if (process.env.IL_ONLY && !name.includes(process.env.IL_ONLY)) return; /* IL_ONLY=<substring> runs a subset locally */
  try { const d = await fn(); console.log('PASS ' + name + (d ? ' — ' + d : '')); }
  catch (e) { failed++; console.error('FAIL ' + name + ': ' + e.message); }
}
async function open(p) {
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  await page.goto(base + p, { waitUntil: 'load' });
  return { page, errors };
}
const waitAuthored = (page, n) => page.waitForFunction(k => document.querySelectorAll('.il-immersive__badge[data-il-mesh="authored"]').length >= k, n, { timeout: 30000 });

await check('/immersive/: every authored-glb stage renders authored meshes; WebGL contexts stay under the browser cap', async () => {
  const { page, errors } = await open('/immersive/');
  const warnings = [];
  page.on('console', m => { if (/Too many active WebGL contexts/.test(m.text())) warnings.push(m.text()); });
  const hosts = page.locator('[data-gltf$=".glb"]');
  const want = await hosts.count();
  let maxAwake = 0;
  for (let i = 0; i < want; i++) {
    const h = hosts.nth(i);
    await h.scrollIntoViewIfNeeded();
    await h.locator('.il-immersive__badge[data-il-mesh="authored"]').waitFor({ timeout: 30000 });
    maxAwake = Math.max(maxAwake, await page.evaluate(() => document.querySelectorAll('[data-il-gl="awake"]').length));
  }
  const info = await page.evaluate(() => ({
    authored: document.querySelectorAll('.il-immersive__badge[data-il-mesh="authored"]').length,
    delegated: document.querySelectorAll('[data-il-delegated="immersive-3d"]').length,
    lies: [...document.querySelectorAll('[data-imm-engine]')].filter(e => /Three\/glTF/.test(e.textContent)).length,
    lodCaps: [...document.querySelectorAll('.il-immersive__captions')].filter(c => /LOD1 skipped/.test(c.textContent)).length,
    uniqueGlb: new Set([...document.querySelectorAll('[data-gltf]')].map(h => h.getAttribute('data-gltf'))).size,
    psGltf: document.querySelectorAll('[data-engine="unreal"][data-gltf]').length
  }));
  assert.equal(info.authored, want, 'authored stages');
  assert.equal(info.delegated, 4, 'grid stages delegated');
  assert.equal(info.lies, 0, 'no "Three/glTF" label on procedural stages');
  assert.ok(info.lodCaps >= 10, 'LOD1 skip reported in captions');
  assert.ok(info.uniqueGlb >= 15, 'curriculum-sync must not collapse hosts onto one .glb (got ' + info.uniqueGlb + ')');
  assert.equal(info.psGltf, 0, 'Unreal PS stub must not be stamped with a glTF');
  assert.ok(maxAwake <= 10, 'awake contexts ' + maxAwake);
  assert.deepEqual(warnings, [], 'context-cap warnings');
  assert.deepEqual(errors, []);
  await page.close();
  return `${info.authored}/${want} authored · ${info.delegated} delegated · ${info.uniqueGlb} distinct glb · max ${maxAwake} live contexts`;
});

for (const [sim, scenario, expectVerdict] of [['aws-az-failure', 'single-az-db', 'down'], ['iam-eval', 'deny-wins', 'explicit-deny'], ['etcd-quorum', 'lose-two', 'down'],
  ['netpol-isolation', 'flannel', 'down'], ['rbac-authz', 'clusterrole-rb', 'degraded'], ['sched-taints', 'untaint', 'healthy'], ['hpa-scale', 'cap', 'degraded'],
  ['storage-csi', 'reclaim-retain', 'released'], ['ingress-routing', 'no-endpoints', 'degraded'], ['gateway-api', 'no-refgrant', 'degraded'], ['config-propagation', 'missing-key', 'down'],
  ['cni-network', 'no-cni', 'down'], ['mesh-mtls', 'strict-plain', 'down'], ['control-plane-failure', 'api-down', 'down'], ['node-troubleshoot', 'disk-pressure', 'degraded'], ['service-dns', 'corefile', 'down'], ['cks-pod-security', 'rbac-admin', 'exposed'], ['cks-supply-chain', 'critical-cve', 'exposed'], ['cks-runtime-security', 'falco-alert', 'exposed'], ['cks-cluster-hardening', 'no-restart', 'exposed'], ['cks-static-analysis', 'no-gate', 'exposed'], ['cks-sandbox-runtime', 'runc-kernel-bug', 'exposed'], ['cks-image-trust', 'ns-not-included', 'exposed']]) {
  await check(`sim ${sim}: predict → reveal changes scene state (${scenario} → ${expectVerdict})`, async () => {
    const { page, errors } = await open('/immersive/');
    await page.locator(`[data-il-sim="${sim}"]`).scrollIntoViewIfNeeded();
    const host = page.locator(`[data-il-sim-ready="${sim}"]`);
    await host.waitFor({ timeout: 30000 });
    const before = await host.getAttribute('data-il-sim-verdict');
    await host.locator(`[data-il-sim-scenario="${scenario}"]`).click();
    assert.equal(await host.getAttribute('data-il-sim-verdict'), before, 'scene must not change before the prediction');
    /* Click the keyed answer by its original index (answers are no longer always option 0). */
    const key = await page.evaluate(([id, scId]) => window.ILImmersiveSims.get(id).scenarios.find(x => x.id === scId).predict.answer, [sim, scenario]);
    await host.locator(`[data-il-sim-option="${key}"]`).click();
    assert.equal(await host.getAttribute('data-il-sim-verdict'), expectVerdict);
    const res = await host.locator('.il-immersive__sim-result').textContent();
    assert.match(res, /^Correct\./);
    const stored = await page.evaluate(() => JSON.parse(localStorage.getItem('il.immersiveSims.v1') || '{}'));
    assert.equal(stored[sim].correct, 1);
    await host.scrollIntoViewIfNeeded();
    await page.waitForTimeout(900);
    await host.screenshot({ path: path.join(shots, `immersive-sim-${sim}.png`) });
    assert.deepEqual(errors, []);
    await page.close();
    return `${before} → ${expectVerdict}`;
  });
}

await check('AZ toggle: lose us-east-1a with Multi-AZ → degraded + ASG surge revealed', async () => {
  const { page } = await open('/immersive/');
  await page.locator('[data-il-sim="aws-az-failure"]').scrollIntoViewIfNeeded();
  const host = page.locator('[data-il-sim-ready="aws-az-failure"]');
  await host.waitFor({ timeout: 30000 });
  await host.locator('[data-il-sim-toggle="azA"]').click();
  assert.equal(await host.getAttribute('data-il-sim-verdict'), 'degraded');
  const shown = await page.evaluate(() => {
    const el = document.querySelector('[data-il-sim-ready="aws-az-failure"]');
    return el._ilImmersive._authored.filter(v => /^sim-az-b-ec2-surge-\d$/.test(v.name) && v.simStyle && !v.simStyle.hide).length;
  });
  assert.equal(shown, 2);
  await page.close();
  return 'surge nodes visible: ' + shown;
});

await check('RBAC toggle: RoleBinding → ClusterRoleBinding grants cluster-scoped nodes → allow', async () => {
  const { page } = await open('/immersive/');
  await page.locator('[data-il-sim="rbac-authz"]').scrollIntoViewIfNeeded();
  const host = page.locator('[data-il-sim-ready="rbac-authz"]');
  await host.waitFor({ timeout: 30000 });
  assert.equal(await host.getAttribute('data-il-sim-verdict'), 'degraded');
  await host.locator('[data-il-sim-toggle="b2Cluster"]').click();
  assert.equal(await host.getAttribute('data-il-sim-verdict'), 'allow');
  const order = await host.evaluate(el => { el.querySelector('[data-il-sim-scenario="wrong-ns"]').click(); return [...el.querySelectorAll('[data-il-sim-option]')].map(b => b.getAttribute('data-il-sim-option')).join(''); });
  assert.equal([...order].sort().join(''), '012', 'options are a permutation of original indices');
  await page.close();
  return 'degraded → allow · option order ' + order;
});

await check('Storage toggle: delete a PVC still mounted → Terminating (pvc-protection), pod keeps I/O', async () => {
  const { page, errors } = await open('/immersive/');
  await page.locator('[data-il-sim="storage-csi"]').scrollIntoViewIfNeeded();
  const host = page.locator('[data-il-sim-ready="storage-csi"]');
  await host.waitFor({ timeout: 30000 });
  assert.equal(await host.getAttribute('data-il-sim-verdict'), 'healthy');
  await host.locator('[data-il-sim-toggle="pvcDeleted"]').click();
  assert.equal(await host.getAttribute('data-il-sim-verdict'), 'terminating');
  const st = await host.evaluate(el => { const a = el._ilImmersive._authored; const f = n => a.find(v => v.name === n).simStyle; return { pvc: f('pvc-1').hide, bead: f('io-bead-0').hide, pv: f('pv-1').hide }; });
  assert.deepEqual(st, { pvc: false, bead: false, pv: false });
  await host.locator('[data-il-sim-toggle="podDeleted"]').click();
  assert.equal(await host.getAttribute('data-il-sim-verdict'), 'data-deleted', 'pod gone → reclaim Delete runs');
  assert.equal(await host.evaluate(el => el._ilImmersive._authored.find(v => v.name === 'pv-1').simStyle.hide), true);
  /* 2026-10-19 (#24 Codex review): the deleted disk vanishes, and the badge is styled as unsafe, not healthy cyan. */
  assert.deepEqual(await host.evaluate(el => ['backend-disk-1', 'platter-1'].map(n => el._ilImmersive._authored.find(v => v.name === n).simStyle.hide)), [true, true]);
  const badge = host.locator('.il-immersive__sim-verdict');
  assert.equal(await badge.getAttribute('data-tone'), 'bad');
  assert.notEqual(await badge.evaluate(b => getComputedStyle(b).color), 'rgb(94, 234, 212)', 'data-deleted is not healthy cyan');
  assert.deepEqual(errors, []);
  await page.close();
  return 'healthy → terminating → data-deleted';
});

await check('Mesh toggle: pods pre-date the injection label → sidecar-0 hidden; STRICT rejects; PERMISSIVE accepts plaintext', async () => {
  const { page, errors } = await open('/immersive/');
  await page.locator('[data-il-sim="mesh-mtls"]').scrollIntoViewIfNeeded();
  const host = page.locator('[data-il-sim-ready="mesh-mtls"]');
  await host.waitFor({ timeout: 30000 });
  const sidecarHidden = () => host.evaluate(el => el._ilImmersive._authored.filter(v => v.name === 'sidecar-0').every(v => v.simStyle && v.simStyle.hide));
  assert.equal(await sidecarHidden(), false);
  await host.locator('[data-il-sim-toggle="restarted"]').click();
  assert.equal(await sidecarHidden(), true);
  assert.equal(await host.getAttribute('data-il-sim-verdict'), 'down');
  await host.locator('[data-il-sim-toggle="strict"]').click();
  assert.equal(await host.getAttribute('data-il-sim-verdict'), 'degraded');
  assert.match(await host.locator('.il-immersive__captions').first().textContent(), /plaintext accepted/);
  assert.deepEqual(errors, []);
  await page.close();
  return 'sidecar hidden · STRICT down → PERMISSIVE degraded';
});

await check('Ingress + CNI + control-plane toggles re-derive the authored scene', async () => {
  const { page, errors } = await open('/immersive/');
  const out = [];
  for (const [sim, toggle, want] of [['ingress-routing', 'controller', 'down'], ['ingress-routing', 'controller', 'healthy'], ['ingress-routing', 'apiExact', 'degraded'],
    ['cni-network', 'kubeProxy', 'degraded'], ['config-propagation', 'encryptAtRest', 'healthy'], ['control-plane-failure', 'cmUp', 'degraded'], ['node-troubleshoot', 'cniOk', 'down'], ['node-troubleshoot', 'cniOk', 'healthy'], ['service-dns', 'targetPortOk', 'degraded'], ['service-dns', 'targetPortOk', 'healthy']]) {
    await page.locator(`[data-il-sim="${sim}"]`).scrollIntoViewIfNeeded();
    const host = page.locator(`[data-il-sim-ready="${sim}"]`);
    await host.waitFor({ timeout: 30000 });
    await host.locator(`[data-il-sim-toggle="${toggle}"]`).click();
    assert.equal(await host.getAttribute('data-il-sim-verdict'), want, sim + ' ' + toggle);
    out.push(sim + ':' + toggle + '→' + want);
  }
  const simHosts = page.locator('[data-il-sim]');
  const nSims = await simHosts.count();
  const matched = [];
  for (let i = 0; i < nSims; i++) {
    const h = simHosts.nth(i);
    await h.scrollIntoViewIfNeeded();
    const id = await h.getAttribute('data-il-sim');
    await page.locator(`[data-il-sim-ready="${id}"]`).waitFor({ timeout: 30000 });
    /* Off-screen stages release their WebGL context (v1.4.0) and drop _authored; wait for the
     * wake → re-upload → sim re-apply cycle instead of reading a sleeping stage. */
    await h.evaluate(el => new Promise((ok, no) => {
      const t0 = Date.now();
      (function poll() {
        if ((el._ilImmersive._authored || []).length) return ok();
        if (Date.now() - t0 > 30000) return no(new Error('stage never re-uploaded after wake'));
        setTimeout(poll, 100);
      })();
    }));
    const n = await h.evaluate(el => (el._ilImmersive._authored || []).filter(v => v.simStyle && v.simStyle.matched).length);
    assert.ok(n > 0, id + ' rules hit authored nodes');
    assert.match(await h.locator('.il-immersive__captions').first().textContent(), /sim \(rules engine, not a live system\) · authored \.glb \(\d+ nodes/, id + ' caption keeps glTF provenance');
    matched.push(id);
  }
  assert.ok(matched.length >= 13, 'sims mounted: ' + matched.length);
  assert.deepEqual(errors, []);
  await page.close();
  return out.join(' · ') + ' · ' + matched.length + ' sims mounted';
});

/* 2026-10-12 merge with main: /learn/ and the AWS/CKA path heroes were deleted in the
 * Oct 10-11 nav simplification and now 301 → /topics/ (+ /topics/cloud-devops/). The
 * immersive suite above already covers authored glTF + all 13 sims on /immersive/.
 * Keep a smoke check that the worker redirect map still names those legacy URLs. */
await check('legacy learn/path URLs remain redirected in worker (nav simplification)', async () => {
  const worker = await readFile(path.join(docs, '_worker.js'), 'utf8');
  for (const [from, to] of [['/learn', '/topics/'], ['/paths/aws-cloud-ops', '/topics/cloud-devops/'],
    ['/paths/aws-cloud-practitioner-plus', '/topics/cloud-devops/'], ['/paths/k8s-cka-exceed', '/topics/cloud-devops/']]) {
    const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    assert.match(worker, new RegExp('"' + esc(from) + '"\\s*:\\s*"' + esc(to) + '"'), from + ' → ' + to);
  }
  return '4 legacy redirects intact';
});

await check('/immersive/exam/: lobby lists pool and a paper can be started', async () => {
  const { page, errors } = await open('/immersive/exam/');
  const pool = await page.locator('[data-il-exam-pool]').textContent();
  assert.ok(Number(pool) >= 40, 'pool ' + pool);
  await page.locator('[data-il-exam-start]').first().click();
  await page.locator('[data-il-exam-run]:not([hidden])').waitFor({ timeout: 15000 });
  await page.locator('[data-il-exam-option]').first().waitFor({ timeout: 30000 });
  // Answer with whatever option 0 is on screen — just prove commit advances or scores.
  const before = await page.locator('[data-il-exam-progress]').textContent();
  await page.locator('[data-il-exam-option]').first().click();
  await page.waitForTimeout(1600);
  const after = await page.locator('[data-il-exam-progress]').textContent();
  const finished = await page.locator('html').getAttribute('data-il-exam-finished');
  assert.ok(after !== before || finished, 'exam progressed or finished');
  assert.deepEqual(errors, []);
  await page.close();
  return 'pool ' + pool + ' · ' + before + ' → ' + (after || finished);
});

/* 2026-10-13 adaptive remediation loop: drills + exam papers feed an on-device SR queue that re-serves the 3D checkpoint. */
const keyFor = (page, qText) => page.evaluate((q) => {
  const S = window.ILImmersiveSims;
  for (const id of S.list()) for (const sc of S.get(id).scenarios) if (sc.predict && sc.predict.q === q) return { sim: id, sc: sc.id, answer: sc.predict.answer, n: sc.predict.options.length };
  return null;
}, qText);

/* 2026-10-29: CKS paper — the CKS button draws only CKS-mapped checkpoints and scores the 6 official CKS domains.
 * 2026-11-02: Supply Chain Security has its drill, so a clean paper covers all 6 domains (100% of the weight). */
await check('/immersive/exam/: CKS paper (8 · 12:00) scores the 6 official CKS domains; since 2026-11-02 every domain is on the paper (Supply Chain via cks-supply-chain)', async () => {
  const { page, errors } = await open('/immersive/exam/');
  await page.evaluate(() => localStorage.clear());
  await page.reload({ waitUntil: 'load' });
  const poolCks = Number(await page.locator('[data-il-exam-pool-cks]').textContent());
  const want = await page.evaluate(() => window.ILImmersiveExam.pool(window.ILImmersiveSims, 'CKS').length);
  assert.equal(poolCks, want);
  assert.ok(poolCks >= 50, 'CKS pool ' + poolCks + ' (15 on 2026-10-29 + 7 supply-chain + 7 runtime-security + 7 CIS-benchmark + 7 static-analysis + 7 sandboxed-runtime checkpoints)');
  await page.locator('[data-il-exam-start][data-track="CKS"]').click();
  await page.locator('[data-il-exam-run]:not([hidden])').waitFor({ timeout: 15000 });
  assert.equal(await page.locator('html').getAttribute('data-il-exam-track'), 'CKS');
  assert.match(await page.locator('[data-il-exam-timer]').textContent(), /^1[12]:\d\d$/);
  const sims = new Set();
  for (let i = 0; i < 8; i++) {
    await page.waitForFunction(n => document.querySelector('[data-il-exam-progress]').textContent === 'Q ' + n + '/8', i + 1, { timeout: 30000 });
    await page.locator('[data-il-exam-option]').first().waitFor({ timeout: 30000 });
    const k = await keyFor(page, await page.locator('[data-il-exam-q]').textContent());
    assert.ok(k && ['cks-pod-security', 'cks-supply-chain', 'cks-runtime-security', 'cks-cluster-hardening', 'cks-static-analysis', 'cks-sandbox-runtime', 'cks-image-trust', 'netpol-isolation', 'rbac-authz'].includes(k.sim), 'CKS pool only: ' + (k && k.sim));
    sims.add(k.sim);
    await page.locator(`[data-il-exam-option="${k.answer}"]`).click();
  }
  await page.locator('[data-il-exam-done]:not([hidden])').waitFor({ timeout: 15000 });
  /* Two drills now feed Minimize Microservice Vulnerabilities and Supply Chain Security, and each domain draws one of its own checkpoints, so assert the domain's drills, not one named drill. */
  assert.ok(sims.has('cks-pod-security') || sims.has('cks-sandbox-runtime'), 'a Minimize Microservice Vulnerabilities drill is on the paper');
  assert.ok(sims.has('cks-supply-chain') || sims.has('cks-static-analysis') || sims.has('cks-image-trust'), 'a Supply Chain Security drill is on the paper');
  assert.equal(await page.locator('html').getAttribute('data-il-exam-score'), '8/8');
  assert.equal(await page.locator('[data-il-exam-blueprint] tbody tr').count(), 6);
  assert.doesNotMatch(await page.locator('[data-il-exam-bp-domain="Supply Chain Security"]').textContent(), /not on this paper/);
  assert.equal(await page.locator('[data-il-exam-weighted]').textContent(), 'Blueprint-weighted score: 100% over the domains this paper covered (100% of the CKS weight).');
  assert.match(await page.locator('[data-il-exam-blueprint-title]').textContent(), /Official CNCF CKS blueprint/);
  assert.match(await page.locator('[data-il-exam-blueprint-honesty]').textContent(), /Every CKS domain has at least one drill since 2026-11-02/);
  assert.match(await page.locator('[data-il-exam-history]').textContent(), /\(CKS\): 8\/8/);
  await page.screenshot({ path: path.join(shots, 'immersive-exam-cks.png'), fullPage: false });
  assert.deepEqual(errors, []);
  await page.close();
  return 'CKS pool ' + poolCks + ' · 8/8 · 6/6 domains · 100% of the CKS weight';
});

await check('/immersive/: a free-play CKA drill miss lands in the review queue (box 0, due now) and the badge updates', async () => {
  const { page, errors } = await open('/immersive/');
  await page.evaluate(() => localStorage.clear());
  await page.reload({ waitUntil: 'load' });
  await page.locator('[data-il-sim="etcd-quorum"]').scrollIntoViewIfNeeded();
  const host = page.locator('[data-il-sim-ready="etcd-quorum"]');
  await host.waitFor({ timeout: 30000 });
  await host.locator('[data-il-sim-scenario="lose-two"]').click();
  const key = await page.evaluate(() => window.ILImmersiveSims.get('etcd-quorum').scenarios.find(x => x.id === 'lose-two').predict.answer);
  const wrong = (key + 1) % 2;
  await host.locator(`[data-il-sim-option="${wrong}"]`).click();
  const card = await page.evaluate(() => JSON.parse(localStorage.getItem('il.immersiveReview.v1')).cards['etcd-quorum::lose-two']);
  assert.equal(card.box, 0);
  assert.equal(card.lapses, 1);
  assert.equal(card.src.drill, 1);
  await page.waitForFunction(() => /1 due now/.test(document.querySelector('[data-il-review-due-badge]').textContent), null, { timeout: 5000 });
  /* AWS / mesh drills stay out of the CKA queue. */
  await page.locator('[data-il-sim="iam-eval"]').scrollIntoViewIfNeeded();
  const iam = page.locator('[data-il-sim-ready="iam-eval"]');
  await iam.waitFor({ timeout: 30000 });
  await iam.locator('[data-il-sim-scenario="deny-wins"]').click();
  await iam.locator('[data-il-sim-option="0"]').click();
  const n = await page.evaluate(() => Object.keys(JSON.parse(localStorage.getItem('il.immersiveReview.v1')).cards).length);
  assert.equal(n, 1, 'IAM drill not in CKA queue');
  assert.deepEqual(errors, []);
  await page.close();
  return 'etcd-quorum::lose-two box 0 · badge "1 due now" · AWS excluded';
});

await check('exam → remediation → 3D review: missed paper items are re-served on the authored scene, then rescheduled', async () => {
  const { page, errors } = await open('/immersive/exam/');
  let step = 'exam', total = 0, boxes = [];
  try {
  await page.evaluate(() => localStorage.clear());
  await page.reload({ waitUntil: 'load' });
  await page.locator('[data-il-exam-start][data-count="5"]').click();
  await page.locator('[data-il-exam-run]:not([hidden])').waitFor({ timeout: 15000 });
  for (let i = 0; i < 5; i++) {
    await page.waitForFunction(n => document.querySelector('[data-il-exam-progress]').textContent === 'Q ' + n + '/5', i + 1, { timeout: 30000 });
    await page.locator('[data-il-exam-option]').first().waitFor({ timeout: 30000 });
    const k = await keyFor(page, await page.locator('[data-il-exam-q]').textContent());
    assert.ok(k, 'question maps to a sim scenario');
    /* Answer wrong on purpose: every item should come back as a relearn card. */
    step = 'exam Q' + (i + 1);
    await page.locator(`[data-il-exam-option="${(k.answer + 1) % k.n}"]`).click();
  }
  await page.locator('[data-il-exam-done]:not([hidden])').waitFor({ timeout: 15000 });
  assert.equal(await page.locator('[data-il-exam-remediate]').getAttribute('data-lapses'), '5');
  assert.match(await page.locator('[data-il-exam-remediate]').textContent(), /5 checkpoints scheduled on this device · 5 to relearn now/);
  assert.match(await page.locator('[data-il-exam-adaptive-note]').textContent(), /weakest on-device domains: /);
  await page.locator('[data-il-exam-remediate-link]').click();
  await page.waitForURL(/\/immersive\/review\/$/);
  await page.locator('[data-il-review-due]').waitFor();
  assert.equal(await page.locator('[data-il-review-due]').textContent(), '5');
  assert.equal(await page.locator('[data-il-review-exams]').textContent(), '1');
  assert.match(await page.locator('[data-il-review-plan]').textContent(), /5 relearn \(missed\)/);
  assert.ok(await page.locator('[data-il-review-mastery] tbody tr').count() >= 7, 'mastery rows');
  step = 'review start';
  await page.locator('[data-il-review-start]').click();
  await page.locator('[data-il-review-run]:not([hidden])').waitFor({ timeout: 15000 });
  assert.match(await page.locator('[data-il-review-reason]').textContent(), /Relearn — missed 1× \(incl\. timed exam\)/);
  const stage = page.locator('[data-il-review-stage]');
  const k0 = await keyFor(page, await page.locator('[data-il-review-q]').textContent());
  await page.waitForFunction(id => document.querySelector('[data-il-review-stage]').getAttribute('data-il-sim-ready') === id, k0.sim, { timeout: 30000 });
  await stage.locator('.il-immersive__badge[data-il-mesh="authored"]').waitFor({ timeout: 30000 });
  const before = await stage.getAttribute('data-il-sim-verdict');
  await page.locator(`[data-il-review-option="${k0.answer}"]`).click();
  const fb = await page.locator('[data-il-review-feedback]').textContent();
  assert.match(fb, /^Correct\. .* Box 0 → 1\. Next review in 10 min\.$/);
  const after = await stage.getAttribute('data-il-sim-verdict');
  const expected = await page.evaluate(([id, sc]) => { const S = window.ILImmersiveSims, sim = S.get(id); return sim.derive(S.merge(sim.initial, sim.scenarios.find(x => x.id === sc).set)).verdict; }, [k0.sim, k0.sc]);
  assert.equal(after, expected, 'reveal re-derived the authored scene');
  await page.waitForTimeout(700);
  await stage.screenshot({ path: path.join(shots, 'immersive-review-card.png') });
  /* Queue = 5 relearn cards first, then weak-domain top-ups up to the 10-card session. */
  total = Number((await page.locator('[data-il-review-progress]').textContent()).split('/')[1]);
  assert.ok(total >= 5 && total <= 10, 'session size ' + total);
  for (let i = 1; i < total; i++) {
    step = 'review card ' + (i + 1);
    if (i === 5) assert.match(await page.locator('[data-il-review-reason]').textContent(), /Relearn/);
    await page.locator('[data-il-review-next-card]:not([hidden])').click();
    await page.waitForFunction(([n, t]) => document.querySelector('[data-il-review-progress]').textContent === 'Card ' + n + '/' + t, [i + 1, total], { timeout: 30000 });
    if (i >= 5) assert.match(await page.locator('[data-il-review-reason]').textContent(), /^New · (weak|untested) domain: /);
    await page.locator('[data-il-review-option]').first().waitFor({ timeout: 30000 });
    const k = await keyFor(page, await page.locator('[data-il-review-q]').textContent());
    await page.locator(`[data-il-review-option="${i === 4 ? (k.answer + 1) % k.n : k.answer}"]`).click();
  }
  await page.locator('[data-il-review-next-card]:not([hidden])').click();
  await page.locator('[data-il-review-done]:not([hidden])').waitFor({ timeout: 10000 });
  assert.equal(await page.locator('html').getAttribute('data-il-review-finished'), (total - 1) + '/' + total);
  const db = await page.evaluate(() => JSON.parse(localStorage.getItem('il.immersiveReview.v1')));
  const fromExam = Object.values(db.cards).filter(c => c.src.exam);
  boxes = fromExam.map(c => c.box).sort();
  assert.deepEqual(boxes, [0, 1, 1, 1, 1], 'four exam misses promoted to the 10-min step, one back to relearn');
  assert.ok(Object.values(db.cards).filter(c => !c.src.exam).every(c => c.box === 1 && c.src.review === 1), 'new top-up cards start at the 10-min step');
  assert.ok(Object.values(db.cards).every(c => !c.src.drill), 'exam/review stages never double-count as free-play drills');
  await page.locator('[data-il-review-again]').click();
  assert.equal(await page.locator('[data-il-review-due]').textContent(), '1');
  step = 'adaptive paper';
  await page.goto(base + '/immersive/exam/', { waitUntil: 'load' });
  await page.locator('[data-il-exam-start][data-adaptive="1"]').click();
  await page.locator('[data-il-exam-run]:not([hidden])').waitFor({ timeout: 15000 });
  assert.equal(await page.locator('html').getAttribute('data-il-exam-adaptive'), '1', 'adaptive paper used on-device focus');
  assert.deepEqual(errors, []);
  } catch (e) { e.message = '[' + step + '] ' + e.message; throw e; }
  await page.close();
  return 'paper 0/5 → 5 relearn → review ' + (total - 1) + '/' + total + ' → exam-card boxes ' + boxes.join(',') + ' · adaptive paper focused';
});

/* 2026-10-14 WebXR entry. Headless Chromium has no XR device, so the session is a scripted fake
 * (navigator.xr + XRWebGLLayer with framebuffer = null → frames draw into the real canvas via the
 * real WebGL context). This proves wiring + stereo render path + restore; it is NOT a headset demo. */
const XR_FAKE = () => {
  const frames = [];
  const persp = (aspect) => { const f = 1 / Math.tan(Math.PI / 4), n = 0.05, fa = 40, nf = 1 / (n - fa);
    return new Float32Array([f / aspect, 0, 0, 0, 0, f, 0, 0, 0, 0, (fa + n) * nf, -1, 0, 0, 2 * fa * n * nf, 0]); };
  const eye = (x) => new Float32Array([1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -x, 0, 0, 1]);
  class FakeSession extends EventTarget {
    constructor(mode) { super(); this.mode = mode; this.environmentBlendMode = mode === 'immersive-ar' ? 'alpha-blend' : 'opaque'; this._t = new Set(); this.refAsked = []; }
    updateRenderState(s) { this.renderState = s; }
    requestReferenceSpace(t) { this.refAsked.push(t); return t === 'local-floor' ? Promise.reject(new DOMException('no floor', 'NotSupportedError')) : Promise.resolve({ type: t }); }
    requestAnimationFrame(cb) {
      const id = setTimeout(() => { this._t.delete(id); if (this.ended) return;
        const views = [{ eye: 'left', projectionMatrix: persp(1), transform: { inverse: { matrix: eye(-0.032) } } },
          { eye: 'right', projectionMatrix: persp(1), transform: { inverse: { matrix: eye(0.032) } } }];
        frames.push(views.length);
        cb(performance.now(), { session: this, getViewerPose: () => ({ views }) });
        /* Same task as the draw → drawing buffer not yet presented: count non-clear pixels per eye half. */
        const gl = window.__xr.gl;
        if (gl && this.mode === 'immersive-vr') {
          const w = gl.drawingBufferWidth, h = gl.drawingBufferHeight, row = new Uint8Array(w * h * 4), lit = [0, 0];
          gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, row);
          for (let i = 0; i < w * h; i++) { const r = row[i * 4], g2 = row[i * 4 + 1], b = row[i * 4 + 2];
            if (Math.abs(r - 7) + Math.abs(g2 - 11) + Math.abs(b - 22) > 24) lit[(i % w) < w / 2 ? 0 : 1]++; }
          window.__xr.lit = lit;
        } }, 16);
      this._t.add(id); return id;
    }
    cancelAnimationFrame(id) { clearTimeout(id); }
    end() { if (this.ended) return Promise.resolve(); this.ended = true; this._t.forEach(clearTimeout);
      setTimeout(() => this.dispatchEvent(new Event('end')), 0); return Promise.resolve(); }
  }
  window.__xr = { frames, requests: [], compat: 0, layers: 0 };
  WebGLRenderingContext.prototype.makeXRCompatible = function () { window.__xr.compat++; return Promise.resolve(); };
  window.XRWebGLLayer = class { constructor(session, gl, opts) { window.__xr.layers++; window.__xr.gl = gl; this.opts = opts; this.framebuffer = null; this.w = gl.drawingBufferWidth; this.h = gl.drawingBufferHeight; }
    getViewport(v) { return { x: v.eye === 'left' ? 0 : Math.floor(this.w / 2), y: 0, width: Math.floor(this.w / 2), height: this.h }; } };
  Object.defineProperty(navigator, 'xr', { configurable: true, value: Object.assign(new EventTarget(), {
    isSessionSupported: (m) => Promise.resolve(m === 'immersive-vr' || m === 'immersive-ar'),
    requestSession: (mode, init) => { const s = new FakeSession(mode); if (init.domOverlay) s.domOverlayState = { type: 'screen' }; window.__xr.requests.push({ mode, req: [...(init.requiredFeatures || [])], opt: [...(init.optionalFeatures || [])], overlay: !!(init.domOverlay && init.domOverlay.root) }); window.__xr.session = s; return Promise.resolve(s); }
  }) });
  try { localStorage.setItem('noah-onboarded', '1'); } catch (e) {}
};

async function xrContext(opts = {}, init) {
  const c = await browser.newContext({ viewport: { width: 1280, height: 900 }, ...opts });
  await c.route(/^https?:\/\/(?!127\.0\.0\.1)/, r => r.abort());
  await c.addInitScript(() => { try { localStorage.setItem('noah-onboarded', '1'); } catch (e) {} });
  if (init) await c.addInitScript(init);
  return c;
}

await check('WebXR absent (no navigator.xr): no Enter VR/AR buttons on any stage', async () => {
  const c = await xrContext({}, () => { Object.defineProperty(Navigator.prototype, 'xr', { configurable: true, get: () => undefined }); });
  const page = await c.newPage(); const errors = []; page.on('pageerror', e => errors.push(String(e)));
  await page.goto(base + '/immersive/', { waitUntil: 'load' });
  await page.waitForFunction(() => { const r = [...document.querySelectorAll('.il-immersive[data-il-xr]')]; return r.length > 0 && r.every(x => x.getAttribute('data-il-xr') !== 'probing'); }, null, { timeout: 15000 });
  const info = await page.evaluate(() => ({
    stages: document.querySelectorAll('.il-immersive[data-il-xr]').length,
    unsupported: document.querySelectorAll('.il-immersive[data-il-xr="unsupported"][data-il-xr-support="no-webxr"]').length,
    visibleBtns: [...document.querySelectorAll('[data-il-xr-enter]')].filter(b => b.offsetParent !== null).length
  }));
  assert.ok(info.stages >= 13, 'stages probed ' + info.stages);
  assert.equal(info.unsupported, info.stages);
  assert.equal(info.visibleBtns, 0);
  assert.deepEqual(errors, []);
  await c.close();
  return `${info.stages} stages · all unsupported · 0 buttons`;
});

await check('WebXR supported but prefers-reduced-motion: no XR buttons (static fallback only)', async () => {
  const c = await xrContext({ reducedMotion: 'reduce' }, XR_FAKE);
  const page = await c.newPage();
  await page.goto(base + '/immersive/', { waitUntil: 'load' });
  await page.waitForTimeout(500);
  const n = await page.evaluate(() => ({ btns: document.querySelectorAll('[data-il-xr-enter]').length, reduced: document.querySelectorAll('.il-immersive.is-reduced').length }));
  assert.ok(n.reduced > 0, 'reduced stages');
  assert.equal(n.btns, 0);
  assert.equal(await page.evaluate(() => window.__xr.requests.length), 0);
  await c.close();
  return n.reduced + ' reduced stages · 0 buttons';
});

await check('WebXR mocked supported: Enter VR on an authored CKA sim → stereo XR frames → select re-tints → Exit restores 2D orbit', async () => {
  const c = await xrContext({}, XR_FAKE);
  const page = await c.newPage(); const errors = []; page.on('pageerror', e => errors.push(String(e)));
  await page.goto(base + '/immersive/', { waitUntil: 'load' });
  await page.locator('[data-il-sim="etcd-quorum"]').scrollIntoViewIfNeeded();
  const host = page.locator('[data-il-sim-ready="etcd-quorum"]');
  await host.waitFor({ timeout: 30000 });
  await host.locator('.il-immersive__badge[data-il-mesh="authored"]').waitFor({ timeout: 30000 });
  assert.equal(await host.getAttribute('data-il-xr'), 'available');
  assert.equal(await host.getAttribute('data-il-xr-support'), 'vr ar');
  const vr = host.locator('[data-il-xr-enter="vr"]'), ar = host.locator('[data-il-xr-enter="ar"]');
  assert.ok(await vr.isVisible() && await ar.isVisible(), 'both buttons visible');
  assert.equal(await vr.textContent(), 'Enter VR');
  assert.equal(await ar.textContent(), 'Enter AR');
  assert.match(await host.locator('.il-immersive__xr-note').textContent(), /authored glTF.*not Unreal Pixel Streaming.*no hosted cluster/);
  const visibleOnPage = await page.evaluate(() => document.querySelectorAll('.il-immersive[data-il-xr="available"]').length);
  assert.ok(visibleOnPage >= 13, 'every stage got the entry: ' + visibleOnPage);
  const verdict0 = await host.getAttribute('data-il-sim-verdict');
  await vr.click();
  await page.waitForFunction(() => document.querySelector('[data-il-sim-ready="etcd-quorum"]').getAttribute('data-il-xr-state') === 'active', null, { timeout: 10000 });
  await host.evaluate(el => new Promise((ok, no) => { const t0 = Date.now(); (function p() { if (el._ilImmersive._xrFrames >= 6) return ok(); if (Date.now() - t0 > 10000) return no(new Error('xr frames ' + el._ilImmersive._xrFrames)); setTimeout(p, 50); })(); }));
  const live = await host.evaluate(el => { const P = el._ilImmersive; return {
    raf: P.raf, frames: P._xrFrames, views: el.getAttribute('data-il-xr-views'), ref: el.getAttribute('data-il-xr-ref'),
    glErr: P.gl.getError(), cap: el.querySelector('.il-immersive__captions').textContent, badge: el.querySelector('.il-immersive__badge').textContent,
    exit: el.querySelector('[data-il-xr-enter="vr"]').textContent, arDisabled: el.querySelector('[data-il-xr-enter="ar"]').disabled }; });
  const req = await page.evaluate(() => window.__xr.requests[0]);
  assert.deepEqual(req, { mode: 'immersive-vr', req: [], opt: ['local-floor'], overlay: false });
  assert.equal(await page.evaluate(() => window.__xr.compat), 1, 'makeXRCompatible on the existing context');
  assert.equal(await page.evaluate(() => window.__xr.session.refAsked.join('>')), 'local-floor>local');
  assert.equal(live.ref, 'local', 'graceful fallback when local-floor is refused');
  assert.equal(live.views, '2', 'stereo views');
  assert.equal(live.raf, 0, 'page orbit RAF paused');
  assert.equal(live.glErr, 0, 'no GL error from per-view draws');
  const lit = await page.evaluate(() => window.__xr.lit);
  assert.ok(lit && lit[0] > 500 && lit[1] > 500, 'authored geometry drawn in BOTH eye viewports: ' + JSON.stringify(lit));
  assert.match(live.cap, /in WebXR VR \(local render, not Pixel Streaming\)/);
  assert.match(live.cap, /authored \.glb \(\d+ nodes/);
  assert.match(live.badge, /authored \.glb · WebXR VR/);
  assert.equal(live.exit, 'Exit VR');
  assert.equal(live.arDisabled, true);
  const otherDisabled = await page.evaluate(() => [...document.querySelectorAll('.il-immersive[data-il-xr="available"]:not([data-il-sim-ready="etcd-quorum"]) [data-il-xr-enter="vr"]')].every(b => b.disabled));
  assert.ok(otherDisabled, 'one session per page');
  /* Controller select flips the next free-play toggle → authored nodes re-tint in the headset. */
  await page.evaluate(() => window.__xr.session.dispatchEvent(new Event('select')));
  const st = await host.evaluate(el => ({ v: el.getAttribute('data-il-sim-verdict'), s: JSON.stringify(el._ilImmersive._simState) }));
  const st0 = await page.evaluate(() => JSON.stringify(window.ILImmersiveSims.get('etcd-quorum').initial));
  assert.notEqual(st.s, st0, 'select changed sim state');
  await host.screenshot({ path: path.join(shots, 'immersive-webxr-vr-stereo.png') });
  await vr.click();
  await page.waitForFunction(() => document.querySelector('[data-il-sim-ready="etcd-quorum"]').getAttribute('data-il-xr-state') === 'idle', null, { timeout: 10000 });
  await page.waitForTimeout(100);
  const after = await host.evaluate(el => ({ raf: el._ilImmersive.raf, cap: el.querySelector('.il-immersive__captions').textContent, badge: el.querySelector('.il-immersive__badge').textContent, label: el.querySelector('[data-il-xr-enter="vr"]').textContent, mode: el.getAttribute('data-il-xr-mode') }));
  assert.ok(after.raf > 0, '2D orbit RAF resumed');
  assert.doesNotMatch(after.cap, /in WebXR/);
  assert.doesNotMatch(after.badge, /WebXR/);
  assert.equal(after.label, 'Enter VR');
  assert.equal(after.mode, null);
  assert.equal(await page.evaluate(() => window.ILImmersive3D.xr.active()), null);
  assert.deepEqual(errors, []);
  await c.close();
  return `${live.frames}+ stereo frames (lit px L/R ${lit.join('/')}) · ref ${live.ref} · ${verdict0} → select → ${st.v} · exit → 2D RAF resumed`;
});

await check('WebXR AR: requests dom-overlay optionally, shows Exit overlay only when granted, denial is reported honestly', async () => {
  const c = await xrContext({}, XR_FAKE);
  const page = await c.newPage(); const errors = []; page.on('pageerror', e => errors.push(String(e)));
  await page.goto(base + '/immersive/', { waitUntil: 'load' });
  await page.locator('[data-il-sim="rbac-authz"]').scrollIntoViewIfNeeded();
  const host = page.locator('[data-il-sim-ready="rbac-authz"]');
  await host.waitFor({ timeout: 30000 });
  await host.locator('[data-il-xr-enter="ar"]:not([hidden])').click();
  await page.waitForFunction(() => document.querySelector('[data-il-sim-ready="rbac-authz"]').getAttribute('data-il-xr-state') === 'active', null, { timeout: 10000 });
  const req = await page.evaluate(() => window.__xr.requests[0]);
  assert.deepEqual(req, { mode: 'immersive-ar', req: [], opt: ['local-floor', 'dom-overlay'], overlay: true });
  assert.ok(await host.locator('.il-immersive__xr-overlay').isVisible(), 'AR overlay shown');
  assert.match(await host.locator('.il-immersive__xr-overlay-cap').textContent(), /not Unreal Pixel Streaming, not a hosted cluster/);
  /* A granted dom-overlay sits in the top layer; headless has none, so dispatch instead of hit-testing past page chrome. */
  await host.locator('[data-il-xr-exit]').dispatchEvent('click');
  await page.waitForFunction(() => document.querySelector('[data-il-sim-ready="rbac-authz"]').getAttribute('data-il-xr-state') === 'idle', null, { timeout: 10000 });
  /* User / UA refuses the session → back to idle, no fake "in headset" caption. */
  await page.evaluate(() => { navigator.xr.requestSession = () => Promise.reject(new DOMException('denied', 'NotAllowedError')); });
  await host.locator('[data-il-xr-enter="vr"]').click();
  await page.waitForFunction(() => document.querySelector('[data-il-sim-ready="rbac-authz"]').getAttribute('data-il-xr-error') === 'NotAllowedError', null, { timeout: 5000 });
  assert.equal(await host.getAttribute('data-il-xr-state'), 'idle');
  assert.match(await host.locator('.il-immersive__captions').first().textContent(), /WebXR VR not started \(NotAllowedError\)/);
  assert.ok(await host.evaluate(el => el._ilImmersive.raf > 0), '2D loop never stopped');
  assert.deepEqual(errors, []);
  await c.close();
  return 'AR dom-overlay optional · exit via overlay · NotAllowedError → idle';
});

await check('WebXR on /immersive/review/: inherits Enter VR; in-headset select commits via review chrome; next card ends session', async () => {
  const c = await xrContext({}, XR_FAKE);
  const page = await c.newPage(); const errors = []; page.on('pageerror', e => errors.push(String(e)));
  await page.goto(base + '/immersive/review/', { waitUntil: 'load' });
  await page.locator('[data-il-review-start]').click();
  await page.locator('[data-il-review-run]:not([hidden])').waitFor({ timeout: 15000 });
  const stage = page.locator('[data-il-review-stage]');
  await stage.locator('.il-immersive__badge[data-il-mesh="authored"]').waitFor({ timeout: 30000 });
  await page.waitForFunction(() => document.querySelector('[data-il-review-stage]').getAttribute('data-il-xr') === 'available', null, { timeout: 10000 });
  await stage.locator('[data-il-xr-enter="vr"]').click();
  await page.waitForFunction(() => document.querySelector('[data-il-review-stage]').getAttribute('data-il-xr-state') === 'active', null, { timeout: 10000 });
  await page.waitForFunction(() => document.querySelector('[data-il-review-stage]').getAttribute('data-il-xr-hud') === 'predict', null, { timeout: 5000 });
  /* In-headset select commits the highlighted option through review chrome (same path as clicking a DOM option). */
  const beforeFb = await page.locator('[data-il-review-feedback]').textContent();
  await page.evaluate(() => window.__xr.session.dispatchEvent(new Event('select')));
  await page.waitForFunction(() => document.querySelector('[data-il-review-next-card]:not([hidden])'), null, { timeout: 10000 });
  assert.notEqual(await page.locator('[data-il-review-feedback]').textContent(), beforeFb);
  assert.ok(await stage.evaluate(el => /reveal/.test(el.getAttribute('data-il-xr-hud') || '') || !el._ilImmersive._simPending));
  await page.locator('[data-il-review-next-card]:not([hidden])').click();
  await page.waitForFunction(() => window.__xr.session.ended === true, null, { timeout: 10000 });
  await page.waitForFunction(() => document.querySelector('[data-il-review-stage]').getAttribute('data-il-xr') === 'available', null, { timeout: 30000 });
  assert.equal(await page.evaluate(() => window.ILImmersive3D.xr.active()), null);
  assert.equal(await stage.getAttribute('data-il-xr-state'), 'idle');
  assert.deepEqual(errors, []);
  await c.close();
  return 'review stage XR · in-headset select commits via chrome · remount ended session';
});


await check('WebXR in-headset world HUD: open predict → select commits option without DOM click → reveal → next chip', async () => {
  const c = await xrContext({}, XR_FAKE);
  const page = await c.newPage(); const errors = []; page.on('pageerror', e => errors.push(String(e)));
  await page.goto(base + '/immersive/', { waitUntil: 'load' });
  await page.locator('[data-il-sim="etcd-quorum"]').scrollIntoViewIfNeeded();
  const host = page.locator('[data-il-sim-ready="etcd-quorum"]');
  await host.waitFor({ timeout: 30000 });
  await host.locator('.il-immersive__badge[data-il-mesh="authored"]').waitFor({ timeout: 30000 });
  assert.equal(await page.evaluate(() => window.ILImmersive3D.version), '1.15.0');
  assert.equal(await page.evaluate(() => window.ILImmersive3D.xrHud), true);
  await host.locator('[data-il-xr-enter="vr"]').click();
  await page.waitForFunction(() => document.querySelector('[data-il-sim-ready="etcd-quorum"]').getAttribute('data-il-xr-state') === 'active', null, { timeout: 10000 });
  /* Open a predict scenario from the player API (no DOM option click) while XR is live. */
  const opened = await host.evaluate(el => {
    const sc = window.ILImmersiveSims.get('etcd-quorum').scenarios.find(x => x.id === 'lose-two');
    el._ilImmersive._simScenario(sc);
    const P = el._ilImmersive;
    return {
      phase: P._xrHudModel && P._xrHudModel.phase,
      pending: !!(P._simPending && P._simPending.sc && P._simPending.sc.id),
      attr: el.getAttribute('data-il-xr-hud'),
      nOpt: P._xrHudLayout ? P._xrHudLayout.filter(q => q.kind === 'option').length : 0
    };
  });
  assert.equal(opened.phase, 'predict', 'hud model after _simScenario: ' + JSON.stringify(opened));
  assert.equal(opened.attr, 'predict');
  assert.ok(opened.nOpt >= 2, 'option quads laid out');
  const hud = await host.evaluate(el => {
    const P = el._ilImmersive;
    return {
      honesty: P._xrHudLayout && P._xrHudLayout.some(q => q.kind === 'honesty'),
      badge: el.querySelector('.il-immersive__badge').textContent
    };
  });
  assert.ok(hud.honesty, 'honesty chip in layout');
  assert.match(hud.badge, /world HUD/);
  const key = await page.evaluate(() => window.ILImmersiveSims.get('etcd-quorum').scenarios.find(x => x.id === 'lose-two').predict.answer);
  /* Point the cursor at the keyed answer (shuffled display order) then select — no DOM option click. */
  const picked = await host.evaluate((el, answer) => {
    const P = el._ilImmersive;
    const i = P._xrHudModel.options.findIndex(o => o.origIdx === answer);
    P._xrHudSetCursor(i < 0 ? 0 : i);
    return { i, cursor: P._xrHudModel.cursor, orig: P._xrHudModel.options[P._xrHudModel.cursor].origIdx };
  }, key);
  assert.equal(picked.orig, key, 'cursor on keyed answer: ' + JSON.stringify(picked));
  const sel = await page.evaluate(() => {
    const el = document.querySelector('[data-il-sim-ready="etcd-quorum"]');
    const r = el._ilImmersive._xrSelect(new Event('select'));
    return { r, hud: el.getAttribute('data-il-xr-hud'), result: el.querySelector('.il-immersive__sim-result').textContent, pending: !!el._ilImmersive._simPending };
  });
  assert.match(String(sel.r), /^opt:/, 'select committed option: ' + JSON.stringify(sel));
  assert.match(sel.hud || '', /reveal/, 'reveal attr: ' + JSON.stringify(sel));
  assert.match(sel.result, /Correct/);
  const after = { hud: sel.hud, result: sel.result, verdict: await host.getAttribute('data-il-sim-verdict') };
  /* After reveal settles (~2.8s), the Next drill chip appears so the loop continues without the page. */
  await page.waitForFunction(() => document.querySelector('[data-il-sim-ready="etcd-quorum"]').getAttribute('data-il-xr-hud') === 'next', null, { timeout: 10000 });
  await page.evaluate(() => window.__xr.session.dispatchEvent(new Event('select')));
  await page.waitForFunction(() => document.querySelector('[data-il-sim-ready="etcd-quorum"]').getAttribute('data-il-xr-hud') === 'predict', null, { timeout: 10000 });
  assert.deepEqual(errors, []);
  await host.screenshot({ path: path.join(shots, 'immersive-webxr-world-hud.png') });
  await c.close();
  return `world HUD predict→select→${after.hud}→next→predict · verdict ${after.verdict} · no DOM option required`;
});

await check('/immersive/review/: Lab Muse reads the relearn queue aloud via browser speechSynthesis (hidden when unavailable)', async () => {
  const c = await xrContext({}, () => {
    window.__spoken = [];
    window.SpeechSynthesisUtterance = class { constructor(t) { this.text = t; } };
    Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: { cancel() {}, speak(u) { window.__spoken.push(u.text); }, getVoices: () => [] } });
  });
  const page = await c.newPage(); const errors = []; page.on('pageerror', e => errors.push(String(e)));
  await page.goto(base + '/immersive/', { waitUntil: 'load' });
  /* Seed one real miss through a free-play drill so the line has a relearn card. */
  await page.locator('[data-il-sim="etcd-quorum"]').scrollIntoViewIfNeeded();
  const host = page.locator('[data-il-sim-ready="etcd-quorum"]');
  await host.waitFor({ timeout: 30000 });
  await host.locator('[data-il-sim-scenario="lose-two"]').click();
  const key = await page.evaluate(() => window.ILImmersiveSims.get('etcd-quorum').scenarios.find(x => x.id === 'lose-two').predict.answer);
  await host.locator(`[data-il-sim-option="${(key + 1) % 2}"]`).click();
  await page.goto(base + '/immersive/review/', { waitUntil: 'load' });
  const btn = page.locator('[data-il-review-speak]');
  assert.ok(await btn.isVisible(), 'CTA visible when speech synthesis exists');
  await btn.click();
  const spoken = await page.evaluate(() => window.__spoken);
  assert.equal(spoken.length, 1);
  assert.match(spoken[0], /^Lab Muse: 1 checkpoint due now on this device\. Next session is \d+ cards: 1 to relearn from misses/);
  assert.match(spoken[0], /Weakest domain: [^,]+, \d+ percent mastery\./);
  assert.match(await page.locator('[data-il-review-spoken]').textContent(), /spoken by this browser’s speech synthesis/);
  await c.close();
  const c2 = await xrContext({}, () => { Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: undefined }); });
  const p2 = await c2.newPage();
  await p2.goto(base + '/immersive/review/', { waitUntil: 'load' });
  await p2.locator('[data-il-review-due]').waitFor();
  assert.equal(await p2.locator('[data-il-review-speak]').isVisible(), false, 'hidden without speechSynthesis');
  await c2.close();
  assert.deepEqual(errors, []);
  return spoken[0].slice(0, 96) + '…';
});

/* 2026-10-16 in-scene CLI lab: typed kubectl/etcdctl/aws syntax drives the same sim state + authored glTF. */
async function openCli() {
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  /* First-visit Noah onboarding dialog would sit over the terminal; mark it seen for these checks only. */
  await page.addInitScript(() => { try { localStorage.setItem('noah-onboarded', '1'); } catch (e) { /* ignore */ } });
  await page.goto(base + '/immersive/', { waitUntil: 'load' });
  return { page, errors };
}
async function cliHost(page, sim, openIt = true) {
  await page.locator(`[data-il-sim="${sim}"]`).scrollIntoViewIfNeeded();
  const host = page.locator(`[data-il-cli-ready="${sim}"]`);
  await host.waitFor({ timeout: 30000 });
  await host.locator('.il-immersive__badge[data-il-mesh="authored"]').waitFor({ timeout: 30000 });
  if (openIt) await host.locator('.il-immersive__cli-summary').click();
  return host;
}
async function type(host, line) {
  const inp = host.locator('[data-il-cli-input]');
  await inp.fill(line);
  await inp.press('Enter');
}
const logText = (host) => host.locator('.il-immersive__cli-log').innerText();

await check('CLI lab: control-plane task — mv scheduler manifest → scale → Pending pods → restore → Running; scene re-tints; task verified + stored', async () => {
  const { page, errors } = await openCli();
  await page.evaluate(() => { window.__cliEv = []; addEventListener('il-immersive-sim', e => window.__cliEv.push(e.detail)); });
  const host = await cliHost(page, 'control-plane-failure', false);
  const summary = host.locator('.il-immersive__cli-summary');
  assert.match(await summary.textContent(), /simulated shell/);
  assert.equal(await host.locator('details.il-immersive__cli').getAttribute('open'), null, 'terminal collapsed by default');
  await summary.click();
  await host.locator('[data-il-cli-task="pending-scale"]').click();
  assert.equal(await host.locator('details.il-immersive__cli').getAttribute('open'), '', 'terminal open');
  assert.equal(await host.getAttribute('data-il-cli-task'), 'pending-scale:0/5');
  await type(host, 'sudo mv /etc/kubernetes/manifests/kube-scheduler.yaml /tmp/');
  assert.equal(await host.getAttribute('data-il-sim-verdict'), 'degraded', 'scheduler down → degraded');
  const schedStyle = await host.evaluate(el => { const v = el._ilImmersive._authored.find(x => x.name === 'scheduler'); return v && v.simStyle && v.simStyle.tint; });
  assert.equal(schedStyle, 'down', 'authored scheduler node re-tinted by a typed command');
  assert.equal(await host.locator('[data-il-sim-toggle="schedUp"]').getAttribute('aria-pressed'), 'false', 'toggle chrome mirrors CLI state');
  await type(host, 'k scale deployment web --replicas=5');
  await type(host, 'kubectl get pods');
  const mid = await logText(host);
  assert.match(mid, /deployment\.apps\/web scaled/);
  assert.equal((mid.match(/web-7c5d8-\w+\s+0\/1\s+Pending\s+0\s+8s\s+<none>/g) || []).length, 2, 'two new pods Pending with no node');
  assert.equal(await host.getAttribute('data-il-cli-task'), 'pending-scale:3/5');
  await type(host, 'hint');
  assert.doesNotMatch(await logText(host), /\$ sudo mv \/tmp\/kube-scheduler\.yaml/, 'hint is a tip, not the command (Killercoda hint mode)');
  await type(host, 'solution');
  assert.match(await logText(host), /solution → \$ sudo mv \/tmp\/kube-scheduler\.yaml \/etc\/kubernetes\/manifests\//);
  await type(host, 'sudo mv /tmp/kube-scheduler.yaml /etc/kubernetes/manifests/');
  await type(host, 'kubectl get pods');
  assert.equal(await host.getAttribute('data-il-sim-verdict'), 'healthy');
  assert.equal(await host.getAttribute('data-il-cli-task'), 'pending-scale:5/5');
  const done = await logText(host);
  assert.match(done, /✓ Task complete: Diagnose a scale-up stuck in Pending/);
  assert.equal(await host.locator('[data-il-cli-task="pending-scale"]').getAttribute('data-done'), '1');
  const stored = await page.evaluate(() => JSON.parse(localStorage.getItem('il.immersiveCli.v1') || '{}'));
  assert.ok(stored['control-plane-failure']['pending-scale'].done > 0, 'completion stored on device');
  const ev = await page.evaluate(() => window.__cliEv.filter(d => /^immersive_cli/.test(d.name)));
  assert.ok(ev.some(d => d.name === 'immersive_cli_task' && d.detail.task === 'pending-scale'), 'task analytics event');
  const cmdEv = ev.filter(d => d.name === 'immersive_cli_cmd');
  assert.ok(cmdEv.length >= 6, 'command events');
  assert.ok(cmdEv.every(d => !/\/etc\/kubernetes|--replicas|tmp/.test(JSON.stringify(d.detail))), 'analytics carry verb + exit only, never raw command text');
  await host.locator('.il-immersive__cli').scrollIntoViewIfNeeded();
  await host.screenshot({ path: path.join(shots, 'immersive-cli-control-plane.png') });
  assert.deepEqual(errors, []);
  await page.close();
  return 'degraded → healthy · 5/5 steps · ' + cmdEv.length + ' cmd events (verb-only)';
});

await check('CLI lab: etcd quorum via fault + etcdctl; toggles and CLI share state; history ↑ + Tab completion; unmodelled commands are honest', async () => {
  const { page, errors } = await openCli();
  const host = await cliHost(page, 'etcd-quorum');
  await host.locator('[data-il-cli-task="lose-quorum"]').click();
  await type(host, 'fault stop etcd-1');
  await host.locator('[data-il-sim-toggle="m2"]').click(); /* second failure via the 3D toggle chrome, not the CLI */
  assert.equal(await host.getAttribute('data-il-sim-verdict'), 'down');
  await type(host, 'ETCDCTL_API=3 etcdctl endpoint health --cluster');
  let log = await logText(host);
  assert.match(log, /10\.0\.0\.11:2379 is unhealthy: failed to commit proposal: context deadline exceeded/, 'survivor cannot commit without quorum');
  assert.match(log, /Error: unhealthy cluster/);
  assert.equal(await host.getAttribute('data-il-cli-exit'), '1');
  await type(host, 'kubectl create deployment api --image=nginx');
  assert.match(await logText(host), /Error from server: etcdserver: request timed out/);
  const inp = host.locator('[data-il-cli-input]');
  await inp.press('ArrowUp');
  assert.equal(await inp.inputValue(), 'kubectl create deployment api --image=nginx', 'history recall');
  await inp.fill('fault start etcd');
  await inp.press('Tab');
  assert.equal(await inp.inputValue(), 'fault start etcd', 'Tab completes only modelled examples (none for start)');
  await inp.fill('etcdctl mem');
  await inp.press('Tab');
  assert.equal(await inp.inputValue(), 'etcdctl member list');
  await type(host, 'fault start etcd-1');
  assert.equal(await host.getAttribute('data-il-sim-verdict'), 'degraded');
  await type(host, 'kubectl create deployment api --image=nginx');
  assert.equal(await host.getAttribute('data-il-cli-task'), 'lose-quorum:4/4');
  await type(host, 'kubectl get secrets');
  await type(host, 'rm -rf /');
  log = await logText(host);
  assert.match(log, /`kubectl get secrets` is not modelled in this drill \(simulated shell — no output is invented\)/);
  assert.match(log, /bash: rm: command not found {2}\(simulated shell — type help\)/);
  assert.match(await host.locator('.il-immersive__cli-honesty').textContent(), /Not a real shell, not a cluster, no AWS account, no hosted lab fleet/);
  assert.deepEqual(errors, []);
  await page.close();
  return 'down → degraded · lose-quorum 4/4 · honest unmodelled + 127';
});

await check('CLI lab: AWS Multi-AZ via aws rds modify-db-instance → AZ fault → curl 200; only free-play stages with a pack get a terminal', async () => {
  const { page, errors } = await openCli();
  const host = await cliHost(page, 'aws-az-failure');
  await host.locator('[data-il-cli-task="survive-az"]').click();
  await type(host, 'aws rds describe-db-instances --db-instance-identifier shop-db');
  assert.match(await logText(host), /"MultiAZ": false/);
  await type(host, 'aws rds modify-db-instance --db-instance-identifier shop-db --multi-az --apply-immediately');
  assert.equal(await host.locator('[data-il-sim-toggle="multiAz"]').getAttribute('aria-pressed'), 'true');
  await type(host, 'fault az us-east-1a down');
  assert.equal(await host.getAttribute('data-il-sim-verdict'), 'degraded');
  await type(host, 'curl -sI https://shop.example.com');
  assert.match(await logText(host), /HTTP\/2 200/);
  assert.equal(await host.getAttribute('data-il-cli-task'), 'survive-az:4/4');
  /* Stages mount lazily near the viewport: visit every sim stage, then compare terminals with packs. */
  const sims = await page.evaluate(() => window.ILImmersiveSims.list());
  for (const id of sims) {
    await page.locator(`[data-il-sim="${id}"]`).scrollIntoViewIfNeeded();
    await page.locator(`[data-il-sim-ready="${id}"]`).waitFor({ timeout: 30000 });
  }
  const counts = await page.evaluate(() => {
    const C = window.ILImmersiveCLI;
    const hosts = [...document.querySelectorAll('[data-il-sim-ready]')];
    return {
      terminals: document.querySelectorAll('details[data-il-cli]').length,
      packs: C.list().length,
      mismatched: hosts.filter(h => !!h.querySelector('[data-il-cli]') !== C.has(h.getAttribute('data-il-sim-ready'))).map(h => h.getAttribute('data-il-sim-ready'))
    };
  });
  assert.deepEqual(counts.mismatched, [], 'terminal iff the sim has a CLI pack');
  assert.equal(counts.terminals, counts.packs, 'one terminal per pack');
  assert.deepEqual(errors, []);
  await page.close();
  return 'survive-az 4/4 · ' + counts.terminals + ' terminals';
});

/* 2026-10-19 Lab Muse task coach (answer to Killercoda Brain): Check button → diagnosis → tip → solution; scene focus; voice. */
await check('CLI coach: Check explains why a step is not verified, 2nd check offers a tip (no command), lights the authored node, speaks via speechSynthesis', async () => {
  const c = await xrContext({}, () => {
    window.__spoken = [];
    window.SpeechSynthesisUtterance = class { constructor(t) { this.text = t; } };
    Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: { cancel() {}, speak(u) { window.__spoken.push(u.text); }, getVoices: () => [] } });
  });
  const page = await c.newPage(); const errors = []; page.on('pageerror', e => errors.push(String(e)));
  await page.goto(base + '/immersive/', { waitUntil: 'load' });
  await page.evaluate(() => { window.__coachEv = []; addEventListener('il-immersive-sim', e => { if (e.detail.name === 'immersive_cli_coach') window.__coachEv.push(e.detail.detail); }); });
  const host = await cliHost(page, 'control-plane-failure');
  await host.locator('[data-il-cli-task="pending-scale"]').click();
  const voice = host.locator('[data-il-cli-voice]');
  assert.ok(await voice.isVisible(), 'voice toggle visible when speechSynthesis exists');
  await voice.click();
  assert.equal(await voice.getAttribute('aria-pressed'), 'true');
  await type(host, 'kubectl scale deployment web --replicas=5'); /* out of order on purpose */
  await host.locator('[data-il-cli-check]').click();
  assert.equal(await host.getAttribute('data-il-cli-coach'), 'diagnose:1');
  let log = await logText(host);
  assert.match(log, /✗ check: step 1\/5 not verified — Stop kube-scheduler/);
  assert.match(log, /Scene now: .*\[healthy\]/);
  assert.equal(await host.getAttribute('data-il-cli-focus'), 'scheduler', 'coach names the authored glTF node');
  const beacon = await host.evaluate(el => { const p = el._ilImmersive; return !!p._cliFocusRe && p._cliFocusRe.test('scheduler') && p._cliFocusUntil > performance.now(); });
  assert.ok(beacon, 'gold focus beacon armed on the authored scheduler node');
  await host.locator('[data-il-cli-check]').click();
  assert.equal(await host.getAttribute('data-il-cli-coach'), 'hint:1', '2nd failed check auto-offers a hint');
  log = await logText(host);
  assert.match(log, /hint → The scheduler is a static pod on controlplane/);
  assert.doesNotMatch(log, /\$ sudo mv \/etc\/kubernetes\/manifests\/kube-scheduler\.yaml/, 'tip never prints the command');
  await type(host, 'sudo mv /etc/kubernetes/manifests/kube-scheduler.yaml /tmp/');
  await type(host, 'check');
  log = await logText(host);
  assert.match(log, /related command \(`scale`, `scale-scheduled`\) before step 1 was verified — steps count in order/);
  /* web already has 5 bound replicas from the out-of-order scale, so (like a real cluster) nothing would go Pending: reset. */
  await type(host, 'reset');
  for (const l of ['sudo mv /etc/kubernetes/manifests/kube-scheduler.yaml /tmp/', 'kubectl scale deployment web --replicas=5', 'kubectl get pods', 'sudo mv /tmp/kube-scheduler.yaml /etc/kubernetes/manifests/', 'kubectl get pods']) await type(host, l);
  await host.locator('[data-il-cli-check]').click();
  assert.equal(await host.getAttribute('data-il-cli-coach'), 'done:0');
  assert.match(await logText(host), /✓ check: all 5 steps verified/);
  const spoken = await page.evaluate(() => window.__spoken);
  assert.equal(spoken.length, 4, 'one spoken line per check');
  assert.match(spoken[0], /^Lab Muse: step 1 of 5 is not verified yet/);
  assert.match(spoken[3], /^Lab Muse: every step of Diagnose a scale-up stuck in Pending is verified/);
  const ev = await page.evaluate(() => window.__coachEv);
  assert.deepEqual(ev.map(e => e.level), ['diagnose', 'hint', 'diagnose', 'done']);
  assert.ok(ev.every(e => Object.keys(e).sort().join() === 'action,done,level,sim,step,task' && !/\/|--|kubectl|sudo/.test(JSON.stringify(e))), 'coach analytics carry action/level/step only, never command text');
  await host.locator('.il-immersive__cli').scrollIntoViewIfNeeded();
  await host.screenshot({ path: path.join(shots, 'immersive-cli-coach.png') });
  assert.deepEqual(errors, []);
  await c.close();
  const c2 = await xrContext({}, () => { Object.defineProperty(window, 'speechSynthesis', { configurable: true, value: undefined }); });
  const p2 = await c2.newPage();
  await p2.goto(base + '/immersive/', { waitUntil: 'load' });
  const h2 = await cliHost(p2, 'etcd-quorum');
  assert.equal(await h2.locator('[data-il-cli-voice]').isVisible(), false, 'voice toggle hidden without speechSynthesis');
  await c2.close();
  return 'diagnose → hint → order → done · focus scheduler · ' + spoken.length + ' spoken';
});

await check('prefers-reduced-motion (#24 Codex review): drills keep scenarios, predictions, toggles, scoring and the CLI coach with the static fallback', async () => {
  const c = await xrContext({ reducedMotion: 'reduce' });
  const page = await c.newPage(); const errors = []; page.on('pageerror', e => errors.push(String(e)));
  await page.goto(base + '/immersive/', { waitUntil: 'load' });
  await page.waitForFunction(() => document.querySelectorAll('[data-il-sim-ready]').length >= 13, null, { timeout: 15000 });
  const info = await page.evaluate(() => ({
    simHosts: document.querySelectorAll('[data-il-sim]').length,
    ready: document.querySelectorAll('.il-immersive.is-reduced[data-il-sim-ready][data-il-sim-render="static:reduced-motion"]').length,
    gl: document.querySelectorAll('canvas').length,
    terminals: document.querySelectorAll('details[data-il-cli]').length
  }));
  assert.ok(info.ready >= 13, 'reduced-motion drills mounted: ' + info.ready);
  assert.equal(info.terminals, 22, 'CLI terminals still mount (22 packs since 2026-12-09)');
  const host = page.locator('[data-il-sim-ready="storage-csi"]');
  await host.scrollIntoViewIfNeeded();
  assert.ok(await host.locator('.il-immersive__sim').isVisible(), 'drill panel visible');
  assert.ok(await host.locator('.il-immersive__fallback').isVisible(), 'static fallback art visible');
  assert.ok(await host.locator('.il-immersive__captions').isVisible(), 'scene-state caption visible outside the hidden stage');
  assert.match(await host.locator('.il-immersive__sim-static').textContent(), /Motion reduced — the drill runs without the 3D render/);
  await host.locator('[data-il-sim-scenario="reclaim-delete"]').click();
  const key = await page.evaluate(() => window.ILImmersiveSims.get('storage-csi').scenarios.find(x => x.id === 'reclaim-delete').predict.answer);
  await host.locator(`[data-il-sim-option="${key}"]`).click();
  assert.equal(await host.getAttribute('data-il-sim-verdict'), 'data-deleted');
  assert.equal(await host.locator('.il-immersive__sim-verdict').getAttribute('data-tone'), 'bad');
  assert.match(await host.locator('.il-immersive__sim-result').textContent(), /^Correct\./);
  assert.match(await host.locator('.il-immersive__captions').textContent(), /pv-1 \+ disk deleted \(reclaim Delete\)/);
  assert.match(await host.locator('.il-immersive__sim-score').textContent(), /Predictions 1\/1 correct/);
  const cp = page.locator('[data-il-cli-ready="etcd-quorum"]');
  await cp.scrollIntoViewIfNeeded();
  await cp.locator('.il-immersive__cli-summary').click();
  await cp.locator('[data-il-cli-task="tolerate-one"]').click();
  await type(cp, 'fault stop etcd-1');
  assert.equal(await cp.getAttribute('data-il-sim-verdict'), 'degraded');
  assert.equal(await cp.locator('.il-immersive__sim-verdict').getAttribute('data-tone'), 'warn');
  await type(cp, 'check');
  assert.match(await logText(cp), /Look at \(scene nodes, no 3D render here\): etcd-heart-\*/);
  assert.equal(info.gl, 0, 'no WebGL canvas under reduced motion');
  assert.deepEqual(errors, []);
  await c.close();
  return `${info.ready}/${info.simHosts} drills static · ${info.terminals} terminals · 0 canvases`;
});

/* 2026-10-20 Musk-bar: four new CLI packs, coach-driven CLI review cards, optional voice-to-command. */
const tints = (host) => host.evaluate(el => (el._ilImmersive._authored || []).filter(v => !v.lod).map(v => v.name + '=' + ((v.simStyle && v.simStyle.tint) || '-')).join('|'));

await check('CLI packs: NetworkPolicy lock-api typed end-to-end re-tints authored nodes; RBAC can-i --as; Ingress Exact 404 → Prefix 200', async () => {
  const { page, errors } = await openCli();
  await page.evaluate(() => { window.__cliEv = []; addEventListener('il-immersive-sim', e => window.__cliEv.push(e.detail)); });
  const np = await cliHost(page, 'netpol-isolation');
  await np.locator('[data-il-cli-task="lock-api"]').click();
  assert.equal(await np.getAttribute('data-il-cli-task'), 'lock-api:0/6');
  const t0 = await tints(np);
  const scan = 'kubectl exec -n untrusted deploy/scanner -- curl -s -m 3 http://api.backend:8080';
  const web = 'kubectl exec -n frontend deploy/web -- curl -s -m 3 http://api.backend:8080';
  await type(np, scan);
  assert.match(await logText(np), /"service":"api"/);
  await type(np, 'cat api-allow-frontend.yaml');
  assert.match(await logText(np), /kind: NetworkPolicy/);
  for (const l of ['kubectl apply -f api-deny-all.yaml', web, 'kubectl apply -f api-allow-frontend.yaml', web, scan]) await type(np, l);
  assert.match(await logText(np), /curl: \(28\) Connection timed out after 3002 milliseconds/);
  assert.equal(await np.getAttribute('data-il-cli-task'), 'lock-api:6/6');
  assert.equal(await np.getAttribute('data-il-sim-verdict'), 'healthy');
  assert.notEqual(await tints(np), t0, 'typed policy changes re-tint authored glTF nodes');

  const rb = await cliHost(page, 'rbac-authz');
  await rb.locator('[data-il-cli-task="least-privilege"]').click();
  await type(rb, 'kubectl auth can-i list pods -n dev --as alice');
  assert.equal(await rb.getAttribute('data-il-cli-exit'), '1', 'can-i "no" exits 1 like kubectl');
  await type(rb, 'kubectl create rolebinding alice-pod-reader --role=pod-reader --user=alice -n dev');
  await type(rb, 'kubectl auth can-i list pods -n dev --as alice');
  assert.equal(await rb.getAttribute('data-il-cli-exit'), '0');
  assert.equal(await rb.getAttribute('data-il-cli-task'), 'least-privilege:3/4');

  const ig = await cliHost(page, 'ingress-routing');
  await ig.locator('[data-il-cli-task="exact-404"]').click();
  for (const l of ['curl -sI https://shop.example.com/api/v1/orders', 'kubectl get ingress shop -o yaml']) await type(ig, l);
  assert.match(await logText(ig), /HTTP\/2 404[\s\S]*pathType: Exact/);
  await type(ig, 'hint');
  assert.doesNotMatch(await logText(ig), /hint →[^\n]*kubectl patch/, 'tip never prints the command');
  await type(ig, `kubectl patch ingress shop --type=json -p '[{"op":"replace","path":"/spec/rules/0/http/paths/0/pathType","value":"Prefix"}]'`);
  await type(ig, 'curl -sI https://shop.example.com/api/v1/orders');
  assert.equal(await ig.getAttribute('data-il-cli-task'), 'exact-404:4/4');
  await type(ig, 'help');
  assert.match(await logText(ig), /retired ingress-nginx on 2026-03-24[\s\S]*Ingress API only/);
  const ev = await page.evaluate(() => window.__cliEv.filter(d => d.name === 'immersive_cli_cmd'));
  assert.ok(ev.length >= 14 && ev.every(d => !/api\.backend|rolebinding|alice|shop\.example|pathType/.test(JSON.stringify(d.detail))), 'analytics carry verb + exit only');
  await np.locator('.il-immersive__cli').scrollIntoViewIfNeeded();
  await np.screenshot({ path: path.join(shots, 'immersive-cli-netpol.png') });
  assert.deepEqual(errors, []);
  await page.close();
  return 'lock-api 6/6 · least-privilege 3/4 · exact-404 4/4 · ' + ev.length + ' verb-only events';
});

await check('CLI review cards: solution / 2 failed checks queue the step on device → /immersive/review/ re-opens it on the authored stage (replayed) → typed pass and give-up graded', async () => {
  const c = await xrContext({});
  const page = await c.newPage(); const errors = []; page.on('pageerror', e => errors.push(String(e)));
  await page.goto(base + '/immersive/', { waitUntil: 'load' });
  await page.evaluate(() => { window.__cardEv = []; addEventListener('il-immersive-sim', e => { if (e.detail.name === 'immersive_cli_review_card') window.__cardEv.push(e.detail.detail); }); });
  const rb = await cliHost(page, 'rbac-authz');
  await rb.locator('[data-il-cli-task="least-privilege"]').click();
  await type(rb, 'kubectl auth can-i list pods -n dev --as alice');
  await type(rb, 'solution');
  assert.equal(await rb.getAttribute('data-il-cli-carded'), 'least-privilege:2');
  assert.match(await logText(rb), /Lab Muse queued this step for spaced review/);
  const np = await cliHost(page, 'netpol-isolation');
  await np.locator('[data-il-cli-task="lock-api"]').click();
  await type(np, 'check');
  assert.equal(await np.getAttribute('data-il-cli-carded'), null, 'one failed check is not a card');
  await type(np, 'check');
  assert.equal(await np.getAttribute('data-il-cli-carded'), 'lock-api:1', '2nd failed check queues the step');
  await type(np, 'check');
  const cards = await page.evaluate(() => Object.values(JSON.parse(localStorage.getItem('il.immersiveReview.v1')).cards).filter(x => x.kind === 'cli').map(x => x.k + ':' + x.box));
  assert.deepEqual(cards.sort(), ['netpol-isolation::cli:lock-api:0:0', 'rbac-authz::cli:least-privilege:1:0'], 'once per step, box 0');
  const cev = await page.evaluate(() => window.__cardEv);
  assert.deepEqual(cev.map(e => e.how), ['solution', 'check-fail']);
  assert.ok(cev.every(e => Object.keys(e).sort().join() === 'how,sim,step,task'), 'card analytics: sim/task/step/how only');

  await page.goto(base + '/immersive/review/', { waitUntil: 'load' });
  await page.locator('[data-il-review-due]').waitFor();
  assert.ok(+(await page.locator('[data-il-review-due]').textContent()) >= 2);
  await page.locator('[data-il-review-start]').click();
  const stage = page.locator('[data-il-review-stage]');
  const seen = {};
  for (let i = 0; i < 2; i++) {
    const label = await page.locator('[data-il-review-label]').textContent();
    assert.match(await page.locator('[data-il-review-reason]').textContent(), /Relearn CLI step — Lab Muse had to help/);
    if (/least-privilege|Least privilege|step 2\/4/i.test(label) && !seen.rb) {
      seen.rb = true;
      await page.waitForFunction(() => document.querySelector('[data-il-review-stage]').getAttribute('data-il-cli-review') === 'least-privilege:2', null, { timeout: 30000 });
      const log = await stage.locator('.il-immersive__cli-log').innerText();
      assert.match(log, /steps 1–1 were replayed for you\. Your turn — step 2\/4/);
      assert.equal(await stage.getAttribute('data-il-cli-task'), 'least-privilege:1/4', 'step 1 replayed from its own solution');
      await type(stage, 'kubectl create rolebinding alice-pod-reader --role=pod-reader --user=alice -n dev');
      await page.waitForFunction(() => /Verified without the solution/.test(document.querySelector('[data-il-review-feedback]').textContent));
      assert.equal(await stage.getAttribute('data-il-cli-review-result'), 'pass');
    } else {
      seen.np = true;
      await page.waitForFunction(() => document.querySelector('[data-il-review-stage]').getAttribute('data-il-cli-review') === 'lock-api:1', null, { timeout: 30000 });
      assert.match(await stage.locator('.il-immersive__cli-log').innerText(), /── Review: Your turn — step 1\/6/);
      await page.locator('[data-il-review-cli-giveup]').click();
      await page.waitForFunction(() => /Needed the solution/.test(document.querySelector('[data-il-review-feedback]').textContent));
      assert.equal(await page.locator('[data-il-review-feedback]').getAttribute('data-grade'), 'again');
      assert.match(await stage.locator('.il-immersive__cli-log').innerText(), /solution → \$ kubectl exec -n untrusted deploy\/scanner/);
    }
    if (i === 0) await page.locator('[data-il-review-next-card]:not([hidden])').click();
  }
  assert.ok(seen.rb && seen.np, 'both CLI cards served first (relearn)');
  const after = await page.evaluate(() => { const d = JSON.parse(localStorage.getItem('il.immersiveReview.v1')).cards; return [d['rbac-authz::cli:least-privilege:1'].box, d['netpol-isolation::cli:lock-api:0'].box]; });
  assert.deepEqual(after, [1, 0], 'typed pass promotes; give-up stays in relearn');
  await stage.screenshot({ path: path.join(shots, 'immersive-review-cli-card.png') });
  assert.deepEqual(errors, []);
  await c.close();
  return 'cards ' + cards.length + ' · review pass → box 1 · give-up → box 0';
});

await check('Voice-to-command: Speak (SpeechRecognition, mocked) runs lab verbs, types commands into the prompt (never auto-runs), honest denial; hidden when unsupported', async () => {
  const c = await xrContext({}, () => {
    window.__srQueue = [
      ['give me a hint please'],
      ['cube control auth can i list pods dash n dev dash dash as alice', 'kubectl auth can-i list pods -n dev --as alice'],
      'deny'
    ];
    window.webkitSpeechRecognition = class {
      start() {
        const alts = window.__srQueue.shift();
        setTimeout(() => {
          if (alts === 'deny') { if (this.onerror) this.onerror({ error: 'not-allowed' }); if (this.onend) this.onend(); return; }
          const res0 = alts.map(t => ({ transcript: t }));
          if (this.onresult) this.onresult({ results: [res0] });
          if (this.onend) this.onend();
        }, 20);
      }
      stop() { if (this.onend) this.onend(); }
    };
    window.SpeechRecognition = window.webkitSpeechRecognition; /* Chromium also ships the unprefixed name */
  });
  const page = await c.newPage(); const errors = []; page.on('pageerror', e => errors.push(String(e)));
  await page.goto(base + '/immersive/', { waitUntil: 'load' });
  await page.evaluate(() => { window.__voiceEv = []; addEventListener('il-immersive-sim', e => { if (e.detail.name === 'immersive_cli_voice') window.__voiceEv.push(e.detail.detail); }); });
  const rb = await cliHost(page, 'rbac-authz');
  await rb.locator('[data-il-cli-task="least-privilege"]').click();
  const mic = rb.locator('[data-il-cli-mic]');
  assert.ok(await mic.isVisible(), 'Speak visible when SpeechRecognition exists');
  assert.match(await rb.locator('.il-immersive__cli-voice-note').textContent(), /Interstitium receives no audio or transcript/);
  await mic.click();
  await page.waitForFunction(() => /heard “give me a hint please” → hint/.test(document.querySelector('[data-il-cli-ready="rbac-authz"] .il-immersive__cli-log').innerText));
  assert.equal(await rb.getAttribute('data-il-cli-coach'), 'hint:1', 'spoken lab verb runs');
  await mic.click();
  await page.locator('[data-il-cli-ready="rbac-authz"][data-il-cli-voice-line]').waitFor();
  const inp = rb.locator('[data-il-cli-input]');
  assert.equal(await inp.inputValue(), 'kubectl auth can-i list pods -n dev --as alice', 'spoken command normalised into the prompt');
  assert.equal(await rb.getAttribute('data-il-cli-task'), 'least-privilege:0/4', 'not auto-run');
  await inp.press('Enter');
  assert.equal(await rb.getAttribute('data-il-cli-task'), 'least-privilege:1/4');
  await mic.click();
  await page.waitForFunction(() => /microphone permission was denied/.test(document.querySelector('[data-il-cli-ready="rbac-authz"] .il-immersive__cli-log').innerText));
  assert.equal(await mic.getAttribute('aria-pressed'), 'false');
  const vev = await page.evaluate(() => window.__voiceEv);
  assert.deepEqual(vev.map(e => e.kind), ['verb', 'command', 'error']);
  assert.ok(vev.every(e => Object.keys(e).sort().join() === 'kind,ok,sim'), 'voice analytics: sim/kind/ok only, never the transcript');
  assert.deepEqual(errors, []);
  await c.close();
  const c2 = await xrContext({}, () => { window.SpeechRecognition = undefined; window.webkitSpeechRecognition = undefined; });
  const p2 = await c2.newPage();
  await p2.goto(base + '/immersive/', { waitUntil: 'load' });
  const h2 = await cliHost(p2, 'etcd-quorum');
  assert.equal(await h2.locator('[data-il-cli-mic]').isVisible(), false, 'Speak hidden without SpeechRecognition');
  assert.equal(await h2.locator('.il-immersive__cli-voice-note').count(), 0, 'no voice note when unsupported');
  await c2.close();
  return 'verb ran · command typed (not run) · denial honest · hidden when unsupported';
});

/* 2026-10-21: Gateway API drill + CLI pack, ConfigMap/Secret CLI pack, official CKA blueprint on exam + review. */
await check('CLI packs 2026-10-21: Gateway API RefNotPermitted 500 → ReferenceGrant → 200 and ConfigMap volume-vs-env typed end-to-end re-tint authored nodes', async () => {
  const { page, errors } = await openCli();
  await page.evaluate(() => { window.__cliEv = []; addEventListener('il-immersive-sim', e => window.__cliEv.push(e.detail)); });
  const gw = await cliHost(page, 'gateway-api');
  assert.match(await gw.locator('.il-immersive__cli-summary').textContent(), /simulated shell/);
  await gw.locator('[data-il-cli-task="gw-refgrant"]').click();
  assert.equal(await gw.getAttribute('data-il-cli-task'), 'gw-refgrant:0/5');
  assert.equal(await gw.getAttribute('data-il-sim-verdict'), 'degraded');
  const svc0 = () => gw.evaluate(el => { const v = el._ilImmersive._authored.find(x => x.name === 'service-0'); return v && v.simStyle && v.simStyle.tint; });
  assert.equal(await svc0(), 'deny', 'authored service-0 node shows the unresolved backendRef');
  const t0 = await tints(gw);
  await type(gw, 'curl -sI https://shop.example.com/api/v1/orders');
  assert.match(await logText(gw), /HTTP\/2 500[\s\S]*RefNotPermitted/);
  await type(gw, 'kubectl describe httproute shop-route');
  assert.match(await logText(gw), /Reason:\s+RefNotPermitted/);
  await type(gw, 'hint');
  assert.doesNotMatch(await logText(gw), /hint →[^\n]*kubectl get referencegrant/, 'tip never prints the command');
  await type(gw, 'kubectl get referencegrant -n shop-api');
  await type(gw, 'kubectl apply -f shop-api-refgrant.yaml');
  assert.equal(await gw.locator('[data-il-sim-toggle="refGrant"]').getAttribute('aria-pressed'), 'true', 'toggle chrome mirrors CLI state');
  await type(gw, 'curl -sI https://shop.example.com/api/v1/orders');
  assert.match(await logText(gw), /HTTP\/2 200/);
  assert.equal(await gw.getAttribute('data-il-cli-task'), 'gw-refgrant:5/5');
  assert.equal(await gw.getAttribute('data-il-sim-verdict'), 'healthy');
  assert.equal(await svc0(), 'gold');
  assert.notEqual(await tints(gw), t0, 'typed Gateway API changes re-tint authored glTF nodes');
  await type(gw, 'help');
  assert.match(await logText(gw), /lab implementation computed by the rules engine/);
  await gw.locator('.il-immersive__cli').scrollIntoViewIfNeeded();
  await gw.screenshot({ path: path.join(shots, 'immersive-cli-gateway-api.png') });

  const cf = await cliHost(page, 'config-propagation');
  await cf.locator('[data-il-cli-task="volume-vs-env"]').click();
  assert.equal(await cf.getAttribute('data-il-cli-task'), 'volume-vs-env:0/7');
  const file = 'kubectl exec deploy/api -- cat /etc/config/LOG_LEVEL', env = 'kubectl exec deploy/api -- printenv LOG_LEVEL';
  for (const l of [`kubectl patch configmap app-config -p '{"data":{"LOG_LEVEL":"debug"}}'`, file, 'sleep 90', file, env]) await type(cf, l);
  assert.equal(await cf.getAttribute('data-il-cli-task'), 'volume-vs-env:5/7');
  assert.equal(await cf.getAttribute('data-il-sim-verdict'), 'stale', 'env still stale → scene says so');
  const envChip = () => cf.evaluate(el => { const v = el._ilImmersive._authored.find(x => x.name === 'env-chip-1'); return v && v.simStyle && v.simStyle.tint; });
  assert.equal(await envChip(), 'warn');
  for (const l of ['kubectl rollout restart deployment/api', env]) await type(cf, l);
  assert.equal(await cf.getAttribute('data-il-cli-task'), 'volume-vs-env:7/7');
  assert.equal(await envChip(), 'ok');
  assert.match(await logText(cf), /simulated, nothing waited/);
  const ev = await page.evaluate(() => window.__cliEv.filter(d => d.name === 'immersive_cli_cmd'));
  assert.ok(ev.length >= 12 && ev.every(d => !/shop\.example|referencegrant|LOG_LEVEL|app-config|s3cr3t/.test(JSON.stringify(d.detail))), 'analytics carry verb + exit only');
  assert.deepEqual(errors, []);
  await page.close();
  return 'gw-refgrant 5/5 · volume-vs-env 7/7 · ' + ev.length + ' verb-only events';
});

/* 2026-10-22: worker-node troubleshooting on the NEW authored node-troubleshoot.glb. */
await check('CLI pack 2026-10-22: kubelet 203/EXEC typed end-to-end over ssh — prompt follows the host, daemon-reload gate, authored node re-tints', async () => {
  const { page, errors } = await openCli();
  await page.evaluate(() => { window.__cliEv = []; addEventListener('il-immersive-sim', e => window.__cliEv.push(e.detail)); });
  const nt = await cliHost(page, 'node-troubleshoot');
  assert.match(await nt.locator('.il-immersive__badge[data-il-mesh="authored"]').textContent(), /./);
  await nt.locator('[data-il-cli-task="kubelet-203"]').click();
  assert.equal(await nt.getAttribute('data-il-cli-task'), 'kubelet-203:0/8');
  assert.equal(await nt.getAttribute('data-il-sim-verdict'), 'down');
  const kub = () => nt.evaluate(el => { const v = el._ilImmersive._authored.find(x => x.name === 'kubelet'); return v && v.simStyle && v.simStyle.tint; });
  assert.equal(await kub(), 'deny', 'authored kubelet node shows the 203 crash loop');
  const t0 = await tints(nt);
  const prompt = () => nt.locator('.il-immersive__cli-prompt').textContent();
  await type(nt, 'kubectl get nodes');
  await type(nt, 'kubectl describe node node-01');
  await type(nt, 'ssh node-01');
  assert.equal(await prompt(), 'student@node-01:~$', 'prompt follows the ssh session');
  await type(nt, 'systemctl status kubelet');
  assert.match(await logText(nt), /status=203\/EXEC/);
  await type(nt, 'cat /usr/lib/systemd/system/kubelet.service.d/10-kubeadm.conf');
  await type(nt, "sudo sed -i 's|/usr/local/bin/kubelet|/usr/bin/kubelet|' /usr/lib/systemd/system/kubelet.service.d/10-kubeadm.conf");
  await type(nt, 'sudo systemctl restart kubelet');
  assert.match(await logText(nt), /Run 'systemctl daemon-reload' to reload units\./);
  assert.equal(await kub(), 'deny', 'still crash-looping before daemon-reload');
  assert.equal(await nt.getAttribute('data-il-cli-task'), 'kubelet-203:5/8');
  await type(nt, 'sudo systemctl daemon-reload');
  await type(nt, 'sudo systemctl restart kubelet');
  await type(nt, 'systemctl status kubelet');
  assert.equal(await kub(), 'ok');
  await type(nt, 'kubectl get nodes');
  assert.match(await logText(nt), /localhost:8080 was refused/, 'no admin kubeconfig on the worker');
  await type(nt, 'exit');
  assert.equal(await prompt(), 'student@controlplane:~$');
  await type(nt, 'kubectl get nodes');
  assert.equal(await nt.getAttribute('data-il-cli-task'), 'kubelet-203:8/8');
  assert.equal(await nt.getAttribute('data-il-sim-verdict'), 'healthy');
  assert.notEqual(await tints(nt), t0, 'typed systemd fixes re-tint authored glTF nodes');
  await nt.locator('.il-immersive__cli').scrollIntoViewIfNeeded();
  await nt.screenshot({ path: path.join(shots, 'immersive-cli-node-troubleshoot.png') });
  const ev = await page.evaluate(() => window.__cliEv.filter(d => d.name === 'immersive_cli_cmd'));
  assert.ok(ev.length >= 12 && ev.every(d => !/10-kubeadm|usr\/bin|node-01/.test(JSON.stringify(d.detail))), 'analytics carry verb + exit only');
  assert.deepEqual(errors, []);
  await page.close();
  return 'kubelet-203 8/8 · prompt node-01 ↔ controlplane · ' + ev.length + ' verb-only events';
});

/* 2026-10-23: Service + DNS troubleshooting on the NEW authored service-dns.glb. */
await check('CLI pack 2026-10-23: CoreDNS Corefile crash typed end-to-end — refused lookups, logs, get -o yaml > file, sed -i, apply -f; authored CoreDNS nodes re-tint', async () => {
  const { page, errors } = await openCli();
  await page.evaluate(() => { window.__cliEv = []; addEventListener('il-immersive-sim', e => window.__cliEv.push(e.detail)); });
  const sd = await cliHost(page, 'service-dns');
  assert.match(await sd.locator('.il-immersive__badge[data-il-mesh="authored"]').textContent(), /./);
  await sd.locator('[data-il-cli-task="coredns-corefile"]').click();
  assert.equal(await sd.getAttribute('data-il-cli-task'), 'coredns-corefile:0/7');
  assert.equal(await sd.getAttribute('data-il-sim-verdict'), 'down');
  const node = (n) => sd.evaluate((el, nm) => { const v = el._ilImmersive._authored.find(x => x.name === nm); return v && v.simStyle && { tint: v.simStyle.tint, hide: !!v.simStyle.hide }; }, n);
  assert.equal((await node('coredns-0')).tint, 'deny', 'authored CoreDNS pod shows the crash loop');
  assert.equal((await node('sim-crash-ring-0')).hide, false, 'sim-only crash ring revealed');
  const t0 = await tints(sd);
  await type(sd, 'kubectl exec -n shop dnsutils -- nslookup api');
  assert.match(await logText(sd), /connection refused/);
  await type(sd, 'kubectl get pods -n kube-system -l k8s-app=kube-dns');
  await type(sd, 'kubectl logs -n kube-system -l k8s-app=kube-dns');
  assert.match(await logText(sd), /Unknown directive 'forwrd'/);
  await type(sd, 'kubectl get configmap coredns -n kube-system -o yaml > coredns.yaml');
  await type(sd, "sed -i 's/forwrd/forward/' coredns.yaml");
  assert.equal(await sd.getAttribute('data-il-cli-task'), 'coredns-corefile:5/7');
  await type(sd, 'kubectl apply -f coredns.yaml');
  assert.equal((await node('coredns-0')).tint, 'ok');
  assert.equal((await node('sim-crash-ring-0')).hide, true);
  await type(sd, 'kubectl exec -n shop dnsutils -- nslookup api');
  assert.match(await logText(sd), /Name:\s+api\.shop\.svc\.cluster\.local/);
  assert.equal(await sd.getAttribute('data-il-cli-task'), 'coredns-corefile:7/7');
  assert.equal(await sd.getAttribute('data-il-sim-verdict'), 'healthy');
  assert.notEqual(await tints(sd), t0, 'typed ConfigMap fix re-tints authored glTF nodes');
  await sd.locator('.il-immersive__cli').scrollIntoViewIfNeeded();
  await sd.screenshot({ path: path.join(shots, 'immersive-cli-service-dns.png') });
  const ev = await page.evaluate(() => window.__cliEv.filter(d => d.name === 'immersive_cli_cmd'));
  assert.ok(ev.length >= 7 && ev.every(d => !/coredns\.yaml|forwrd|dnsutils|nslookup api|kube-dns/.test(JSON.stringify(d.detail))), 'analytics carry verb + exit only');
  assert.deepEqual(errors, []);
  await page.close();
  return 'coredns-corefile 7/7 · crash ring hidden after fix · ' + ev.length + ' verb-only events';
});

/* 2026-10-29: the first CKS pack on the NEW authored cks-pod-security.glb. */
await check('CLI pack 2026-10-29 (CKS): ServiceAccount least privilege typed end-to-end — can-i yes → delete cluster-admin binding → Role + RoleBinding → can-i no; crown hides, verdict healthy', async () => {
  const { page, errors } = await openCli();
  await page.evaluate(() => { window.__cliEv = []; addEventListener('il-immersive-sim', e => window.__cliEv.push(e.detail)); });
  const ck = await cliHost(page, 'cks-pod-security');
  await ck.locator('[data-il-cli-task="sa-least-privilege"]').click();
  assert.equal(await ck.getAttribute('data-il-cli-task'), 'sa-least-privilege:0/7');
  assert.equal(await ck.getAttribute('data-il-sim-verdict'), 'exposed');
  const node = (n) => ck.evaluate((el, nm) => { const v = el._ilImmersive._authored.find(x => x.name === nm); return v && v.simStyle && { tint: v.simStyle.tint, hide: !!v.simStyle.hide }; }, n);
  assert.equal((await node('sim-cluster-admin-crown')).hide, false, 'sim-only cluster-admin crown revealed');
  assert.equal((await node('edge-token-secrets')).tint, 'deny');
  const t0 = await tints(ck);
  const SA = 'system:serviceaccount:payments:api-sa';
  await type(ck, 'kubectl auth can-i get secrets -A --as ' + SA);
  await type(ck, 'kubectl get clusterrolebindings -o wide');
  assert.match(await logText(ck), /api-sa-admin\s+ClusterRole\/cluster-admin/);
  await type(ck, 'kubectl delete clusterrolebinding api-sa-admin');
  assert.equal((await node('sim-cluster-admin-crown')).hide, true);
  await type(ck, 'kubectl create role config-reader -n payments --verb=get,list,watch --resource=configmaps');
  await type(ck, 'kubectl create rolebinding api-sa-config-reader -n payments --role=config-reader --serviceaccount=payments:api-sa');
  await type(ck, 'kubectl auth can-i get secrets -A --as ' + SA);
  await type(ck, 'kubectl auth can-i list configmaps -n payments --as ' + SA);
  assert.equal(await ck.getAttribute('data-il-cli-task'), 'sa-least-privilege:7/7');
  assert.equal(await ck.getAttribute('data-il-sim-verdict'), 'healthy');
  assert.notEqual(await tints(ck), t0, 'typed RBAC fix re-tints authored glTF nodes');
  await ck.locator('.il-immersive__cli').scrollIntoViewIfNeeded();
  await ck.screenshot({ path: path.join(shots, 'immersive-cli-cks-pod-security.png') });
  const ev = await page.evaluate(() => window.__cliEv.filter(d => d.name === 'immersive_cli_cmd'));
  assert.ok(ev.length >= 7 && ev.every(d => !/api-sa|config-reader|serviceaccount/.test(JSON.stringify(d.detail))), 'analytics carry verb + exit only');
  assert.deepEqual(errors, []);
  await page.close();
  return 'sa-least-privilege 7/7 · exposed → healthy · ' + ev.length + ' verb-only events';
});

await check('CKS toggles (2026-10-29): audit backend off → degraded; both ingress policies off → exposed; allow-frontend alone still isolates', async () => {
  const { page, errors } = await openCli();
  const host = await cliHost(page, 'cks-pod-security', false);
  const out = [];
  for (const [toggle, want] of [['auditOn', 'degraded'], ['auditOn', 'healthy'], ['denyIngress', 'healthy'], ['allowFrontend', 'exposed'], ['allowFrontend', 'healthy'], ['denyIngress', 'healthy']]) {
    await host.locator(`[data-il-sim-toggle="${toggle}"]`).click();
    assert.equal(await host.getAttribute('data-il-sim-verdict'), want, toggle);
    out.push(toggle + '→' + want);
  }
  assert.deepEqual(errors, []);
  await page.close();
  return out.join(' · ');
});

/* 2026-11-02: CKS supply chain pack on the NEW authored cks-supply-chain.glb. */
await check('CLI pack 2026-11-02 (CKS supply chain): Trivy gate typed end-to-end — CRITICAL CVE → sed --exit-code 1 → job blocked → distroless → clean release; CVE flare hides, verdict healthy', async () => {
  const { page, errors } = await openCli();
  await page.evaluate(() => { window.__cliEv = []; addEventListener('il-immersive-sim', e => window.__cliEv.push(e.detail)); });
  const sc = await cliHost(page, 'cks-supply-chain');
  await sc.locator('[data-il-cli-task="scan-gate"]').click();
  assert.equal(await sc.getAttribute('data-il-cli-task'), 'scan-gate:0/6');
  assert.equal(await sc.getAttribute('data-il-sim-verdict'), 'exposed');
  const node = (n) => sc.evaluate((el, nm) => { const v = el._ilImmersive._authored.find(x => x.name === nm); return v && v.simStyle && { tint: v.simStyle.tint, hide: !!v.simStyle.hide }; }, n);
  assert.equal((await node('sim-cve-flare')).hide, false, 'sim-only CVE flare revealed');
  assert.equal((await node('sim-vuln-halo')).hide, false);
  const t0 = await tints(sc);
  await type(sc, 'trivy image --severity CRITICAL registry.example.com/payments/api:2.4.1');
  assert.match(await logText(sc), /CVE-2023-45853/);
  await type(sc, 'cat ci/build.sh');
  await type(sc, "sed -i 's|--severity CRITICAL|--severity CRITICAL --exit-code 1|' ci/build.sh");
  await type(sc, './ci/build.sh');
  assert.equal(await sc.getAttribute('data-il-sim-verdict'), 'rejected');
  assert.equal((await node('sim-ci-block')).hide, false, 'pipeline block revealed');
  await type(sc, "sed -i 's|debian:bookworm-20230904|gcr.io/distroless/static-debian12:nonroot|' Dockerfile");
  await type(sc, './ci/build.sh');
  assert.equal(await sc.getAttribute('data-il-cli-task'), 'scan-gate:6/6');
  assert.equal(await sc.getAttribute('data-il-sim-verdict'), 'healthy');
  assert.equal((await node('sim-cve-flare')).hide, true);
  assert.equal((await node('sim-ci-block')).hide, true);
  assert.notEqual(await tints(sc), t0, 'typed supply-chain fix re-tints authored glTF nodes');
  await sc.locator('.il-immersive__cli').scrollIntoViewIfNeeded();
  await sc.screenshot({ path: path.join(shots, 'immersive-cli-cks-supply-chain.png') });
  const ev = await page.evaluate(() => window.__cliEv.filter(d => d.name === 'immersive_cli_cmd'));
  assert.ok(ev.length >= 6 && ev.every(d => !/distroless|exit-code|CVE|payments\/api/.test(JSON.stringify(d.detail))), 'analytics carry verb + exit only');
  assert.deepEqual(errors, []);
  await page.close();
  return 'scan-gate 6/6 · exposed → rejected → healthy · ' + ev.length + ' verb-only events';
});

await check('CKS supply-chain toggles (2026-11-02): public image → VAP denies (rejected); allow-list off → exposed; unsigned → signature check denies; tag → degraded', async () => {
  const { page, errors } = await openCli();
  const host = await cliHost(page, 'cks-supply-chain', false);
  const out = [];
  for (const [toggle, want] of [['fromTrusted', 'rejected'], ['vapRegistry', 'rejected'], ['verifySig', 'exposed'], ['verifySig', 'rejected'], ['vapRegistry', 'rejected'], ['fromTrusted', 'healthy'], ['signed', 'rejected'], ['signed', 'healthy'], ['pinnedDigest', 'degraded'], ['pinnedDigest', 'healthy']]) {
    await host.locator(`[data-il-sim-toggle="${toggle}"]`).click();
    assert.equal(await host.getAttribute('data-il-sim-verdict'), want, toggle + ' → ' + want);
    out.push(toggle + '→' + want);
  }
  assert.deepEqual(errors, []);
  await page.close();
  return out.join(' · ');
});

/* 2026-11-03: CKS runtime security pack on the NEW authored cks-runtime-security.glb. */
await check('CLI pack 2026-11-03 (CKS runtime): incident typed end-to-end — Falco alert → evidence → pods/exec audit → readOnlyRootFilesystem → Read-only file system; shell + dropped binary hide, write barrier shows', async () => {
  const { page, errors } = await openCli();
  await page.evaluate(() => { window.__cliEv = []; addEventListener('il-immersive-sim', e => window.__cliEv.push(e.detail)); });
  const rt = await cliHost(page, 'cks-runtime-security');
  await rt.locator('[data-il-cli-task="contain"]').click();
  assert.equal(await rt.getAttribute('data-il-cli-task'), 'contain:0/5');
  assert.equal(await rt.getAttribute('data-il-sim-verdict'), 'exposed');
  const node = (n) => rt.evaluate((el, nm) => { const v = el._ilImmersive._authored.find(x => x.name === nm); return v && v.simStyle && { tint: v.simStyle.tint, hide: !!v.simStyle.hide }; }, n);
  assert.equal((await node('sim-attacker-shell')).hide, false, 'sim-only attacker shell revealed');
  assert.equal((await node('sim-rootfs-write')).hide, false);
  assert.equal((await node('sim-falco-alert')).hide, false);
  const t0 = await tints(rt);
  await type(rt, 'kubectl logs -n falco ds/falco');
  assert.match(await logText(rt), /Warning Shell spawned in a container/);
  await type(rt, 'kubectl exec -n payments deploy/payments-api -- ls /usr/local/bin');
  await type(rt, 'grep pods/exec /var/log/kubernetes/audit/audit.log');
  await type(rt, 'kubectl apply -f payments-api-readonly.yaml');
  await type(rt, 'kubectl exec -n payments deploy/payments-api -- touch /usr/local/bin/miner');
  assert.match(await logText(rt), /Read-only file system/);
  assert.equal(await rt.getAttribute('data-il-cli-task'), 'contain:5/5');
  assert.equal(await rt.getAttribute('data-il-sim-verdict'), 'degraded', 'contained; AppArmor still missing is a gap');
  assert.equal((await node('sim-attacker-shell')).hide, true);
  assert.equal((await node('sim-rootfs-write')).hide, true);
  assert.notEqual(await tints(rt), t0, 'typed containment re-tints authored glTF nodes');
  await rt.locator('.il-immersive__cli').scrollIntoViewIfNeeded();
  await rt.screenshot({ path: path.join(shots, 'immersive-cli-cks-runtime-security.png') });
  const ev = await page.evaluate(() => window.__cliEv.filter(d => d.name === 'immersive_cli_cmd'));
  assert.ok(ev.length >= 5 && ev.every(d => !/miner|audit\.log|payments-api|pods\/exec/.test(JSON.stringify(d.detail))), 'analytics carry verb + exit only');
  assert.deepEqual(errors, []);
  await page.close();
  return 'contain 5/5 · exposed → degraded · ' + ev.length + ' verb-only events';
});

await check('CKS runtime toggles (2026-11-03): profile unloaded → degraded (rollout stuck); attacker shell → degraded (detected, write refused); Falco off → exposed; writable + unconfined → exposed', async () => {
  const { page, errors } = await openCli();
  const host = await cliHost(page, 'cks-runtime-security', false);
  const out = [];
  for (const [toggle, want] of [['profileLoaded', 'degraded'], ['profileLoaded', 'healthy'], ['intrusion', 'degraded'], ['falco', 'exposed'], ['falco', 'degraded'], ['readOnlyRoot', 'degraded'], ['apparmor', 'exposed'], ['intrusion', 'degraded'], ['apparmor', 'degraded'], ['readOnlyRoot', 'healthy']]) {
    await host.locator(`[data-il-sim-toggle="${toggle}"]`).click();
    assert.equal(await host.getAttribute('data-il-sim-verdict'), want, toggle + ' → ' + want);
    out.push(toggle + '→' + want);
  }
  assert.deepEqual(errors, []);
  await page.close();
  return out.join(' · ');
});

/* 2026-11-04: CKS CIS-benchmark pack on the NEW authored cks-cluster-hardening.glb. */
await check('CLI pack 2026-11-04 (CKS CIS benchmark): kubelet-auth typed end-to-end — FAIL 4.2.1/4.2.2 → 200 → sed → restart → 401 → PASS; exposure flare hides, refusal barrier shows', async () => {
  const { page, errors } = await openCli();
  await page.evaluate(() => { window.__cliEv = []; addEventListener('il-immersive-sim', e => window.__cliEv.push(e.detail)); });
  const ch = await cliHost(page, 'cks-cluster-hardening');
  await ch.locator('[data-il-cli-task="kubelet-auth"]').click();
  assert.equal(await ch.getAttribute('data-il-cli-task'), 'kubelet-auth:0/7');
  assert.equal(await ch.getAttribute('data-il-sim-verdict'), 'degraded');
  const node = (n) => ch.evaluate((el, nm) => { const v = el._ilImmersive._authored.find(x => x.name === nm); return v && v.simStyle && { tint: v.simStyle.tint, hide: !!v.simStyle.hide }; }, n);
  assert.equal((await node('sim-bench-fail')).hide, false, 'sim-only FAIL badge revealed');
  const t0 = await tints(ch);
  await type(ch, 'kube-bench run --targets node');
  assert.match(await logText(ch), /\[FAIL\] 4\.2\.1/);
  await type(ch, 'curl -sk https://localhost:10250/pods');
  assert.match(await logText(ch), /PodList/);
  await type(ch, "sed -i '5s/true/false/' /var/lib/kubelet/config.yaml");
  await type(ch, "sed -i 's/mode: AlwaysAllow/mode: Webhook/' /var/lib/kubelet/config.yaml");
  assert.equal((await node('sim-stale-config')).hide, false, 'edited but not restarted');
  await type(ch, 'systemctl restart kubelet');
  await type(ch, 'curl -sk https://localhost:10250/pods');
  assert.match(await logText(ch), /Unauthorized/);
  await type(ch, 'kube-bench run --targets node --check 4.2.1,4.2.2');
  assert.equal(await ch.getAttribute('data-il-cli-task'), 'kubelet-auth:7/7');
  assert.equal(await ch.getAttribute('data-il-sim-verdict'), 'healthy');
  assert.equal((await node('sim-stale-config')).hide, true);
  assert.equal((await node('sim-bench-fail')).hide, true);
  assert.notEqual(await tints(ch), t0, 'typed hardening re-tints authored glTF nodes');
  await ch.locator('.il-immersive__cli').scrollIntoViewIfNeeded();
  await ch.screenshot({ path: path.join(shots, 'immersive-cli-cks-cluster-hardening.png') });
  const ev = await page.evaluate(() => window.__cliEv.filter(d => d.name === 'immersive_cli_cmd'));
  assert.ok(ev.length >= 7 && ev.every(d => !/config\.yaml|10250|AlwaysAllow|4\.2\.1/.test(JSON.stringify(d.detail))), 'analytics carry verb + exit only');
  assert.deepEqual(errors, []);
  await page.close();
  return 'kubelet-auth 7/7 · degraded → healthy · ' + ev.length + ' verb-only events';
});

await check('CKS CIS toggles (2026-11-04): probe → healthy (401); AlwaysAllow → exposed with token, degraded after Webhook; read-only port → exposed; not restarted → exposed; etcd 755 → degraded', async () => {
  const { page, errors } = await openCli();
  const host = await cliHost(page, 'cks-cluster-hardening', false);
  const out = [];
  for (const [toggle, want] of [['probe', 'healthy'], ['webhookAuthz', 'degraded'], ['probeToken', 'exposed'], ['webhookAuthz', 'healthy'], ['roPortClosed', 'exposed'], ['roPortClosed', 'healthy'], ['kubeletRestarted', 'exposed'], ['kubeletRestarted', 'healthy'], ['probe', 'healthy'], ['etcdLocked', 'degraded'], ['etcdLocked', 'healthy']]) {
    await host.locator(`[data-il-sim-toggle="${toggle}"]`).click();
    assert.equal(await host.getAttribute('data-il-sim-verdict'), want, toggle + ' → ' + want);
    out.push(toggle + '→' + want);
  }
  assert.deepEqual(errors, []);
  await page.close();
  return out.join(' · ');
});

/* 2026-11-05: CKS static-analysis pack on the NEW authored cks-static-analysis.glb. */
await check('CLI pack 2026-11-05 (CKS static analysis): kubesec-gate typed end-to-end — Failed -24 → ungated CI ships it → gate → blocked → fix → Passed → ship; bypass flare hides', async () => {
  const { page, errors } = await openCli();
  await page.evaluate(() => { window.__cliEv = []; addEventListener('il-immersive-sim', e => window.__cliEv.push(e.detail)); });
  const sa = await cliHost(page, 'cks-static-analysis');
  await sa.locator('[data-il-cli-task="kubesec-gate"]').click();
  assert.equal(await sa.getAttribute('data-il-cli-task'), 'kubesec-gate:0/7');
  assert.equal(await sa.getAttribute('data-il-sim-verdict'), 'exposed');
  const node = (n) => sa.evaluate((el, nm) => { const v = el._ilImmersive._authored.find(x => x.name === nm); return v && v.simStyle && { tint: v.simStyle.tint, hide: !!v.simStyle.hide }; }, n);
  assert.equal((await node('sim-gate-bypass')).hide, false, 'sim-only bypass flare revealed');
  const t0 = await tints(sa);
  await type(sa, 'kubesec scan payments-api.yaml');
  assert.match(await logText(sa), /Failed with a score of -24 points/);
  await type(sa, './ci/lint.sh');
  assert.match(await logText(sa), /swallowed the findings/);
  await type(sa, "sed -i 's/ || true//' ci/lint.sh");
  await type(sa, './ci/lint.sh');
  assert.match(await logText(sa), /kubectl apply never ran/);
  assert.equal(await sa.getAttribute('data-il-sim-verdict'), 'degraded');
  assert.equal((await node('sim-gate-block')).hide, false, 'gate barrier shows');
  await type(sa, "sed -i 's/privileged: true/privileged: false/' payments-api.yaml");
  await type(sa, 'kubesec scan payments-api.yaml');
  assert.match(await logText(sa), /Passed with a score of 6 points/);
  await type(sa, './ci/lint.sh');
  assert.equal(await sa.getAttribute('data-il-cli-task'), 'kubesec-gate:7/7');
  assert.equal(await sa.getAttribute('data-il-sim-verdict'), 'healthy');
  assert.equal((await node('sim-gate-bypass')).hide, true);
  assert.equal((await node('sim-kubesec-critical')).hide, true);
  assert.notEqual(await tints(sa), t0, 'typed gating re-tints authored glTF nodes');
  await sa.locator('.il-immersive__cli').scrollIntoViewIfNeeded();
  await sa.screenshot({ path: path.join(shots, 'immersive-cli-cks-static-analysis.png') });
  const ev = await page.evaluate(() => window.__cliEv.filter(d => d.name === 'immersive_cli_cmd'));
  assert.ok(ev.length >= 7 && ev.every(d => !/payments-api\.yaml|privileged|\|\| true|-24/.test(JSON.stringify(d.detail))), 'analytics carry verb + exit only');
  assert.deepEqual(errors, []);
  await page.close();
  return 'kubesec-gate 7/7 · exposed → healthy · ' + ev.length + ' verb-only events';
});

await check('CKS static-analysis toggles (2026-11-05): privileged → degraded (gated); || true → exposed; clean → healthy; literal secret → exposed; :latest → degraded (CreateContainerConfigError); gate on → degraded (latest-tag); pinned → healthy', async () => {
  const { page, errors } = await openCli();
  const host = await cliHost(page, 'cks-static-analysis', false);
  const out = [];
  for (const [toggle, want] of [['privOff', 'degraded'], ['ciGate', 'exposed'], ['privOff', 'healthy'], ['secretRef', 'exposed'], ['secretRef', 'healthy'], ['pinned', 'degraded'], ['ciGate', 'degraded'], ['pinned', 'healthy']]) {
    await host.locator(`[data-il-sim-toggle="${toggle}"]`).click();
    assert.equal(await host.getAttribute('data-il-sim-verdict'), want, toggle + ' → ' + want);
    out.push(toggle + '→' + want);
  }
  assert.deepEqual(errors, []);
  await page.close();
  return out.join(' · ');
});

/* 2026-11-06: CKS sandboxed-runtime pack on the NEW authored cks-sandbox-runtime.glb. */
await check('CLI pack 2026-11-06 (CKS sandboxed runtimes): node-handler typed end-to-end — FailedCreatePodSandBox → containerd config → sed → restart → Running → gVisor dmesg; sandbox + gofer light up, no-runtime flare hides', async () => {
  const { page, errors } = await openCli();
  await page.evaluate(() => { window.__cliEv = []; addEventListener('il-immersive-sim', e => window.__cliEv.push(e.detail)); });
  const sb = await cliHost(page, 'cks-sandbox-runtime');
  await sb.locator('[data-il-cli-task="node-handler"]').click();
  assert.equal(await sb.getAttribute('data-il-cli-task'), 'node-handler:0/7');
  assert.equal(await sb.getAttribute('data-il-sim-verdict'), 'degraded');
  const node = (n) => sb.evaluate((el, nm) => { const v = el._ilImmersive._authored.find(x => x.name === nm); return v && v.simStyle && { tint: v.simStyle.tint, hide: !!v.simStyle.hide }; }, n);
  assert.equal((await node('sim-no-runtime-n1')).hide, false, 'sim-only no-runtime flare revealed');
  const t0 = await tints(sb);
  await type(sb, 'kubectl get pods -n payments -o wide');
  assert.match(await logText(sb), /ContainerCreating/);
  await type(sb, 'kubectl describe pod -n payments -l app=payments-api');
  assert.match(await logText(sb), /no runtime for "runsc" is configured/);
  await type(sb, 'cat /etc/containerd/config.toml');
  await type(sb, "sed -i '/runsc/s/^#//' /etc/containerd/config.toml");
  assert.equal(await sb.getAttribute('data-il-sim-verdict'), 'degraded', 'containerd has not reloaded yet');
  await type(sb, 'systemctl restart containerd');
  assert.equal(await sb.getAttribute('data-il-sim-verdict'), 'healthy');
  await type(sb, 'kubectl get pods -n payments -o wide');
  await type(sb, 'kubectl exec -n payments deploy/payments-api -- dmesg');
  assert.match(await logText(sb), /Starting gVisor/);
  assert.equal(await sb.getAttribute('data-il-cli-task'), 'node-handler:7/7');
  assert.equal((await node('sim-no-runtime-n1')).hide, true);
  assert.equal((await node('sentry')).tint, 'ok');
  assert.notEqual(await tints(sb), t0, 'typed handler fix re-tints authored glTF nodes');
  await sb.locator('.il-immersive__cli').scrollIntoViewIfNeeded();
  await sb.screenshot({ path: path.join(shots, 'immersive-cli-cks-sandbox-runtime.png') });
  const ev = await page.evaluate(() => window.__cliEv.filter(d => d.name === 'immersive_cli_cmd'));
  assert.ok(ev.length >= 7 && ev.every(d => !/runsc|config\.toml|gVisor|payments-api/.test(JSON.stringify(d.detail))), 'analytics carry verb + exit only');
  assert.deepEqual(errors, []);
  await page.close();
  return 'node-handler 7/7 · degraded → healthy · ' + ev.length + ' verb-only events';
});

await check('CKS sandbox toggles (2026-11-06): RuntimeClass off → degraded; back → healthy; no handler → degraded; no selector → degraded; runc → degraded; runc + kernel bug → exposed; gVisor + bug → healthy (contained)', async () => {
  const { page, errors } = await openCli();
  const host = await cliHost(page, 'cks-sandbox-runtime', false);
  const out = [];
  for (const [toggle, want] of [['rcExists', 'degraded'], ['rcExists', 'healthy'], ['handlerNode01', 'degraded'], ['handlerNode01', 'healthy'], ['rcSelector', 'degraded'], ['rcSelector', 'healthy'], ['bigReq', 'degraded'], ['bigReq', 'healthy'],
    ['useRC', 'degraded'], ['kernelBug', 'exposed'], ['useRC', 'healthy']]) {
    await host.locator(`[data-il-sim-toggle="${toggle}"]`).click();
    assert.equal(await host.getAttribute('data-il-sim-verdict'), want, toggle + ' → ' + want);
    out.push(toggle + '→' + want);
  }
  assert.deepEqual(errors, []);
  await page.close();
  return out.join(' · ');
});

/* 2026-12-09: CKS image trust pack on the NEW authored cks-image-trust.glb, and the Kata toggles on cks-sandbox-runtime. */
await check('CLI pack 2026-12-09 (CKS image trust): admission-keyless typed end-to-end — policy applied, unlabelled namespace admits the hotfix, label, unsigned + wrong identity denied, signed release admitted; unenforced flare hides', async () => {
  const { page, errors } = await openCli();
  await page.evaluate(() => { window.__cliEv = []; addEventListener('il-immersive-sim', e => window.__cliEv.push(e.detail)); });
  const it = await cliHost(page, 'cks-image-trust');
  await it.locator('[data-il-cli-task="admission-keyless"]').click();
  assert.equal(await it.getAttribute('data-il-cli-task'), 'admission-keyless:0/8');
  const node = (n) => it.evaluate((el, nm) => { const v = el._ilImmersive._authored.find(x => x.name === nm); return v && v.simStyle && { tint: v.simStyle.tint, hide: !!v.simStyle.hide }; }, n);
  const t0 = await tints(it);
  await type(it, 'cat cluster-image-policy.yaml');
  assert.match(await logText(it), /kind: ClusterImagePolicy/);
  await type(it, 'kubectl apply -f cluster-image-policy.yaml');
  await type(it, 'kubectl apply -f payments-api-hotfix.yaml');
  assert.match(await logText(it), /not opted in/);
  assert.equal(await it.getAttribute('data-il-sim-verdict'), 'exposed');
  assert.equal((await node('sim-ns-unenforced')).hide, false, 'unenforced-namespace flare revealed');
  await type(it, 'kubectl get ns payments --show-labels');
  await type(it, 'kubectl label namespace payments policy.sigstore.dev/include=true');
  await type(it, 'kubectl apply -f payments-api-hotfix.yaml');
  assert.match(await logText(it), /admission webhook "policy\.sigstore\.dev" denied the request/);
  await type(it, 'kubectl apply -f payments-api-rc.yaml');
  await type(it, 'kubectl apply -f payments-api-release.yaml');
  assert.equal(await it.getAttribute('data-il-cli-task'), 'admission-keyless:8/8');
  assert.equal(await it.getAttribute('data-il-sim-verdict'), 'healthy');
  assert.equal((await node('sim-ns-unenforced')).hide, true);
  assert.notEqual(await tints(it), t0, 'typed admission fix re-tints authored glTF nodes');
  await it.locator('.il-immersive__cli').scrollIntoViewIfNeeded();
  await it.screenshot({ path: path.join(shots, 'immersive-cli-cks-image-trust.png') });
  const ev = await page.evaluate(() => window.__cliEv.filter(d => d.name === 'immersive_cli_cmd'));
  assert.ok(ev.length >= 8 && ev.every(d => !/sigstore|payments|hotfix|registry/.test(JSON.stringify(d.detail))), 'analytics carry verb + exit only');
  assert.deepEqual(errors, []);
  await page.close();
  return 'admission-keyless 8/8 · exposed → healthy · ' + ev.length + ' verb-only events';
});

await check('CKS image-trust + Kata toggles (2026-12-09): opt-in label, unsigned, wrong identity, wildcard policy, root Dockerfile, raised lint threshold, no Rekor proof; Kata without a selector → degraded', async () => {
  const { page, errors } = await openCli();
  const host = await cliHost(page, 'cks-image-trust', false);
  const out = [];
  for (const [toggle, want] of [['nsInclude', 'degraded'], ['signed', 'exposed'], ['nsInclude', 'degraded'], ['signed', 'healthy'], ['signedMain', 'degraded'], ['policyLoose', 'exposed'], ['policyLoose', 'degraded'], ['signedMain', 'healthy'],
    ['dfRoot', 'degraded'], ['lintErrOnly', 'degraded'], ['lintErrOnly', 'degraded'], ['dfRoot', 'healthy'], ['inRekor', 'degraded'], ['inRekor', 'healthy']]) {
    await host.locator(`[data-il-sim-toggle="${toggle}"]`).click();
    assert.equal(await host.getAttribute('data-il-sim-verdict'), want, toggle + ' → ' + want);
    out.push(toggle + '→' + want);
  }
  const sb = await cliHost(page, 'cks-sandbox-runtime', false);
  for (const [toggle, want] of [['useKata', 'healthy'], ['kataSelector', 'degraded'], ['kataSelector', 'healthy'], ['useKata', 'healthy']]) {
    await sb.locator(`[data-il-sim-toggle="${toggle}"]`).click();
    assert.equal(await sb.getAttribute('data-il-sim-verdict'), want, toggle + ' → ' + want);
    out.push(toggle + '→' + want);
  }
  assert.deepEqual(errors, []);
  await page.close();
  return out.join(' · ');
});

/* 2026-10-27: CNI + service-mesh mTLS packs — the last two drills without a typed task, on their existing authored .glb. */
await check('CLI pack 2026-10-27: CNI cidr-overlap typed end-to-end — cross-node ping fails, Calico pool migration, pods re-IP; overlay arcs re-tint', async () => {
  const { page, errors } = await openCli();
  await page.evaluate(() => { window.__cliEv = []; addEventListener('il-immersive-sim', e => window.__cliEv.push(e.detail)); });
  const cn = await cliHost(page, 'cni-network');
  await cn.locator('[data-il-cli-task="cidr-overlap"]').click();
  assert.equal(await cn.getAttribute('data-il-cli-task'), 'cidr-overlap:0/8');
  assert.equal(await cn.getAttribute('data-il-sim-verdict'), 'degraded');
  const node = (n) => cn.evaluate((el, nm) => { const v = el._ilImmersive._authored.find(x => x.name === nm); return v && v.simStyle && v.simStyle.tint; }, n);
  assert.equal(await node('overlay-arc-0-0'), 'deny', 'cross-node arcs show the broken path');
  const t0 = await tints(cn);
  await type(cn, 'kubectl exec deploy/client -- ping -c 2 10.0.77.3');
  assert.match(await logText(cn), /100% packet loss/);
  await type(cn, 'check');
  assert.match(await cn.getAttribute('data-il-cli-focus') || '', /cni-bridge|veth-0-/, 'coach focuses authored CNI nodes');
  await type(cn, 'kubectl exec deploy/client -- ping -c 2 10.0.10.5');
  await type(cn, 'kubectl get nodes -o wide');
  await type(cn, 'kubectl get ippool default-ipv4-ippool -o yaml');
  assert.match(await logText(cn), /cidr: 10\.0\.0\.0\/16/);
  await type(cn, 'kubectl apply -f new-pool.yaml');
  await type(cn, `kubectl patch ippool default-ipv4-ippool --type merge -p '{"spec":{"disabled":true}}'`);
  await type(cn, 'kubectl rollout restart deployment');
  await type(cn, 'kubectl rollout restart deployment coredns -n kube-system');
  assert.equal(await cn.getAttribute('data-il-cli-task'), 'cidr-overlap:7/8');
  assert.equal(await node('overlay-arc-0-0'), 'ok');
  await type(cn, 'kubectl exec deploy/client -- ping -c 2 192.168.77.3');
  assert.equal(await cn.getAttribute('data-il-cli-task'), 'cidr-overlap:8/8');
  assert.equal(await cn.getAttribute('data-il-sim-verdict'), 'healthy');
  assert.notEqual(await tints(cn), t0, 'typed pool migration re-tints authored glTF nodes');
  await cn.locator('.il-immersive__cli').scrollIntoViewIfNeeded();
  await cn.screenshot({ path: path.join(shots, 'immersive-cli-cni-network.png') });
  const ev = await page.evaluate(() => window.__cliEv.filter(d => d.name === 'immersive_cli_cmd'));
  assert.ok(ev.length >= 9 && ev.every(d => !/10\.0\.|192\.168|ippool|new-pool|ping/.test(JSON.stringify(d.detail))), 'analytics carry verb + exit only');
  assert.deepEqual(errors, []);
  await page.close();
  return 'cidr-overlap 8/8 · overlay arcs deny → ok · ' + ev.length + ' verb-only events';
});

await check('CLI pack 2026-10-27: mesh strict-reset typed end-to-end — reset by peer, label + restart, XFCC header; client sidecar node revealed', async () => {
  const { page, errors } = await openCli();
  await page.evaluate(() => { window.__cliEv = []; addEventListener('il-immersive-sim', e => window.__cliEv.push(e.detail)); });
  const ms = await cliHost(page, 'mesh-mtls');
  await ms.locator('[data-il-cli-task="strict-reset"]').click();
  assert.equal(await ms.getAttribute('data-il-cli-task'), 'strict-reset:0/7');
  assert.equal(await ms.getAttribute('data-il-sim-verdict'), 'down');
  const node = (n) => ms.evaluate((el, nm) => { const v = el._ilImmersive._authored.find(x => x.name === nm); return v && v.simStyle && { tint: v.simStyle.tint, hide: !!v.simStyle.hide }; }, n);
  assert.equal((await node('sidecar-0')).hide, true, 'no client sidecar yet');
  const pay = 'kubectl exec -n shop deploy/frontend -- curl -s -m 3 http://payments.payments:8080/headers';
  await type(ms, pay);
  assert.match(await logText(ms), /Connection reset by peer/);
  await type(ms, 'kubectl get peerauthentication -n payments');
  await type(ms, 'kubectl get pods -n shop');
  await type(ms, 'kubectl get namespace shop --show-labels');
  await type(ms, 'kubectl label namespace shop istio-injection=enabled');
  assert.equal((await node('sidecar-0')).hide, true, 'a label alone does not inject running pods');
  await type(ms, 'kubectl rollout restart deployment/frontend -n shop');
  assert.equal((await node('sidecar-0')).hide, false, 'recreated pods get the sidecar');
  await type(ms, pay);
  assert.match(await logText(ms), /X-Forwarded-Client-Cert/);
  assert.equal(await ms.getAttribute('data-il-cli-task'), 'strict-reset:7/7');
  assert.equal(await ms.getAttribute('data-il-sim-verdict'), 'healthy');
  const ev = await page.evaluate(() => window.__cliEv.filter(d => d.name === 'immersive_cli_cmd'));
  assert.ok(ev.length >= 7 && ev.every(d => !/payments|istio-injection|frontend|headers/.test(JSON.stringify(d.detail))), 'analytics carry verb + exit only');
  await ms.locator('.il-immersive__cli').scrollIntoViewIfNeeded();
  await ms.screenshot({ path: path.join(shots, 'immersive-cli-mesh-mtls.png') });
  assert.deepEqual(errors, []);
  await page.close();
  return 'strict-reset 7/7 · sidecar-0 revealed only after restart · ' + ev.length + ' verb-only events';
});

await check('CKA blueprint: finished paper scores the 5 official domains by weight, names the weakest by points at stake with a 3D drill link; review lobby shows readiness', async () => {
  const { page, errors } = await open('/immersive/exam/');
  await page.evaluate(() => localStorage.clear());
  await page.reload({ waitUntil: 'load' });
  assert.match(await page.locator('[data-il-exam-lobby]').textContent(), /13 drills[\s\S]*5 official CNCF CKA domains/);
  await page.locator('[data-il-exam-start][data-count="5"]').click();
  await page.locator('[data-il-exam-run]:not([hidden])').waitFor({ timeout: 15000 });
  for (let i = 0; i < 5; i++) {
    await page.waitForFunction(n => document.querySelector('[data-il-exam-progress]').textContent === 'Q ' + n + '/5', i + 1, { timeout: 30000 });
    await page.locator('[data-il-exam-option]').first().waitFor({ timeout: 30000 });
    const k = await keyFor(page, await page.locator('[data-il-exam-q]').textContent());
    /* Miss the first two, answer the rest correctly. */
    await page.locator(`[data-il-exam-option="${i < 2 ? (k.answer + 1) % k.n : k.answer}"]`).click();
  }
  await page.locator('[data-il-exam-done]:not([hidden])').waitFor({ timeout: 15000 });
  const rows = page.locator('[data-il-exam-blueprint] tbody tr');
  assert.equal(await rows.count(), 5, 'one row per official CKA domain');
  const cells = await rows.evaluateAll(trs => trs.map(tr => [...tr.children].map(td => td.textContent)));
  assert.deepEqual(cells.map(c => c[1]), ['30%', '25%', '20%', '15%', '10%']);
  const weakest = await page.locator('html').getAttribute('data-il-exam-weakest-domain');
  assert.ok(weakest, 'two misses → a weakest domain is named');
  assert.equal(await page.locator('[data-il-exam-blueprint] tr[data-weakest="1"]').getAttribute('data-il-exam-bp-domain'), weakest);
  assert.match(await page.locator('[data-il-exam-weakest]').textContent(), new RegExp('Weakest domain by points at stake: ' + weakest.replace(/[&()]/g, '.')));
  const href = await page.locator('[data-il-exam-weakest-link]').getAttribute('href');
  assert.match(href, /^\/immersive\/#cka-[a-z-]+$/);
  assert.match(await page.locator('[data-il-exam-weighted]').textContent(), /Blueprint-weighted score: \d+% over the domains this paper covered \(\d+% of the CKA weight\)/);
  assert.match(await page.locator('[data-il-exam-blueprint-honesty]').textContent(), /not a predicted CNCF exam score/);
  await page.locator('[data-il-exam-done]').screenshot({ path: path.join(shots, 'immersive-exam-blueprint.png') });
  await page.goto(base + '/immersive/review/', { waitUntil: 'load' });
  await page.locator('[data-il-review-due]').waitFor();
  assert.equal(await page.locator('[data-il-review-blueprint] tbody tr').count(), 5);
  const rWeak = await page.locator('html').getAttribute('data-il-review-weakest-domain');
  assert.ok(rWeak, 'review names a weakest official domain once there is evidence');
  assert.match(await page.locator('[data-il-review-weakest]').textContent(), /Blueprint-weighted readiness: \d+%\. Biggest gap: /);
  assert.match(await page.locator('[data-il-review-weakest-link]').getAttribute('href'), /^\/immersive\/#cka-/);
  const anchorOk = await page.evaluate(async (h) => { const r = await fetch('/immersive/'); const t = await r.text(); return t.includes('id="' + h.split('#')[1] + '"'); }, href);
  assert.ok(anchorOk, 'weakest-domain link lands on a real 3D drill section');
  assert.deepEqual(errors, []);
  await page.close();
  return 'exam weakest: ' + weakest + ' · review weakest: ' + rWeak;
});

/* 2026-10-28: hands-on mixed-incident Troubleshooting paper on graded CLI stages over the authored glTF. */
async function tsIncident(page, opts = {}) {
  const id = await page.waitForFunction(() => document.documentElement.getAttribute('data-il-ts-incident')).then(h => h.jsonValue());
  const inc = await page.evaluate(() => { const p = window.ILTroubleshootExamUI.paper(); return p.incidents.find(i => i.id === document.documentElement.getAttribute('data-il-ts-incident')); });
  const host = page.locator(`[data-il-ts-stage][data-il-cli-exam="${inc.taskId}"]`);
  await host.waitFor({ timeout: 30000 });
  const steps = await page.evaluate(([sim, task]) => window.ILImmersiveCLI.task(sim, task).steps.map(s => s.hint), [inc.simId, inc.taskId]);
  /* 2026-11-10: a CKS paper task with seeded variants is typed in the paper's names (canon = the drill's own commands). */
  const typed = inc.variant ? await page.evaluate(([hs, pairs]) => { const sw = window.ILCksPaper.swapper(pairs); return hs.map(h => sw(h)); }, [steps, inc.variant.pairs]) : steps;
  /* 2026-11-13: a CKS paper task names its kubectl context; land on it first (as on the exam) unless the check is about contexts. */
  if (inc.context && opts.ctx !== false) await type(host, 'kubectl config use-context ' + inc.context);
  return { id, inc, host, cmds: typed.slice(inc.pre).map(h => h.split(/\s{2}then\s{2}/)), canon: steps.slice(inc.pre).map(h => h.split(/\s{2}then\s{2}/)) };
}
await check('Troubleshooting paper: 3 mixed incidents on authored .glb stages, ticket-only graded shell (no step list, solution off), typed fix / hint / stall → per-incident feedback, weakest area, CKA 30% blueprint, review cards', async () => {
  const { page, errors } = await open('/immersive/troubleshoot/?seed=4242');
  await page.evaluate(() => localStorage.clear());
  await page.reload({ waitUntil: 'load' });
  assert.equal(await page.locator('[data-il-ts-bank]').textContent(), '14');
  assert.equal(await page.locator('[data-il-ts-mesh-count]').textContent(), '2');
  await page.locator('[data-il-ts-start][data-count="3"]').click();
  await page.locator('[data-il-ts-run]:not([hidden])').waitFor();
  const seen = [];
  /* 1: type the whole fix. */
  let t = await tsIncident(page);
  seen.push(t);
  await t.host.locator('.il-immersive__badge[data-il-mesh="authored"]').waitFor({ timeout: 30000 });
  assert.equal(await t.host.getAttribute('data-gltf'), await page.evaluate(sim => window.ILImmersiveSims.get(sim).glb, t.inc.simId));
  assert.equal(await t.host.locator('.il-immersive__cli-tasks').isHidden(), true, 'no task picker');
  assert.equal(await t.host.locator('.il-immersive__cli-step').count(), 0, 'no step list — the ticket is the brief');
  assert.equal(await page.locator('[data-il-ts-ticket]').textContent(), t.inc.ticket);
  assert.match(await t.host.locator('.il-immersive__captions').textContent(), /^Graded incident: the diagnosis caption is hidden[\s\S]*authored \.glb/, 'caption keeps provenance, not the diagnosis');
  await type(t.host, 'solution');
  assert.match(await logText(t.host), /solution is off during the paper/);
  await type(t.host, 'task');
  assert.match(await logText(t.host), /progress: 0\/\d+ checkpoints verified/);
  for (const group of t.cmds) for (const c of group) await type(t.host, c);
  assert.match(await page.locator('[data-il-ts-live]').textContent(), /resolved ✓/);
  assert.equal(await page.locator('[data-il-ts-next]').getAttribute('data-resolved'), '1');
  await t.host.screenshot({ path: path.join(shots, 'immersive-troubleshoot-incident.png') });
  await page.locator('[data-il-ts-next]').click();
  /* 2: one hint, then the fix. */
  await page.waitForFunction(id => document.documentElement.getAttribute('data-il-ts-incident') !== id, t.id);
  t = await tsIncident(page);
  seen.push(t);
  await type(t.host, 'hint');
  assert.match(await logText(t.host), /hint \(checkpoint 1\/\d+, half credit\) → /);
  for (const group of t.cmds) for (const c of group) await type(t.host, c);
  assert.match(await page.locator('[data-il-ts-live]').textContent(), /1 hinted — resolved ✓/);
  await page.locator('[data-il-ts-next]').click();
  /* 3: one diagnostic command, then submit (partial). */
  await page.waitForFunction(id => document.documentElement.getAttribute('data-il-ts-incident') !== id, t.id);
  t = await tsIncident(page);
  seen.push(t);
  if (t.inc.pre) assert.doesNotMatch(await logText(t.host), /mv |systemctl stop|--replicas=5/, 'the replayed break is not shown');
  await type(t.host, 'history');
  assert.doesNotMatch(await logText(t.host), /\/tmp\/|systemctl stop/, '`history` does not reveal the replayed break');
  for (const c of t.cmds[0]) await type(t.host, c);
  assert.match(await page.locator('[data-il-ts-next]').textContent(), /finish paper/);
  await page.locator('[data-il-ts-next]').click();
  await page.locator('[data-il-ts-done]:not([hidden])').waitFor({ timeout: 15000 });
  assert.equal(new Set(seen.map(x => x.inc.area)).size, 3, 'quick paper mixes 3 areas');
  const items = page.locator('[data-il-ts-inc]');
  assert.equal(await items.count(), 3);
  const pcts = await items.evaluateAll(li => li.map(x => +x.getAttribute('data-pct')));
  assert.equal(pcts[0], 100);
  assert.ok(pcts[1] < 100 && pcts[1] >= 50, 'hinted checkpoint is half credit: ' + pcts[1]);
  assert.ok(pcts[2] > 0 && pcts[2] < 50, 'one checkpoint of several: ' + pcts[2]);
  assert.match(await items.nth(1).locator('[data-il-ts-feedback]').textContent(), /Resolved with 1 hint/);
  assert.match(await items.nth(2).locator('[data-il-ts-feedback]').textContent(), /^Stalled after 1\/\d+ checkpoints\. Next checkpoint: /);
  assert.ok(await items.nth(2).locator('[data-il-ts-note="missed"] code').count() >= 1, 'missed checkpoints show the command after the paper');
  assert.equal(await page.locator('html').getAttribute('data-il-ts-weakest'), seen[2].inc.area);
  assert.equal(await page.locator(`[data-il-ts-areas] tr[data-weakest="1"]`).getAttribute('data-il-ts-area-row'), seen[2].inc.area);
  const href = await page.locator('[data-il-ts-weakest-link]').getAttribute('href');
  assert.match(href, /^\/immersive\/#cka-/);
  const anchorOk = await page.evaluate(async (h) => (await (await fetch('/immersive/')).text()).includes('id="' + h.split('#')[1] + '"'), href);
  assert.ok(anchorOk, 'weakest-area link lands on a real 3D drill');
  const pct = +(await page.locator('html').getAttribute('data-il-ts-pct'));
  assert.ok(Math.abs(pct - pcts.reduce((a, b) => a + b, 0) / 3) <= 1, 'CKA % = mean incident credit');
  assert.match(await page.locator('[data-il-ts-blueprint]').textContent(), /Troubleshooting is 30% of the CKA\. At \d+% here it leaves [\d.]+ of those 30 points at stake/);
  assert.match(await page.locator('[data-il-ts-honesty]').textContent(), /SIMULATED shell[\s\S]*not a live cluster/i);
  assert.equal(await page.locator('[data-il-ts-remediate]').getAttribute('data-queued'), '2', 'hinted + stalled incidents queue review cards');
  const cards = await page.evaluate(() => Object.values((JSON.parse(localStorage.getItem('il.immersiveReview.v1') || '{}').cards) || {}).filter(c => c.kind === 'cli').length);
  assert.ok(cards >= 2, 'CLI review cards on device: ' + cards);
  assert.match(await page.locator('[data-il-ts-history]').textContent(), /Last paper on this device: \d+%/);
  await page.locator('[data-il-ts-done]').screenshot({ path: path.join(shots, 'immersive-troubleshoot-results.png') });
  assert.deepEqual(errors, []);
  await page.close();
  return seen.map(x => x.id).join(' · ') + ' → ' + pcts.join('/') + '% · weakest ' + seen[2].inc.area;
});

await check('Troubleshooting paper: opt-in mesh incident is scored separately; clock expiry grades the open incident and zeroes the rest; reset re-stages', async () => {
  const { page, errors } = await open('/immersive/troubleshoot/?seed=99');
  await page.evaluate(() => localStorage.clear());
  await page.reload({ waitUntil: 'load' });
  await page.locator('[data-il-ts-mesh]').check();
  await page.locator('[data-il-ts-start][data-count="3"]').click();
  const paper = await page.evaluate(() => window.ILTroubleshootExamUI.paper().incidents.map(i => ({ id: i.id, area: i.area, cka: i.cka })));
  assert.equal(paper.length, 4);
  assert.equal(paper[3].area, 'mesh'); assert.equal(paper[3].cka, false);
  const t = await tsIncident(page);
  await type(t.host, t.cmds[0][0]);
  assert.match(await t.host.getAttribute('data-il-cli-exam-progress'), /^1\/\d+$/);
  await type(t.host, 'reset');
  assert.match(await logText(t.host), /incident re-staged/);
  assert.match(await t.host.getAttribute('data-il-cli-exam-progress'), /^0\/\d+$/);
  await type(t.host, t.cmds[0][0]);
  await page.evaluate(() => { window.ILTroubleshootExamUI.paper().endsAt = Date.now() - 1; });
  await page.locator('[data-il-ts-done]:not([hidden])').waitFor({ timeout: 10000 });
  assert.match(await page.locator('[data-il-ts-summary]').textContent(), /Time expired/);
  const pcts = await page.locator('[data-il-ts-inc]').evaluateAll(li => li.map(x => +x.getAttribute('data-pct')));
  assert.ok(pcts[0] > 0 && pcts.slice(1).every(p => p === 0), 'open incident keeps its verified checkpoint: ' + pcts.join('/'));
  assert.match(await page.locator('[data-il-ts-mesh-result]').textContent(), /beyond CKA, not in the score above\): 0%/);
  assert.match(await page.locator('[data-il-ts-areas] tr[data-il-ts-area-row="mesh"]').textContent(), /not in CKA score/);
  assert.equal(await page.locator('html').getAttribute('data-il-ts-finished'), 'fail');
  assert.deepEqual(errors, []);
  await page.close();
  return 'mesh separate · expiry ' + pcts.join('/') + '%';
});

/* 2026-11-09: hands-on CKS paper (shared paper UI, ILCksPaper) + the CKS-only review queue. */
await check('CKS paper: quick 3 = the three 20% domains on authored .glb stages, task-only graded shell, typed fix / hint / stall → CKS-weighted score, coverage, weakest domain by points at stake, cks-paper review cards', async () => {
  const { page, errors } = await open('/immersive/cks/?seed=2026');
  await page.evaluate(() => localStorage.clear());
  await page.reload({ waitUntil: 'load' });
  assert.equal(await page.locator('[data-il-ts-bank]').textContent(), '24');
  assert.equal(await page.locator('[data-il-ts-mesh]').count(), 0, 'no mesh opt-in on the CKS paper');
  assert.match(await page.locator('[data-il-ts-history]').textContent(), /No CKS papers on this device yet/);
  await page.locator('[data-il-ts-start][data-count="3"]').click();
  await page.locator('[data-il-ts-run]:not([hidden])').waitFor();
  const seen = [];
  let t = await tsIncident(page);
  seen.push(t);
  assert.match(await page.locator('[data-il-ts-progress]').textContent(), /^Task 1\/3$/);
  assert.match(await page.locator('[data-il-ts-area]').textContent(), / · 20%$/);
  await t.host.locator('.il-immersive__badge[data-il-mesh="authored"]').waitFor({ timeout: 30000 });
  assert.equal(await t.host.getAttribute('data-gltf'), await page.evaluate(sim => window.ILImmersiveSims.get(sim).glb, t.inc.simId));
  assert.equal(await t.host.locator('.il-immersive__cli-step').count(), 0, 'no step list — the task statement is the brief');
  assert.equal(await page.locator('[data-il-ts-ticket]').textContent(), t.inc.ticket);
  await type(t.host, 'solution');
  assert.match(await logText(t.host), /solution is off during the paper/);
  for (const group of t.cmds) for (const c of group) await type(t.host, c);
  assert.match(await page.locator('[data-il-ts-live]').textContent(), /resolved ✓/);
  await t.host.screenshot({ path: path.join(shots, 'immersive-cks-paper-task.png') });
  await page.locator('[data-il-ts-next]').click();
  await page.waitForFunction(id => document.documentElement.getAttribute('data-il-ts-incident') !== id, t.id);
  t = await tsIncident(page);
  seen.push(t);
  await type(t.host, 'hint');
  assert.match(await logText(t.host), /hint \(checkpoint 1\/\d+, half credit\) → /);
  for (const group of t.cmds) for (const c of group) await type(t.host, c);
  await page.locator('[data-il-ts-next]').click();
  await page.waitForFunction(id => document.documentElement.getAttribute('data-il-ts-incident') !== id, t.id);
  t = await tsIncident(page);
  seen.push(t);
  for (const c of t.cmds[0]) await type(t.host, c);
  assert.match(await page.locator('[data-il-ts-next]').textContent(), /finish paper/);
  await page.locator('[data-il-ts-next]').click();
  await page.locator('[data-il-ts-done]:not([hidden])').waitFor({ timeout: 15000 });
  assert.deepEqual(seen.map(x => x.inc.area).sort(), ['microservice', 'runtime', 'supply'], 'quick paper = the three 20% domains');
  const items = page.locator('[data-il-ts-inc]');
  const pcts = await items.evaluateAll(li => li.map(x => +x.getAttribute('data-pct')));
  assert.equal(pcts[0], 100);
  assert.ok(pcts[1] < 100 && pcts[1] >= 50, 'hinted checkpoint is half credit: ' + pcts[1]);
  assert.ok(pcts[2] > 0 && pcts[2] < 50, 'one checkpoint of several: ' + pcts[2]);
  const pct = +(await page.locator('html').getAttribute('data-il-ts-pct'));
  assert.ok(Math.abs(pct - pcts.reduce((a, b) => a + b, 0) / 3) <= 1, 'three equal 20% weights → weighted = mean');
  assert.match(await page.locator('[data-il-ts-summary]').textContent(), /^CKS score: \d+% \(weighted by the CNCF CKS domain weights over the 60% of the blueprint this paper tested; unweighted \d+%\)/);
  assert.match(await page.locator('[data-il-ts-blueprint]').textContent(), /60% of the exam weight was tested \(not on this paper: Cluster Setup, Cluster Hardening, System Hardening\)/);
  assert.equal(await page.locator('html').getAttribute('data-il-ts-weakest'), seen[2].inc.area);
  assert.match(await page.locator('p[data-il-ts-weakest]').textContent(), /^Weakest CKS domain: .+ — \d+%, [\d.]+ of its 20 blueprint points at stake/);
  const href = await page.locator('[data-il-ts-weakest-link]').getAttribute('href');
  const anchorOk = await page.evaluate(async (h) => (await (await fetch('/immersive/')).text()).includes('id="' + h.split('#')[1] + '"'), href);
  assert.ok(anchorOk, 'weakest-domain link lands on a real 3D drill: ' + href);
  assert.match(await page.locator('[data-il-ts-areas] tbody').textContent(), /\(20%\)/);
  assert.match(await page.locator('[data-il-ts-honesty]').textContent(), /not the CNCF CKS/);
  assert.equal(await page.locator('[data-il-ts-remediate]').getAttribute('data-queued'), '2');
  assert.equal(await page.locator('[data-il-ts-remediate] a').getAttribute('href'), '/immersive/review/?track=cks');
  const src = await page.evaluate(() => Object.values(JSON.parse(localStorage.getItem('il.immersiveReview.v1')).cards).filter(c => c.kind === 'cli' && c.src['cks-paper']).length);
  assert.equal(src, 2);
  assert.match(await page.locator('[data-il-ts-history]').textContent(), /^Last CKS paper on this device: \d+% \(CKS-weighted, 60% of the blueprint tested\)/);
  await page.locator('[data-il-ts-done]').screenshot({ path: path.join(shots, 'immersive-cks-paper-results.png') });

  /* The CKS review queue serves only those cards, even with a CKA card due on the same device. */
  await page.evaluate(() => window.ILImmersiveReview.recordCli({ simId: 'node-troubleshoot', taskId: 'runtime-down', step: 1, how: 'solution' }));
  await page.goto(base + '/immersive/review/?track=cks', { waitUntil: 'load' });
  const cksBtn = page.locator('[data-il-review-start-cks]');
  await page.waitForFunction(() => document.querySelector('[data-il-review-start-cks]').getAttribute('data-count') !== null);
  assert.equal(await cksBtn.getAttribute('data-count'), '2');
  assert.equal(await cksBtn.textContent(), 'CKS queue · 2 cards');
  assert.equal(await cksBtn.getAttribute('data-requested'), '1');
  assert.ok(+(await page.locator('[data-il-review-due]').textContent()) >= 3, 'the full queue still counts the CKA card');
  await cksBtn.click();
  await page.locator('[data-il-review-run]:not([hidden])').waitFor();
  assert.equal(await page.locator('html').getAttribute('data-il-review-track'), 'cks');
  const want = new Set(seen.slice(1).map(x => x.inc.taskId));
  await page.waitForFunction(() => /^[a-z-]+:\d+$/.test(document.querySelector('[data-il-review-stage]').getAttribute('data-il-cli-review') || ''), null, { timeout: 30000 });
  const first = await page.locator('[data-il-review-stage]').getAttribute('data-il-cli-review');
  assert.ok(want.has(first.split(':')[0]), 'CKS queue serves a CKS-paper card first: ' + first);
  assert.deepEqual(errors, []);
  await page.close();
  return seen.map(x => x.id).join(' · ') + ' → ' + pcts.join('/') + '% · CKS ' + pct + '% · weakest ' + seen[2].inc.area + ' · CKS queue 2';
});

await check('CKS paper: a 6-task paper covers all six CKS domains; ending at once scores every domain 0 (tested, not passed) and keeps the CKA Troubleshooting page wording intact', async () => {
  const { page, errors } = await open('/immersive/cks/?seed=7');
  await page.evaluate(() => localStorage.clear());
  await page.reload({ waitUntil: 'load' });
  await page.locator('[data-il-ts-start][data-count="6"]').click();
  assert.equal(await page.locator('[data-il-ts-timer]').textContent(), '36:00');
  const areas = await page.evaluate(() => window.ILTroubleshootExamUI.paper().incidents.map(i => i.area));
  assert.equal(new Set(areas).size, 6);
  await tsIncident(page);
  await page.locator('[data-il-ts-end]').click();
  await page.locator('[data-il-ts-done]:not([hidden])').waitFor({ timeout: 10000 });
  assert.equal(await page.locator('[data-il-ts-area-row]').count(), 6);
  assert.match(await page.locator('[data-il-ts-blueprint]').textContent(), /100% of the exam weight was tested — all six domains/);
  assert.equal(await page.locator('html').getAttribute('data-il-ts-finished'), 'fail');
  assert.equal(await page.locator('html').getAttribute('data-il-ts-weakest'), 'microservice', 'all at 0%: a 20% domain wins on points at stake, ties broken by checkpoints lost');
  assert.deepEqual(errors, []);
  await page.close();
  const ts = await open('/immersive/troubleshoot/');
  assert.match(await ts.page.locator('[data-il-ts-history]').textContent(), /^No troubleshooting papers on this device yet\.$/);
  assert.equal(await ts.page.locator('a[href="/immersive/cks/"]').count(), 1);
  await ts.page.close();
  return 'areas ' + [...new Set(areas)].join(',');
});

/* 2026-11-10: seeded CKS paper variants — the shell speaks the paper's names; a drill replay is refused; ?variants=0 replays. */
await check('CKS paper variants: seeded names in ticket + shell + sim panel, variant commands resolve, canonical replay verifies nothing, results show the paper\'s commands; ?variants=0 keeps the drill names', async () => {
  const { page, errors } = await open('/immersive/cks/?seed=1110');
  await page.evaluate(() => localStorage.clear());
  await page.reload({ waitUntil: 'load' });
  assert.equal(await page.locator('[data-il-ts-variants]').isChecked(), true, 'variants on by default');
  await page.locator('[data-il-ts-start][data-count="3"]').click();
  await page.locator('[data-il-ts-run]:not([hidden])').waitFor();
  assert.equal(await page.locator('html').getAttribute('data-il-ts-variants'), '1');
  const t = await tsIncident(page);
  assert.ok(t.inc.variant && t.inc.variant.pairs.length >= 1, 'first task carries a variant');
  assert.equal(await t.host.getAttribute('data-il-ts-variant'), t.inc.variant.label);
  const canonRe = new RegExp('(^|[^A-Za-z0-9_])(' + t.inc.variant.pairs.map(([c]) => c.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')(?![A-Za-z0-9_])');
  const ticket = await page.locator('[data-il-ts-ticket]').textContent();
  assert.equal(canonRe.test(ticket), false, 'ticket speaks the variant: ' + ticket);
  assert.ok(t.inc.variant.pairs.some(([, v]) => ticket.includes(v)));
  await t.host.locator('.il-immersive__badge[data-il-mesh="authored"]').waitFor({ timeout: 30000 });
  /* Drill replay: the canonical commands hit names that do not exist in this paper. */
  for (const group of t.canon) for (const c of group) await type(t.host, c);
  assert.doesNotMatch(await page.locator('[data-il-ts-live]').textContent(), /resolved/);
  const replayed = +(await t.host.getAttribute('data-il-cli-exam-progress')).split('/')[0];
  assert.equal(replayed, 0, 'the drill replay verifies no checkpoint');
  await type(t.host, 'reset');
  /* Variant commands: resolve, and nothing canonical is printed anywhere on the stage. */
  for (const group of t.cmds) for (const c of group) await type(t.host, c);
  assert.match(await page.locator('[data-il-ts-live]').textContent(), /resolved ✓/);
  const log = await logText(t.host);
  const echoed = new Set(t.canon.flat());
  const printed = log.split('\n').filter(ln => ![...echoed].some(c => ln.endsWith(' ' + c)));
  assert.equal(printed.some(ln => canonRe.test(ln)), false, 'no canonical name printed by the shell after the reset');
  const panel = await t.host.locator('.il-immersive__sim-verdict, .il-immersive__sim-btn').allInnerTexts();
  assert.deepEqual(panel.filter(x => canonRe.test(x)), [], 'sim panel speaks the variant');
  await t.host.screenshot({ path: path.join(shots, 'immersive-cks-paper-variant.png') });
  await page.locator('[data-il-ts-next]').click();
  await page.waitForFunction(id => document.documentElement.getAttribute('data-il-ts-incident') !== id, t.id);
  const t3 = await tsIncident(page);
  for (const c of t3.cmds[0]) await type(t3.host, c); /* one checkpoint, then stop: the rest are listed with their commands */
  await page.locator('[data-il-ts-end]').click();
  await page.locator('[data-il-ts-done]:not([hidden])').waitFor({ timeout: 10000 });
  assert.equal(await page.locator('[data-il-ts-variant-note]').first().textContent(), 'Variant (drill name → this paper): ' + t.inc.variant.label);
  const codes = await page.locator('[data-il-ts-inc="' + t3.id + '"] code').allTextContents();
  assert.ok(codes.length > 0, 'missed checkpoints list their commands');
  if (t3.inc.variant) {
    const re3 = new RegExp('(^|[^A-Za-z0-9_])(' + t3.inc.variant.pairs.map(([c]) => c.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')).join('|') + ')(?![A-Za-z0-9_])');
    assert.deepEqual(codes.filter(x => re3.test(x)), [], 'results show the paper\'s commands');
  }
  assert.deepEqual(errors, []);
  await page.close();

  const off = await open('/immersive/cks/?seed=1110&variants=0');
  await off.page.locator('[data-il-ts-start][data-count="3"]').click();
  await off.page.locator('[data-il-ts-run]:not([hidden])').waitFor();
  assert.equal(await off.page.locator('html').getAttribute('data-il-ts-variants'), '0');
  const t2 = await tsIncident(off.page);
  assert.equal(t2.id, t.id, 'same seed, same draw');
  assert.equal(t2.inc.variant, null);
  assert.equal(await off.page.locator('[data-il-ts-ticket]').textContent(), await off.page.evaluate(id => window.ILCksPaper.get(id).ticket, t2.id));
  await t2.host.locator('.il-immersive__badge[data-il-mesh="authored"]').waitFor({ timeout: 30000 });
  for (const group of t2.canon) for (const c of group) await type(t2.host, c);
  assert.match(await off.page.locator('[data-il-ts-live]').textContent(), /resolved ✓/);
  assert.deepEqual(off.errors, []);
  await off.page.close();
  return t.id + ' [' + t.inc.variant.label + '] · replay ' + replayed + '/' + t.cmds.length + ' · variant resolved · variants=0 resolves canonical';
});

/* 2026-11-11: seeded FAULT variants + multi-node — the kube-bench task stages a node01 fault under a re-drawn worker name. */
await check('CKS paper fault variants: seed 1174 stages the node01 kubelet fault under a re-drawn worker name; ssh session prompt follows; canonical-fault replay does not resolve it; results name the fault; ?variants=0 gives the drill fault', async () => {
  const { page, errors } = await open('/immersive/cks/?seed=1174');
  await page.evaluate(() => localStorage.clear());
  await page.reload({ waitUntil: 'load' });
  await page.locator('[data-il-ts-start][data-count="6"]').click();
  await page.locator('[data-il-ts-run]:not([hidden])').waitFor();
  assert.equal(await page.locator('html').getAttribute('data-il-ts-faults'), '1');
  const t = await tsIncident(page);
  assert.equal(t.id, 'cks-bench-kubelet');
  assert.equal(t.inc.fault.id, 'w1-anon-alwaysallow');
  assert.equal(t.inc.taskId, 'worker-kubelet');
  assert.equal(await t.host.getAttribute('data-il-ts-fault'), 'w1-anon-alwaysallow');
  const worker = t.inc.variant.pairs.find(([c]) => c === 'node01')[1];
  const n01 = /(^|[^A-Za-z0-9_])node01(?![A-Za-z0-9_])/;
  const ticket = await page.locator('[data-il-ts-ticket]').textContent();
  assert.ok(ticket.includes('ssh ' + worker) && !n01.test(ticket), 'ticket names the drawn worker: ' + ticket);
  await t.host.locator('.il-immersive__badge[data-il-mesh="authored"]').waitFor({ timeout: 30000 });
  /* Replay of the free-play fault (controlplane kubelet-auth): wrong host, wrong probe — not resolved. */
  const canonFault = await page.evaluate(() => window.ILImmersiveCLI.task('cks-cluster-hardening', 'kubelet-auth').steps.map(s => s.hint));
  for (const c of canonFault) await type(t.host, c);
  const replayed = +(await t.host.getAttribute('data-il-cli-exam-progress')).split('/')[0];
  assert.ok(replayed < t.cmds.length, 'kubelet-auth replay stalls at ' + replayed + '/' + t.cmds.length);
  assert.doesNotMatch(await page.locator('[data-il-ts-live]').textContent(), /resolved/);
  await type(t.host, 'reset');
  /* ssh session on the drawn worker: the prompt follows, node01 does not exist on this paper. */
  await type(t.host, 'ssh node01');
  assert.match(await logText(t.host), /Could not resolve hostname node01/);
  await type(t.host, 'ssh ' + worker);
  assert.equal(await t.host.locator('.il-immersive__cli-prompt').textContent(), 'root@' + worker + ':~#');
  await type(t.host, 'exit');
  assert.equal(await t.host.locator('.il-immersive__cli-prompt').textContent(), 'root@controlplane:~#');
  await type(t.host, 'reset');
  for (const group of t.cmds) for (const c of group) await type(t.host, c);
  assert.match(await page.locator('[data-il-ts-live]').textContent(), /resolved ✓/);
  const log = await logText(t.host);
  assert.equal(n01.test(log), false, 'the shell never prints node01 on a re-drawn paper');
  const panel = await t.host.locator('.il-immersive__sim-verdict, .il-immersive__sim-btn').allInnerTexts();
  assert.deepEqual(panel.filter(x => n01.test(x)), [], 'sim panel speaks the drawn worker name');
  await t.host.screenshot({ path: path.join(shots, 'immersive-cks-paper-fault-node01.png') });
  await page.locator('[data-il-ts-end]').click();
  await page.locator('[data-il-ts-done]:not([hidden])').waitFor({ timeout: 10000 });
  const note = await page.locator('[data-il-ts-fault-note="cks-bench-kubelet"]').textContent();
  assert.ok(note.startsWith('Fault staged on this paper: ' + worker + ' kubelet') && note.endsWith('(a fault variant)'), note);
  assert.deepEqual(errors, []);
  await page.close();

  const off = await open('/immersive/cks/?seed=1174&variants=0');
  await off.page.locator('[data-il-ts-start][data-count="6"]').click();
  await off.page.locator('[data-il-ts-run]:not([hidden])').waitFor();
  const t2 = await tsIncident(off.page);
  assert.equal(t2.id, 'cks-bench-kubelet', 'same seed, same draw');
  assert.equal(t2.inc.fault, null);
  assert.equal(t2.inc.taskId, 'kubelet-auth');
  assert.equal(await t2.host.getAttribute('data-il-ts-fault'), null);
  assert.deepEqual(off.errors, []);
  await off.page.close();
  return t.inc.fault.id + ' on ' + worker + ' · kubelet-auth replay ' + replayed + '/' + t.cmds.length + ' · resolved · variants=0 → kubelet-auth';
});

/* 2026-11-13: kubeconfig contexts on the CKS paper — the task panel names the context, kubectl on another one verifies nothing, the authored scene is dimmed until use-context. */
await check('CKS paper contexts: context line per task, decoy start, wrong-context kubectl verifies nothing and dims the authored scene, use-context lights it and the fix resolves, context carries to the next task, results report the habit; ?contexts=0 off', async () => {
  const { page, errors } = await open('/immersive/cks/?seed=1113');
  await page.evaluate(() => localStorage.clear());
  await page.reload({ waitUntil: 'load' });
  await page.locator('[data-il-ts-start][data-count="3"]').click();
  await page.locator('[data-il-ts-run]:not([hidden])').waitFor();
  assert.equal(await page.locator('html').getAttribute('data-il-ts-kube'), '1');
  const paper = await page.evaluate(() => { const p = window.ILTroubleshootExamUI.paper(); return { contexts: p.contexts, start: p.startContext }; });
  const t = await tsIncident(page, { ctx: false });
  assert.ok(t.inc.context && t.inc.context !== paper.start);
  assert.equal(await page.locator('[data-il-ts-context]').textContent(), 'Context for this task: ' + t.inc.context + ' · kubectl config use-context ' + t.inc.context);
  assert.equal(await page.locator('[data-il-ts-context]').isVisible(), true);
  await t.host.locator('.il-immersive__badge[data-il-mesh="authored"]').waitFor({ timeout: 30000 });
  assert.equal(await t.host.getAttribute('data-il-cli-context'), 'other');
  assert.equal(await t.host.getAttribute('data-il-cli-context-current'), paper.start, 'first task starts on the decoy');
  assert.equal(await t.host.evaluate(el => el._ilImmersive._ctxDimNow()), 1, 'authored scene fully dimmed off-context');
  await t.host.screenshot({ path: path.join(shots, 'immersive-cks-paper-context-off.png') });
  /* The whole fix typed on the decoy: nothing reaches the task's cluster. */
  for (const group of t.cmds) for (const c of group) await type(t.host, c);
  const kubectlSteps = t.cmds.filter(g => g.some(c => /^(sudo )?(kubectl|k) /.test(c))).length;
  assert.ok(kubectlSteps > 0);
  assert.doesNotMatch(await page.locator('[data-il-ts-live]').textContent(), /resolved/);
  assert.ok(+(await t.host.getAttribute('data-il-cli-context-wrong')) >= kubectlSteps);
  assert.match(await logText(t.host), /No resources found in|Error from server \(NotFound\)/);
  await type(t.host, 'kubectl config get-contexts');
  const log = await logText(t.host);
  assert.match(log, new RegExp('\\*\\s+' + paper.start + '\\s+' + paper.start + '\\s+' + paper.start + '-admin'));
  for (const c of paper.contexts) assert.match(log, new RegExp(c.name + '-admin'));
  await type(t.host, 'kubectl config use-context ' + t.inc.context);
  assert.match(await logText(t.host), new RegExp('Switched to context "' + t.inc.context + '"\\.'));
  assert.equal(await t.host.getAttribute('data-il-cli-context'), 'target');
  await t.host.evaluate(el => new Promise(r => { const f = () => (el._ilImmersive._ctxDimNow() === 0 ? r() : requestAnimationFrame(f)); f(); }));
  await type(t.host, 'reset');
  for (const group of t.cmds) for (const c of group) await type(t.host, c);
  assert.match(await page.locator('[data-il-ts-live]').textContent(), /resolved ✓/);
  await t.host.screenshot({ path: path.join(shots, 'immersive-cks-paper-context-on.png') });
  await page.locator('[data-il-ts-next]').click();
  await page.waitForFunction(id => document.documentElement.getAttribute('data-il-ts-incident') !== id, t.id);
  const t2 = await tsIncident(page, { ctx: false });
  assert.notEqual(t2.inc.context, t.inc.context);
  assert.equal(await t2.host.getAttribute('data-il-cli-context-current'), t.inc.context, 'the shell stays where the previous task left it');
  assert.equal(await t2.host.getAttribute('data-il-cli-context'), 'other');
  await type(t2.host, 'kubectl --context ' + t2.inc.context + ' get pods -A');
  assert.equal(await t2.host.getAttribute('data-il-cli-context'), 'other', '--context is one command only');
  await type(t2.host, 'kubectl config use-context ' + t2.inc.context);
  for (const group of t2.cmds) for (const c of group) await type(t2.host, c);
  assert.match(await page.locator('[data-il-ts-live]').textContent(), /resolved ✓/);
  await page.locator('[data-il-ts-end]').click();
  await page.locator('[data-il-ts-done]:not([hidden])').waitFor({ timeout: 10000 });
  const n1 = page.locator('[data-il-ts-context-note="' + t.id + '"]');
  assert.match(await n1.textContent(), new RegExp('^Context ' + t.inc.context + ': your first kubectl command went to ' + paper.start + ' ✗ · \\d+ kubectl commands hit another cluster and verified nothing\\.$'));
  assert.equal(await n1.getAttribute('data-ok'), '0');
  const n2 = page.locator('[data-il-ts-context-note="' + t2.id + '"]');
  assert.match(await n2.textContent(), /switched before your first kubectl command ✓/);
  assert.match(await page.locator('[data-il-ts-contexts]').textContent(), /^Cluster contexts: 1\/2 tasks that used kubectl started on the right cluster; \d+ kubectl commands on 1 task went to another context/);
  const att = await page.evaluate(() => JSON.parse(localStorage.getItem('il.cksPaper.v1')).last);
  assert.ok(att.wrongContext > 0);
  await page.locator('[data-il-ts-done]').screenshot({ path: path.join(shots, 'immersive-cks-paper-context-results.png') });
  assert.deepEqual(errors, []);
  await page.close();

  const off = await open('/immersive/cks/?seed=1113&contexts=0');
  await off.page.locator('[data-il-ts-start][data-count="3"]').click();
  await off.page.locator('[data-il-ts-run]:not([hidden])').waitFor();
  assert.equal(await off.page.locator('html').getAttribute('data-il-ts-kube'), '0');
  const o = await tsIncident(off.page);
  assert.equal(o.id, t.id, 'same seed, same draw');
  assert.equal(o.inc.context, null);
  assert.equal(await off.page.locator('[data-il-ts-context]').isVisible(), false);
  assert.equal(await o.host.getAttribute('data-il-cli-context'), null);
  for (const group of o.cmds) for (const c of group) await type(o.host, c);
  assert.match(await off.page.locator('[data-il-ts-live]').textContent(), /resolved ✓/);
  assert.deepEqual(off.errors, []);
  await off.page.close();
  return t.inc.context + ' (start ' + paper.start + ') · wrong-context replay unresolved · use-context → resolved · carried to ' + t2.inc.context;
});

await browser.close();
server.close();
if (failed) { console.error(failed + ' check(s) failed'); process.exit(1); }
console.log('immersive browser checks OK');
