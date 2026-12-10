p='docs/assets/il-immersive-sims.js'
s=open(p).read()
def rep(old,new):
    global s
    assert s.count(old)==1,(old[:70],s.count(old))
    s=s.replace(old,new)
SIM = r"""
  /* ── CKS: Supply Chain Security — image trust: hadolint → keyless signing (Sigstore) → admission by identity — v1.14.0 (2026-12-09) ──
   * Scene contract (cks-image-trust.glb, authored 2026-12-09 — the seventh CKS asset): git-repo / dockerfile with df-from, df-add,
   * df-user; hadolint → lint-report (+ sim-lint-findings); ci-runner with ci-lint-gate (+ sim-gate-bypass) and oidc-token;
   * fulcio-ca → cert-short-lived (+ sim-cert-expired); rekor-log (+ sim-rekor-proof); registry with image-artifact and
   * signature-seal (+ sim-sig-foreign); kube-apiserver → policy-controller with cip-card / cip-identity (+ sim-identity-loose);
   * ns-payments with ns-include-label (+ sim-ns-unenforced); payments-pod (+ sim-root-user, sim-admitted-bad, sim-denied).
   * Rules follow hadolint, cosign and the Sigstore policy-controller: hadolint prints `Dockerfile:LINE CODE level: message` and
   * exits 1 when any finding is at or above --failure-threshold (default info, so any finding fails); --failure-threshold error
   * lets warnings such as DL3002 (last USER root) and DL3007 (:latest) through. `cosign sign` with no --key in a CI job with an
   * OIDC token is keyless: Fulcio issues a certificate valid for 10 minutes binding an ephemeral key to the workflow identity
   * (SAN = workflow ref, issuer https://token.actions.githubusercontent.com) and the signing event goes to Rekor. Verification
   * needs an identity (--certificate-identity[-regexp]) and an issuer (--certificate-oidc-issuer[-regexp]), because Fulcio
   * certifies anyone who has an OIDC account; an expired certificate still verifies when Rekor's integrated time falls inside
   * its validity window, and fails without a log entry. The policy-controller webhook only validates namespaces labelled
   * policy.sigstore.dev/include=true, and a ClusterImagePolicy with subjectRegExp ".*" trusts every identity. */
  var IT_RELEASE_ID = 'https://github.com/acme/payments-api/.github/workflows/release.yml@refs/heads/main';
  var IT_ISSUER = 'https://token.actions.githubusercontent.com';
  var IT_LINT = {
    latest: { line: 1, code: 'DL3007', level: 'warning', msg: 'Using latest is prone to errors if the image will ever update. Pin the version explicitly to a release tag' },
    add: { line: 4, code: 'DL3020', level: 'error', msg: 'Use COPY instead of ADD for files and folders' },
    root: { line: 7, code: 'DL3002', level: 'warning', msg: 'Last USER should not be root' }
  };
  var IT_LEVEL = { error: 3, warning: 2, info: 1, style: 0 };
  /** hadolint over the Dockerfile state: findings and the exit code at a failure threshold (default 'info'). */
  function itLint(s, threshold) {
    var f = [];
    if (s.dfLatest) f.push(IT_LINT.latest);
    if (s.dfAdd) f.push(IT_LINT.add);
    if (s.dfRoot) f.push(IT_LINT.root);
    var t = IT_LEVEL[threshold || 'info'];
    if (t == null) t = 1;
    return { findings: f, exit: f.some(function (x) { return IT_LEVEL[x.level] >= t; }) ? 1 : 0 };
  }
  function cksTrustDecide(s) {
    var lint = itLint(s, 'info'), gateLint = itLint(s, s.lintErrOnly ? 'error' : 'info');
    var ciBlocks = !!s.lintGate && gateLint.exit !== 0;
    var shipsRoot = !!s.dfRoot && !ciBlocks;
    var timeOk = !s.certExpired || !!s.inRekor;
    var sigValid = !!s.signed && timeOk;
    var identityOk = sigValid && !!s.signedMain;
    var enforced = !!s.policy && !!s.nsInclude;
    var admitted = !enforced || (sigValid && (!!s.signedMain || !!s.policyLoose));
    var badAdmitted = admitted && !identityOk;
    var gaps = [];
    if (lint.findings.length && !ciBlocks) gaps.push('hadolint findings shipped (' + lint.findings.map(function (x) { return x.code; }).join(', ') + ')');
    if (ciBlocks) gaps.push('CI job stopped at the lint gate: nothing was signed or pushed');
    if (shipsRoot) gaps.push('the released image runs as root (DL3002)');
    if (s.signed && !s.signedMain) gaps.push('signature identity is not ' + IT_RELEASE_ID);
    if (!s.signed) gaps.push('image has no signature');
    if (s.signed && !timeOk) gaps.push('certificate expired and no Rekor entry proves when it signed');
    if (!s.policy) gaps.push('no ClusterImagePolicy: admission checks nothing');
    if (s.policy && !s.nsInclude) gaps.push('namespace payments lacks policy.sigstore.dev/include=true: the webhook skips it');
    if (s.policy && s.policyLoose) gaps.push('ClusterImagePolicy trusts any identity (subjectRegExp ".*")');
    return { lint: lint, gateLint: gateLint, ciBlocks: ciBlocks, shipsRoot: shipsRoot, timeOk: timeOk, sigValid: sigValid, identityOk: identityOk,
      enforced: enforced, admitted: admitted, badAdmitted: badAdmitted, denied: !admitted, gaps: gaps,
      podStatus: !admitted ? 'denied by policy.sigstore.dev (old pods keep serving)' : (badAdmitted ? 'Running an image that is not signed by the release workflow' : 'Running the release-signed digest') };
  }
  function itMix(p) { var b = { dfLatest: false, dfAdd: false, dfRoot: false, lintGate: true, lintErrOnly: false, signed: true, signedMain: true, certExpired: true, inRekor: true, policy: true, policyLoose: false, nsInclude: true }; for (var k in p) b[k] = p[k]; return b; }
  var cksImageTrust = {
    id: 'cks-image-trust',
    title: 'CKS drill: image trust — hadolint as a CI gate, Sigstore keyless signing (OIDC → Fulcio → Rekor), and verifying the signer\'s identity at admission',
    cert: 'CKS',
    glb: '/assets/immersive/cks-image-trust.glb',
    initial: itMix({}),
    toggles: [
      { id: 'dfRoot', label: 'Dockerfile last USER', on: 'root (DL3002)', off: '10001' },
      { id: 'dfLatest', label: 'Dockerfile FROM', on: 'node:latest (DL3007)', off: 'node:22.11-bookworm-slim' },
      { id: 'lintErrOnly', label: 'CI hadolint --failure-threshold', on: 'error (warnings pass)', off: 'default (info: any finding fails)' },
      { id: 'signed', label: 'image signature (keyless)', on: 'signed', off: 'unsigned' },
      { id: 'signedMain', label: 'signer identity', on: 'release.yml @ refs/heads/main', off: 'another workflow identity' },
      { id: 'inRekor', label: 'Rekor transparency-log entry', on: 'logged', off: 'none (--tlog-upload=false)' },
      { id: 'policy', label: 'ClusterImagePolicy payments-keyless', on: 'applied', off: 'missing' },
      { id: 'policyLoose', label: 'policy identity', on: 'subjectRegExp ".*" (any)', off: 'exact issuer + subject' },
      { id: 'nsInclude', label: 'namespace label policy.sigstore.dev/include', on: 'true', off: 'unset' }
    ],
    scenarios: [
      { id: 'hadolint-default', label: 'hadolint, default threshold', set: itMix({ dfLatest: true, dfAdd: true, dfRoot: true, lintGate: false }),
        predict: { q: 'The Dockerfile starts FROM node:latest, copies the app with ADD and ends with USER root. You run hadolint Dockerfile with no flags. What does it print and with which exit code?',
          options: ['Only DL3020 (the ADD is an error); warnings are hidden unless you pass --verbose; exit 1',
            'Three findings, one per line as Dockerfile:LINE CODE level: message — DL3007 warning (:latest), DL3020 error (ADD → COPY), DL3002 warning (last USER should not be root) — and exit 1, because the default --failure-threshold is info, so any finding fails',
            'Three findings and exit 0: hadolint is advisory unless you pass --strict'],
          answer: 1, why: 'hadolint parses the Dockerfile into an AST, runs its DL rules (and ShellCheck on RUN lines) and prints every finding with its line, rule code and severity. Its exit code is non-zero when any finding is at or above --failure-threshold, which defaults to info, so a bare hadolint fails on a single warning. That makes it a usable CI gate out of the box. The levels matter when a team loosens the gate: --failure-threshold error would pass this Dockerfile once the ADD is fixed, root user and all.' } },
      { id: 'threshold-error', label: '--failure-threshold error', set: itMix({ dfLatest: true, dfRoot: true, lintErrOnly: true }),
        predict: { q: 'CI runs hadolint --failure-threshold error Dockerfile under set -e. The ADD was fixed, but FROM node:latest and the final USER root are still there. What happens to the release?',
          options: ['The job stops: hadolint always fails on DL3002 because running as root is a security finding',
            'The job passes. DL3007 and DL3002 are warnings, below the error threshold, so hadolint prints them and exits 0; the image is built, signed and pushed, and it runs as root on a mutable base tag. A lint gate is only as strict as its threshold — pair it with runAsNonRoot at admission',
            'The job passes, but cosign refuses to sign an image whose Dockerfile has warnings'],
          answer: 1, why: 'Severity thresholds are where linting gates quietly stop gating. hadolint classifies DL3002 (last USER root) and DL3007 (:latest) as warnings, and --failure-threshold error only fails on errors. Teams raise the threshold to silence noise and lose the findings that matter. Prefer the default threshold plus targeted ignores (--ignore DLxxxx, or a # hadolint ignore=DLxxxx comment on the line before) for the rules you have consciously accepted. Signing is unrelated: cosign signs whatever digest it is given. A signature proves who built an image, not that it is safe.' } },
      { id: 'keyless-sign', label: 'What keyless signing does', set: itMix({}),
        predict: { q: 'In the GitHub Actions release job (permissions: id-token: write), the step is cosign sign --yes registry.example.com/payments/api@sha256:… with no --key. What happens?',
          options: ['cosign fails: signing needs a key pair from cosign generate-key-pair',
            'cosign signs with a key stored in the GitHub repository secrets',
            'cosign requests the job\'s OIDC token, generates an ephemeral key pair, and Fulcio issues a code-signing certificate valid for 10 minutes that binds the public key to the workflow identity (SAN https://github.com/acme/payments-api/.github/workflows/release.yml@refs/heads/main, issuer https://token.actions.githubusercontent.com). The signature and certificate are pushed next to the image and the signing event is recorded in the Rekor transparency log; the private key is thrown away'],
          answer: 2, why: 'Keyless signing replaces a long-lived private key with an identity. There is nothing to store in a secret, rotate or leak: the key lives for one signature, the certificate for 10 minutes, and what you trust later is the identity that Fulcio certified, backed by the public Rekor log. The trade-off moves to verification: because the identity is the only thing that distinguishes your signature from anyone else\'s, every verifier must pin the identity and the issuer.' } },
      { id: 'verify-no-identity', label: 'cosign verify without an identity', set: itMix({}),
        predict: { q: 'You run cosign verify registry.example.com/payments/api@sha256:… with no --key and no other flags against the keyless-signed release. What does cosign do?',
          options: ['Refuses: --certificate-identity or --certificate-identity-regexp is required for verification in keyless mode, and so is --certificate-oidc-issuer (or its -regexp). Fulcio certifies anyone with a GitHub, Google or Microsoft account, so "has a valid Sigstore signature" proves nothing until you say whose signature you expect',
            'Succeeds and prints the signer, since every Fulcio certificate is trusted',
            'Downloads the public key from Rekor and verifies with it'],
          answer: 0, why: 'Since cosign 2.0 a keyless verify requires both an identity and an issuer. The certificate chain only proves that Fulcio issued the certificate to someone who proved control of an OIDC identity; what makes it your release is the specific subject (here the release workflow on refs/heads/main) from the specific issuer. Pin both exactly where you can; when you must use -regexp, anchor it (^…$) to your organisation, repository, workflow and ref.' } },
      { id: 'loose-identity', label: 'Policy trusts any identity', set: itMix({ policyLoose: true, signedMain: false }),
        predict: { q: 'The ClusterImagePolicy for registry.example.com/payments/** has a keyless authority with issuerRegExp ".*" and subjectRegExp ".*". An attacker who can push to the registry signs their image keylessly from a workflow in their own GitHub repository, then deploys it to payments (namespace opted in). What does admission do?',
          options: ['Denies it: the certificate was not issued to acme',
            'Admits it. The signature and certificate are genuine — Fulcio certified the attacker\'s workflow, and Rekor logged it — and the policy accepts any subject from any issuer. Pin the issuer (https://token.actions.githubusercontent.com) and the exact subject of the release workflow on refs/heads/main',
            'Admits it with a warning that the identity is unusual'],
          answer: 1, why: 'A keyless policy with wildcard identities is equivalent to "any signature from anyone", and anyone can get a signature for free. The policy-controller (and Kyverno\'s keyless attestors, which take subject and issuer the same way) can only be as strict as the identities you list. Use exact values; if you need a pattern, anchor it to your repository and the protected branch, because a feature branch of your own repository is another identity too.' } },
      { id: 'ns-not-included', label: 'Namespace not opted in', set: itMix({ nsInclude: false, signed: false, signedMain: false }),
        predict: { q: 'The ClusterImagePolicy payments-keyless is correct and applied, the policy-controller pods are Running, and someone deploys an unsigned image to namespace payments. The namespace has no policy.sigstore.dev/include label. What happens?',
          options: ['Admitted. The policy-controller webhook only validates namespaces labelled policy.sigstore.dev/include=true, so this namespace is never checked; kubectl label namespace payments policy.sigstore.dev/include=true turns enforcement on for new pods (existing pods are not re-checked)',
            'Denied: a ClusterImagePolicy is cluster-scoped, so it applies everywhere',
            'Denied, but only after the pod has started'],
          answer: 0, why: 'The Sigstore policy-controller is opt-in per namespace: its webhook configuration selects namespaces carrying policy.sigstore.dev/include: "true". A perfect policy over an unlabelled namespace is a policy over nothing. Admission webhooks also only see new requests, so already-running pods keep running until they are replaced. Kyverno selects resources through each policy\'s match block instead, so the equivalent mistake there is a match that misses the namespace or kind.' } },
      { id: 'expired-cert', label: 'Certificate expired days ago', set: itMix({ certExpired: true }),
        predict: { q: 'The release was signed keylessly three days ago; its Fulcio certificate expired 10 minutes after signing. Today the policy-controller verifies the same digest. What happens?',
          options: ['Verification fails: the certificate expired, so the image must be re-signed',
            'Verification passes because cosign ignores certificate expiry in keyless mode',
            'Verification passes. The Rekor entry carries an integrated time signed by the log, and the verifier checks that this moment falls inside the certificate\'s 10-minute validity window — the certificate only had to be valid when it signed. Without a transparency-log entry (or an RFC 3161 timestamp) the same expired certificate would fail'],
          answer: 2, why: 'Short-lived certificates avoid revocation: a stolen ephemeral key is useless minutes later. What keeps old signatures verifiable is trusted time. Rekor records when the signature was made, and the verifier checks the log entry\'s inclusion proof and that the integrated time lies within NotBefore/NotAfter. That is why skipping the log (--tlog-upload=false) breaks keyless verification once the certificate expires, and why the log is also an audit trail: you can search it for every signature ever made with your identity.' } },
      { id: 'heal', label: 'Reset', set: itMix({}) }
    ],
    derive: function (s) {
      var d = cksTrustDecide(s), rules = [];
      var ok = { tint: 'ok', glow: 0.3 }, off = { tint: 'muted', glow: 0.08 };
      rules.push(rule('^df-from$', s.dfLatest ? { tint: 'warn', glow: 0.5 } : ok));
      rules.push(rule('^df-add$', s.dfAdd ? { tint: 'deny', glow: 0.5 } : ok));
      rules.push(rule('^df-user$', s.dfRoot ? { tint: 'warn', glow: 0.55 } : ok));
      rules.push(rule('^(git-repo|dockerfile|ci-runner|registry|ns-payments)$', { tint: 'muted', glow: 0.1 }));
      rules.push(rule('^(hadolint|kube-apiserver|fulcio-ca)$', { tint: 'gold', glow: 0.3 }));
      rules.push(rule('^lint-report$', d.lint.findings.length ? { tint: 'warn', glow: 0.4 } : ok));
      rules.push(rule('^sim-lint-findings$', d.lint.findings.length ? { show: true, tint: d.ciBlocks ? 'warn' : 'deny', glow: 0.7, pulse: !d.ciBlocks } : { hide: true }));
      rules.push(rule('^ci-lint-gate$', !s.lintGate ? { tint: 'muted', glow: 0.05 } : (d.ciBlocks ? { tint: 'deny', glow: 0.6 } : (s.lintErrOnly ? { tint: 'warn', glow: 0.4 } : { tint: 'ok', glow: 0.45 }))));
      rules.push(rule('^sim-gate-bypass$', s.lintGate && s.lintErrOnly && !d.ciBlocks && d.lint.findings.length ? { show: true, tint: 'deny', glow: 0.8, pulse: true } : { hide: true }));
      rules.push(rule('^oidc-token$', s.signed ? { tint: 'gold', glow: 0.45 } : off));
      rules.push(rule('^cert-short-lived$', s.signed ? (s.signedMain ? { tint: 'ok', glow: 0.4 } : { tint: 'warn', glow: 0.5 }) : off));
      rules.push(rule('^sim-cert-expired$', s.signed && s.certExpired ? { show: true, tint: d.timeOk ? 'gold' : 'deny', glow: 0.5, pulse: !d.timeOk } : { hide: true }));
      rules.push(rule('^rekor-log$', s.inRekor ? { tint: 'ok', glow: 0.4 } : { tint: 'warn', glow: 0.4 }));
      rules.push(rule('^sim-rekor-proof$', s.signed && s.inRekor ? { show: true, tint: 'ok', glow: 0.6 } : { hide: true }));
      rules.push(rule('^image-artifact$', d.badAdmitted ? { tint: 'deny', glow: 0.5 } : ok));
      rules.push(rule('^signature-seal$', !s.signed ? { tint: 'muted', glow: 0.05 } : (d.identityOk ? { tint: 'ok', glow: 0.55 } : { tint: 'warn', glow: 0.55 })));
      rules.push(rule('^sim-sig-foreign$', s.signed && !s.signedMain ? { show: true, tint: 'deny', glow: 0.7, pulse: true } : { hide: true }));
      rules.push(rule('^policy-controller$', d.enforced ? { tint: 'ok', glow: 0.45 } : { tint: 'warn', glow: 0.35 }));
      rules.push(rule('^cip-card$', s.policy ? { tint: 'gold', glow: 0.35 } : { tint: 'deny', glow: 0.4 }));
      rules.push(rule('^cip-identity$', !s.policy ? off : (s.policyLoose ? { tint: 'deny', glow: 0.6 } : ok)));
      rules.push(rule('^sim-identity-loose$', s.policy && s.policyLoose ? { show: true, tint: 'deny', glow: 0.8, pulse: true } : { hide: true }));
      rules.push(rule('^ns-include-label$', s.nsInclude ? ok : { tint: 'warn', glow: 0.55 }));
      rules.push(rule('^sim-ns-unenforced$', s.policy && !s.nsInclude ? { show: true, tint: 'deny', glow: 0.8, pulse: true } : { hide: true }));
      rules.push(rule('^payments-pod$', d.badAdmitted ? { tint: 'deny', glow: 0.6 } : (d.denied ? { tint: 'muted', glow: 0.15 } : { tint: 'ok', glow: 0.4 })));
      rules.push(rule('^sim-root-user$', d.shipsRoot ? { show: true, tint: 'warn', glow: 0.7, pulse: true } : { hide: true }));
      rules.push(rule('^sim-admitted-bad$', d.badAdmitted ? { show: true, tint: 'deny', glow: 0.85, pulse: true } : { hide: true }));
      rules.push(rule('^sim-denied$', d.denied ? { show: true, tint: 'ok', glow: 0.7 } : { hide: true }));
      rules.push(rule('^edge-ci-(fulcio|rekor)$', s.signed ? { tint: 'ok', glow: 0.4 } : off));
      rules.push(rule('^edge-ci-registry$', d.ciBlocks ? { tint: 'deny', glow: 0.4 } : { tint: 'ok', glow: 0.35 }));
      rules.push(rule('^(edge-repo-lint|edge-lint-gate)$', { tint: 'gold', glow: 0.25 }));
      rules.push(rule('^(edge-api-webhook|edge-webhook-registry|edge-webhook-rekor)$', d.enforced ? { tint: 'ok', glow: 0.4 } : off));
      var verdict = d.badAdmitted ? 'exposed' : (d.gaps.length ? 'degraded' : 'healthy');
      var cap = [];
      cap.push('hadolint: ' + (d.lint.findings.length ? d.lint.findings.map(function (x) { return x.code + ' ' + x.level; }).join(', ') : 'clean') + (s.lintGate ? ' · CI ' + (d.ciBlocks ? 'stopped' : 'passed') + (s.lintErrOnly ? ' (--failure-threshold error)' : '') : ''));
      cap.push('signature: ' + (!s.signed ? 'none' : (s.signedMain ? 'keyless, release.yml @ refs/heads/main' : 'keyless, another identity')) + (s.signed && s.certExpired ? (s.inRekor ? ' · cert expired, Rekor time inside its window' : ' · cert expired, no Rekor entry') : ''));
      cap.push('admission: ' + (!s.policy ? 'no ClusterImagePolicy' : (!s.nsInclude ? 'payments not opted in (policy.sigstore.dev/include unset)' : (s.policyLoose ? 'policy trusts any identity' : 'pinned issuer + subject'))));
      cap.push('pod: ' + d.podStatus);
      if (d.shipsRoot) cap.push('image runs as root');
      return { verdict: verdict, metrics: d, caption: cap.join(' · '), rules: rules };
    }
  };
"""
rep("""
  var SIMS = { 'etcd-quorum': etcd,""", SIM + """
  var SIMS = { 'etcd-quorum': etcd,""")
rep("""'cks-sandbox-runtime': cksSandboxRuntime };""","""'cks-sandbox-runtime': cksSandboxRuntime, 'cks-image-trust': cksImageTrust };""")
rep("""    cksSandboxDecide: cksSandboxDecide,
""","""    cksSandboxDecide: cksSandboxDecide,
    cksTrustDecide: cksTrustDecide,
    itLint: itLint,
    IT_LINT: IT_LINT,
    IT_RELEASE_ID: IT_RELEASE_ID,
    IT_ISSUER: IT_ISSUER,
""")
rep("""    VERSION: '1.13.0',""","""    VERSION: '1.14.0',""")
rep(""" * IL Immersive Sims v1.13.0 (2026-11-11; v1.12.0""",""" * IL Immersive Sims v1.14.0 (2026-12-09; v1.13.0 2026-11-11; v1.12.0""")
rep(""" * controlplane report pad turns warn while node01 still fails). Same honest scope: no live cluster, no real kubelet.
 *""",""" * controlplane report pad turns warn while node01 still fails). Same honest scope: no live cluster, no real kubelet.
 *
 * v1.14.0 (2026-12-09): the seventh CKS drill, cks-image-trust (Supply Chain Security: Dockerfile linting with hadolint,
 * Sigstore keyless signing and verifying the signer's identity at admission), on a NEW authored asset cks-image-trust.glb
 * (kit-v2 + Blender CLI polish): hadolint's default threshold fails on any finding, --failure-threshold error lets the root
 * user through, keyless signing (OIDC → Fulcio 10-minute certificate → Rekor), cosign verify refuses without an identity and an
 * issuer, a wildcard identity admits an attacker's genuine signature, the policy-controller skips namespaces without
 * policy.sigstore.dev/include=true, and an expired certificate still verifies through Rekor's integrated time. Plus Kata
 * Containers on cks-sandbox-runtime (re-authored, Blender-polished node03 bay): RuntimeClass kata-qemu needs /dev/kvm (a pod
 * on node01 fails FailedCreatePodSandBox until the selector is set and the pod re-created), and a kernel exploit inside a Kata
 * pod reaches only the VM's own kernel. Same honest scope: no live cluster, real hadolint, cosign, Fulcio, Rekor, KVM or Kata.
 *""")
open(p,'w').write(s)
