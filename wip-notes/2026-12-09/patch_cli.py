p='docs/assets/il-immersive-cli.js'
s=open(p).read()
def rep(old,new,cnt=1):
    global s
    assert s.count(old)==cnt,(old[:90],s.count(old))
    s=s.replace(old,new)

# ---------- Kata in sbPack ----------
rep("""  var SB_NOTE = 'Lab box = node01 (labelled sandbox.gvisor.dev/runtime=gvisor; containerd config ' + SB_CFG + ') with an admin kubeconfig and root; node02 has no runsc and more free CPU.""",
"""  var SB_NOTE = 'Lab box = node01 (labelled sandbox.gvisor.dev/runtime=gvisor; containerd config ' + SB_CFG + '; a cloud VM: no /dev/kvm) with an admin kubeconfig and root; node02 has no runsc and more free CPU; node03 is bare metal with /dev/kvm and Kata (kata-deploy labelled it katacontainers.io/kata-runtime=true).""")
rep("""  var SB_REV = { orig: 'payments-api-6c8f9d7b5-k9w2x', gv: 'payments-api-7d5b8c6f4-q4m7z', big: 'payments-api-5b9f7c8d6-r8n2t' };""",
"""  var SB_REV = { orig: 'payments-api-6c8f9d7b5-k9w2x', gv: 'payments-api-7d5b8c6f4-q4m7z', big: 'payments-api-5b9f7c8d6-r8n2t', kata: 'payments-api-58d4f9b7c-w6h3d' };
  /* v1.15.0 (2026-12-09): Kata Containers — RuntimeClass kata-qemu as kata-deploy installs it (handler kata-qemu, overhead, nodeSelector). */
  var SB_KATA_LABEL = 'katacontainers.io/kata-runtime';
  var SB_RC_KATA = ['apiVersion: node.k8s.io/v1', 'kind: RuntimeClass', 'metadata:', '  name: kata-qemu', 'handler: kata-qemu', 'overhead:', '  podFixed:', '    cpu: 250m', '    memory: 160Mi', 'scheduling:', '  nodeSelector:', '    ' + SB_KATA_LABEL + ': "true"'];
  var SB_RC_KATA_BARE = ['apiVersion: node.k8s.io/v1', 'kind: RuntimeClass', 'metadata:', '  name: kata-qemu', 'handler: kata-qemu', 'overhead:', '  podFixed:', '    cpu: 250m', '    memory: 160Mi'];
  function sbDeployKata() { return sbDeploy(false, '600m').map(function (l) { return l === '    spec:' ? '    spec:\\n      runtimeClassName: kata-qemu' : l; }).join('\\n').split('\\n'); }
  var SB_KVM_ERR = 'Failed to create pod sandbox: rpc error: code = Unknown desc = failed to create containerd task: failed to create shim task: Could not access KVM kernel module: No such file or directory: qemu-system-x86_64: failed to initialize kvm: No such file or directory';""")
rep("""  function sbRows(s, m, wide) {
    var rev = s.useRC ? (s.bigReq ? SB_REV.big : SB_REV.gv) : SB_REV.orig, hdr = ['NAME', 'READY', 'STATUS', 'RESTARTS', 'AGE'].concat(wide ? ['IP', 'NODE'] : []);""",
"""  function sbRows(s, m, wide) {
    var rev = s.useKata ? SB_REV.kata : (s.useRC ? (s.bigReq ? SB_REV.big : SB_REV.gv) : SB_REV.orig), hdr = ['NAME', 'READY', 'STATUS', 'RESTARTS', 'AGE'].concat(wide ? ['IP', 'NODE'] : []);
    if (m.phase === 'running-kata') return table([hdr, [rev, '1/1', 'Running', '0', '38s'].concat(wide ? ['10.244.3.9', 'node03'] : [])]);""")
rep("""    if (m.phase === 'sandbox-fail') rows.push([rev, '0/1', 'ContainerCreating', '0', '36s'].concat(wide ? ['<none>', m.node] : []));""",
"""    if (m.phase === 'sandbox-fail' || m.phase === 'kata-no-kvm') rows.push([rev, '0/1', 'ContainerCreating', '0', '36s'].concat(wide ? ['<none>', m.node] : []));""")
rep("""      'payments-api-gvisor-big.yaml': { set: { useRC: true, bigReq: true }, yaml: sbDeploy(true, '800m') }
    },""","""      'payments-api-gvisor-big.yaml': { set: { useRC: true, bigReq: true }, yaml: sbDeploy(true, '800m') },
      'runtimeclass-kata.yaml': { set: { kataRC: true, kataSelector: true }, yaml: SB_RC_KATA },
      'runtimeclass-kata-bare.yaml': { set: { kataRC: true, kataSelector: false }, yaml: SB_RC_KATA_BARE },
      'payments-api-kata.yaml': { set: { useKata: true, useRC: false, bigReq: false }, yaml: sbDeployKata() }
    },""")
rep("""      'kubectl exec -n payments deploy/payments-api -- /lab/kernel-bug-poc'],
    run: function (u, s, d, ctx) {
      var t = u.t, m = d.metrics, head = t[0] || '';
      var fr = null;""","""      'kubectl exec -n payments deploy/payments-api -- /lab/kernel-bug-poc', 'kubectl describe runtimeclass kata-qemu', 'kubectl apply -f payments-api-kata.yaml', 'ls /dev/kvm',
      'kubectl get nodes -L ' + SB_KATA_LABEL, 'kubectl apply -f runtimeclass-kata.yaml'],
    run: function (u, s, d, ctx) {
      var t = u.t, m = d.metrics, head = t[0] || '';
      var fr = null;
      if (head === 'ls' && /^\\/dev\\/kvm$/.test(t[t.length - 1] || '')) return res(["ls: cannot access '/dev/kvm': No such file or directory", '(sim) node01 is a cloud VM without nested virtualization; node03 is the bare-metal node with /dev/kvm'], 2, null, ['no-kvm-node01']);
      if (head === 'kata-runtime' || head === 'kata-ctl') return res(['(sim) not installed on node01 — kata-deploy installed Kata on node03 only (where it can run). On node03, `kata-ctl check` would report the KVM and CPU-virtualization checks.'], 127);""")
# exec handling for kata
rep("""        var c = ea.cmd, answering = m.sandboxed;
        if (c[0] === 'uname' && c[1] === '-r') return res([answering ? '4.4.0' : SB_HOST_KERNEL], 0, null, [answering ? 'uname-gvisor' : 'uname-host']);""",
"""        var c = ea.cmd, answering = m.sandboxed;
        if (s.useKata && !m.kata) return res(['error: unable to upgrade connection: container not found ("api")', '(sim) the Kata pod has no running container (' + m.phase + ')'], 1);
        if (m.kata) {
          if (c[0] === 'uname' && c[1] === '-r') return res(['6.12.28'], 0, null, ['uname-kata']);
          if (c[0] === 'dmesg' && c.length === 1) return res(['[    0.000000] Linux version 6.12.28 (kata) #1 SMP', '[    0.000000] Command line: tsc=reliable no_timer_check rcupdate.rcu_expedited=1 ... agent.log=debug', '[    0.012000] Hypervisor detected: KVM', '[    0.410000] virtio_blk virtio1: [vda] 262144 512-byte logical blocks', '(sim) representative, trimmed: the boot log of the pod\\'s own VM kernel, not node03\\'s'], 0, null, ['dmesg-kata']);
          if (c[0] === '/lab/kernel-bug-poc' && c.length === 1) {
            var kpre = ['[lab-only PoC — simulated, no real exploit code]', '[*] calling the vulnerable syscall path from inside payments-api'];
            if (!s.kernelBug) return res(kpre.concat(['[-] this kernel is patched: not vulnerable']), 1, null, ['poc-run', 'poc-patched']);
            return res(kpre.concat(['[+] kernel reached: root — inside the Kata VM (kernel 6.12.28), not on node03', '[-] node03 is behind the hypervisor: no host namespaces, no kubelet credentials in this VM', 'poc failed to reach the host (exit 1) — contained by the VM boundary (a second, hypervisor bug would be needed)']), 1, null, ['poc-run', 'poc-vm-contained']);
          }
          return res(['sim: this drill models uname -r, dmesg and /lab/kernel-bug-poc inside the pod'], 2);
        }
        if (c[0] === 'uname' && c[1] === '-r') return res([answering ? '4.4.0' : SB_HOST_KERNEL], 0, null, [answering ? 'uname-gvisor' : 'uname-host']);""")
# apply
rep("""        var base = a.name.replace(/\\.yaml$/, '');
        if (/^runtimeclass-/.test(base)) {""","""        var base = a.name.replace(/\\.yaml$/, '');
        if (/^runtimeclass-kata/.test(base)) {
          var ksame = s.kataRC && !!s.kataSelector === a.f.set.kataSelector;
          var kset = { kataRC: true, kataSelector: a.f.set.kataSelector };
          if (s.useKata && !s.kataRC) kset.backoff = true;
          /* the selector is merged at admission: a Kata pod already bound to node01 stays there until it is re-created */
          if (s.useKata && s.kataRC && !s.kataSelector && a.f.set.kataSelector) kset.kataStale = true;
          return res(['runtimeclass.node.k8s.io/kata-qemu ' + (!s.kataRC ? 'created' : (ksame ? 'unchanged' : 'configured'))], 0, kset, ['apply', 'apply-' + base]);
        }
        if (/^runtimeclass-/.test(base)) {""")
rep("""        var same2 = !!s.useRC === a.f.set.useRC && !!s.bigReq === a.f.set.bigReq;
        return res(['deployment.apps/payments-api ' + (same2 ? 'unchanged' : 'configured')], 0, { useRC: a.f.set.useRC, bigReq: a.f.set.bigReq, rolled: true }, ['apply', 'apply-' + base]);""",
"""        var toKata = !!a.f.set.useKata, same2 = !!s.useRC === a.f.set.useRC && !!s.bigReq === a.f.set.bigReq && !!s.useKata === toKata;
        var dset = { useRC: a.f.set.useRC, bigReq: a.f.set.bigReq, useKata: toKata, rolled: true };
        if (!same2) dset.kataStale = false;
        return res(['deployment.apps/payments-api ' + (same2 ? 'unchanged' : 'configured')], 0, dset, ['apply', 'apply-' + base]);""")
rep("""        return res(['deployment.apps/payments-api restarted'], 0, { backoff: false, rolled: true }, ['rollout-restart']);""",
"""        return res(['deployment.apps/payments-api restarted'], 0, { backoff: false, rolled: true, kataStale: false }, ['rollout-restart']);""")
rep("""      if (verb === 'get' && /^(runtimeclass(es)?|rc)$/.test(args[0] || '')) {
        if (!s.rcExists) return res(['No resources found'], 0, null, ['get-rc', 'rc-none']);
        if (args[1] && args[1] !== 'gvisor') return notFound('runtimeclasses.node.k8s.io', args[1]);
        return res(table([['NAME', 'HANDLER', 'AGE'], ['gvisor', 'runsc', '5m']]), 0, null, ['get-rc', 'rc-seen']);
      }
      if (verb === 'describe' && /^(runtimeclass(es)?|rc)$/.test(args[0] || '')) {
        if (!s.rcExists || (args[1] && args[1] !== 'gvisor')) return notFound('runtimeclasses.node.k8s.io', args[1] || 'gvisor');""",
"""      if (verb === 'get' && /^(nodes?|no)$/.test(args[0] || '')) {
        var lc = flag(t, ['-L', '--label-columns']), wantK = lc && String(lc).split(',').indexOf(SB_KATA_LABEL) >= 0;
        var nh = ['NAME', 'STATUS', 'ROLES', 'AGE', 'VERSION'].concat(wantK ? [SB_KATA_LABEL.toUpperCase()] : []);
        var nr = [['controlplane', 'Ready', 'control-plane', '41d', 'v1.34.1'], ['node01', 'Ready', '<none>', '41d', 'v1.34.1'], ['node02', 'Ready', '<none>', '41d', 'v1.34.1'], ['node03', 'Ready', '<none>', '9d', 'v1.34.1']]
          .map(function (r) { return wantK ? r.concat([r[0] === 'node03' ? 'true' : '']) : r; });
        return res(table([nh].concat(nr)), 0, null, ['get-nodes'].concat(wantK ? ['nodes-kata-label'] : []));
      }
      if (verb === 'get' && /^(runtimeclass(es)?|rc)$/.test(args[0] || '')) {
        if (!s.rcExists && !s.kataRC) return res(['No resources found'], 0, null, ['get-rc', 'rc-none']);
        if (args[1] && !((args[1] === 'gvisor' && s.rcExists) || (args[1] === 'kata-qemu' && s.kataRC))) return notFound('runtimeclasses.node.k8s.io', args[1]);
        var rcr = [['NAME', 'HANDLER', 'AGE']];
        if (s.rcExists && (!args[1] || args[1] === 'gvisor')) rcr.push(['gvisor', 'runsc', '5m']);
        if (s.kataRC && (!args[1] || args[1] === 'kata-qemu')) rcr.push(['kata-qemu', 'kata-qemu', '9d']);
        return res(table(rcr), 0, null, ['get-rc'].concat(s.rcExists ? ['rc-seen'] : ['rc-none']));
      }
      if (verb === 'describe' && /^(runtimeclass(es)?|rc)$/.test(args[0] || '') && args[1] === 'kata-qemu') {
        if (!s.kataRC) return notFound('runtimeclasses.node.k8s.io', 'kata-qemu');
        var ko = ['Name:         kata-qemu', 'Labels:       <none>', 'API Version:  node.k8s.io/v1', 'Kind:         RuntimeClass', 'Handler:      kata-qemu', 'Overhead:', '  Pod Fixed:', '    Cpu:     250m', '    Memory:  160Mi'];
        if (s.kataSelector) ko.push('Scheduling:', '  Node Selector:', '    ' + SB_KATA_LABEL + ':  true');
        ko.push('(sim) representative, trimmed' + (s.kataSelector ? '' : ' — no Scheduling stanza: any node may get a Kata pod, including nodes without /dev/kvm'));
        return res(ko, 0, null, ['describe-rc', s.kataSelector ? 'describe-rc-kata' : 'describe-rc-kata-bare']);
      }
      if (verb === 'describe' && /^(runtimeclass(es)?|rc)$/.test(args[0] || '')) {
        if (!s.rcExists || (args[1] && args[1] !== 'gvisor')) return notFound('runtimeclasses.node.k8s.io', args[1] || 'gvisor');""")
rep("""        var evs = ['get-pods', 'pods-' + m.phase.replace('running-', '')];
        if (m.phase === 'running-gvisor') evs.push('pods-sandboxed');""","""        var evs = ['get-pods', 'pods-' + m.phase.replace('running-', '')];
        if (m.phase === 'running-gvisor') evs.push('pods-sandboxed');
        if (m.phase === 'kata-no-kvm' && out !== 'wide') evs.pop();""")
rep("""          'sandbox-fail': '(sim) the new pod is stuck on ' + m.node + '; the old pod keeps serving (maxUnavailable rounds down to 0)',""",
"""          'sandbox-fail': '(sim) the new pod is stuck on ' + m.node + '; the old pod keeps serving (maxUnavailable rounds down to 0)',
          'kata-no-kvm': '(sim) the new Kata pod is stuck on node01; the old pod keeps serving' + (s.kataStale ? ' — the RuntimeClass now has a nodeSelector, but this pod was bound before it existed' : ''),""")
rep("""        var ev = {
          rejected: ['replicaset/' + SB_REV.gv.replace(/-[a-z0-9]+$/, ''), 'Warning  FailedCreate', 'Error creating: pods "' + SB_REV.gv.replace(/-[a-z0-9]+$/, '') + '-" is forbidden: pod rejected: RuntimeClass "gvisor" not found'],
          backoff: ['replicaset/' + SB_REV.gv.replace(/-[a-z0-9]+$/, ''), 'Warning  FailedCreate', 'Error creating: pods "' + SB_REV.gv.replace(/-[a-z0-9]+$/, '') + '-" is forbidden: pod rejected: RuntimeClass "gvisor" not found'],""",
"""        var rsn = (s.useKata ? SB_REV.kata : SB_REV.gv).replace(/-[a-z0-9]+$/, '');
        var ev = {
          rejected: ['replicaset/' + rsn, 'Warning  FailedCreate', 'Error creating: pods "' + rsn + '-" is forbidden: pod rejected: RuntimeClass "' + m.rcName + '" not found'],
          backoff: ['replicaset/' + rsn, 'Warning  FailedCreate', 'Error creating: pods "' + rsn + '-" is forbidden: pod rejected: RuntimeClass "' + m.rcName + '" not found'],
          'kata-no-kvm': ['pod/' + SB_REV.kata, 'Warning  FailedCreatePodSandBox', SB_KVM_ERR],""")
rep("""        var tag = { rejected: 'events-rc-missing', backoff: 'events-rc-missing', 'sandbox-fail': 'events-no-runtime', 'pending-cpu': 'events-pending-cpu' }[m.phase];""",
"""        var tag = { rejected: 'events-rc-missing', backoff: 'events-rc-missing', 'sandbox-fail': 'events-no-runtime', 'pending-cpu': 'events-pending-cpu', 'kata-no-kvm': 'events-no-kvm' }[m.phase];""")
rep("""        var rev = s.useRC ? (s.bigReq ? SB_REV.big : SB_REV.gv) : SB_REV.orig;
        if (m.phase === 'sandbox-fail') return""","""        var rev = s.useRC ? (s.bigReq ? SB_REV.big : SB_REV.gv) : SB_REV.orig;
        if (m.phase === 'kata-no-kvm') return res(['Name:                 ' + SB_REV.kata, 'Namespace:            payments', 'Node:                 node01/10.0.0.12', 'Status:               Pending', 'Runtime Class Name:   kata-qemu', 'Events:', '  Type     Reason                  Age   From     Message', '  ----     ------                  ----  ----     -------',
          '  Warning  FailedCreatePodSandBox  7s    kubelet  ' + SB_KVM_ERR, '(sim) representative, trimmed — the kubelet keeps retrying; node01 cannot ever start a Kata VM'], 0, null, ['describe', 'describe-no-kvm']);
        if (m.phase === 'running-kata') return res(['Name:                 ' + SB_REV.kata, 'Namespace:            payments', 'Node:                 node03/10.0.0.14', 'Status:               Running', 'Runtime Class Name:   kata-qemu', 'Node-Selectors:       ' + SB_KATA_LABEL + '=true', 'Events:               <none>', '(sim) representative, trimmed'], 0, null, ['describe']);
        if (m.phase === 'sandbox-fail') return""")
# kata task
rep("""          { label: 'Run the PoC again: the Sentry contains it', event: 'poc-contained', hint: 'kubectl exec -n payments deploy/payments-api -- /lab/kernel-bug-poc' }
        ] }
    ]
  };""","""          { label: 'Run the PoC again: the Sentry contains it', event: 'poc-contained', hint: 'kubectl exec -n payments deploy/payments-api -- /lab/kernel-bug-poc' }
        ] },
      { id: 'kata-vm', title: 'Kata Containers: a VM per pod — RuntimeClass kata-qemu, /dev/kvm, and which kernel the pod gets',
        goal: 'payments-api runs on runc and RuntimeClass kata-qemu exists without a scheduling stanza. Move payments-api into a Kata VM: apply the Kata variant, find why the pod never starts on node01, prove node01 has no /dev/kvm and find the node kata-deploy labelled, fix the RuntimeClass, re-create the pod, and prove with uname -r and the lab PoC that the pod has its own kernel behind the hypervisor.',
        setup: { rcExists: true, rcSelector: true, overhead: true, useRC: false, bigReq: false, handlerNode01: true, cfgRunsc: true, kernelBug: true, rolled: true, backoff: false, useKata: false, kataRC: true, kataSelector: false, kataStale: false },
        steps: [
          { label: 'Apply the Deployment that sets runtimeClassName: kata-qemu', event: 'apply-payments-api-kata', hint: 'kubectl apply -f payments-api-kata.yaml' },
          { label: 'See the new pod stuck in ContainerCreating on node01', event: 'pods-kata-no-kvm', hint: 'kubectl get pods -n payments -o wide' },
          { label: 'Read the reason: the Kata shim cannot access the KVM kernel module', event: 'events-no-kvm', hint: 'kubectl get events -n payments' },
          { label: 'Prove node01 has no /dev/kvm', event: 'no-kvm-node01', hint: 'ls /dev/kvm' },
          { label: 'Find the node kata-deploy labelled for Kata', event: 'nodes-kata-label', hint: 'kubectl get nodes -L ' + SB_KATA_LABEL },
          { label: 'Give RuntimeClass kata-qemu its nodeSelector', state: function (s) { return !!(s.kataRC && s.kataSelector); }, hint: 'kubectl apply -f runtimeclass-kata.yaml' },
          { label: 'Re-create the pod (the selector is merged at admission, not into a bound pod)', event: 'rollout-restart', hint: 'kubectl rollout restart deployment payments-api -n payments' },
          { label: 'See the pod Running on node03', event: 'pods-kata', hint: 'kubectl get pods -n payments -o wide' },
          { label: 'Prove the pod has its own VM kernel (not node03\\'s 6.8.0-45-generic, not gVisor\\'s 4.4.0)', event: 'uname-kata', hint: 'kubectl exec -n payments deploy/payments-api -- uname -r' },
          { label: 'Run the PoC: it reaches the VM kernel only', event: 'poc-vm-contained', hint: 'kubectl exec -n payments deploy/payments-api -- /lab/kernel-bug-poc' }
        ] }
    ]
  };

  /* ── pack: CKS Supply Chain Security — image trust: hadolint gate · Sigstore keyless signing · admission by identity (v1.15.0, 2026-12-09 — the seventh CKS pack) ──
   * Drives cks-image-trust on the NEW authored cks-image-trust.glb. The lab box is a release workstation: a checkout of acme/payments-api
   * (Dockerfile, Dockerfile.hardened, ci/release.sh = the release.yml job's script), an admin kubeconfig, cosign and rekor-cli.
   * ./ci/release.sh runs the job here as the GitHub Actions runner would (set -e: hadolint → docker build → push → cosign sign
   * --yes with no key = keyless). hadolint output follows hadolint's tty format and exit codes (DL3007 / DL3020 / DL3002 with
   * their real levels and messages; --failure-threshold, --ignore); cosign keyless output and errors follow cosign 2.x (the
   * identity / issuer requirement, "none of the expected identities matched…"); the policy-controller answers with its webhook
   * denial. All computed from sim state and labelled representative: no real hadolint, Docker, registry, Fulcio, Rekor, OIDC
   * provider or policy-controller, and no network. */
  var IT_IMG = 'registry.example.com/payments/api', IT_TAG = IT_IMG + ':2.4.1', IT_RC = IT_IMG + ':2.5.0-rc1', IT_HOT = IT_IMG + ':2.4.1-hotfix';
  var IT_DIG = { rel: 'sha256:7d3f1a9c5e2b8d40f6a1c3e5b7d9f0a2c4e6b8d1f3a5c7e9b0d2f4a6c8e1b3d5', rc: 'sha256:c81e5a7f3b9d2c4e6f8a0b1d3c5e7f9a2b4d6f8e0c1a3b5d7f9e2c4a6b8d0f17', hot: 'sha256:e40b6c8d2f4a1e3c5b7d9f1a3c5e7b9d0f2a4c6e8b1d3f5a7c9e0b2d4f6a8c95' };
  var IT_RC_ID = 'https://github.com/acme/payments-api/.github/workflows/release.yml@refs/heads/feature-fast-checkout';
  var IT_LOG = { rel: 168230977, rc: 168411502 };
  var IT_CIP = ['apiVersion: policy.sigstore.dev/v1beta1', 'kind: ClusterImagePolicy', 'metadata:', '  name: payments-keyless', 'spec:', '  images:', '  - glob: "registry.example.com/payments/**"', '  authorities:', '  - keyless:', '      url: https://fulcio.sigstore.dev', '      identities:'];
  function itCipYaml(loose) {
    return IT_CIP.concat(loose ? ['      - issuerRegExp: ".*"', '        subjectRegExp: ".*"'] : ['      - issuer: https://token.actions.githubusercontent.com', '        subject: https://github.com/acme/payments-api/.github/workflows/release.yml@refs/heads/main'])
      .concat(['    ctlog:', '      url: https://rekor.sigstore.dev', '# (sim) the policy-controller only validates namespaces labelled policy.sigstore.dev/include=true']);
  }
  function itDeploy(image) { return ['apiVersion: apps/v1', 'kind: Deployment', 'metadata:', '  name: payments-api', '  namespace: payments', 'spec:', '  replicas: 2', '  selector:', '    matchLabels: {app: payments-api}', '  template:', '    metadata:', '      labels: {app: payments-api}', '    spec:', '      containers:', '      - name: api', '        image: ' + image]; }
  function itDockerfile(s) {
    return ['FROM ' + (s.dfLatest ? 'node:latest' : 'node:22.11-bookworm-slim'), 'WORKDIR /app', 'COPY package*.json ./', (s.dfAdd ? 'ADD' : 'COPY') + ' . /app', 'RUN npm ci --omit=dev', 'EXPOSE 8080', 'USER ' + (s.dfRoot ? 'root' : '10001'), 'CMD ["node", "server.js"]'];
  }
  function itParseDockerfile(lines) {
    if (lines.length !== 8) return null;
    var f = /^FROM node:(latest|22\\.11-bookworm-slim)$/.exec(lines[0]), a = /^(ADD|COPY) \\. \\/app$/.exec(lines[3]), us = /^USER (root|10001)$/.exec(lines[6]);
    if (!f || !a || !us) return null;
    var st = { dfLatest: f[1] === 'latest', dfAdd: a[1] === 'ADD', dfRoot: us[1] === 'root' };
    return itDockerfile(st).join('\\n') === lines.join('\\n') ? st : null;
  }
  function itThr(s) { return s.lintErrOnly ? 'error' : (s.lintWarn ? 'warning' : null); }
  function itCi(s) {
    var thr = itThr(s);
    return ['#!/bin/sh', '# release.yml job (GitHub Actions on refs/heads/main, permissions: id-token: write) — run here as ./ci/release.sh', 'set -e', 'IMAGE=' + IT_TAG,
      'hadolint ' + (thr ? '--failure-threshold ' + thr + ' ' : '') + 'Dockerfile', 'docker build -t "$IMAGE" .', 'docker push "$IMAGE"', 'DIGEST=$(docker inspect --format \\'{{index .RepoDigests 0}}\\' "$IMAGE")', 'cosign sign --yes "$DIGEST"', 'echo "released $DIGEST"'];
  }
  function itParseCi(lines) {
    var base = itCi({}), hl = lines.filter(function (l) { return /^hadolint /.test(l); });
    if (lines.length !== base.length || hl.length !== 1) return null;
    var m = /^hadolint (?:--failure-threshold (error|warning) )?Dockerfile$/.exec(hl[0]);
    if (!m) return null;
    var st = { lintErrOnly: m[1] === 'error', lintWarn: m[1] === 'warning' };
    return itCi(st).join('\\n') === lines.join('\\n') ? st : null;
  }
  function itLintLines(f) { return f.map(function (x) { return 'Dockerfile:' + x.line + ' ' + x.code + ' ' + x.level + ': ' + x.msg; }); }
  /** Which artifact a reference names: rel (2.4.1, signed by release.yml on main), rc (signed from a feature branch), hot (unsigned). */
  function itWhich(ref) {
    ref = String(ref || '');
    if (ref === IT_TAG || ref === IT_IMG + '@' + IT_DIG.rel) return 'rel';
    if (ref === IT_RC || ref === IT_IMG + '@' + IT_DIG.rc) return 'rc';
    if (ref === IT_HOT || ref === IT_IMG + '@' + IT_DIG.hot) return 'hot';
    return null;
  }
  var IT_ART = { rel: { signed: true, signedMain: true, id: null, file: 'payments-api-release.yaml' }, rc: { signed: true, signedMain: false, file: 'payments-api-rc.yaml' }, hot: { signed: false, signedMain: false, file: 'payments-api-hotfix.yaml' } };
  /** cosign identity matcher: exact string or a (try-compiled) regular expression. */
  function itMatch(val, exact, re) {
    if (exact !== null && exact !== true) return val === exact;
    if (re !== null && re !== true) { try { return new RegExp(re).test(val); } catch (e) { return null; } }
    return false;
  }
  function itDenial(which, why) {
    var ref = which === 'rel' ? IT_TAG : (which === 'rc' ? IT_RC : IT_HOT);
    return ['Error from server (BadRequest): error when applying patch: admission webhook "policy.sigstore.dev" denied the request: validation failed: failed policy: payments-keyless: spec.template.spec.containers[0].image',
      ref + ' signature keyless validation failed for authority authority-0 for ' + IT_IMG + '@' + IT_DIG[which] + ': ' + why, '(sim) representative policy-controller denial; the running pods keep serving'];
  }
  var itPack = {
    sim: 'cks-image-trust',
    prompt: 'dev@release:~/payments-api$',
    note: 'Release workstation: a checkout of acme/payments-api (Dockerfile · Dockerfile.hardened · ci/release.sh = the release.yml job, run here as ./ci/release.sh), an admin kubeconfig, cosign and rekor-cli. cluster-image-policy.yaml / cluster-image-policy-loose.yaml (Sigstore policy-controller ClusterImagePolicy) · payments-api-release.yaml (2.4.1, keyless-signed by release.yml on main) · payments-api-rc.yaml (2.5.0-rc1, signed from a feature branch) · payments-api-hotfix.yaml (pushed from a laptop, unsigned). hadolint, cosign, Rekor and admission answers are computed by the rules engine — no real hadolint, Docker, registry, Fulcio, Rekor, OIDC provider or policy-controller.',
    files: {
      'cluster-image-policy.yaml': { set: { policy: true, policyLoose: false }, yaml: itCipYaml(false) },
      'cluster-image-policy-loose.yaml': { set: { policy: true, policyLoose: true }, yaml: itCipYaml(true) },
      'payments-api-release.yaml': { art: 'rel', yaml: itDeploy(IT_IMG + '@' + IT_DIG.rel) },
      'payments-api-rc.yaml': { art: 'rc', yaml: itDeploy(IT_RC) },
      'payments-api-hotfix.yaml': { art: 'hot', yaml: itDeploy(IT_HOT) },
      'Dockerfile.hardened': { yaml: itDockerfile({}) }
    },
    examples: ['ls', 'cat Dockerfile', 'hadolint Dockerfile', 'hadolint --failure-threshold error Dockerfile', 'cat ci/release.sh', './ci/release.sh', "sed -i 's/ --failure-threshold error//' ci/release.sh", 'cp Dockerfile.hardened Dockerfile',
      'cosign verify ' + IT_TAG, 'cosign verify --certificate-identity https://github.com/acme/payments-api/.github/workflows/release.yml@refs/heads/main --certificate-oidc-issuer https://token.actions.githubusercontent.com ' + IT_TAG,
      "cosign verify --certificate-identity-regexp '^https://github.com/acme/payments-api/' --certificate-oidc-issuer https://token.actions.githubusercontent.com " + IT_RC, 'rekor-cli search --sha ' + IT_DIG.rel, 'rekor-cli get --log-index ' + IT_LOG.rel,
      'cat cluster-image-policy.yaml', 'kubectl apply -f cluster-image-policy.yaml', 'kubectl get clusterimagepolicy', 'kubectl get ns payments --show-labels', 'kubectl label namespace payments policy.sigstore.dev/include=true',
      'kubectl apply -f payments-api-hotfix.yaml', 'kubectl apply -f payments-api-release.yaml', 'kubectl get deploy payments-api -n payments -o wide'],
    run: function (u, s, d, ctx) {
      var t = u.t, m = d.metrics, head = t[0] || '';
      var fileArg = String(t[t.length - 1] || '').replace(/^(\\.\\/|~\\/payments-api\\/)/, '');
      function body(f) { return f === 'Dockerfile' ? itDockerfile(s) : (f === 'ci/release.sh' ? itCi(s) : (itPack.files[f] ? itPack.files[f].yaml : null)); }
      if (head === 'ls') return res(['Dockerfile  Dockerfile.hardened  ci/  cluster-image-policy.yaml  cluster-image-policy-loose.yaml  payments-api-release.yaml  payments-api-rc.yaml  payments-api-hotfix.yaml'], 0, null, ['ls']);
      if (head === 'cat' || head === 'less' || head === 'head') {
        var b = body(fileArg);
        if (!b) return res([head + ': ' + t[t.length - 1] + ': No such file or directory'], 1);
        if (t.indexOf('-n') > 0) b = b.map(function (l, i) { return ('     ' + (i + 1)).slice(-6) + '\\t' + l; });
        return res(b, 0, null, ['cat', fileArg === 'ci/release.sh' ? 'ci-seen' : 'cat-' + fileArg.replace(/\\.ya?ml$/, '').replace(/[^a-z0-9.-]/gi, '-').toLowerCase()]);
      }
      if (head === 'cp') {
        var src = String(t[1] || '').replace(/^\\.\\//, ''), dst = String(t[2] || '').replace(/^\\.\\//, '');
        if (src !== 'Dockerfile.hardened' || dst !== 'Dockerfile') return res(['sim: this drill models cp Dockerfile.hardened Dockerfile'], 2);
        return res([], 0, { dfLatest: false, dfAdd: false, dfRoot: false }, ['dockerfile-hardened']);
      }
      if (head === 'sed') {
        var file = fileArg;
        if (file !== 'Dockerfile' && file !== 'ci/release.sh') return res(['sim: this drill models sed on Dockerfile and ci/release.sh'], 2);
        var inPlace = t.some(function (a) { return /^-[a-zA-Z]*i/.test(a) || a === '--in-place'; });
        var ex = []; for (var i = 1; i < t.length - 1; i++) { if (t[i] === '-e') { ex.push(t[++i]); continue; } if (t[i].charAt(0) === '-') continue; ex.push(t[i]); }
        var before = body(file), after = before;
        for (var j = 0; j < ex.length && after; j++) after = sbSed(after, ex[j]);
        if (!after) return res(["sed: -e expression #1, char 1: unknown command: `" + String(ex[0] || '').charAt(0) + "'  (sim: this drill models s/a/b/[g], optionally behind a /address/)"], 1);
        if (!inPlace) return res(['(sim) without -i sed prints the edited file to stdout — nothing was written'].concat(after), 0);
        if (after.join('\\n') === before.join('\\n')) return res([], 0, null, ['sed-nochange']);
        var st = file === 'Dockerfile' ? itParseDockerfile(after) : itParseCi(after);
        if (!st) return res(['(sim) refused: that edit leaves ' + file + ' in a shape this drill does not model' + (file === 'Dockerfile' ? ' (FROM node:latest|node:22.11-bookworm-slim, ADD|COPY . /app, USER root|10001)' : ' (the hadolint line with no threshold, --failure-threshold warning or error)')], 1, null, ['sed-bad-edit']);
        return res([], 0, st, [file === 'Dockerfile' ? 'dockerfile-edited' : 'ci-edited']);
      }
      if (head === 'hadolint') {
        var hf = positional(t.slice(1), ['--failure-threshold', '-t', '--ignore', '-f', '--format', '-c', '--config']);
        if (hf[0] !== 'Dockerfile' && hf[0] !== './Dockerfile') return res(['sim: this drill models hadolint [--failure-threshold LEVEL] [--ignore CODE] Dockerfile'], 2);
        var thrF = flag(t, ['--failure-threshold', '-t']), ign = [];
        for (var k = 0; k < t.length; k++) if (t[k] === '--ignore' && t[k + 1]) ign.push(t[k + 1]); else if (/^--ignore=/.test(t[k])) ign.push(t[k].slice(9));
        if (thrF !== null && !/^(error|warning|info|style|ignore|none)$/.test(String(thrF))) return res(['option --failure-threshold: cannot parse value `' + thrF + "'"], 1);
        var L = Sims().itLint(s, thrF === null ? 'info' : (/^(ignore|none)$/.test(thrF) ? 'none' : thrF));
        var shown = L.findings.filter(function (x) { return ign.indexOf(x.code) < 0; });
        var lvl = Sims().itLint({ dfLatest: shown.indexOf(Sims().IT_LINT.latest) >= 0, dfAdd: shown.indexOf(Sims().IT_LINT.add) >= 0, dfRoot: shown.indexOf(Sims().IT_LINT.root) >= 0 }, thrF === null ? 'info' : thrF);
        var hexit = /^(ignore|none)$/.test(String(thrF)) ? 0 : lvl.exit;
        var hev = ['hadolint', shown.length ? 'hadolint-findings' : 'hadolint-clean'].concat(shown.map(function (x) { return 'hadolint-hit-' + x.code; }));
        if (thrF === null && !ign.length && shown.length && hexit) hev.push('hadolint-default-fail');
        if (thrF !== null && shown.length && !hexit) hev.push('hadolint-threshold-pass');
        return res(itLintLines(shown).concat(shown.length ? ['(sim) hadolint tty format; exit ' + hexit + (thrF === null ? ' (default --failure-threshold info: any finding fails)' : ' (--failure-threshold ' + thrF + ')')] : []), hexit, null, hev);
      }
      if (head === './ci/release.sh' || (head === 'sh' && /ci\\/release\\.sh$/.test(t[1] || '')) || head === 'ci/release.sh') {
        var thr = itThr(s), g = Sims().itLint(s, thr || 'info'), o = ['+ IMAGE=' + IT_TAG, '+ hadolint ' + (thr ? '--failure-threshold ' + thr + ' ' : '') + 'Dockerfile'].concat(itLintLines(g.findings));
        if (g.exit) return res(o.concat(['Error: Process completed with exit code 1.', '(sim) set -e stopped the job at the lint gate: nothing was built, pushed or signed']), 1, null, ['ci-run', 'ci-lint-block']);
        o = o.concat(['+ docker build -t ' + IT_TAG + ' .', '(sim) build output trimmed', '+ docker push ' + IT_TAG, '2.4.1: digest: ' + IT_DIG.rel + ' size: 1789',
          '+ cosign sign --yes ' + IT_IMG + '@' + IT_DIG.rel, 'Generating ephemeral keys...', 'Retrieving signed certificate...', 'Successfully verified SCT...', 'tlog entry created with index: ' + IT_LOG.rel, 'Pushing signature to: ' + IT_IMG,
          '+ echo released ' + IT_IMG + '@' + IT_DIG.rel, 'released ' + IT_IMG + '@' + IT_DIG.rel, '(sim) keyless: OIDC token (issuer ' + Sims().IT_ISSUER + ') → Fulcio certificate valid 10 minutes for ' + Sims().IT_RELEASE_ID + ' → Rekor']);
        var cev = ['ci-run', 'ci-released', g.findings.length ? 'ci-released-findings' : 'ci-released-clean'];
        if (s.dfRoot) cev.push('ci-released-root');
        return res(o, 0, null, cev);
      }
      if (head === 'cosign') {
        var cv = t[1] || '';
        if (cv === 'sign') return res(['(sim) releases are signed by the release.yml job (./ci/release.sh), where GitHub Actions provides the OIDC token; this workstation has no ambient OIDC identity and the lab does not open a browser login'], 2);
        if (cv !== 'verify') return res(['sim: this drill models cosign verify (keyless: --certificate-identity[-regexp] --certificate-oidc-issuer[-regexp])'], 2);
        var cpos = positional(t.slice(2), ['--key', '--certificate-identity', '--certificate-identity-regexp', '--certificate-oidc-issuer', '--certificate-oidc-issuer-regexp', '-o', '--output']);
        var ref = cpos[0] || '', which = itWhich(ref);
        if (!ref) return res(['Error: accepts at least 1 arg(s), received 0'], 1);
        var ckey = flag(t, ['--key']);
        if (ckey !== null) return res(['Error: loading public key: open ' + (ckey === true ? '' : ckey) + ': no such file or directory', '(sim) these releases are signed keylessly: there is no key pair to verify against'], 1);
        var cid = flag(t, ['--certificate-identity']), cidr = flag(t, ['--certificate-identity-regexp']), ciss = flag(t, ['--certificate-oidc-issuer']), cissr = flag(t, ['--certificate-oidc-issuer-regexp']);
        if ((cid === null || cid === true) && (cidr === null || cidr === true)) return res(['Error: --certificate-identity or --certificate-identity-regexp is required for verification in keyless mode', 'error during command execution: --certificate-identity or --certificate-identity-regexp is required for verification in keyless mode'], 1, null, ['verify-needs-identity']);
        if ((ciss === null || ciss === true) && (cissr === null || cissr === true)) return res(['Error: --certificate-oidc-issuer or --certificate-oidc-issuer-regexp is required for verification in keyless mode', 'error during command execution: --certificate-oidc-issuer or --certificate-oidc-issuer-regexp is required for verification in keyless mode'], 1, null, ['verify-needs-identity']);
        if (!which) return res(['Error: GET https://' + ref.split('/')[0] + '/v2/: MANIFEST_UNKNOWN (sim: this lab has ' + IT_TAG + ', ' + IT_RC + ' and ' + IT_HOT + ')'], 1);
        var art = IT_ART[which];
        if (!art.signed) return res(['Error: no signatures found', 'error during command execution: no signatures found'], 1, null, ['verify-no-sig']);
        var subj = which === 'rel' ? Sims().IT_RELEASE_ID : IT_RC_ID, iss = Sims().IT_ISSUER;
        var mi = itMatch(subj, cid, cidr), ms = itMatch(iss, ciss, cissr);
        if (mi === null || ms === null) return res(['Error: invalid regular expression (sim: Go RE2 syntax)'], 1);
        var loose = (cidr === '.*' || cidr === '.+') || (cissr === '.*' || cissr === '.+');
        if (!mi || !ms) return res(['Error: no matching signatures: none of the expected identities matched what was in the certificate, got subjects [' + subj + '] with issuer ' + iss, 'error during command execution: no matching signatures: none of the expected identities matched what was in the certificate, got subjects [' + subj + '] with issuer ' + iss], 1, null, ['identity-mismatch']);
        var dg = IT_DIG[which], wref = which === 'rel' ? 'refs/heads/main' : 'refs/heads/feature-fast-checkout';
        var vev = ['cosign-verified'];
        if (which === 'rel' && cid !== null && cid !== true && ciss !== null && ciss !== true) vev.push('keyless-verified');
        if (which === 'rc') vev.push('rc-signer-feature');
        if (loose) vev.push('verify-loose');
        return res(['Verification for ' + ref + ' --', 'The following checks were performed on each of these signatures:', '  - The cosign claims were validated', '  - Existence of the claims in the transparency log was verified offline', '  - The code-signing certificate was verified using trusted certificate authority certificates', '',
          '[{"critical":{"identity":{"docker-reference":"' + IT_IMG + '"},"image":{"docker-manifest-digest":"' + dg + '"},"type":"cosign container image signature"},"optional":{"Issuer":"' + iss + '","Subject":"' + subj + '","githubWorkflowRef":"' + wref + '","githubWorkflowRepository":"acme/payments-api","githubWorkflowTrigger":"push"}}]',
          '(sim) representative: Bundle (Rekor SET, logIndex ' + IT_LOG[which] + ') trimmed' + (loose ? ' — a ".*" pattern accepts any identity: this proves only that SOMEONE signed it' : '')], 0, null, vev);
      }
      if (head === 'rekor-cli') {
        var rv = t[1] || '';
        if (rv === 'search') {
          var sha = String(flag(t, ['--sha']) || '').replace(/^sha256:/, '');
          var hit = Object.keys(IT_LOG).filter(function (w) { return IT_DIG[w].replace(/^sha256:/, '') === sha; })[0];
          if (!sha || sha === 'true') return res(['Error: one of --artifact, --sha, --public-key or --email is required'], 1);
          if (!hit) return res(['no matching entries found'], 0, null, ['rekor-none']);
          return res(['Found matching entries (listed by UUID):', '24296fb24b8ad77a' + (hit === 'rel' ? '0f3c9e2b7d5a1c8e4f6b0d2a9c7e5b3f1d8a6c4e2b0f9d7c5a3e1b8f6d4c2a0e9b7d' : '9a1c3e5b7d9f2a4c6e8b0d1f3a5c7e9b2d4f6a8c0e1b3d5f7a9c0d2e4f6a8b0c1d')], 0, null, ['rekor-search']);
        }
        if (rv === 'get') {
          var li = Number(flag(t, ['--log-index'])), w2 = li === IT_LOG.rel ? 'rel' : (li === IT_LOG.rc ? 'rc' : null);
          if (!w2) return res(['Error: (sim) this lab models --log-index ' + IT_LOG.rel + ' (2.4.1) and ' + IT_LOG.rc + ' (2.5.0-rc1)'], 1);
          return res(['LogID: c0d23d6ad406973f9559f3ba2d1ca01f84147d8ffc5b8445c224f98b9591801d', 'Index: ' + li, 'IntegratedTime: ' + (w2 === 'rel' ? '2026-12-06T14:02:11Z' : '2026-12-08T19:47:03Z'), 'UUID: 24296fb24b8ad77a…', 'Body: {', '  "HashedRekordObj": {', '    "data": {"hash": {"algorithm": "sha256", "value": "' + IT_DIG[w2].replace(/^sha256:/, '') + '"}},',
            '    "signature": {"publicKey": {"content": "(certificate PEM trimmed: SAN ' + (w2 === 'rel' ? Sims().IT_RELEASE_ID : IT_RC_ID) + ', valid 10 minutes from IntegratedTime − a few seconds)"}}', '  }', '}', '(sim) representative: the verifier checks that IntegratedTime falls inside the certificate\\'s 10-minute validity window'], 0, null, ['rekor-entry']);
        }
        return res(['sim: this drill models rekor-cli search --sha DIGEST and rekor-cli get --log-index N'], 2);
      }
      if (head !== 'kubectl') return null;
      var verb = t[1] || '', args = positional(t.slice(2), KUBECTL_VALUED), ns = nsOf(t), outF = flag(t, ['-o', '--output']);
      if (verb === 'apply') {
        var a = applyFile(itPack, t); if (a.err) return a.err;
        if (a.f.set) {
          var same = s.policy && !!s.policyLoose === a.f.set.policyLoose;
          return res(['clusterimagepolicy.policy.sigstore.dev/payments-keyless ' + (!s.policy ? 'created' : (same ? 'unchanged' : 'configured'))], 0, { policy: true, policyLoose: a.f.set.policyLoose }, ['apply', 'apply-' + a.name.replace(/\\.yaml$/, '')]);
        }
        var w = a.f.art, A = IT_ART[w], enforced = s.policy && s.nsInclude;
        if (!a.f.art) return res(['error: error validating "' + a.name + '": not a Kubernetes manifest'], 1);
        if (enforced) {
          var timeOk = true;
          if (!A.signed) return res(itDenial(w, 'no signatures found'), 1, null, ['apply', 'denied', 'denied-unsigned']);
          if (!A.signedMain && !s.policyLoose) return res(itDenial(w, 'no matching signatures: none of the expected identities matched what was in the certificate, got subjects [' + IT_RC_ID + '] with issuer ' + Sims().IT_ISSUER), 1, null, ['apply', 'denied', 'denied-identity']);
          if (!timeOk) return null;
        }
        var cur = !!s.signed === A.signed && !!s.signedMain === A.signedMain;
        var aev = ['apply', 'apply-' + a.name.replace(/\\.yaml$/, '')];
        if (!A.signedMain) aev.push(enforced ? 'admitted-loose' : 'admitted-unenforced');
        else aev.push('admitted-signed');
        return res(['deployment.apps/payments-api ' + (cur ? 'unchanged' : 'configured')].concat(!A.signedMain && !enforced && s.policy ? ['(sim) no webhook call: namespace payments is not opted in to policy.sigstore.dev'] : []), 0, { signed: A.signed, signedMain: A.signedMain }, aev);
      }
      if (verb === 'get' && /^(clusterimagepolic(y|ies)|cip)$/.test(args[0] || '')) {
        if (!s.policy) return res(['No resources found'], 0, null, ['get-cip']);
        return res(table([['NAME', 'AGE'], ['payments-keyless', '3m']]), 0, null, ['get-cip']);
      }
      if (verb === 'get' && /^(ns|namespaces?)$/.test(args[0] || '')) {
        if (args[1] && args[1] !== 'payments') return notFound('namespaces', args[1]);
        var labels = 'kubernetes.io/metadata.name=payments' + (s.nsInclude ? ',policy.sigstore.dev/include=true' : '');
        var showL = hasFlag(t, ['--show-labels']);
        return res(table([['NAME', 'STATUS', 'AGE'].concat(showL ? ['LABELS'] : []), ['payments', 'Active', '41d'].concat(showL ? [labels] : [])]), 0, null, ['get-ns'].concat(showL ? [s.nsInclude ? 'ns-include' : 'ns-no-include'] : []));
      }
      if (verb === 'label' && /^(ns|namespaces?)$/.test(args[0] || '')) {
        if (args[1] !== 'payments') return notFound('namespaces', args[1] || '');
        var lab = args.slice(2).join(' ');
        if (/^policy\\.sigstore\\.dev\\/include=true$/.test(lab)) {
          if (s.nsInclude && !hasFlag(t, ['--overwrite'])) return res(['namespace/payments not labeled'], 0, null, ['ns-labelled']);
          return res(['namespace/payments labeled'], 0, { nsInclude: true }, ['ns-labelled']);
        }
        if (/^policy\\.sigstore\\.dev\\/include-$/.test(lab)) return res(['namespace/payments unlabeled'], 0, { nsInclude: false }, ['ns-unlabelled']);
        return res(['sim: this drill models kubectl label namespace payments policy.sigstore.dev/include=true (or include- to remove it)'], 2);
      }
      if (verb === 'get' && /^(deploy|deployments?)(\\.apps)?$/.test(args[0] || '')) {
        if (ns !== 'payments') return res(['No resources found in ' + (typeof ns === 'string' ? ns : 'default') + ' namespace.'], 0);
        var img = !s.signed ? IT_HOT : (s.signedMain ? IT_IMG + '@' + IT_DIG.rel : IT_RC);
        return res(table([['NAME', 'READY', 'UP-TO-DATE', 'AVAILABLE', 'AGE'].concat(outF === 'wide' ? ['CONTAINERS', 'IMAGES'] : []), ['payments-api', '2/2', '2', '2', '6d'].concat(outF === 'wide' ? ['api', img] : [])]), 0, null, ['get-deploy']);
      }
      return null;
    },
    tasks: [
      { id: 'hadolint-gate', title: 'hadolint as a real CI gate: the threshold that let USER root ship',
        goal: 'The release job lints the Dockerfile with hadolint --failure-threshold error, and the last release still runs as root on node:latest. Lint with the defaults, read the job, watch it ship anyway, make the gate use the default threshold, watch it stop, fix the Dockerfile from Dockerfile.hardened, lint clean, and release through the gated job.',
        setup: { dfLatest: true, dfAdd: false, dfRoot: true, lintGate: true, lintErrOnly: true, lintWarn: false, signed: true, signedMain: true, certExpired: true, inRekor: true, policy: true, policyLoose: false, nsInclude: true },
        steps: [
          { label: 'Lint the Dockerfile with hadolint\\'s defaults: findings and exit 1', event: 'hadolint-default-fail', hint: 'hadolint Dockerfile' },
          { label: 'Read the release job: its hadolint line raises the threshold', event: 'ci-seen', hint: 'cat ci/release.sh' },
          { label: 'Run the job: it passes the warnings and signs a root image', event: 'ci-released-root', hint: './ci/release.sh' },
          { label: 'Make the gate fail on any finding (drop --failure-threshold error)', state: function (s) { return !s.lintErrOnly; }, hint: "sed -i 's/ --failure-threshold error//' ci/release.sh" },
          { label: 'Run the job: it stops at the lint gate before build, push and sign', event: 'ci-lint-block', hint: './ci/release.sh' },
          { label: 'Fix the Dockerfile: pinned base, COPY, USER 10001', state: function (s) { return !s.dfLatest && !s.dfAdd && !s.dfRoot; }, hint: 'cp Dockerfile.hardened Dockerfile' },
          { label: 'Lint clean (exit 0)', event: 'hadolint-clean', hint: 'hadolint Dockerfile' },
          { label: 'Release through the gated job: keyless-signed, clean', event: 'ci-released-clean', hint: './ci/release.sh' }
        ] },
      { id: 'keyless-verify', title: 'Verify a keyless signature: pin the identity and the issuer, and read who signed the release candidate',
        goal: 'registry.example.com/payments/api:2.4.1 was signed keylessly by the release workflow. Show that cosign refuses a keyless verify without an identity, verify it pinned to the exact workflow identity and issuer, find its entry in Rekor, then show that 2.5.0-rc1 fails that identity and find out which identity did sign it.',
        setup: { dfLatest: false, dfAdd: false, dfRoot: false, lintGate: true, lintErrOnly: false, lintWarn: false, signed: true, signedMain: true, certExpired: true, inRekor: true, policy: true, policyLoose: false, nsInclude: true },
        steps: [
          { label: 'Try a keyless verify with no identity: cosign refuses', event: 'verify-needs-identity', hint: 'cosign verify ' + IT_TAG },
          { label: 'Verify 2.4.1 pinned to release.yml on refs/heads/main and the GitHub Actions issuer', event: 'keyless-verified', hint: 'cosign verify --certificate-identity https://github.com/acme/payments-api/.github/workflows/release.yml@refs/heads/main --certificate-oidc-issuer https://token.actions.githubusercontent.com ' + IT_TAG },
          { label: 'Find the signing event in the Rekor transparency log', event: 'rekor-search', hint: 'rekor-cli search --sha ' + IT_DIG.rel },
          { label: 'Verify 2.5.0-rc1 with the same pinned identity: no matching signatures', event: 'identity-mismatch', hint: 'cosign verify --certificate-identity https://github.com/acme/payments-api/.github/workflows/release.yml@refs/heads/main --certificate-oidc-issuer https://token.actions.githubusercontent.com ' + IT_RC },
          { label: 'Read which identity signed 2.5.0-rc1 (a repository-anchored regexp)', event: 'rc-signer-feature', hint: "cosign verify --certificate-identity-regexp '^https://github.com/acme/payments-api/' --certificate-oidc-issuer https://token.actions.githubusercontent.com " + IT_RC }
        ] },
      { id: 'admission-keyless', title: 'Enforce keyless signatures at admission: the policy that checked nothing until the namespace opted in',
        goal: 'Only images signed by release.yml on main may run in namespace payments. Read and apply cluster-image-policy.yaml, see an unsigned hotfix get in anyway and find why, opt the namespace in, prove the unsigned hotfix and the feature-branch release candidate are now denied, and roll back to the signed release.',
        setup: { dfLatest: false, dfAdd: false, dfRoot: false, lintGate: true, lintErrOnly: false, lintWarn: false, signed: true, signedMain: true, certExpired: true, inRekor: true, policy: false, policyLoose: false, nsInclude: false },
        steps: [
          { label: 'Read the ClusterImagePolicy: keyless, exact issuer and subject', event: 'cat-cluster-image-policy', hint: 'cat cluster-image-policy.yaml' },
          { label: 'Apply it', state: function (s) { return !!(s.policy && !s.policyLoose); }, hint: 'kubectl apply -f cluster-image-policy.yaml' },
          { label: 'Deploy the unsigned hotfix: it is admitted anyway', event: 'admitted-unenforced', hint: 'kubectl apply -f payments-api-hotfix.yaml' },
          { label: 'Find why: namespace payments has no policy.sigstore.dev/include label', event: 'ns-no-include', hint: 'kubectl get ns payments --show-labels' },
          { label: 'Opt namespace payments in to the policy-controller', state: function (s) { return !!s.nsInclude; }, hint: 'kubectl label namespace payments policy.sigstore.dev/include=true' },
          { label: 'Deploy the unsigned hotfix again: denied (no signatures found)', event: 'denied-unsigned', hint: 'kubectl apply -f payments-api-hotfix.yaml' },
          { label: 'Deploy the feature-branch release candidate: denied (identity)', event: 'denied-identity', hint: 'kubectl apply -f payments-api-rc.yaml' },
          { label: 'Roll back to the release-signed digest: admitted', event: 'admitted-signed', hint: 'kubectl apply -f payments-api-release.yaml' }
        ] }
    ]
  };""")
rep("""[etcdPack, cpPack, schedPack, hpaPack, awsPack, netpolPack, rbacPack, storagePack, ingressPack, gatewayPack, configPack, nodePack, svcDnsPack, cniPack, meshPack, cksPack, scPack, rtPack, chPack, saPack, sbPack].forEach""",
"""[etcdPack, cpPack, schedPack, hpaPack, awsPack, netpolPack, rbacPack, storagePack, ingressPack, gatewayPack, configPack, nodePack, svcDnsPack, cniPack, meshPack, cksPack, scPack, rtPack, chPack, saPack, sbPack, itPack].forEach""")
open(p,'w').write(s)
print('ok')
