p='docs/assets/il-immersive-cli.js'
s=open(p).read()
def rep(old,new,cnt=1):
    global s
    assert s.count(old)==cnt,(old[:90],s.count(old))
    s=s.replace(old,new)
rep("""          var timeOk = true;
          if (!A.signed)""","""          if (!A.signed)""")
rep("""          if (!timeOk) return null;
""","")
rep("""        ['Run the same proof-of-concept again.', '^(sim-contained|sentry|attacker-poc)$']
      ]
    }
  };""","""        ['Run the same proof-of-concept again.', '^(sim-contained|sentry|attacker-poc)$']
      ],
      /* v1.15.0 (2026-12-09) — Kata Containers on the re-authored cks-sandbox-runtime.glb (node03 bay) */
      'kata-vm': [
        ['Send the Deployment variant that names the Kata class.', '^(rc-kata|deploy-card|field-runtimeclass)$'],
        ['List the pods with the NODE column; note where the new pod was bound.', '^(sim-kata-pod-n1|node-01)$'],
        ['The namespace events carry the sandbox error from the kubelet.', '^(sim-no-kvm|sim-kata-pod-n1)$'],
        ['A Kata pod is a VM. Check whether this node exposes the hardware-virtualization device.', '^(sim-no-kvm|node-01)$'],
        ['kata-deploy labels the nodes it installed; show that label as a column.', '^(node-03|kvm-device)$'],
        ['Use the lab file that gives the Kata class a scheduling stanza.', '^(rc-kata|rc-kata-selector)$'],
        ['A bound pod never moves. Make the Deployment create a new one.', '^(deploy-card|kata-pod|node-03)$'],
        ['List the pods with node names again.', '^(kata-pod|kata-vm|node-03)$'],
        ['Ask the kernel inside the pod for its release; compare with node03 and with gVisor.', '^(vm-kernel|kata-vm|edge-syscall-vm)$'],
        ['Run the same proof-of-concept binary inside the Kata pod.', '^(sim-vm-contained|kata-vm|vm-kernel)$']
      ]
    },
    /* v1.15.0 (2026-12-09) — CKS supply chain: image trust (hadolint · Sigstore keyless · policy-controller) on cks-image-trust.glb */
    'cks-image-trust': {
      'hadolint-gate': [
        ['Run the Dockerfile linter with no options and read the exit status.', '^(hadolint|lint-report|sim-lint-findings)$'],
        ['Read the job script; look at how the linter is invoked.', '^(ci-runner|ci-lint-gate)$'],
        ['Run the job and watch what it does with warnings.', '^(sim-gate-bypass|ci-lint-gate|sim-root-user)$'],
        ['Remove the option that raises the failure threshold, in place.', '^(ci-lint-gate|ci-runner)$'],
        ['Run the job again.', '^(ci-lint-gate|sim-lint-findings)$'],
        ['The repository already holds a reviewed Dockerfile; put it in place.', '^(dockerfile|df-from|df-add|df-user)$'],
        ['Lint again.', '^(hadolint|lint-report)$'],
        ['Release through the job.', '^(oidc-token|fulcio-ca|rekor-log|signature-seal)$']
      ],
      'keyless-verify': [
        ['Verify the tag with no key and no identity, and read the error.', '^(signature-seal|cert-short-lived)$'],
        ['Pin both the certificate identity (the workflow ref) and the OIDC issuer, exactly.', '^(cert-short-lived|oidc-token|signature-seal)$'],
        ['The transparency log is searchable by artifact digest.', '^(rekor-log|sim-rekor-proof)$'],
        ['Run the same pinned verify against the release candidate.', '^(sim-sig-foreign|signature-seal)$'],
        ['Loosen only the identity to an anchored pattern for this repository, and read the Subject.', '^(cert-short-lived|sim-sig-foreign)$']
      ],
      'admission-keyless': [
        ['Read the policy file before applying it.', '^(cip-card|cip-identity)$'],
        ['Apply the pinned policy.', '^(cip-card|policy-controller)$'],
        ['Deploy the laptop-built hotfix.', '^(sim-admitted-bad|payments-pod|sim-ns-unenforced)$'],
        ['This webhook is opt-in. Show the namespace labels.', '^(ns-include-label|sim-ns-unenforced)$'],
        ['Add the opt-in label to the namespace.', '^(ns-include-label|policy-controller)$'],
        ['Deploy the hotfix again.', '^(sim-denied|policy-controller)$'],
        ['Deploy the release candidate.', '^(sim-denied|cip-identity|sim-sig-foreign)$'],
        ['Apply the manifest that pins the release digest.', '^(payments-pod|signature-seal|image-artifact)$']
      ]
    }
  };""")
rep("""[/\\bco ?sign\\b/g, 'cosign'],""","""[/\\bco ?sign\\b/g, 'cosign'], [/\\bhad ?o ?lint\\b/g, 'hadolint'], [/\\brecord ?cli\\b|\\brekor ?cli\\b/g, 'rekor-cli'],""")
open(p,'w').write(s)
print('ok')
