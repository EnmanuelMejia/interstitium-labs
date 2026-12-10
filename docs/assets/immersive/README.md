# Immersive glTF assets

Authored via **Interstitium glTF kit v2** (`scripts/author_immersive_glb.py`) — **glTF 2.0 binary** (`.glb`).

Kit-v2: higher-density meshes, chamfer boxes, spheres, pedagogical `extras` on nodes, LOD1 proxy meshes, Interstitium PBR (cyan `#5EEAD4` · gold `#D4A853` · void `#070B16`).

## Blender polish provenance (2026-10-01 · 2026-10-02 · 2026-10-05 · 2026-10-06 · 2026-10-22 · 2026-10-23 · 2026-10-29 · 2026-11-02 · 2026-11-03 · 2026-11-04 · 2026-11-05 · 2026-11-06 · 2026-12-09)

**Polished via Blender CLI 4.2.3 LTS on 2026-10-01, 2026-10-02, 2026-10-05, 2026-10-06, 2026-10-22, 2026-10-23, 2026-10-29, 2026-11-02, 2026-11-03, 2026-11-04, 2026-11-05, 2026-11-06 and 2026-12-09 (America/New_York)** using `scripts/blender_polish_glb.py --all --promote`:

- shade smooth + weighted normals
- LOD1 decimate duplicates
- promoted `.polished.glb` → in-place `.glb` (kit backups are `*.kit-v2.bak.glb`, gitignored)

Honest: this is **CLI polish on kit meshes**, not hand-sculpted artist sets. Sidecars `*.blender_polish.py` remain for P920 re-runs.

```bash
python3 scripts/author_immersive_glb.py --out docs/assets/immersive
export PATH="/workspace/bin:$PATH"   # if Blender lives under /workspace/opt/blender
python3 scripts/blender_polish_glb.py --all --dir docs/assets/immersive --promote
```

Native load: `ILSceneKit.parseGlb` → `il-immersive-3d.js` / `il-muse-3d.js` (CSP-safe, no Three CDN).  
Pixel Streaming client: `/immersive/pixel-stream/` · Runbook: `/ops/PIXEL-STREAMING-DEV.md`

| File | Scene / family |
|------|----------------|
| `lecture-k8s-control-plane.glb` | Control-plane + scheduler/CM + workers (Blender-polished 2026-10-01) |
| `lecture-k8s-control-plane.glb` | Canonical (the `k8s-cluster.glb` alias was retired as a byte-identical duplicate 2026-10-07) |
| `cert-cka.glb` | CKA shell variant (Blender-polished 2026-10-01) |
| `cka-etcd-quorum.glb` | CKA etcd raft quorum + API front (Blender-polished 2026-10-01) |
| `cni-pod-network.glb` | CNI / pod networking spatial pedagogy (Blender-polished 2026-10-01) |
| `rbac-authz-graph.glb` | RBAC User→Role→API spatial graph (Blender-polished 2026-10-01) |
| `service-mesh-sidecar.glb` | Sidecar data-plane vs control-plane (Blender-polished 2026-10-01) |
| `storage-csi-pv.glb` | StorageClass → CSI → PV → PVC → Pod volumeMount (Blender-polished 2026-10-02) |
| `ingress-gateway.glb` | Client → Ingress/Gateway → Service → Endpoints (Blender-polished 2026-10-02) |
| `hpa-autoscaling.glb` | metrics-server → HPA → Deployment replica stretch (Blender-polished 2026-10-02) |
| `network-policy-isolation.glb` | **NEW** Namespaces + NetworkPolicy shield, ALLOW (cyan) vs DENY (red) edges, DNS egress, CNI enforcer (Blender-polished 2026-10-05) |
| `secrets-configmaps.glb` | **NEW** Pod with Secret volume (emissive gold, tmpfs) vs ConfigMap volume (paper), env refs, etcd store (Blender-polished 2026-10-05) |
| `scheduling-affinity.glb` | **NEW** kube-scheduler filter/score/bind, node labels + taints, affinity/toleration-bound pods vs Pending pod (Blender-polished 2026-10-05) |
| `aws-vpc-multi-az.glb` | **NEW 2026-10-06** AWS SAA/CCP: VPC across us-east-1a/1b — IGW, ALB nodes, zonal NAT, ASG EC2 (+ hidden `sim-*` surge capacity), RDS primary + synchronous standby, endpoint CNAME. Drives the `aws-az-failure` sim (Blender-polished 2026-10-06) |
| `aws-iam-policy-eval.glb` | **NEW 2026-10-06** AWS IAM evaluation gates: explicit Deny → SCP/RCP → resource policy → identity → permissions boundary → session → ALLOW / implicit / explicit deny. Drives the `iam-eval` sim (Blender-polished 2026-10-06) |
| `node-troubleshoot.glb` | **NEW 2026-10-22** worker node-01 cutaway: systemd ring → kubelet (+ kubeadm drop-in, config.yaml) → CRI socket → containerd → CNI conf/plugin; node Lease to kube-apiserver + node lifecycle controller; Guaranteed/Burstable/BestEffort pods; nodefs gauge with `sim-disk-fill-3/4`; journal pages; `sim-taint-flag`. Drives the `node-troubleshoot` sim (Blender CLI 4.2.3 polished 2026-10-22 on the box) |
| `service-dns.glb` | **NEW 2026-10-23** Service + DNS cutaway across namespaces shop / kube-system / data: client pod + `resolv-conf` (search list, ndots:5), Service `svc-api` with port/targetPort tag and selector, `endpointslice-api`, api pods with `container-port-0/1`, `kube-proxy-rules`, `svc-kube-dns` → `coredns-0/1` + `corefile` ConfigMap, `netpol-tablet`, `svc-db` + `db-pod`; sim-only `sim-crash-ring-0/1`, `sim-netpol-wall`, `sim-nxdomain-flag`. Drives the `service-dns` sim (Blender CLI 4.2.3 polished 2026-10-23 on the box) |
| `cks-pod-security.glb` | **NEW 2026-10-29** first CKS scene — workload security cutaway: control plane with `kube-apiserver`, the `psa-gate` (Pod Security Admission) and `audit-policy` → `audit-log`; namespace `payments` with its `psa-label`, `payments-pod` + `sec-context` shield on a `node-kernel` slab with a `seccomp-filter`, `sa-token` → `rbac-binding` → `secrets-vault` / `secret-db-creds`, `netpol-tablet`; namespaces `frontend` (frontend pod) and `default` (attacker pod) with their API edges. Sim-only `sim-psa-reject`, `sim-privileged-flare`, `sim-netpol-wall`, `sim-cluster-admin-crown`, `sim-audit-gap`. Drives the `cks-pod-security` sim (Blender CLI 4.2.3 polished 2026-10-29 on the box) |
| `cks-supply-chain.glb` | **NEW 2026-11-02** second CKS scene — Supply Chain Security cutaway: CI lane `ci-pipeline` / `ci-build` → `trivy-scanner` (+ `sim-cve-flare`, `sim-ci-block`) → `sbom-doc` → `cosign-key` → `signature-seal`; `registry-trusted` with `image-artifact` + `digest-pin` (+ `sim-tag-drift`, `sim-unsigned-mark`); `registry-untrusted` / `untrusted-image`; `kube-apiserver` → `vap-gate` (+ `sim-vap-deny`) → `sig-webhook` (+ `sim-sig-deny`); `ns-payments` / `payments-pod` (+ `sim-vuln-halo`). Drives the `cks-supply-chain` sim (kit-v2 + Blender CLI 4.2.3 polish on the box, 2026-11-02) |
| `cks-runtime-security.glb` | **NEW 2026-11-03** third CKS scene — Monitoring, Logging & Runtime Security + AppArmor cutaway: `node01` / `node-kernel` / `syscall-stream` → `edge-kernel-falco` → `falco-ds` (+ `sim-falco-alert`, `sim-falco-blind`) with `falco-rules` → `edge-falco-out` → `falco-alerts`; `apparmor-profile` (+ `sim-apparmor-missing`); `kube-apiserver` → `audit-log` (+ `sim-exec-recorded`); `ns-payments` / `rootfs-layer` / `payments-pod` / `apparmor-shield`; sim-only `sim-attacker-shell`, `sim-rootfs-write`, `sim-write-denied`. Drives the `cks-runtime-security` sim (kit-v2 + Blender CLI 4.2.3 polish on the box, 2026-11-03) |
| `cks-cluster-hardening.glb` | **NEW 2026-11-04** fourth CKS scene — Cluster Setup / CIS benchmark cutaway: `cp-node` with `kube-apiserver` + `apiserver-manifest` (+ `sim-profiling-on`), `etcd-db` over `etcd-dir` (+ `sim-etcd-open`), `kubelet` + `kubelet-config` (+ `sim-stale-config`), `authn-gate`, `authz-gate` (`edge-kubelet-sar` to the API server), `port-10250` (+ `sim-kubelet-open`, `sim-kubelet-denied`), `port-10255` (+ `sim-ro-port-open`); `kube-bench` → `bench-report` (+ `sim-bench-fail`, `sim-bench-pass`) wired to each component; `pod-network` / `attacker-pod` (+ `sim-attacker-probe`). Drives the `cks-cluster-hardening` sim (kit-v2 + Blender CLI 4.2.3 polish on the box, 2026-11-04). **2026-11-11:** + node01 worker bay — `w1-floor`, `w1-node`, `w1-kubelet`, `w1-kubelet-config` (+ `sim-w1-stale-config`), `w1-authn-gate`, `w1-authz-gate`, `w1-port-10250` (+ `sim-w1-kubelet-open`, `sim-w1-kubelet-denied`), `w1-port-10255` (+ `sim-w1-ro-port-open`), `w1-kube-bench` (+ `sim-w1-bench-fail`), edges `edge-ssh-w1` / `edge-bench-w1` / `edge-probe-w1`; re-authored and re-polished (Blender 4.2.3) |
| `cks-static-analysis.glb` | **NEW 2026-11-05** fifth CKS scene — Supply Chain Security / static analysis cutaway: `git-repo` with `manifest-file` and its fields `field-privileged`, `field-nonroot`, `field-rootfs`, `field-resources`, `field-secret` (+ `sim-secret-leak`), `field-image`, and the `lint-ignore` annotation tag; `kubesec` → `kubesec-score` (+ `sim-kubesec-critical`), `kube-linter` → `lint-report` (+ `sim-lint-fail`); `ci-pipeline` / `ci-gate` (+ `sim-gate-block`, `sim-gate-bypass`); `kube-apiserver` → `ns-payments` / `payments-pod` over `image-layer` (+ `sim-ccce`, `sim-privileged-flare`). Drives the `cks-static-analysis` sim (kit-v2 + Blender CLI 4.2.3 polish on the box, 2026-11-05) |
| `cks-sandbox-runtime.glb` | **NEW 2026-11-06** sixth CKS scene — Minimize Microservice Vulnerabilities / sandboxed runtimes cutaway: `kube-apiserver` with the `runtimeclass` card (`rc-selector`, `rc-overhead`, + `sim-rc-missing`) and the `deploy-card` (`field-runtimeclass`, `field-requests`); `node-01` with `containerd` → `handler-runc` / `handler-runsc` (+ `sim-no-runtime-n1`), `sentry` + `gofer` under `payments-pod` over `host-kernel`, `cpu-capacity` (+ `sim-overhead-slab`, `sim-pending-cpu`); `attacker-poc` (+ `sim-escape`, `sim-contained`); `node-02` with `containerd-n2` and no runsc (+ `sim-pod-node02`, `sim-no-runtime-n2`); edges `edge-syscall-host` / `edge-syscall-sentry`. Drives the `cks-sandbox-runtime` sim (kit-v2 + Blender CLI 4.2.3 polish on the box, 2026-11-06). **Re-authored + re-polished 2026-12-09** with a node03 Kata bay: `rc-kata` card (+ `rc-kata-selector`), `node-03` with `kvm-device`, `containerd-n3` → `handler-kata`, a `kata-vm` around `kata-pod` with its own `vm-kernel` over `node03-kernel`; sim-only `sim-no-kvm` and `sim-kata-pod-n1` on node01, `sim-vm-contained`; edges `edge-containerd-kata` / `edge-syscall-vm` |
| `cks-image-trust.glb` | **NEW 2026-12-09** seventh CKS scene — Supply Chain Security / image trust, left to right: `git-repo` with the `dockerfile` card (`df-from`, `df-add`, `df-user`), `hadolint` + `lint-report` (+ `sim-lint-findings`); `ci-runner` with `ci-lint-gate` (+ `sim-gate-bypass`) and `oidc-token`; `fulcio-ca` issuing `cert-short-lived` (+ `sim-cert-expired`), `rekor-log` (+ `sim-rekor-proof`); `registry` with `image-artifact` and `signature-seal` (+ `sim-sig-foreign`); `kube-apiserver` → `policy-controller` with the `cip-card` / `cip-identity` (+ `sim-identity-loose`) → `ns-payments` with `ns-include-label` (+ `sim-ns-unenforced`) → `payments-pod` (+ `sim-root-user`, `sim-admitted-bad`, `sim-denied`). Drives the `cks-image-trust` sim (kit-v2 + Blender CLI 4.2.3 polish on the box, 2026-12-09) |
| `rack-19u.glb` | Three rack frames with bay LEDs (Blender-polished 2026-10-02) |
| `hermetic-monas.glb` | Hermetica / Monas lecture (Blender-polished 2026-10-02) |
| `sim-superlab.glb` | SuperLab sim (rack + cluster combo) (Blender-polished 2026-10-02) |
| `muse-dee-monas.glb` | Lab Muse Dee/Monas avatar (Blender-polished 2026-10-01) |

Translucent pedagogy shells (e.g. the NetworkPolicy shield) use `alphaMode: BLEND` + `doubleSided` — emitted automatically by the kit when `baseColorFactor` alpha < 1.

## Interactive sims + node naming contract (2026-10-06)

`il-immersive-sims.js` derives per-node styles from a small state object (Raft quorum, AWS Multi-AZ failover, IAM evaluation) and `il-immersive-3d.js` v1.4.0 applies them to authored nodes (`data-il-sim="etcd-quorum|aws-az-failure|iam-eval"`). Predict-then-reveal: the scene does not change until the learner commits a prediction.

- `sim-*` nodes are hidden unless a sim state reveals them (e.g. ASG surge instances).
- `*_LOD1` (Blender decimate duplicates) and `lod1-*` (kit proxies) are **never drawn** by the curriculum player — they used to overdraw/z-fight LOD0 and the kit proxy slabs cut through scenes.
- `blender_polish_glb.py` now exports with `export_extras=True`, so kit pedagogy extras (labels, kind, `simOnly`) survive polish. Scenes polished before 2026-10-06 lost their extras; node names (the sim contract) were always preserved.
- `node --test scripts/tests/immersive-sims.test.js` fails if a sim rule addresses a node that is missing from its .glb.
- 2026-10-07 / 2026-10-08: sims now cover `network-policy-isolation`, `rbac-authz-graph`, `scheduling-affinity`, `hpa-autoscaling`, `storage-csi-pv`, `ingress-gateway`, `secrets-configmaps`, `cni-pod-network`, `service-mesh-sidecar` and `lecture-k8s-control-plane` (`data-il-sim` ids in `/assets/scenes/manifest.json` → `sims.list`). **No asset was regenerated or re-polished for these drills** — they re-tint, pulse, hide or reveal the existing named nodes from the 2026-10-01/02/05 Blender CLI polish.

Honest scope: authored + CLI-polished open-web glTF. **No live Unreal host and no hosted lab fleet** back these scenes.
- 2026-10-13: `/immersive/review/` (adaptive remediation queue) re-mounts the same authored CKA `.glb` files per spaced-repetition card. **No asset was regenerated** — the queue reuses the sim rules and node names; see `sims.review` in `/assets/scenes/manifest.json`.
