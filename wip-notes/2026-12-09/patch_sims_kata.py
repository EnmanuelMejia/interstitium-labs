import re,sys
p='docs/assets/il-immersive-sims.js'
s=open(p).read()
def rep(old,new,count=1):
    global s
    assert s.count(old)==count, (old[:80], s.count(old))
    s=s.replace(old,new)

rep("""  var SB_FREE = 1000, SB_OVERHEAD = 250;
  function cksSandboxDecide(s) {
    var req = s.bigReq ? 800 : 600, ovh = s.overhead ? SB_OVERHEAD : 0;
    var phase, node = 'node01';
    if (!s.useRC) phase = 'running-runc';
    else if (!s.rcExists) { phase = 'rejected'; node = null; }""",
"""  var SB_FREE = 1000, SB_OVERHEAD = 250, SB_KATA_KERNEL = '6.12.28', SB_KATA_OVERHEAD = 250;
  /* v1.14.0 (2026-12-09): Kata Containers. RuntimeClass kata-qemu (handler kata-qemu, the name kata-deploy installs) puts each pod
   * in its own lightweight VM (QEMU + KVM) with its own Linux kernel. It needs hardware virtualization on the node (/dev/kvm: bare
   * metal or nested virt), which node01 (a cloud VM) lacks and node03 (bare metal, labelled katacontainers.io/kata-runtime=true by
   * kata-deploy) has. Without scheduling.nodeSelector the pod can land on node01, where the shim cannot start the VM (QEMU: Could
   * not access KVM kernel module). The selector is merged at admission, so a pod already bound to node01 stays there until it is
   * re-created (kataStale → kubectl rollout restart). A host-kernel bug exploited from inside reaches the VM's own kernel, not
   * node03's: escaping needs a second bug in the hypervisor (KVM / QEMU / virtio). */
  function cksSandboxDecide(s) {
    var req = s.bigReq ? 800 : 600, ovh = s.overhead ? SB_OVERHEAD : 0;
    var phase, node = 'node01', rcName = s.useKata ? 'kata-qemu' : 'gvisor';
    if (s.useKata) {
      if (!s.kataRC) { phase = 'rejected'; node = null; }
      else if (s.backoff) { phase = 'backoff'; node = null; }
      else if (!s.kataSelector || s.kataStale) phase = 'kata-no-kvm';
      else { phase = 'running-kata'; node = 'node03'; ovh = SB_KATA_OVERHEAD; }
    }
    else if (!s.useRC) phase = 'running-runc';
    else if (!s.rcExists) { phase = 'rejected'; node = null; }""")
rep("""    var sandboxed = phase === 'running-gvisor', runc = phase === 'running-runc';
    var escape = !!s.kernelBug && runc, contained = !!s.kernelBug && sandboxed;
    var gaps = [];
    if (runc) gaps.push('shared host kernel (runc)');
    if (phase === 'rejected') gaps.push('RuntimeClass "gvisor" not found');""",
"""    var sandboxed = phase === 'running-gvisor', runc = phase === 'running-runc', kata = phase === 'running-kata';
    var escape = !!s.kernelBug && runc, contained = !!s.kernelBug && sandboxed, vmContained = !!s.kernelBug && kata;
    var gaps = [];
    if (runc) gaps.push('shared host kernel (runc)');
    if (phase === 'rejected') gaps.push('RuntimeClass "' + rcName + '" not found');
    if (phase === 'kata-no-kvm') gaps.push('FailedCreatePodSandBox on node01: Kata needs hardware virtualization (/dev/kvm) and node01 has none' + (s.kataSelector ? ' (the pod was bound before the nodeSelector existed: re-create it)' : ''));""")
rep("""      'running-gvisor': 'Running (gVisor · runsc on node01)',
      'backoff': 'no new pod yet: the ReplicaSet controller is backing off after FailedCreate (old pods keep serving; kubectl rollout restart retries now)',
      'rejected': 'no new pod: ReplicaSet FailedCreate (pod rejected: RuntimeClass "gvisor" not found); old pods keep serving',""",
"""      'running-gvisor': 'Running (gVisor · runsc on node01)',
      'running-kata': 'Running (Kata · a VM with its own kernel on node03)',
      'kata-no-kvm': 'ContainerCreating on node01 (FailedCreatePodSandBox: the Kata shim cannot start the VM — no /dev/kvm)',
      'backoff': 'no new pod yet: the ReplicaSet controller is backing off after FailedCreate (old pods keep serving; kubectl rollout restart retries now)',
      'rejected': 'no new pod: ReplicaSet FailedCreate (pod rejected: RuntimeClass "' + rcName + '" not found); old pods keep serving',""")
rep("""    return { phase: phase, node: node, req: req, overheadCpu: ovh, total: req + ovh, free: SB_FREE, sandboxed: sandboxed, runc: runc, escape: escape, contained: contained,
      gaps: gaps, podStatus: status, kernel: sandboxed ? '4.4.0' : '6.8.0-45-generic' };
  }
  function sbMix(p) { var b = { rcExists: true, handlerNode01: true, cfgRunsc: true, rcSelector: true, useRC: true, overhead: true, bigReq: false, kernelBug: false, rolled: true, backoff: false }; for (var k in p) b[k] = p[k]; return b; }""",
"""    return { phase: phase, node: node, req: req, overheadCpu: ovh, total: req + ovh, free: SB_FREE, sandboxed: sandboxed, runc: runc, escape: escape, contained: contained,
      kata: kata, vmContained: vmContained, rcName: rcName,
      gaps: gaps, podStatus: status, kernel: sandboxed ? '4.4.0' : (kata ? SB_KATA_KERNEL : '6.8.0-45-generic') };
  }
  function sbMix(p) { var b = { rcExists: true, handlerNode01: true, cfgRunsc: true, rcSelector: true, useRC: true, overhead: true, bigReq: false, kernelBug: false, rolled: true, backoff: false, useKata: false, kataRC: true, kataSelector: true, kataStale: false }; for (var k in p) b[k] = p[k]; return b; }""")
rep("""      { id: 'kernelBug', label: 'host-kernel bug reachable by a syscall (lab PoC)', on: 'present', off: 'patched' }
    ],""","""      { id: 'kernelBug', label: 'host-kernel bug reachable by a syscall (lab PoC)', on: 'present', off: 'patched' },
      { id: 'useKata', label: 'Deployment runtimeClassName kata-qemu (Kata, overrides the line above)', on: 'kata-qemu', off: 'unset' },
      { id: 'kataSelector', label: 'RuntimeClass kata-qemu scheduling.nodeSelector', on: 'katacontainers.io/kata-runtime=true', off: 'unset' }
    ],""")
# scenarios before heal (in sandbox sim only: find the sandbox heal)
old="""      { id: 'heal', label: 'Reset', set: sbMix({}) }"""
new="""      { id: 'kata-no-kvm', label: 'Kata on a node without /dev/kvm', set: sbMix({ useKata: true, kataSelector: false }),
        predict: { q: 'RuntimeClass kata-qemu (handler kata-qemu, installed by kata-deploy) has no scheduling.nodeSelector. node01 is a cloud VM without nested virtualization; only node03 (bare metal) exposes /dev/kvm, and kata-deploy labelled it katacontainers.io/kata-runtime=true. The new payments-api pod lands on node01. What happens?',
          options: ['Kata notices there is no KVM and runs the pod in a software-emulated VM, only slower',
            'The pod sits in ContainerCreating on node01. Events: FailedCreatePodSandBox — the Kata shim cannot start the VM (QEMU: Could not access KVM kernel module: No such file or directory). Kata needs hardware virtualization; put the nodeSelector katacontainers.io/kata-runtime: "true" on the RuntimeClass and re-create the pod, because the selector is merged at admission and a pod already bound to node01 stays there',
            'The scheduler filters out nodes without /dev/kvm, so the pod goes to node03 on its own'],
          answer: 1, why: 'Kata Containers runs every pod inside its own lightweight VM, so the node must offer hardware virtualization: /dev/kvm on bare metal, or nested virtualization on a cloud VM. Nothing in the control plane checks that, exactly like runsc: the scheduler places the pod by labels, taints and resources only, and the failure appears on the node as FailedCreatePodSandBox. kata-deploy labels the nodes it installed (katacontainers.io/kata-runtime=true) and ships RuntimeClasses that select them; a hand-written RuntimeClass must do the same. The RuntimeClass admission plugin merges the selector when the pod is created, so fixing the RuntimeClass does not move a pod that is already bound: kubectl rollout restart creates a new one.' } },
      { id: 'kata-vm', label: 'Kata + the same bug', set: sbMix({ useKata: true, kernelBug: true }),
        predict: { q: 'payments-api now runs under kata-qemu on node03 (host kernel 6.8.0-45-generic), and the same compromised app fires the same host-kernel-class bug. What does uname -r print inside the pod, and what does the attacker reach?',
          options: ['6.8.0-45-generic and root on node03: Kata shares the host kernel the way runc does',
            '4.4.0 and nothing: Kata uses gVisor\\'s Sentry under the hood',
            'The VM\\'s own kernel version (6.12.28 here): Kata boots a separate Linux kernel per pod. The exploit can win root inside that VM, but node03\\'s kernel is behind the hypervisor, so escaping needs a second bug in KVM, QEMU or the virtio devices. The price: hardware virtualization on the node, a VM boot per pod and memory overhead (overhead.podFixed 160Mi on kata-qemu)'],
          answer: 2, why: 'gVisor and Kata draw the boundary in different places. gVisor answers the syscalls in a user-space kernel (the Sentry) on the host. Kata gives each pod a real Linux kernel inside a VM, and the boundary is hardware virtualization: what the pod can reach is the VM\\'s kernel and the paravirtual devices the hypervisor exposes. So uname -r shows the VM kernel, not the host\\'s and not 4.4.0, and a kernel exploit only gets the VM. Kata has better syscall compatibility than gVisor (it is a real kernel) at the cost of needing KVM and of a heavier per-pod footprint. Either way it narrows the attack surface; it does not replace patching the host.' } },
      { id: 'heal', label: 'Reset', set: sbMix({}) }"""
rep(old,new)
# derive additions: insert before verdict line in sandbox derive
old="""      rules.push(rule('^(edge-api-containerd|edge-rc-deploy)$', { tint: 'gold', glow: 0.2 }));
      var verdict = d.escape ? 'exposed' : (d.gaps.length ? 'degraded' : 'healthy');"""
new="""      rules.push(rule('^(edge-api-containerd|edge-rc-deploy)$', { tint: 'gold', glow: 0.2 }));
      /* v1.14.0 Kata bay (node-03 with /dev/kvm, the kata-qemu handler, a VM with its own kernel around kata-pod) */
      var kNoKvm = d.phase === 'kata-no-kvm';
      rules.push(rule('^rc-kata$', s.kataRC ? { tint: 'gold', glow: s.useKata ? 0.45 : 0.2 } : { tint: 'muted', glow: 0.1 }));
      rules.push(rule('^rc-kata-selector$', s.kataSelector ? ok : { tint: 'warn', glow: 0.5 }));
      rules.push(rule('^(node-03|containerd-n3)$', { tint: d.kata ? 'gold' : 'muted', glow: d.kata ? 0.3 : 0.05 }));
      rules.push(rule('^kvm-device$', { tint: 'ok', glow: d.kata ? 0.5 : 0.2 }));
      rules.push(rule('^handler-kata$', d.kata ? { tint: 'ok', glow: 0.55 } : { tint: 'muted', glow: 0.1 }));
      rules.push(rule('^(kata-vm|vm-kernel)$', d.kata ? { tint: 'ok', glow: 0.5 } : { tint: 'muted', glow: 0.05 }));
      rules.push(rule('^kata-pod$', d.kata ? { tint: 'ok', glow: 0.4 } : { tint: 'muted', glow: 0.05 }));
      rules.push(rule('^node03-kernel$', { tint: 'muted', glow: 0.1 }));
      rules.push(rule('^sim-no-kvm$', kNoKvm ? { show: true, tint: 'deny', glow: 0.8, pulse: true } : { hide: true }));
      rules.push(rule('^sim-kata-pod-n1$', kNoKvm ? { show: true, tint: 'warn', glow: 0.6 } : { hide: true }));
      rules.push(rule('^sim-vm-contained$', d.vmContained ? { show: true, tint: 'ok', glow: 0.7 } : { hide: true }));
      rules.push(rule('^edge-containerd-kata$', d.kata ? { tint: 'ok', glow: 0.5 } : (kNoKvm ? { tint: 'deny', glow: 0.5 } : { tint: 'muted', glow: 0.05 })));
      rules.push(rule('^edge-syscall-vm$', d.kata ? (s.kernelBug ? { tint: 'warn', glow: 0.6, pulse: true } : { tint: 'ok', glow: 0.4 }) : { tint: 'muted', glow: 0.05 }));
      var verdict = d.escape ? 'exposed' : (d.gaps.length ? 'degraded' : 'healthy');"""
rep(old,new)
old="""      if (d.contained) cap.push('PoC: contained by the Sentry');
      return { verdict: verdict, metrics: d, caption: cap.join(' · '), rules: rules };"""
new="""      if (d.contained) cap.push('PoC: contained by the Sentry');
      if (s.useKata) cap.push('Kata: RuntimeClass kata-qemu ' + (s.kataRC ? (s.kataSelector ? '· nodeSelector katacontainers.io/kata-runtime=true' : '· no nodeSelector') : 'missing') + (d.kata ? ' · kernel the pod sees: ' + d.kernel + ' (its own VM)' : ''));
      if (d.vmContained) cap.push('PoC: root inside the Kata VM only — node03 is behind the hypervisor');
      return { verdict: verdict, metrics: d, caption: cap.join(' · '), rules: rules };"""
rep(old,new)
open(p,'w').write(s)
print('ok')
