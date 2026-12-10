/**
 * 2026-12-09 Musk-bar pass: CKS track part 7 — Supply Chain Security (20% of the CKS): image trust from Dockerfile to admission.
 * hadolint as a real CI gate (default threshold vs --failure-threshold error), Sigstore keyless signing (OIDC → Fulcio
 * 10-minute certificate → Rekor), keyless cosign verify pinned to identity + issuer, and the Sigstore policy-controller
 * (ClusterImagePolicy keyless identities, namespace opt-in). A NEW authored asset, cks-image-trust.glb (kit-v2 + Blender CLI
 * polish), its rules-engine drill (7 predict checkpoints), a 3-task CLI pack, and the hands-on CKS paper drawing from it.
 * Generic tip/focus/replay/example/solvability coverage for the new pack comes from the loops in immersive-cli.test.js /
 * immersive-cli-packs.test.js (22 packs). Kata Containers (same pass) is tested in immersive-cks-sandbox-runtime.test.js.
 */
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import test from 'node:test';

const require = createRequire(import.meta.url);
const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '../..');
const S = require(path.join(root, 'docs/assets/il-immersive-sims.js'));
const C = require(path.join(root, 'docs/assets/il-immersive-cli.js'));
const E = require(path.join(root, 'docs/assets/il-immersive-exam.js'));
const R = require(path.join(root, 'docs/assets/il-immersive-review.js'));
const K = require(path.join(root, 'docs/assets/il-immersive-cks-paper.js'));
const SIM = 'cks-image-trust';
const TAG = 'registry.example.com/payments/api:2.4.1';
const RC = 'registry.example.com/payments/api:2.5.0-rc1';
const ID = 'https://github.com/acme/payments-api/.github/workflows/release.yml@refs/heads/main';
const ISS = 'https://token.actions.githubusercontent.com';
const VERIFY = (img, id) => 'cosign verify --certificate-identity ' + (id || ID) + ' --certificate-oidc-issuer ' + ISS + ' ' + img;

function session(taskId, extra) {
  const tk = taskId ? C.task(SIM, taskId) : null;
  let state = S.merge(S.merge(S.get(SIM).initial, tk ? tk.setup : {}), extra || {});
  const ctx = C.newCtx(taskId);
  return {
    ctx,
    get state() { return state; },
    run(line) { const r = C.run(SIM, state, line, ctx); if (r.set) state = S.merge(state, r.set); return r; },
    status() { return C.taskStatus(SIM, taskId, state, ctx); },
    verdict() { return S.get(SIM).derive(state).verdict; }
  };
}
function glbJson(rel) {
  const buf = readFileSync(path.join(root, 'docs', rel));
  const jl = buf.readUInt32LE(12);
  return JSON.parse(buf.toString('utf8', 20, 20 + jl).trim());
}

test('NEW asset: cks-image-trust.glb is authored + Blender-polished, the seventh CKS scene; sim-* nodes hidden when healthy', () => {
  const sim = S.get(SIM);
  assert.equal(S.VERSION, '1.14.0');
  assert.equal(sim.cert, 'CKS');
  assert.equal(sim.glb, '/assets/immersive/cks-image-trust.glb');
  assert.ok(!S.list().filter(id => id !== SIM).map(id => S.get(id).glb).includes(sim.glb), 'a new asset, not a re-read of an existing scene');
  const j = glbJson('assets/immersive/cks-image-trust.glb');
  const names = j.nodes.map(n => n.name);
  for (const n of ['git-repo', 'dockerfile', 'df-from', 'df-add', 'df-user', 'hadolint', 'lint-report', 'sim-lint-findings', 'ci-runner', 'ci-lint-gate', 'sim-gate-bypass',
    'oidc-token', 'fulcio-ca', 'cert-short-lived', 'sim-cert-expired', 'rekor-log', 'sim-rekor-proof', 'registry', 'image-artifact', 'signature-seal', 'sim-sig-foreign',
    'kube-apiserver', 'policy-controller', 'cip-card', 'cip-identity', 'sim-identity-loose', 'ns-payments', 'ns-include-label', 'sim-ns-unenforced', 'payments-pod',
    'sim-root-user', 'sim-admitted-bad', 'sim-denied', 'edge-api-webhook', 'edge-webhook-rekor']) assert.ok(names.includes(n), n);
  assert.ok(names.some(n => /_LOD1$/.test(n)), 'Blender CLI polish ran (LOD1 decimate duplicates present)');
  const k = j.nodes.find(n => n.name === 'fulcio-ca');
  assert.equal(k.extras.il.topic, SIM, 'pedagogy extras survive polish');
  assert.equal(k.extras.il.domain, 'supply-chain-security');
  assert.equal(j.nodes.find(n => n.name === 'sim-admitted-bad').extras.simOnly, true);
  const base = sim.derive(sim.initial);
  assert.equal(base.verdict, 'healthy');
  for (const n of ['sim-lint-findings', 'sim-gate-bypass', 'sim-root-user', 'sim-admitted-bad', 'sim-identity-loose', 'sim-ns-unenforced', 'sim-sig-foreign']) assert.equal(S.styleFor(n, base.rules).hide, true, n);
  const at = set => sim.derive(S.merge(sim.initial, set)).rules;
  assert.equal(S.styleFor('sim-lint-findings', at({ dfRoot: true })).hide, false);
  assert.equal(S.styleFor('sim-gate-bypass', at({ dfRoot: true, lintErrOnly: true })).hide, false);
  assert.equal(S.styleFor('sim-ns-unenforced', at({ nsInclude: false })).hide, false);
  assert.equal(S.styleFor('sim-identity-loose', at({ policyLoose: true })).hide, false);
});

test('rules engine: hadolint thresholds, keyless verification, Rekor time, policy-controller identities and namespace opt-in', () => {
  const sim = S.get(SIM);
  const at = set => S.cksTrustDecide(S.merge(sim.initial, set));
  const v = set => sim.derive(S.merge(sim.initial, set)).verdict;
  /* hadolint: DL3007 / DL3002 are warnings, DL3020 an error; the default failure threshold is info (any finding fails) */
  const bad = { dfLatest: true, dfAdd: true, dfRoot: true };
  assert.deepEqual(S.itLint(bad).findings.map(f => f.code + ':' + f.level), ['DL3007:warning', 'DL3020:error', 'DL3002:warning']);
  assert.equal(S.itLint(bad).exit, 1);
  assert.equal(S.itLint({ dfLatest: true, dfRoot: true }).exit, 1, 'warnings fail at the default threshold');
  assert.equal(S.itLint({ dfLatest: true, dfRoot: true }, 'error').exit, 0, '--failure-threshold error passes warnings');
  assert.equal(S.itLint({ dfAdd: true }, 'error').exit, 1, 'an error-level rule still fails');
  assert.deepEqual(S.itLint({}), { findings: [], exit: 0 });
  /* CI gate */
  assert.equal(at({ dfRoot: true }).ciBlocks, true);
  assert.deepEqual([at({ dfRoot: true, lintErrOnly: true }).ciBlocks, at({ dfRoot: true, lintErrOnly: true }).shipsRoot], [false, true], 'the raised threshold ships a root image');
  assert.equal(v({ dfRoot: true, lintErrOnly: true }), 'degraded');
  /* keyless: the 10-minute certificate expired long ago; Rekor's integrated time is what makes it verifiable */
  assert.equal(at({ certExpired: true }).sigValid, true);
  assert.equal(at({ certExpired: true, inRekor: false }).sigValid, false, 'no transparency-log proof of signing time: expired cert fails');
  /* admission */
  assert.equal(at({ signed: false }).denied, true);
  assert.equal(at({ signedMain: false }).identityOk, false, 'a feature-branch workflow is a different identity');
  assert.equal(at({ signedMain: false, policyLoose: true }).badAdmitted, true, 'a wildcard identity admits it');
  assert.equal(at({ signed: false, nsInclude: false }).enforced, false);
  assert.equal(at({ signed: false, nsInclude: false }).badAdmitted, true, 'opt-in webhook: an unlabelled namespace is not checked');
  assert.equal(v({ signed: false, nsInclude: false }), 'exposed');
  assert.equal(S.verdictTone(v({ signed: false, nsInclude: false })), 'bad');
  assert.equal(v({}), 'healthy');
  const pre = sim.scenarios.filter(sc => sc.predict);
  assert.equal(pre.length, 7);
  assert.deepEqual(pre.map(x => x.id), ['hadolint-default', 'threshold-error', 'keyless-sign', 'verify-no-identity', 'loose-identity', 'ns-not-included', 'expired-cert']);
  assert.equal(new Set(pre.map(sc => sc.predict.answer)).size, 3, 'keyed answers spread across positions 0-2');
  for (const sc of pre) {
    assert.ok(sc.predict.why.length > 200, sc.id + ' explains the mechanism');
    assert.equal(sc.predict.options.length, 3);
  }
  assert.ok(sim.scenarios.some(sc => sc.id === 'heal' && !sc.predict));
  assert.equal(sim.toggles.length, 9);
});

test('hadolint-gate: default lint fails → the job raises the threshold → root image ships → gate fixed → job stops → hardened Dockerfile → clean release; 8/8', () => {
  const s = session('hadolint-gate');
  assert.equal(C.pack(SIM).prompt, 'dev@release:~/payments-api$');
  assert.equal(s.verdict(), 'degraded');
  const l = s.run('hadolint Dockerfile');
  assert.equal(l.exit, 1);
  assert.match(l.out.join('\n'), /Dockerfile:1 DL3007 warning: Using latest is prone to errors[\s\S]*Dockerfile:7 DL3002 warning: Last USER should not be root/);
  assert.equal(s.run('hadolint --failure-threshold error Dockerfile').exit, 0, 'warnings pass the raised threshold');
  assert.equal(s.run('hadolint --ignore DL3002 Dockerfile').exit, 1, 'ignoring one rule still leaves DL3007');
  assert.match(s.run('cat ci/release.sh').out.join('\n'), /hadolint --failure-threshold error Dockerfile[\s\S]*cosign sign --yes "\$DIGEST"/);
  const r1 = s.run('./ci/release.sh');
  assert.equal(r1.exit, 0);
  assert.match(r1.out.join('\n'), /tlog entry created with index: 168230977/);
  assert.match(r1.out.join('\n'), /Fulcio certificate valid 10 minutes for https:\/\/github\.com\/acme\/payments-api\/\.github\/workflows\/release\.yml@refs\/heads\/main/);
  assert.equal(s.run("sed -i 's/ --failure-threshold error//' ci/release.sh").exit, 0);
  assert.equal(s.state.lintErrOnly, false);
  const r2 = s.run('./ci/release.sh');
  assert.equal(r2.exit, 1);
  assert.match(r2.out.join('\n'), /set -e stopped the job at the lint gate: nothing was built, pushed or signed/);
  assert.doesNotMatch(r2.out.join('\n'), /docker push/);
  s.run('cp Dockerfile.hardened Dockerfile');
  assert.deepEqual([s.state.dfLatest, s.state.dfAdd, s.state.dfRoot], [false, false, false]);
  assert.match(s.run('cat Dockerfile').out.join('\n'), /USER 10001/);
  assert.equal(s.run('hadolint Dockerfile').exit, 0);
  assert.equal(s.run('./ci/release.sh').exit, 0);
  assert.equal(s.status().total, 8);
  assert.equal(s.status().done, true);
  assert.equal(s.verdict(), 'healthy');
});

test('keyless-verify: no identity → refused; pinned identity + issuer → verified; Rekor entry; the RC was signed from a feature branch; 5/5', () => {
  const s = session('keyless-verify');
  const n = s.run('cosign verify ' + TAG);
  assert.equal(n.exit, 1);
  assert.match(n.out[0], /--certificate-identity or --certificate-identity-regexp is required for verification in keyless mode/);
  assert.match(s.run('cosign verify --key cosign.pub ' + TAG).out.join('\n'), /signed keylessly: there is no key pair/);
  const ok = s.run(VERIFY(TAG));
  assert.equal(ok.exit, 0);
  assert.match(ok.out.join('\n'), /Existence of the claims in the transparency log was verified offline/);
  assert.equal(s.run('cosign verify --certificate-identity ' + ID + ' ' + TAG).exit, 1, 'the issuer must be pinned too');
  const rk = s.run('rekor-cli search --sha sha256:7d3f1a9c5e2b8d40f6a1c3e5b7d9f0a2c4e6b8d1f3a5c7e9b0d2f4a6c8e1b3d5');
  assert.equal(rk.exit, 0);
  assert.match(rk.out[0], /Found matching entries/);
  const mm = s.run(VERIFY(RC));
  assert.equal(mm.exit, 1);
  assert.match(mm.out[0], /none of the expected identities matched what was in the certificate, got subjects \[https:\/\/github\.com\/acme\/payments-api\/\.github\/workflows\/release\.yml@refs\/heads\/feature-fast-checkout\]/);
  const rx = s.run("cosign verify --certificate-identity-regexp '^https://github.com/acme/payments-api/' --certificate-oidc-issuer " + ISS + ' ' + RC);
  assert.equal(rx.exit, 0, 'an anchored regexp shows who signed it — and why a loose policy would admit it');
  assert.equal(s.status().total, 5);
  assert.equal(s.status().done, true);
});

test('admission-keyless: policy applied but namespace not opted in → hotfix admitted → label → unsigned and wrong-identity denied → signed release admitted; 8/8', () => {
  const s = session('admission-keyless');
  assert.match(s.run('cat cluster-image-policy.yaml').out.join('\n'), /kind: ClusterImagePolicy[\s\S]*issuer: https:\/\/token\.actions\.githubusercontent\.com[\s\S]*subject: https:\/\/github\.com\/acme\/payments-api\/\.github\/workflows\/release\.yml@refs\/heads\/main/);
  assert.equal(s.run('kubectl apply -f cluster-image-policy.yaml').out[0], 'clusterimagepolicy.policy.sigstore.dev/payments-keyless created');
  const h1 = s.run('kubectl apply -f payments-api-hotfix.yaml');
  assert.equal(h1.exit, 0);
  assert.match(h1.out.join('\n'), /no webhook call: namespace payments is not opted in/);
  assert.equal(s.verdict(), 'exposed', 'an unsigned image is running');
  assert.doesNotMatch(s.run('kubectl get ns payments --show-labels').out.join('\n'), /policy\.sigstore\.dev\/include/);
  assert.equal(s.run('kubectl label namespace payments policy.sigstore.dev/include=true').out[0], 'namespace/payments labeled');
  const h2 = s.run('kubectl apply -f payments-api-hotfix.yaml');
  assert.equal(h2.exit, 1);
  assert.match(h2.out.join('\n'), /admission webhook "policy\.sigstore\.dev" denied the request/);
  const rc = s.run('kubectl apply -f payments-api-rc.yaml');
  assert.equal(rc.exit, 1);
  assert.match(rc.out.join('\n'), /2\.5\.0-rc1/);
  assert.equal(s.run('kubectl apply -f payments-api-release.yaml').exit, 0);
  assert.equal(s.status().total, 8);
  assert.equal(s.status().done, true);
  assert.equal(s.verdict(), 'healthy');
});

test('honesty: unmodelled forms never invent output; help says simulated', () => {
  const s = session();
  assert.equal(s.run('docker ps').exit, 127);
  assert.equal(s.run('rekor-cli get --uuid nope').exit, 1);
  assert.equal(s.run('kubectl apply -f nothing.yaml').exit, 1);
  const help = s.run('help').out.join('\n');
  assert.match(help, /Simulated shell/);
  assert.match(help, /no hosted lab fleet/);
  assert.match(C.pack(SIM).note, /hadolint/);
});

test('CKS predict paper: the 7 checkpoints count for Supply Chain Security; gap link stays on cks-supply-chain; pool 59', () => {
  assert.equal(E.VERSION, '1.9.0');
  const sc = E.CKS_BLUEPRINT.find(b => b.domain === 'Supply Chain Security');
  assert.equal(sc.sims[0], 'cks-supply-chain');
  assert.ok(sc.sims.includes(SIM));
  for (const x of S.get(SIM).scenarios.filter(y => y.predict)) assert.equal(E.cksDomain(SIM, x.id), 'Supply Chain Security', x.id);
  assert.ok(E.CKS_SIMS.includes(SIM));
  assert.equal(E.pool(S, 'CKS').filter(it => it.simId === SIM).length, 7);
  assert.equal(E.pool(S, 'CKS').length, 59);
  assert.ok(!E.pool(S).some(it => it.simId === SIM), 'the CKA paper never draws a CKS checkpoint');
  for (const seed of [1, 7, 42, 2026]) {
    const ex = E.buildExam(S, { track: 'CKS', seed });
    assert.equal(new Set(ex.items.map(i => i.domain)).size, 6);
    assert.match(ex.honesty, /Kata, hadolint and keyless cosign/);
  }
});

test('review + hands-on paper: honest CKS label; 4 new typed tasks with command-free tickets that vary names and stay solvable', () => {
  assert.equal(R.VERSION, '1.4.1');
  const cards = R.cliCheckpoints(C, S).filter(c => c.simId === SIM);
  assert.equal(cards.length, 21, '8 + 5 + 8 steps');
  assert.ok(cards.every(c => c.domain === 'CKS · Supply chain (image trust: hadolint, keyless signing)'));
  assert.equal(K.VERSION, '1.4.0');
  assert.match(K.HONESTY, /hadolint/);
  assert.equal(K.ANCHOR[SIM], SIM);
  const b = K.bank(C);
  const mine = b.filter(x => ['cks-kata-vm', 'cks-hadolint-gate', 'cks-keyless-verify', 'cks-keyless-admission'].includes(x.id));
  assert.deepEqual(mine.map(x => x.area + ':' + x.simId + '/' + x.taskId).sort(), ['microservice:cks-sandbox-runtime/kata-vm', 'supply:cks-image-trust/admission-keyless', 'supply:cks-image-trust/hadolint-gate', 'supply:cks-image-trust/keyless-verify']);
  for (const x of mine) {
    const tk = C.task(x.simId, x.taskId);
    for (const st of tk.steps) {
      for (const cmd of st.hint.split(/\s{2}then\s{2}/)) assert.ok(!x.ticket.includes(cmd), x.id + ' ticket leaks ' + cmd);
      assert.ok(!x.ticket.includes(st.label), x.id + ' ticket leaks a step label');
    }
  }
  /* drawn by seeded papers; 100% solvability with varied names over 40 seeds is the generic loop in immersive-cks-paper-variants.test.js */
  let seen = 0;
  for (let seed = 1; seed <= 40; seed++) {
    const p = K.buildPaper(C, { seed, count: 12, now: 0 });
    for (const inc of p.incidents.filter(i => mine.some(m => m.id === i.id))) seen++;
  }
  assert.ok(seen > 0, 'the new tasks are drawn');
});

test('wiring: /immersive/ host, exam lobby + CKS page copy, curriculum rows, manifest (new scene, cks_coverage, pack, honest notes)', () => {
  const html = readFileSync(path.join(root, 'docs/immersive/index.html'), 'utf8');
  assert.match(html, /id="cks-image-trust"/);
  assert.match(html, /data-il-sim="cks-image-trust"\s*\n\s*data-gltf="\/assets\/immersive\/cks-image-trust\.glb"/);
  assert.match(html, /no real hadolint, registry, Fulcio, Rekor, OIDC provider or policy-controller/);
  const exam = readFileSync(path.join(root, 'docs/immersive/exam/index.html'), 'utf8');
  assert.match(exam, /image-trust \(added 2026-12-09/);
  const cks = readFileSync(path.join(root, 'docs/immersive/cks/index.html'), 'utf8');
  assert.match(cks, /hadolint/);
  for (const f of ['labs.json', 'mirror.json']) {
    const j = JSON.parse(readFileSync(path.join(root, 'docs/curriculum-os', f), 'utf8'));
    const row = (j.items || j.labs).find(l => l.id === 'lab-sim-cks-image-trust');
    assert.ok(row, f);
    assert.equal(row.gltf, S.get(SIM).glb);
    assert.equal(row.immersive.sim, SIM);
    assert.equal(row.immersive.mode, '3d-first');
    assert.equal(row.publishStatus, 'published');
    assert.match(row.summary, /no live cluster, real hadolint, registry, Fulcio, Rekor, OIDC provider or policy-controller/);
  }
  const m = JSON.parse(readFileSync(path.join(root, 'docs/assets/scenes/manifest.json'), 'utf8'));
  const sc = m.scenes.find(x => x.sim === SIM);
  assert.deepEqual([sc.gltf, sc.cert, sc.polish, sc.polishedOn], [S.get(SIM).glb, 'CKS', 'blender-cli', '2026-12-09']);
  assert.ok(m.sims.list.includes(SIM));
  assert.ok(!m.cka_coverage.interactive.includes(SIM), 'not counted as CKA coverage');
  assert.ok(m.cks_coverage.spatial.includes(SIM) && m.cks_coverage.interactive.includes(SIM));
  assert.match(m.cks_coverage.covered['Supply Chain Security'], /hadolint[\s\S]*Sigstore keyless signing[\s\S]*policy-controller/);
  assert.equal(m.cks_coverage.hostedFleet, false);
  assert.equal(m.cks_coverage.liveUnrealHost, false);
  assert.equal(m.sims.runtime_version, S.VERSION);
  assert.equal(m.sims.exam.version, E.VERSION);
  assert.equal(m.sims.review.version, R.VERSION);
  assert.equal(m.sims.cli.version, C.VERSION);
  assert.equal(m.cks_paper.version, K.VERSION);
  assert.deepEqual(m.sims.cli.packs.find(p => p.sim === SIM).tasks, ['hadolint-gate', 'keyless-verify', 'admission-keyless']);
  assert.match(m.sims.cli.imageTrustNote, /22 packs \/ 73 tasks \/ 414 steps/);
  assert.match(m.sims.cli.imageTrustNote, /no real hadolint, registry, Fulcio, Rekor, OIDC provider, policy-controller, KVM or Kata/);
});

test('voice: "hado lint", "co sign" and "rekor cli" normalise to the real words', () => {
  assert.match(C.fromSpeech('hado lint dockerfile', SIM).line, /^hadolint dockerfile$/i);
  assert.match(C.fromSpeech('rekor cli search', SIM).line, /^rekor-cli search$/);
  assert.match(C.fromSpeech('co sign verify', SIM).line, /^cosign verify$/);
});
