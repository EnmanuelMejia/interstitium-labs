#!/usr/bin/env python3
"""
Interstitium Labs — glTF 2.0 binary (.glb) authoring kit (P920-class polish path).

Honest provenance: kit-authored meshes (POSITION + NORMAL, TRIANGLES, PBR materials,
pedagogical node names, optional LOD child meshes, extras for Blender handoff).
Blender-compatible glTF 2.0 binary — open/polish on P920 via scripts/blender_polish_glb.py.
NOT hand-sculpted in Blender UI yet. Palette: cyan #5EEAD4 · gold #D4A853 · void #070B16.

Usage:
  python3 scripts/author_immersive_glb.py [--out docs/assets/immersive] [--only name.glb ...]
  python3 scripts/blender_polish_glb.py --in docs/assets/immersive/cert-cka.glb  # if blender CLI
"""
from __future__ import annotations

import argparse
import json
import math
import struct
import sys
from pathlib import Path

# Interstitium brand (linear-ish sRGB for glTF baseColorFactor)
CYAN = (0.369, 0.918, 0.831, 1.0)
GOLD = (0.831, 0.659, 0.325, 1.0)
VOID = (0.027, 0.043, 0.086, 1.0)
INK = (0.10, 0.14, 0.20, 1.0)
PAPER = (0.91, 0.933, 0.961, 1.0)


def _norm3(x, y, z):
    l = math.sqrt(x * x + y * y + z * z) or 1.0
    return (x / l, y / l, z / l)


class MeshBuilder:
    def __init__(self):
        self.positions: list[float] = []
        self.normals: list[float] = []
        self.indices: list[int] = []

    def add_tri(self, a, b, c, n=None):
        if n is None:
            ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]
            vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
            n = _norm3(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx)
        base = len(self.positions) // 3
        for p in (a, b, c):
            self.positions.extend(p)
            self.normals.extend(n)
        self.indices.extend([base, base + 1, base + 2])

    def add_quad(self, a, b, c, d, n=None):
        self.add_tri(a, b, c, n)
        self.add_tri(a, c, d, n)

    def add_box(self, cx, cy, cz, sx, sy, sz):
        hx, hy, hz = sx / 2, sy / 2, sz / 2
        # +Z
        self.add_quad(
            (cx - hx, cy - hy, cz + hz),
            (cx + hx, cy - hy, cz + hz),
            (cx + hx, cy + hy, cz + hz),
            (cx - hx, cy + hy, cz + hz),
            (0, 0, 1),
        )
        # -Z
        self.add_quad(
            (cx + hx, cy - hy, cz - hz),
            (cx - hx, cy - hy, cz - hz),
            (cx - hx, cy + hy, cz - hz),
            (cx + hx, cy + hy, cz - hz),
            (0, 0, -1),
        )
        # +Y
        self.add_quad(
            (cx - hx, cy + hy, cz - hz),
            (cx - hx, cy + hy, cz + hz),
            (cx + hx, cy + hy, cz + hz),
            (cx + hx, cy + hy, cz - hz),
            (0, 1, 0),
        )
        # -Y
        self.add_quad(
            (cx - hx, cy - hy, cz + hz),
            (cx - hx, cy - hy, cz - hz),
            (cx + hx, cy - hy, cz - hz),
            (cx + hx, cy - hy, cz + hz),
            (0, -1, 0),
        )
        # +X
        self.add_quad(
            (cx + hx, cy - hy, cz + hz),
            (cx + hx, cy - hy, cz - hz),
            (cx + hx, cy + hy, cz - hz),
            (cx + hx, cy + hy, cz + hz),
            (1, 0, 0),
        )
        # -X
        self.add_quad(
            (cx - hx, cy - hy, cz - hz),
            (cx - hx, cy - hy, cz + hz),
            (cx - hx, cy + hy, cz + hz),
            (cx - hx, cy + hy, cz - hz),
            (-1, 0, 0),
        )

    def add_cylinder(self, cx, cy, cz, radius, height, segments=16, capped=True):
        hy = height / 2
        seg = max(6, segments)
        ring_bot = []
        ring_top = []
        for i in range(seg):
            a = (i / seg) * math.pi * 2
            x = math.cos(a) * radius
            z = math.sin(a) * radius
            ring_bot.append((cx + x, cy - hy, cz + z))
            ring_top.append((cx + x, cy + hy, cz + z))
        for i in range(seg):
            j = (i + 1) % seg
            n = _norm3(ring_bot[i][0] - cx, 0, ring_bot[i][2] - cz)
            # two tris with per-vertex outward normals approximated via face mid
            n2 = _norm3(ring_bot[j][0] - cx, 0, ring_bot[j][2] - cz)
            # use averaged for each corner via explicit verts
            base = len(self.positions) // 3
            for p, nn in (
                (ring_bot[i], n),
                (ring_bot[j], n2),
                (ring_top[j], n2),
                (ring_top[i], n),
            ):
                self.positions.extend(p)
                self.normals.extend(nn)
            self.indices.extend([base, base + 1, base + 2, base, base + 2, base + 3])
        if capped:
            bot_c = (cx, cy - hy, cz)
            top_c = (cx, cy + hy, cz)
            for i in range(seg):
                j = (i + 1) % seg
                self.add_tri(bot_c, ring_bot[j], ring_bot[i], (0, -1, 0))
                self.add_tri(top_c, ring_top[i], ring_top[j], (0, 1, 0))

    def add_sphere(self, cx, cy, cz, radius, stacks=12, slices=16):
        """UV sphere with smooth-ish normals (P920 polish precursor)."""
        stacks = max(4, stacks)
        slices = max(6, slices)
        for i in range(stacks):
            v0 = i / stacks
            v1 = (i + 1) / stacks
            phi0 = (v0 - 0.5) * math.pi
            phi1 = (v1 - 0.5) * math.pi
            y0 = math.sin(phi0) * radius
            y1 = math.sin(phi1) * radius
            r0 = math.cos(phi0) * radius
            r1 = math.cos(phi1) * radius
            for j in range(slices):
                u0 = j / slices
                u1 = (j + 1) / slices
                a0 = u0 * math.pi * 2
                a1 = u1 * math.pi * 2
                p00 = (cx + math.cos(a0) * r0, cy + y0, cz + math.sin(a0) * r0)
                p01 = (cx + math.cos(a1) * r0, cy + y0, cz + math.sin(a1) * r0)
                p10 = (cx + math.cos(a0) * r1, cy + y1, cz + math.sin(a0) * r1)
                p11 = (cx + math.cos(a1) * r1, cy + y1, cz + math.sin(a1) * r1)
                n00 = _norm3(p00[0] - cx, p00[1] - cy, p00[2] - cz)
                n01 = _norm3(p01[0] - cx, p01[1] - cy, p01[2] - cz)
                n10 = _norm3(p10[0] - cx, p10[1] - cy, p10[2] - cz)
                n11 = _norm3(p11[0] - cx, p11[1] - cy, p11[2] - cz)
                # two tris with per-vertex normals
                base = len(self.positions) // 3
                for p, n in ((p00, n00), (p01, n01), (p11, n11), (p10, n10)):
                    self.positions.extend(p)
                    self.normals.extend(n)
                self.indices.extend([base, base + 1, base + 2, base, base + 2, base + 3])

    def add_chamfer_box(self, cx, cy, cz, sx, sy, sz, bevel=0.04):
        """Box with slightly inset faces + edge rails for less toy-block look."""
        b = min(bevel, sx * 0.2, sy * 0.2, sz * 0.2)
        self.add_box(cx, cy, cz, sx - 2 * b, sy - 2 * b, sz - 2 * b)
        # edge rails (thin boxes along edges)
        hx, hy, hz = sx / 2, sy / 2, sz / 2
        for dx in (-hx, hx):
            for dy in (-hy, hy):
                self.add_box(cx + dx * 0.92, cy + dy * 0.92, cz, b * 1.2, b * 1.2, sz - 2 * b)
        for dx in (-hx, hx):
            for dz in (-hz, hz):
                self.add_box(cx + dx * 0.92, cy, cz + dz * 0.92, b * 1.2, sy - 2 * b, b * 1.2)
        for dy in (-hy, hy):
            for dz in (-hz, hz):
                self.add_box(cx, cy + dy * 0.92, cz + dz * 0.92, sx - 2 * b, b * 1.2, b * 1.2)

    def bounds(self):
        if not self.positions:
            return [0, 0, 0], [0, 0, 0]
        xs = self.positions[0::3]
        ys = self.positions[1::3]
        zs = self.positions[2::3]
        return [min(xs), min(ys), min(zs)], [max(xs), max(ys), max(zs)]


def pack_glb(meshes_with_mats: list[tuple], scene_extras: dict | None = None) -> bytes:
    """
    meshes_with_mats: list of (MeshBuilder, material_dict, node_name[, extras_dict])
    material_dict keys: name, baseColorFactor, metallicFactor, roughnessFactor, emissiveFactor
    """
    bin_parts: list[bytes] = []
    buffer_views = []
    accessors = []
    meshes = []
    nodes = []
    materials = []
    mat_index = {}

    def ensure_mat(mat: dict) -> int:
        key = mat["name"]
        if key in mat_index:
            return mat_index[key]
        idx = len(materials)
        mat_index[key] = idx
        pbr = {
            "baseColorFactor": list(mat.get("baseColorFactor", CYAN)),
            "metallicFactor": float(mat.get("metallicFactor", 0.15)),
            "roughnessFactor": float(mat.get("roughnessFactor", 0.45)),
        }
        entry = {"name": key, "pbrMetallicRoughness": pbr}
        if mat.get("emissiveFactor"):
            entry["emissiveFactor"] = list(mat["emissiveFactor"])
        if float(pbr["baseColorFactor"][3]) < 1.0:
            # translucent pedagogy shells (e.g. NetworkPolicy shield)
            entry["alphaMode"] = "BLEND"
            entry["doubleSided"] = True
        materials.append(entry)
        return idx

    def append_bytes(data: bytes, target: int) -> int:
        # pad to 4-byte alignment inside BIN
        pad = (4 - (len(b"".join(bin_parts)) % 4)) % 4
        if pad:
            bin_parts.append(b"\x00" * pad)
        offset = sum(len(p) for p in bin_parts)
        bin_parts.append(data)
        bv_idx = len(buffer_views)
        buffer_views.append(
            {
                "buffer": 0,
                "byteOffset": offset,
                "byteLength": len(data),
                "target": target,
            }
        )
        return bv_idx

    for item in meshes_with_mats:
        mb, mat, name = item[0], item[1], item[2]
        node_extras = item[3] if len(item) > 3 else None
        if not mb.indices:
            continue
        mi = ensure_mat(mat)
        pos = struct.pack(f"<{len(mb.positions)}f", *mb.positions)
        nrm = struct.pack(f"<{len(mb.normals)}f", *mb.normals)
        # use uint16 if fits, else uint32
        if max(mb.indices) < 65535:
            idx = struct.pack(f"<{len(mb.indices)}H", *mb.indices)
            comp = 5123
        else:
            idx = struct.pack(f"<{len(mb.indices)}I", *mb.indices)
            comp = 5125

        # pad idx to 4 bytes
        if len(idx) % 4:
            idx = idx + b"\x00" * (4 - len(idx) % 4)

        bv_pos = append_bytes(pos, 34962)
        bv_nrm = append_bytes(nrm, 34962)
        bv_idx = append_bytes(idx, 34963)

        bmin, bmax = mb.bounds()
        acc_pos = len(accessors)
        accessors.append(
            {
                "bufferView": bv_pos,
                "componentType": 5126,
                "count": len(mb.positions) // 3,
                "type": "VEC3",
                "max": bmax,
                "min": bmin,
            }
        )
        acc_nrm = len(accessors)
        accessors.append(
            {
                "bufferView": bv_nrm,
                "componentType": 5126,
                "count": len(mb.normals) // 3,
                "type": "VEC3",
            }
        )
        acc_idx = len(accessors)
        accessors.append(
            {
                "bufferView": bv_idx,
                "componentType": comp,
                "count": len(mb.indices),
                "type": "SCALAR",
            }
        )

        mesh_idx = len(meshes)
        meshes.append(
            {
                "name": name,
                "primitives": [
                    {
                        "attributes": {"POSITION": acc_pos, "NORMAL": acc_nrm},
                        "indices": acc_idx,
                        "material": mi,
                        "mode": 4,  # TRIANGLES
                    }
                ],
            }
        )
        node = {"name": name, "mesh": mesh_idx}
        if node_extras:
            node["extras"] = node_extras
        nodes.append(node)

    bin_blob = b"".join(bin_parts)
    # pad BIN to 4-byte
    if len(bin_blob) % 4:
        bin_blob += b"\x00" * (4 - len(bin_blob) % 4)

    scene_obj = {"name": "Scene", "nodes": list(range(len(nodes)))}
    if scene_extras:
        scene_obj["extras"] = scene_extras
    gltf = {
        "asset": {
            "version": "2.0",
            "generator": "Interstitium Labs glTF kit (author_immersive_glb.py) v2",
            "copyright": "Interstitium Labs — kit-authored, Blender-compatible; polish on P920",
            "extras": {
                "interstitium": {
                    "kit": "author_immersive_glb",
                    "kitVersion": 2,
                    "blenderHandoff": "scripts/blender_polish_glb.py",
                    "palette": {"cyan": "#5EEAD4", "gold": "#D4A853", "void": "#070B16"},
                }
            },
        },
        "scene": 0,
        "scenes": [scene_obj],
        "nodes": nodes,
        "meshes": meshes,
        "materials": materials,
        "accessors": accessors,
        "bufferViews": buffer_views,
        "buffers": [{"byteLength": len(bin_blob)}],
    }

    json_bytes = json.dumps(gltf, separators=(",", ":")).encode("utf-8")
    while len(json_bytes) % 4:
        json_bytes += b" "

    # GLB: header + JSON chunk + BIN chunk
    total = 12 + 8 + len(json_bytes) + 8 + len(bin_blob)
    out = bytearray()
    out += struct.pack("<4sII", b"glTF", 2, total)
    out += struct.pack("<I4s", len(json_bytes), b"JSON")
    out += json_bytes
    out += struct.pack("<I4s", len(bin_blob), b"BIN\x00")
    out += bin_blob
    assert len(out) == total
    return bytes(out)


def mat(name, color, metallic=0.15, roughness=0.45, emissive=None):
    d = {
        "name": name,
        "baseColorFactor": color,
        "metallicFactor": metallic,
        "roughnessFactor": roughness,
    }
    if emissive:
        d["emissiveFactor"] = emissive
    return d


MAT_CYAN = mat("il-cyan", CYAN, 0.2, 0.4, (0.05, 0.18, 0.15))
MAT_GOLD = mat("il-gold", GOLD, 0.35, 0.35, (0.12, 0.08, 0.02))
MAT_VOID = mat("il-void", VOID, 0.05, 0.85)
MAT_INK = mat("il-ink", INK, 0.1, 0.7)
MAT_LED = mat("il-led", CYAN, 0.0, 0.3, (0.2, 0.7, 0.55))
MAT_PAPER = mat("il-paper", PAPER, 0.05, 0.55)
MAT_CRYSTAL = mat("il-crystal", CYAN, 0.05, 0.18, (0.12, 0.45, 0.38))
MAT_DEE_GOLD = mat("il-dee-gold", GOLD, 0.45, 0.28, (0.22, 0.14, 0.04))


def scene_k8s_control_plane() -> list:
    """Control-plane cylinder + surrounding worker boxes (procedural:k8s family)."""
    parts = []
    ped = {"il": {"role": "pedagogy", "topic": "kubernetes-control-plane"}}
    floor = MeshBuilder()
    floor.add_cylinder(0, -0.2, 0, 2.0, 0.06, 32)
    parts.append((floor, MAT_INK, "floor-ring", {**ped, "label": "cluster-floor"}))
    cp = MeshBuilder()
    cp.add_cylinder(0, 0.9, 0, 0.45, 0.55, 28)
    parts.append((cp, MAT_GOLD, "control-plane", {**ped, "label": "control-plane", "cka": "cp"}))
    api = MeshBuilder()
    api.add_chamfer_box(0, 1.35, 0, 0.42, 0.42, 0.42, 0.03)
    parts.append((api, MAT_CYAN, "api-server", {**ped, "label": "kube-apiserver"}))
    # scheduler + controller-manager side pods
    sched = MeshBuilder()
    sched.add_box(-0.55, 1.15, 0.35, 0.22, 0.22, 0.22)
    parts.append((sched, MAT_LED, "scheduler", {**ped, "label": "kube-scheduler"}))
    cm = MeshBuilder()
    cm.add_box(0.55, 1.15, 0.35, 0.22, 0.22, 0.22)
    parts.append((cm, MAT_LED, "controller-manager", {**ped, "label": "kube-controller-manager"}))
    halo = MeshBuilder()
    halo.add_cylinder(0, 0.55, 0, 0.75, 0.05, 28, capped=True)
    parts.append((halo, MAT_CYAN, "cp-halo", {**ped, "label": "cp-halo"}))
    n = 5
    for i in range(n):
        a = (i / n) * math.pi * 2
        x, z = math.cos(a) * 1.55, math.sin(a) * 1.55
        w = MeshBuilder()
        w.add_chamfer_box(x, 0.2, z, 0.4, 0.55, 0.4, 0.025)
        # kubelet LED
        led = MeshBuilder()
        led.add_sphere(x, 0.52, z + 0.18, 0.05, 8, 10)
        parts.append((w, MAT_CYAN if i % 2 == 0 else MAT_INK, f"worker-{i}", {**ped, "label": f"worker-node-{i}"}))
        parts.append((led, MAT_LED, f"kubelet-led-{i}", {**ped, "label": f"kubelet-{i}"}))
    # LOD1 simplified proxy (single low-poly disk) for Blender LOD workflow demo
    lod = MeshBuilder()
    lod.add_cylinder(0, 0.4, 0, 1.8, 0.08, 12)
    parts.append((lod, MAT_VOID, "lod1-proxy", {"il": {"lod": 1, "role": "lod-proxy"}}))
    return parts


def scene_cert_cka() -> list:
    """CKA shell — k8s family variant with exam pedestal."""
    parts = scene_k8s_control_plane()
    pedestal = MeshBuilder()
    pedestal.add_box(0, -0.55, 0, 1.2, 0.15, 1.2)
    parts.append((pedestal, MAT_GOLD, "cka-pedestal"))
    badge = MeshBuilder()
    badge.add_box(0, 1.7, 0, 0.25, 0.12, 0.25)
    parts.append((badge, MAT_GOLD, "cka-badge"))
    return parts


def scene_rack_19u() -> list:
    """Three rack frames with bay LEDs."""
    parts = []
    floor = MeshBuilder()
    floor.add_box(0, -0.9, 0, 4.4, 0.1, 2.0)
    parts.append((floor, MAT_VOID, "dc-floor"))
    for ri, x in enumerate((-1.35, 0.0, 1.35)):
        frame = MeshBuilder()
        frame.add_box(x, 0.15, 0, 1.0, 2.0, 0.65)
        parts.append((frame, MAT_INK, f"rack-frame-{ri}"))
        posts = MeshBuilder()
        posts.add_box(x - 0.48, 0.15, -0.28, 0.06, 2.0, 0.06)
        posts.add_box(x + 0.48, 0.15, -0.28, 0.06, 2.0, 0.06)
        posts.add_box(x - 0.48, 0.15, 0.28, 0.06, 2.0, 0.06)
        posts.add_box(x + 0.48, 0.15, 0.28, 0.06, 2.0, 0.06)
        parts.append((posts, MAT_VOID, f"rack-posts-{ri}"))
        for bay in range(6):
            led = MeshBuilder()
            y = -0.55 + bay * 0.28
            led.add_box(x, y, 0.28, 0.7, 0.08, 0.1)
            mat_led = MAT_LED if (bay + ri) % 3 != 0 else MAT_GOLD
            parts.append((led, mat_led, f"bay-{ri}-{bay}"))
    return parts


def scene_hermetic_monas() -> list:
    """Hermetica / Monas lecture set — concentric rings + sigil axis."""
    parts = []
    tablet = MeshBuilder()
    tablet.add_box(0, -0.35, 0.7, 1.5, 0.08, 0.9)
    parts.append((tablet, MAT_INK, "tablet"))
    for i, (r, h, m) in enumerate(
        ((1.3, 0.05, MAT_INK), (0.95, 0.04, MAT_CYAN), (0.6, 0.04, MAT_GOLD))
    ):
        ring = MeshBuilder()
        ring.add_cylinder(0, 0.1 + i * 0.12, 0, r, h, 24)
        parts.append((ring, m, f"orrery-ring-{i}"))
    core = MeshBuilder()
    core.add_box(0, 0.85, 0, 0.5, 0.5, 0.5)
    parts.append((core, MAT_CYAN, "monas-core"))
    axis = MeshBuilder()
    axis.add_box(0, 1.35, 0, 0.12, 0.7, 0.12)
    parts.append((axis, MAT_GOLD, "sigil-axis"))
    tip = MeshBuilder()
    tip.add_cylinder(0, 1.8, 0, 0.1, 0.15, 10)
    parts.append((tip, MAT_GOLD, "sigil-tip"))
    return parts


def scene_sim_superlab() -> list:
    """SuperLab sim — rack row + cluster combo."""
    parts = []
    # left: mini rack
    for ri, x in enumerate((-1.8, -0.7)):
        frame = MeshBuilder()
        frame.add_box(x, 0.1, -0.8, 0.85, 1.6, 0.55)
        parts.append((frame, MAT_INK, f"sl-rack-{ri}"))
        for bay in range(4):
            led = MeshBuilder()
            led.add_box(x, -0.4 + bay * 0.28, -0.55, 0.55, 0.08, 0.08)
            parts.append((led, MAT_LED if bay % 2 == 0 else MAT_GOLD, f"sl-bay-{ri}-{bay}"))
    # right: mini cluster
    cp = MeshBuilder()
    cp.add_cylinder(1.2, 0.7, 0.4, 0.35, 0.45, 16)
    parts.append((cp, MAT_GOLD, "sl-cp"))
    for i in range(4):
        a = (i / 4) * math.pi * 2
        x = 1.2 + math.cos(a) * 0.95
        z = 0.4 + math.sin(a) * 0.95
        w = MeshBuilder()
        w.add_box(x, 0.15, z, 0.3, 0.4, 0.3)
        parts.append((w, MAT_CYAN, f"sl-worker-{i}"))
    floor = MeshBuilder()
    floor.add_box(0, -0.75, 0, 4.5, 0.08, 3.0)
    parts.append((floor, MAT_VOID, "sl-floor"))
    return parts



def scene_muse_dee_monas() -> list:
    """Lab Muse Dee / Monas familiar — crystalline avatar for voice-reactive coach (glTF path)."""
    parts = []
    ped = {"il": {"role": "muse-avatar", "avatar": "dee", "voiceReactive": True}}
    # void plinth
    base = MeshBuilder()
    base.add_cylinder(0, -0.55, 0, 0.85, 0.08, 28)
    parts.append((base, MAT_VOID, "muse-plinth", {**ped, "label": "plinth"}))
    # monas core (icosa-ish via sphere)
    core = MeshBuilder()
    core.add_sphere(0, 0.35, 0, 0.38, 14, 18)
    parts.append((core, MAT_CRYSTAL, "monas-core", {**ped, "label": "monas-core", "state": "idle|listen|speak"}))
    # crescent / Dee shell (partial torus approx via thin torus + offset sphere cut look)
    shell = MeshBuilder()
    shell.add_sphere(0.12, 0.42, 0, 0.48, 12, 16)
    parts.append((shell, MAT_DEE_GOLD, "dee-crescent", {**ped, "label": "dee-crescent"}))
    # orrery rings
    for i, (R, y, mname, mat_) in enumerate(
        ((0.72, 0.35, "orrery-inner", MAT_GOLD), (0.98, 0.32, "orrery-outer", MAT_CYAN))
    ):
        ring = MeshBuilder()
        # approximate torus with stacked thin cylinders at angles via many segments box ring
        seg = 28
        for s in range(seg):
            a = (s / seg) * math.pi * 2
            x, z = math.cos(a) * R, math.sin(a) * R
            bead = MeshBuilder()
            bead.add_sphere(x, y, z, 0.035 if i == 0 else 0.028, 6, 8)
            parts.append((bead, mat_, f"{mname}-bead-{s}", {**ped, "label": mname, "ring": i}))
    # sigil stem + cross
    stem = MeshBuilder()
    stem.add_cylinder(0, -0.05, 0, 0.04, 0.7, 12)
    parts.append((stem, MAT_GOLD, "sigil-stem", {**ped, "label": "sigil-stem"}))
    cross = MeshBuilder()
    cross.add_box(0, -0.15, 0, 0.55, 0.05, 0.05)
    parts.append((cross, MAT_GOLD, "sigil-cross", {**ped, "label": "sigil-cross"}))
    # tip crystal
    tip = MeshBuilder()
    tip.add_sphere(0, 0.85, 0, 0.1, 8, 10)
    parts.append((tip, MAT_LED, "sigil-tip", {**ped, "label": "sigil-tip"}))
    # LOD proxy
    lod = MeshBuilder()
    lod.add_sphere(0, 0.3, 0, 0.5, 6, 8)
    parts.append((lod, MAT_VOID, "lod1-muse-proxy", {"il": {"lod": 1, "role": "lod-proxy"}}))
    return parts


def scene_cka_etcd_quorum() -> list:
    """CKA etcd quorum immersive — 3-member raft + API front (honest CKA pedagogy exceed)."""
    parts = []
    ped = {"il": {"role": "pedagogy", "topic": "cka-etcd-quorum", "cert": "CKA"}}
    floor = MeshBuilder()
    floor.add_box(0, -0.85, 0, 4.2, 0.08, 3.0)
    parts.append((floor, MAT_VOID, "exam-floor", {**ped, "label": "exam-floor"}))
    # three etcd members in triangle
    positions = [(0, 0.9), (-1.1, -0.7), (1.1, -0.7)]
    for i, (x, z) in enumerate(positions):
        body = MeshBuilder()
        body.add_cylinder(x, 0.35, z, 0.32, 0.7, 20)
        parts.append((body, MAT_GOLD if i == 0 else MAT_CYAN, f"etcd-member-{i}", {
            **ped, "label": f"etcd-{i}", "raft": "leader" if i == 0 else "follower"
        }))
        cap = MeshBuilder()
        cap.add_sphere(x, 0.78, z, 0.14, 10, 12)
        parts.append((cap, MAT_LED if i == 0 else MAT_INK, f"etcd-heart-{i}", {
            **ped, "label": f"raft-heartbeat-{i}"
        }))
    # quorum ring linking members
    for i in range(3):
        j = (i + 1) % 3
        x0, z0 = positions[i]
        x1, z1 = positions[j]
        mx, mz = (x0 + x1) / 2, (z0 + z1) / 2
        link = MeshBuilder()
        dx, dz = x1 - x0, z1 - z0
        length = math.sqrt(dx * dx + dz * dz) or 1
        link.add_box(mx, 0.55, mz, length * 0.85, 0.04, 0.06)
        parts.append((link, MAT_CYAN, f"raft-link-{i}-{j}", {**ped, "label": "raft-replication"}))
    # API server front desk
    api = MeshBuilder()
    api.add_chamfer_box(0, 0.15, 1.35, 1.1, 0.55, 0.4, 0.03)
    parts.append((api, MAT_INK, "apiserver-front", {**ped, "label": "kube-apiserver"}))
    badge = MeshBuilder()
    badge.add_box(0, 0.55, 1.35, 0.35, 0.12, 0.12)
    parts.append((badge, MAT_GOLD, "cka-badge", {**ped, "label": "CKA"}))
    # exam prompt tablet
    tablet = MeshBuilder()
    tablet.add_box(1.6, -0.35, 1.1, 0.7, 0.06, 0.5)
    parts.append((tablet, MAT_PAPER, "exam-prompt", {**ped, "label": "exam-prompt"}))
    return parts



def scene_cni_pod_network() -> list:
    """CNI / pod networking — nodes, pods, CNI bridge/overlay arcs (CKA networking domain)."""
    parts = []
    ped = {"il": {"role": "pedagogy", "topic": "cni-pod-network", "cert": "CKA", "domain": "networking"}}
    floor = MeshBuilder()
    floor.add_box(0, -0.9, 0, 5.0, 0.08, 3.4)
    parts.append((floor, MAT_VOID, "net-floor", {**ped, "label": "cluster-network-plane"}))
    # two worker nodes as racks/boxes
    node_pos = [(-1.6, 0.0), (1.6, 0.0)]
    for ni, (nx, nz) in enumerate(node_pos):
        node = MeshBuilder()
        node.add_chamfer_box(nx, 0.15, nz, 1.35, 0.85, 1.1, 0.04)
        parts.append((node, MAT_INK, f"node-{ni}", {**ped, "label": f"worker-node-{ni}", "cka": "node"}))
        # kubelet LED
        led = MeshBuilder()
        led.add_sphere(nx, 0.65, nz + 0.45, 0.07, 8, 10)
        parts.append((led, MAT_LED, f"kubelet-{ni}", {**ped, "label": f"kubelet-{ni}"}))
        # pods on node (3 each)
        for pi in range(3):
            px = nx - 0.4 + pi * 0.4
            pz = nz - 0.15
            pod = MeshBuilder()
            pod.add_sphere(px, 0.55, pz, 0.16, 10, 12)
            parts.append((pod, MAT_CYAN if pi != 1 else MAT_GOLD, f"pod-{ni}-{pi}", {
                **ped, "label": f"pod-{ni}-{pi}", "ip": f"10.{ni}.{pi}.2"
            }))
            # veth stub under pod
            veth = MeshBuilder()
            veth.add_cylinder(px, 0.32, pz, 0.03, 0.22, 8)
            parts.append((veth, MAT_GOLD, f"veth-{ni}-{pi}", {**ped, "label": "veth-pair"}))
    # CNI bridge (center cyan bar) + overlay arcs between nodes
    bridge = MeshBuilder()
    bridge.add_chamfer_box(0, 0.05, 0, 2.6, 0.12, 0.35, 0.02)
    parts.append((bridge, MAT_CYAN, "cni-bridge", {**ped, "label": "cni-bridge", "plugin": "bridge|calico|cilium"}))
    # overlay tunnel arcs (approximated as elevated boxes along path)
    for ai, (y, zoff) in enumerate(((0.95, 0.55), (1.15, -0.55))):
        for t in range(7):
            # interpolate x from -1.6 to 1.6
            u = t / 6
            x = -1.6 + 3.2 * u
            # parabolic height
            h = y + 0.35 * math.sin(u * math.pi)
            bead = MeshBuilder()
            bead.add_sphere(x, h, zoff, 0.05, 6, 8)
            parts.append((bead, MAT_GOLD if ai == 0 else MAT_CYAN, f"overlay-arc-{ai}-{t}", {
                **ped, "label": "overlay-tunnel", "encap": "VXLAN|Geneve"
            }))
    # service VIP / ClusterIP orb
    vip = MeshBuilder()
    vip.add_sphere(0, 1.55, 0, 0.18, 10, 12)
    parts.append((vip, MAT_GOLD, "cluster-ip", {**ped, "label": "Service ClusterIP", "cka": "service"}))
    # DNS stub
    dns = MeshBuilder()
    dns.add_chamfer_box(0, 0.35, -1.35, 0.55, 0.35, 0.35, 0.02)
    parts.append((dns, MAT_PAPER, "coredns", {**ped, "label": "CoreDNS"}))
    # LOD proxy
    lod = MeshBuilder()
    lod.add_box(0, 0.2, 0, 4.2, 0.15, 2.4)
    parts.append((lod, MAT_VOID, "lod1-cni-proxy", {"il": {"lod": 1, "role": "lod-proxy"}}))
    return parts


def scene_rbac_authz_graph() -> list:
    """K8s RBAC spatial graph — User → Role → RoleBinding → API resources."""
    parts = []
    ped = {"il": {"role": "pedagogy", "topic": "rbac-authz", "cert": "CKA", "domain": "security"}}
    floor = MeshBuilder()
    floor.add_box(0, -0.85, 0, 4.8, 0.08, 3.2)
    parts.append((floor, MAT_VOID, "rbac-floor", {**ped, "label": "authz-plane"}))
    # layers along +Z depth: users, bindings, roles, resources
    # Users (left / front)
    users = [(-1.4, 0.4, 1.2), (-0.5, 0.4, 1.2), (0.4, 0.4, 1.2)]
    for i, (x, y, z) in enumerate(users):
        u = MeshBuilder()
        u.add_sphere(x, y, z, 0.18, 10, 12)
        parts.append((u, MAT_GOLD, f"user-{i}", {**ped, "label": f"User/SA-{i}", "kind": "User|ServiceAccount"}))
    # RoleBindings (middle)
    bindings = [(-1.0, 0.55, 0.35), (0.0, 0.55, 0.35), (1.0, 0.55, 0.35)]
    for i, (x, y, z) in enumerate(bindings):
        b = MeshBuilder()
        b.add_chamfer_box(x, y, z, 0.45, 0.22, 0.35, 0.02)
        parts.append((b, MAT_CYAN, f"rolebinding-{i}", {**ped, "label": f"RoleBinding-{i}", "kind": "RoleBinding"}))
    # Roles / ClusterRoles
    roles = [(-1.2, 0.7, -0.55), (0.2, 0.7, -0.55), (1.4, 0.7, -0.55)]
    for i, (x, y, z) in enumerate(roles):
        r = MeshBuilder()
        r.add_cylinder(x, y, z, 0.22, 0.45, 16)
        parts.append((r, MAT_LED if i == 2 else MAT_GOLD, f"role-{i}", {
            **ped, "label": "ClusterRole" if i == 2 else f"Role-{i}", "kind": "Role|ClusterRole"
        }))
    # API resources (back row)
    resources = ["pods", "secrets", "deployments", "nodes"]
    for i, name in enumerate(resources):
        x = -1.5 + i * 1.0
        z = -1.35
        res = MeshBuilder()
        res.add_chamfer_box(x, 0.35, z, 0.55, 0.4, 0.28, 0.02)
        parts.append((res, MAT_INK, f"api-{name}", {**ped, "label": name, "apiGroup": "core|apps"}))
        # verb chips (get/list/watch)
        chip = MeshBuilder()
        chip.add_box(x, 0.65, z, 0.35, 0.08, 0.12)
        parts.append((chip, MAT_CYAN, f"verbs-{name}", {**ped, "label": "get,list,watch", "verbs": True}))
    # edges: user→binding→role→resource (thin cylinders / boxes as arcs)
    def link(a, b, name, mat_=MAT_CYAN):
        x0, y0, z0 = a
        x1, y1, z1 = b
        mx, my, mz = (x0 + x1) / 2, (y0 + y1) / 2 + 0.08, (z0 + z1) / 2
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        length = math.sqrt(dx * dx + dy * dy + dz * dz) or 1
        edge = MeshBuilder()
        edge.add_box(mx, my, mz, max(0.08, length * 0.9), 0.035, 0.035)
        parts.append((edge, mat_, name, {**ped, "label": "authz-edge"}))

    link(users[0], bindings[0], "edge-u0-b0")
    link(users[1], bindings[1], "edge-u1-b1")
    link(users[2], bindings[2], "edge-u2-b2", MAT_GOLD)
    link(bindings[0], roles[0], "edge-b0-r0")
    link(bindings[1], roles[1], "edge-b1-r1")
    link(bindings[2], roles[2], "edge-b2-r2", MAT_GOLD)
    link(roles[0], (-1.5, 0.35, -1.35), "edge-r0-pods")
    link(roles[1], (-0.5, 0.35, -1.35), "edge-r1-secrets")
    link(roles[2], (0.5, 0.35, -1.35), "edge-r2-deploys", MAT_LED)
    link(roles[2], (1.5, 0.35, -1.35), "edge-r2-nodes", MAT_LED)
    # apiserver gate
    api = MeshBuilder()
    api.add_chamfer_box(0, 1.35, 0, 1.0, 0.35, 0.35, 0.03)
    parts.append((api, MAT_PAPER, "kube-apiserver", {**ped, "label": "kube-apiserver authz"}))
    lod = MeshBuilder()
    lod.add_box(0, 0.2, 0, 4.0, 0.12, 2.6)
    parts.append((lod, MAT_VOID, "lod1-rbac-proxy", {"il": {"lod": 1, "role": "lod-proxy"}}))
    return parts


def scene_service_mesh_sidecar() -> list:
    """Service mesh — sidecar data-plane vs control-plane (Istio/Linkerd pedagogy)."""
    parts = []
    ped = {"il": {"role": "pedagogy", "topic": "service-mesh-sidecar", "domain": "networking"}}
    floor = MeshBuilder()
    floor.add_box(0, -0.85, 0, 4.6, 0.08, 3.0)
    parts.append((floor, MAT_VOID, "mesh-floor", {**ped, "label": "mesh-plane"}))
    # control plane (gold cylinder center-back)
    cp = MeshBuilder()
    cp.add_cylinder(0, 0.9, -1.0, 0.4, 0.7, 22)
    parts.append((cp, MAT_GOLD, "mesh-control-plane", {**ped, "label": "control-plane", "examples": "istiod|linkerd-control"}))
    halo = MeshBuilder()
    halo.add_cylinder(0, 0.55, -1.0, 0.65, 0.05, 22)
    parts.append((halo, MAT_CYAN, "cp-halo", {**ped, "label": "xDS/config"}))
    # two services with app + sidecar
    for si, sx in enumerate((-1.35, 1.35)):
        app = MeshBuilder()
        app.add_chamfer_box(sx, 0.35, 0.55, 0.7, 0.7, 0.55, 0.03)
        parts.append((app, MAT_INK, f"app-{si}", {**ped, "label": f"workload-{si}", "plane": "app"}))
        side = MeshBuilder()
        side.add_chamfer_box(sx + (0.42 if si == 0 else -0.42), 0.35, 0.55, 0.28, 0.55, 0.45, 0.02)
        parts.append((side, MAT_CYAN, f"sidecar-{si}", {**ped, "label": "envoy|linkerd-proxy", "plane": "data"}))
        # mTLS padlock LED
        lock = MeshBuilder()
        lock.add_sphere(sx, 0.85, 0.55, 0.08, 8, 10)
        parts.append((lock, MAT_LED, f"mtls-{si}", {**ped, "label": "mTLS"}))
    # data-plane traffic between sidecars
    for t in range(6):
        u = t / 5
        x = -0.9 + 1.8 * u
        bead = MeshBuilder()
        bead.add_sphere(x, 0.55, 0.55, 0.045, 6, 8)
        parts.append((bead, MAT_GOLD, f"dataplane-hop-{t}", {**ped, "label": "mTLS hop"}))
    # config push arcs from CP to sidecars
    for si, sx in enumerate((-1.35, 1.35)):
        for t in range(4):
            u = t / 3
            x = 0 + (sx - 0) * u
            z = -1.0 + (0.55 - (-1.0)) * u
            y = 0.9 + 0.25 * math.sin(u * math.pi)
            bead = MeshBuilder()
            bead.add_sphere(x, y, z, 0.04, 6, 8)
            parts.append((bead, MAT_CYAN, f"xds-{si}-{t}", {**ped, "label": "xDS config"}))
    lod = MeshBuilder()
    lod.add_box(0, 0.15, 0, 3.8, 0.1, 2.4)
    parts.append((lod, MAT_VOID, "lod1-mesh-proxy", {"il": {"lod": 1, "role": "lod-proxy"}}))
    return parts


def scene_storage_csi_pv() -> list:
    """Storage pedagogy — StorageClass → PV → PVC → Pod mount + CSI driver (CKA storage)."""
    parts = []
    ped = {"il": {"role": "pedagogy", "topic": "storage-csi-pv", "cert": "CKA", "domain": "storage"}}
    floor = MeshBuilder()
    floor.add_box(0, -0.9, 0, 5.2, 0.08, 3.4)
    parts.append((floor, MAT_VOID, "storage-floor", {**ped, "label": "storage-plane"}))
    # Backend disks (void/ink boxes left-back)
    for i, x in enumerate((-1.8, -0.9, 0.0)):
        disk = MeshBuilder()
        disk.add_chamfer_box(x, 0.15, -1.2, 0.7, 0.45, 0.35, 0.025)
        parts.append((disk, MAT_INK, f"backend-disk-{i}", {**ped, "label": f"volume-backend-{i}", "cka": "volume"}))
        platter = MeshBuilder()
        platter.add_cylinder(x, 0.42, -1.2, 0.22, 0.06, 16)
        parts.append((platter, MAT_GOLD, f"platter-{i}", {**ped, "label": "block-device"}))
    # StorageClass (gold cylinder elevated)
    sc = MeshBuilder()
    sc.add_cylinder(-0.9, 1.15, -0.35, 0.32, 0.4, 20)
    parts.append((sc, MAT_GOLD, "storage-class", {**ped, "label": "StorageClass", "kind": "StorageClass"}))
    sc_halo = MeshBuilder()
    sc_halo.add_cylinder(-0.9, 0.9, -0.35, 0.48, 0.04, 20)
    parts.append((sc_halo, MAT_CYAN, "sc-provisioner", {**ped, "label": "provisioner", "plugin": "csi"}))
    # CSI driver node (cyan chamfer)
    csi = MeshBuilder()
    csi.add_chamfer_box(0.9, 0.55, -0.35, 0.85, 0.55, 0.55, 0.03)
    parts.append((csi, MAT_CYAN, "csi-driver", {**ped, "label": "CSI driver", "cka": "csi"}))
    csi_led = MeshBuilder()
    csi_led.add_sphere(0.9, 0.95, -0.35, 0.08, 8, 10)
    parts.append((csi_led, MAT_LED, "csi-controller", {**ped, "label": "csi-controller"}))
    # PersistentVolumes (middle row)
    for i, x in enumerate((-1.4, -0.2, 1.0)):
        pv = MeshBuilder()
        pv.add_chamfer_box(x, 0.35, 0.45, 0.7, 0.4, 0.4, 0.025)
        parts.append((pv, MAT_PAPER if i == 0 else MAT_INK, f"pv-{i}", {
            **ped, "label": f"PersistentVolume-{i}", "kind": "PersistentVolume", "phase": "Bound" if i < 2 else "Available"
        }))
    # PVCs (front-middle cyan)
    for i, x in enumerate((-0.85, 0.55)):
        pvc = MeshBuilder()
        pvc.add_chamfer_box(x, 0.45, 1.15, 0.55, 0.32, 0.35, 0.02)
        parts.append((pvc, MAT_CYAN, f"pvc-{i}", {**ped, "label": f"PersistentVolumeClaim-{i}", "kind": "PersistentVolumeClaim"}))
    # Pod with volume mount (gold sphere + mount cylinder)
    pod = MeshBuilder()
    pod.add_sphere(1.7, 0.7, 1.15, 0.28, 12, 14)
    parts.append((pod, MAT_GOLD, "consumer-pod", {**ped, "label": "Pod", "cka": "pod"}))
    mount = MeshBuilder()
    mount.add_cylinder(1.7, 0.28, 1.15, 0.08, 0.35, 10)
    parts.append((mount, MAT_CYAN, "volume-mount", {**ped, "label": "volumeMount", "path": "/data"}))
    # Node mount stub
    node = MeshBuilder()
    node.add_chamfer_box(1.7, 0.15, 0.35, 0.7, 0.35, 0.55, 0.02)
    parts.append((node, MAT_INK, "worker-node", {**ped, "label": "Node volume attach"}))
    # Edges: SC→CSI→PV→PVC→Pod and backend→PV
    def link(a, b, name, mat_=MAT_CYAN):
        x0, y0, z0 = a
        x1, y1, z1 = b
        mx, my, mz = (x0 + x1) / 2, (y0 + y1) / 2 + 0.06, (z0 + z1) / 2
        dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
        length = math.sqrt(dx * dx + dy * dy + dz * dz) or 1
        edge = MeshBuilder()
        edge.add_box(mx, my, mz, max(0.08, length * 0.85), 0.03, 0.03)
        parts.append((edge, mat_, name, {**ped, "label": "storage-edge"}))

    link((-0.9, 1.15, -0.35), (0.9, 0.55, -0.35), "edge-sc-csi", MAT_GOLD)
    link((0.9, 0.55, -0.35), (-1.4, 0.35, 0.45), "edge-csi-pv0")
    link((0.9, 0.55, -0.35), (-0.2, 0.35, 0.45), "edge-csi-pv1")
    link((-1.4, 0.35, 0.45), (-0.85, 0.45, 1.15), "edge-pv0-pvc0")
    link((-0.2, 0.35, 0.45), (0.55, 0.45, 1.15), "edge-pv1-pvc1", MAT_GOLD)
    link((0.55, 0.45, 1.15), (1.7, 0.7, 1.15), "edge-pvc-pod", MAT_LED)
    link((-1.8, 0.15, -1.2), (-1.4, 0.35, 0.45), "edge-disk-pv0", MAT_GOLD)
    link((-0.9, 0.15, -1.2), (-0.2, 0.35, 0.45), "edge-disk-pv1", MAT_GOLD)
    # data beads along PVC→Pod
    for t in range(5):
        u = t / 4
        x = 0.55 + (1.7 - 0.55) * u
        y = 0.45 + (0.7 - 0.45) * u + 0.12 * math.sin(u * math.pi)
        z = 1.15
        bead = MeshBuilder()
        bead.add_sphere(x, y, z, 0.04, 6, 8)
        parts.append((bead, MAT_CYAN, f"io-bead-{t}", {**ped, "label": "read/write path"}))
    lod = MeshBuilder()
    lod.add_box(0, 0.15, 0, 4.4, 0.1, 2.6)
    parts.append((lod, MAT_VOID, "lod1-storage-proxy", {"il": {"lod": 1, "role": "lod-proxy"}}))
    return parts


def scene_ingress_gateway() -> list:
    """Ingress path — Client → Ingress/Gateway → Service → Endpoints/Pods (CKA networking)."""
    parts = []
    ped = {"il": {"role": "pedagogy", "topic": "ingress-gateway", "cert": "CKA", "domain": "networking"}}
    floor = MeshBuilder()
    floor.add_box(0, -0.9, 0, 5.0, 0.08, 3.2)
    parts.append((floor, MAT_VOID, "ingress-floor", {**ped, "label": "north-south-plane"}))
    # External clients (front gold spheres)
    for i, x in enumerate((-1.2, 0.0, 1.2)):
        client = MeshBuilder()
        client.add_sphere(x, 0.35, 1.35, 0.16, 10, 12)
        parts.append((client, MAT_GOLD, f"client-{i}", {**ped, "label": f"client-{i}", "proto": "HTTPS"}))
    # Ingress / Gateway controller (wide cyan bar)
    ing = MeshBuilder()
    ing.add_chamfer_box(0, 0.55, 0.45, 2.8, 0.35, 0.45, 0.03)
    parts.append((ing, MAT_CYAN, "ingress-controller", {**ped, "label": "Ingress / Gateway", "kind": "Ingress"}))
    # TLS termination LED
    tls = MeshBuilder()
    tls.add_sphere(0, 0.9, 0.45, 0.1, 8, 10)
    parts.append((tls, MAT_LED, "tls-terminate", {**ped, "label": "TLS terminate"}))
    # Host/path rules as paper chips on ingress
    for i, x in enumerate((-0.9, 0.0, 0.9)):
        rule = MeshBuilder()
        rule.add_box(x, 0.75, 0.45, 0.45, 0.08, 0.2)
        parts.append((rule, MAT_PAPER, f"rule-{i}", {**ped, "label": f"host/path-{i}", "cka": "ingress-rule"}))
    # Services (middle)
    for i, x in enumerate((-1.1, 1.1)):
        svc = MeshBuilder()
        svc.add_cylinder(x, 0.45, -0.35, 0.28, 0.4, 16)
        parts.append((svc, MAT_GOLD, f"service-{i}", {**ped, "label": f"Service-{i}", "kind": "Service", "type": "ClusterIP"}))
    # Pods / endpoints (back)
    pods = [(-1.6, -1.25), (-0.7, -1.25), (0.7, -1.25), (1.6, -1.25)]
    for i, (x, z) in enumerate(pods):
        pod = MeshBuilder()
        pod.add_sphere(x, 0.4, z, 0.18, 10, 12)
        parts.append((pod, MAT_CYAN if i % 2 == 0 else MAT_INK, f"endpoint-pod-{i}", {
            **ped, "label": f"Pod-{i}", "kind": "Pod"
        }))
    # Traffic beads: clients → ingress → services → pods
    for ci, cx in enumerate((-1.2, 0.0, 1.2)):
        for t in range(4):
            u = t / 3
            x = cx + (0 - cx) * u * 0.3
            y = 0.35 + 0.2 * u
            z = 1.35 + (0.45 - 1.35) * u
            bead = MeshBuilder()
            bead.add_sphere(x, y, z, 0.04, 6, 8)
            parts.append((bead, MAT_GOLD, f"req-{ci}-{t}", {**ped, "label": "HTTP request"}))
    for si, sx in enumerate((-1.1, 1.1)):
        for t in range(5):
            u = t / 4
            x = 0 + (sx - 0) * u
            y = 0.55 + 0.15 * math.sin(u * math.pi)
            z = 0.45 + (-0.35 - 0.45) * u
            bead = MeshBuilder()
            bead.add_sphere(x, y, z, 0.045, 6, 8)
            parts.append((bead, MAT_CYAN, f"route-{si}-{t}", {**ped, "label": "ingress→service"}))
    # service to pods
    for pi, (px, pz) in enumerate(pods):
        sx = -1.1 if px < 0 else 1.1
        for t in range(3):
            u = t / 2
            x = sx + (px - sx) * u
            y = 0.45 + 0.1 * math.sin(u * math.pi)
            z = -0.35 + (pz - (-0.35)) * u
            bead = MeshBuilder()
            bead.add_sphere(x, y, z, 0.035, 6, 8)
            parts.append((bead, MAT_LED, f"ep-{pi}-{t}", {**ped, "label": "endpoint"}))
    lod = MeshBuilder()
    lod.add_box(0, 0.12, 0, 4.2, 0.1, 2.5)
    parts.append((lod, MAT_VOID, "lod1-ingress-proxy", {"il": {"lod": 1, "role": "lod-proxy"}}))
    return parts


def scene_hpa_autoscaling() -> list:
    """HPA pedagogy — Metrics → HPA controller → Deployment replicas stretch (CKA workloads)."""
    parts = []
    ped = {"il": {"role": "pedagogy", "topic": "hpa-autoscaling", "cert": "CKA", "domain": "workloads"}}
    floor = MeshBuilder()
    floor.add_box(0, -0.9, 0, 5.0, 0.08, 3.2)
    parts.append((floor, MAT_VOID, "hpa-floor", {**ped, "label": "autoscaling-plane"}))
    # Metrics server (left gold)
    metrics = MeshBuilder()
    metrics.add_chamfer_box(-1.9, 0.55, 0.0, 0.7, 0.7, 0.7, 0.03)
    parts.append((metrics, MAT_GOLD, "metrics-server", {**ped, "label": "metrics-server", "cka": "metrics"}))
    for i in range(3):
        bar = MeshBuilder()
        h = 0.25 + i * 0.15
        bar.add_box(-1.9 - 0.15 + i * 0.15, 0.15 + h / 2, 0.4, 0.1, h, 0.08)
        parts.append((bar, MAT_CYAN, f"cpu-bar-{i}", {**ped, "label": "resource metric", "metric": "cpu|memory"}))
    # HPA controller (center cyan cylinder)
    hpa = MeshBuilder()
    hpa.add_cylinder(0, 0.7, 0.0, 0.38, 0.55, 22)
    parts.append((hpa, MAT_CYAN, "hpa-controller", {**ped, "label": "HorizontalPodAutoscaler", "kind": "HorizontalPodAutoscaler"}))
    halo = MeshBuilder()
    halo.add_cylinder(0, 0.4, 0.0, 0.55, 0.05, 22)
    parts.append((halo, MAT_GOLD, "hpa-halo", {**ped, "label": "scale loop"}))
    # Deployment / ReplicaSet spine
    deploy = MeshBuilder()
    deploy.add_chamfer_box(1.5, 0.85, -0.9, 1.6, 0.28, 0.4, 0.02)
    parts.append((deploy, MAT_PAPER, "deployment", {**ped, "label": "Deployment", "kind": "Deployment"}))
    rs = MeshBuilder()
    rs.add_chamfer_box(1.5, 0.45, -0.9, 1.4, 0.2, 0.35, 0.02)
    parts.append((rs, MAT_INK, "replicaset", {**ped, "label": "ReplicaSet", "kind": "ReplicaSet"}))
    # Replicas stretching along +X (visual scale-out)
    for i in range(5):
        x = 0.7 + i * 0.4
        z = 0.55
        # taller / brighter as "desired" grows
        scale = 0.7 + i * 0.12
        pod = MeshBuilder()
        pod.add_sphere(x, 0.35 * scale + 0.15, z, 0.14 * scale, 10, 12)
        mat_ = MAT_CYAN if i < 3 else MAT_LED
        parts.append((pod, mat_, f"replica-{i}", {
            **ped, "label": f"replica-{i}", "desired": i >= 2, "cka": "pod"
        }))
        # stretch rail under replicas
        rail = MeshBuilder()
        rail.add_box(x, 0.02, z, 0.12, 0.04, 0.5)
        parts.append((rail, MAT_GOLD if i >= 2 else MAT_VOID, f"scale-rail-{i}", {**ped, "label": "replica stretch"}))
    # Metric → HPA → Deployment arcs
    for t in range(6):
        u = t / 5
        x = -1.9 + (0 - (-1.9)) * u
        y = 0.55 + 0.35 * math.sin(u * math.pi)
        z = 0.0
        bead = MeshBuilder()
        bead.add_sphere(x, y, z, 0.045, 6, 8)
        parts.append((bead, MAT_GOLD, f"metric-hop-{t}", {**ped, "label": "metrics scrape"}))
    for t in range(6):
        u = t / 5
        x = 0 + (1.5 - 0) * u
        y = 0.7 + 0.25 * math.sin(u * math.pi)
        z = 0.0 + (-0.9 - 0.0) * u
        bead = MeshBuilder()
        bead.add_sphere(x, y, z, 0.045, 6, 8)
        parts.append((bead, MAT_CYAN, f"scale-cmd-{t}", {**ped, "label": "scale decision"}))
    # Desired vs current callouts
    desired = MeshBuilder()
    desired.add_chamfer_box(1.9, 1.35, 0.55, 0.55, 0.22, 0.3, 0.02)
    parts.append((desired, MAT_GOLD, "desired-replicas", {**ped, "label": "desiredReplicas", "value": "5"}))
    current = MeshBuilder()
    current.add_chamfer_box(0.9, 1.35, 0.55, 0.55, 0.22, 0.3, 0.02)
    parts.append((current, MAT_CYAN, "current-replicas", {**ped, "label": "currentReplicas", "value": "3"}))
    lod = MeshBuilder()
    lod.add_box(0, 0.12, 0, 4.2, 0.1, 2.5)
    parts.append((lod, MAT_VOID, "lod1-hpa-proxy", {"il": {"lod": 1, "role": "lod-proxy"}}))
    return parts



MAT_DENY = mat("il-deny", (0.86, 0.26, 0.24, 1.0), 0.1, 0.5, (0.28, 0.04, 0.03))
MAT_MUTED = mat("il-muted", (0.32, 0.36, 0.42, 1.0), 0.05, 0.8)
MAT_SHIELD = mat("il-shield", (0.369, 0.918, 0.831, 0.55), 0.05, 0.2, (0.06, 0.24, 0.2))
MAT_SECRET = mat("il-secret-gold", GOLD, 0.6, 0.22, (0.32, 0.22, 0.05))
MAT_TAINT = mat("il-taint", (0.95, 0.55, 0.18, 1.0), 0.15, 0.45, (0.25, 0.12, 0.02))


def _edge(parts, a, b, name, mat_, ped, label, thick=0.035, lift=0.06, extra=None):
    """Axis-aligned bead chain edge from a→b (kit-v2 style, readable at LOD0)."""
    x0, y0, z0 = a
    x1, y1, z1 = b
    dist = math.sqrt((x1 - x0) ** 2 + (y1 - y0) ** 2 + (z1 - z0) ** 2) or 1.0
    steps = max(3, int(dist / 0.22))
    mb = MeshBuilder()
    for t in range(steps + 1):
        u = t / steps
        mb.add_sphere(
            x0 + (x1 - x0) * u,
            y0 + (y1 - y0) * u + lift * math.sin(u * math.pi),
            z0 + (z1 - z0) * u,
            thick,
            6,
            8,
        )
    parts.append((mb, mat_, name, {**ped, "label": label, **(extra or {})}))


def scene_network_policy_isolation() -> list:
    """NetworkPolicy isolation — namespaces, pods, policy shield, allowed (cyan) vs denied (red/muted) edges."""
    parts = []
    ped = {"il": {"role": "pedagogy", "topic": "network-policy-isolation", "cert": "CKA", "domain": "networking"}}
    floor = MeshBuilder()
    floor.add_box(0, -0.9, 0, 5.4, 0.08, 3.6)
    parts.append((floor, MAT_VOID, "netpol-floor", {**ped, "label": "cluster-network-plane"}))
    # Namespace pads: frontend (left), backend (center, protected), monitoring (right)
    namespaces = [("frontend", -1.85, MAT_INK), ("backend", 0.0, MAT_INK), ("untrusted", 1.85, MAT_MUTED)]
    pod_pos = {}
    for ns, nx, m in namespaces:
        pad = MeshBuilder()
        pad.add_chamfer_box(nx, -0.7, 0, 1.55, 0.18, 2.4, 0.03)
        parts.append((pad, m, f"ns-{ns}", {**ped, "label": f"Namespace/{ns}", "kind": "Namespace"}))
        for pi, pz in enumerate((-0.6, 0.6)):
            pod = MeshBuilder()
            pod.add_sphere(nx, -0.3, pz, 0.2, 12, 14)
            pm = MAT_GOLD if ns == "backend" else (MAT_CYAN if ns == "frontend" else MAT_MUTED)
            app = {"frontend": "web", "backend": "api", "untrusted": "scanner"}[ns]
            parts.append((pod, pm, f"pod-{ns}-{pi}", {
                **ped, "label": f"Pod {app}-{pi}", "kind": "Pod", "labels": f"app={app}", "namespace": ns
            }))
            pod_pos[(ns, pi)] = (nx, -0.3, pz)
    # NetworkPolicy shield around backend: ring + translucent dome posts
    ring = MeshBuilder()
    ring.add_cylinder(0, -0.55, 0, 1.15, 0.05, 32)
    parts.append((ring, MAT_SHIELD, "netpol-shield-ring", {
        **ped, "label": "NetworkPolicy podSelector app=api", "kind": "NetworkPolicy", "policyTypes": "Ingress"
    }))
    for i in range(12):
        a = (i / 12) * math.pi * 2
        post = MeshBuilder()
        post.add_cylinder(math.cos(a) * 1.15, 0.05, math.sin(a) * 1.15, 0.035, 1.2, 8)
        parts.append((post, MAT_SHIELD, f"netpol-shield-post-{i}", {**ped, "label": "policy boundary"}))
    crown = MeshBuilder()
    crown.add_cylinder(0, 0.68, 0, 1.15, 0.04, 32, capped=False)
    parts.append((crown, MAT_SHIELD, "netpol-shield-crown", {**ped, "label": "default-deny ingress"}))
    # Policy manifest tablet
    tablet = MeshBuilder()
    tablet.add_chamfer_box(0, 1.1, -1.35, 1.2, 0.5, 0.06, 0.02)
    parts.append((tablet, MAT_PAPER, "netpol-manifest", {
        **ped, "label": "ingress.from: namespaceSelector name=frontend · ports: 8080/TCP"
    }))
    # Allowed edges: frontend → backend (cyan)
    for pi in range(2):
        _edge(parts, pod_pos[("frontend", pi)], pod_pos[("backend", pi)], f"edge-allow-{pi}", MAT_CYAN, ped,
              "ALLOW frontend→api :8080", 0.04, 0.35, {"verdict": "allow"})
    # Denied edges: untrusted → backend (red, stops at shield)
    for pi in range(2):
        sx, sy, sz = pod_pos[("untrusted", pi)]
        stop = (1.2, sy, sz * 0.9)
        _edge(parts, (sx, sy, sz), stop, f"edge-deny-{pi}", MAT_DENY, ped,
              "DENY untrusted→api (no matching rule)", 0.04, 0.25, {"verdict": "deny"})
        x = MeshBuilder()
        x.add_box(1.22, sy + 0.12, stop[2], 0.06, 0.32, 0.32)
        parts.append((x, MAT_DENY, f"deny-block-{pi}", {**ped, "label": "dropped at policy", "verdict": "deny"}))
    # Egress to DNS stays allowed (muted dashed hint)
    dns = MeshBuilder()
    dns.add_chamfer_box(0, -0.35, 1.55, 0.5, 0.3, 0.3, 0.02)
    parts.append((dns, MAT_PAPER, "kube-dns", {**ped, "label": "kube-dns :53 (egress allow)"}))
    _edge(parts, pod_pos[("backend", 1)], (0, -0.35, 1.55), "edge-egress-dns", MAT_LED, ped,
          "egress DNS allow", 0.03, 0.15, {"verdict": "allow"})
    # CNI enforcement node (policy enforced by CNI, not apiserver)
    cni = MeshBuilder()
    cni.add_cylinder(-1.85, 0.75, -1.35, 0.25, 0.25, 18)
    parts.append((cni, MAT_LED, "cni-enforcer", {**ped, "label": "CNI enforces (Calico/Cilium)", "cka": "cni"}))
    lod = MeshBuilder()
    lod.add_box(0, -0.4, 0, 5.0, 0.12, 3.0)
    parts.append((lod, MAT_VOID, "lod1-netpol-proxy", {"il": {"lod": 1, "role": "lod-proxy"}}))
    return parts


def scene_secrets_configmaps() -> list:
    """Secrets vs ConfigMaps — Pod with mounted Secret (gold/emissive) + ConfigMap (paper) volumes, env + volumeMount edges."""
    parts = []
    ped = {"il": {"role": "pedagogy", "topic": "secrets-configmaps", "cert": "CKA", "domain": "workloads"}}
    floor = MeshBuilder()
    floor.add_box(0, -0.9, 0, 5.0, 0.08, 3.2)
    parts.append((floor, MAT_VOID, "cfg-floor", {**ped, "label": "config-plane"}))
    # etcd vault (Secrets stored base64 / encrypted-at-rest optional)
    etcd = MeshBuilder()
    etcd.add_cylinder(0, 0.2, -1.25, 0.35, 0.6, 22)
    parts.append((etcd, MAT_INK, "etcd-store", {**ped, "label": "etcd (EncryptionConfiguration at rest)"}))
    # Secret object (gold, emissive vault)
    secret = MeshBuilder()
    secret.add_chamfer_box(-1.5, 0.45, -0.2, 0.8, 0.6, 0.6, 0.04)
    parts.append((secret, MAT_SECRET, "secret-db-creds", {
        **ped, "label": "Secret db-creds (type Opaque, base64)", "kind": "Secret"
    }))
    lock = MeshBuilder()
    lock.add_cylinder(-1.5, 0.92, -0.2, 0.1, 0.18, 14)
    parts.append((lock, MAT_DEE_GOLD, "secret-lock", {**ped, "label": "RBAC-gated get secrets"}))
    for i in range(3):
        key = MeshBuilder()
        key.add_box(-1.5 - 0.22 + i * 0.22, 0.45, 0.13, 0.12, 0.3, 0.04)
        parts.append((key, MAT_GOLD, f"secret-key-{i}", {**ped, "label": ["username", "password", "tls.key"][i]}))
    # ConfigMap object (paper sheets)
    cm = MeshBuilder()
    cm.add_chamfer_box(1.5, 0.4, -0.2, 0.8, 0.5, 0.6, 0.03)
    parts.append((cm, MAT_PAPER, "configmap-app-config", {
        **ped, "label": "ConfigMap app-config (plaintext)", "kind": "ConfigMap"
    }))
    for i in range(3):
        sheet = MeshBuilder()
        sheet.add_box(1.5, 0.72 + i * 0.05, -0.2 + (i - 1) * 0.06, 0.62, 0.025, 0.42)
        parts.append((sheet, MAT_PAPER, f"configmap-sheet-{i}", {
            **ped, "label": ["LOG_LEVEL", "app.properties", "nginx.conf"][i]
        }))
    # Pod (center) with container + volumes
    pod = MeshBuilder()
    pod.add_chamfer_box(0, -0.12, 1.0, 1.4, 0.22, 0.8, 0.03)
    parts.append((pod, MAT_INK, "pod-shell", {**ped, "label": "Pod api-0", "kind": "Pod"}))
    podring = MeshBuilder()
    podring.add_cylinder(0, 0.45, 1.0, 0.36, 0.04, 24, capped=False)
    parts.append((podring, MAT_CYAN, "pod-boundary", {**ped, "label": "Pod sandbox"}))
    ctr = MeshBuilder()
    ctr.add_sphere(0, 0.45, 1.0, 0.24, 12, 14)
    parts.append((ctr, MAT_CYAN, "container-app", {**ped, "label": "container app"}))
    # Volume mounts (cylinders on pod faces)
    vsec = MeshBuilder()
    vsec.add_cylinder(-0.55, 0.35, 1.0, 0.13, 0.5, 14)
    parts.append((vsec, MAT_SECRET, "volume-secret", {
        **ped, "label": "volume secret → /etc/creds (tmpfs, readOnly)", "mountPath": "/etc/creds"
    }))
    vcm = MeshBuilder()
    vcm.add_cylinder(0.55, 0.35, 1.0, 0.13, 0.5, 14)
    parts.append((vcm, MAT_PAPER, "volume-configmap", {
        **ped, "label": "volume configMap → /etc/config", "mountPath": "/etc/config"
    }))
    # env chips (envFrom / valueFrom)
    for i, (lbl, m) in enumerate((("env DB_PASS ← secretKeyRef", MAT_GOLD), ("env LOG_LEVEL ← configMapKeyRef", MAT_PAPER))):
        chip = MeshBuilder()
        chip.add_box(-0.25 + i * 0.5, 0.92, 1.0, 0.36, 0.07, 0.2)
        parts.append((chip, m, f"env-chip-{i}", {**ped, "label": lbl}))
    # volumeMount edges
    _edge(parts, (-1.5, 0.45, -0.2), (-0.55, 0.35, 1.0), "edge-secret-mount", MAT_SECRET, ped,
          "volumeMount secret", 0.045, 0.3, {"source": "Secret"})
    _edge(parts, (1.5, 0.4, -0.2), (0.55, 0.35, 1.0), "edge-configmap-mount", MAT_CYAN, ped,
          "volumeMount configMap", 0.045, 0.3, {"source": "ConfigMap"})
    _edge(parts, (0, 0.2, -1.25), (-1.5, 0.45, -0.2), "edge-etcd-secret", MAT_INK, ped,
          "stored in etcd", 0.03, 0.12)
    _edge(parts, (0, 0.2, -1.25), (1.5, 0.4, -0.2), "edge-etcd-configmap", MAT_INK, ped,
          "stored in etcd", 0.03, 0.12)
    # kubelet projection node
    kubelet = MeshBuilder()
    kubelet.add_chamfer_box(0, -0.55, 1.0, 1.8, 0.2, 1.1, 0.03)
    parts.append((kubelet, MAT_VOID, "node-kubelet", {**ped, "label": "kubelet projects volumes (tmpfs for Secret)"}))
    led = MeshBuilder()
    led.add_sphere(0.8, -0.35, 1.5, 0.06, 8, 10)
    parts.append((led, MAT_LED, "kubelet-led", {**ped, "label": "kubelet"}))
    lod = MeshBuilder()
    lod.add_box(0, 0.1, 0, 4.2, 0.1, 2.6)
    parts.append((lod, MAT_VOID, "lod1-config-proxy", {"il": {"lod": 1, "role": "lod-proxy"}}))
    return parts


def scene_scheduling_affinity() -> list:
    """Scheduling — kube-scheduler, worker nodes with affinity/taint badges, pending vs bound pods."""
    parts = []
    ped = {"il": {"role": "pedagogy", "topic": "scheduling-affinity", "cert": "CKA", "domain": "scheduling"}}
    floor = MeshBuilder()
    floor.add_box(0, -0.9, 0, 5.4, 0.08, 3.6)
    parts.append((floor, MAT_VOID, "sched-floor", {**ped, "label": "scheduling-plane"}))
    # kube-scheduler (gold cylinder, back center)
    sched = MeshBuilder()
    sched.add_cylinder(0, 0.75, -1.3, 0.38, 0.6, 24)
    parts.append((sched, MAT_GOLD, "kube-scheduler", {**ped, "label": "kube-scheduler (filter → score → bind)", "cka": "scheduler"}))
    halo = MeshBuilder()
    halo.add_cylinder(0, 0.4, -1.3, 0.6, 0.05, 24)
    parts.append((halo, MAT_CYAN, "scheduler-halo", {**ped, "label": "scheduling cycle"}))
    # filter/score phase chips
    for i, lbl in enumerate(("Filter (predicates)", "Score (priorities)", "Bind")):
        chip = MeshBuilder()
        chip.add_box(-0.55 + i * 0.55, 1.22, -1.3, 0.45, 0.08, 0.18)
        parts.append((chip, MAT_PAPER if i < 2 else MAT_LED, f"sched-phase-{i}", {**ped, "label": lbl}))
    # Worker nodes with badges
    nodes = [
        ("node-a", -1.8, {"labels": "disktype=ssd zone=us-east-1a", "taint": None}, MAT_CYAN),
        ("node-b", 0.0, {"labels": "zone=us-east-1b", "taint": "gpu=true:NoSchedule"}, MAT_INK),
        ("node-c", 1.8, {"labels": "disktype=hdd", "taint": "maintenance:NoExecute"}, MAT_INK),
    ]
    for name, nx, meta, m in nodes:
        n = MeshBuilder()
        n.add_chamfer_box(nx, -0.35, 0.35, 1.2, 0.7, 1.0, 0.04)
        parts.append((n, m, name, {**ped, "label": name, "kind": "Node", **{k: v for k, v in meta.items() if v}}))
        badge = MeshBuilder()
        badge.add_box(nx - 0.3, 0.08, 0.86, 0.45, 0.14, 0.04)
        parts.append((badge, MAT_LED if "ssd" in meta["labels"] else MAT_PAPER, f"{name}-label-badge", {
            **ped, "label": meta["labels"], "badge": "nodeLabel"
        }))
        if meta["taint"]:
            t = MeshBuilder()
            t.add_cylinder(nx + 0.38, 0.12, 0.86, 0.12, 0.06, 6)
            parts.append((t, MAT_TAINT, f"{name}-taint", {**ped, "label": f"taint {meta['taint']}", "badge": "taint"}))
            tt = MeshBuilder()
            tt.add_box(nx + 0.38, 0.12, 0.9, 0.04, 0.16, 0.02)
            parts.append((tt, MAT_DENY, f"{name}-taint-mark", {**ped, "label": "repels pods without toleration"}))
    # Bound pod on node-a (nodeAffinity disktype=ssd satisfied)
    bound = MeshBuilder()
    bound.add_sphere(-1.8, 0.28, 0.35, 0.22, 12, 14)
    parts.append((bound, MAT_CYAN, "pod-bound-affinity", {
        **ped, "label": "Pod web (nodeAffinity disktype=ssd) → Bound node-a", "phase": "Running", "nodeName": "node-a"
    }))
    # Pod with toleration bound to node-b
    tol = MeshBuilder()
    tol.add_sphere(0.0, 0.28, 0.35, 0.22, 12, 14)
    parts.append((tol, MAT_GOLD, "pod-bound-toleration", {
        **ped, "label": "Pod trainer (toleration gpu=true:NoSchedule) → Bound node-b", "phase": "Running", "nodeName": "node-b"
    }))
    tring = MeshBuilder()
    tring.add_cylinder(0.0, 0.28, 0.35, 0.3, 0.03, 20, capped=False)
    parts.append((tring, MAT_TAINT, "toleration-ring", {**ped, "label": "tolerations[] matches taint"}))
    # Pending pod hovering (no node satisfies requiredDuringScheduling)
    pend = MeshBuilder()
    pend.add_sphere(1.0, 1.25, 1.35, 0.22, 12, 14)
    parts.append((pend, MAT_MUTED, "pod-pending", {
        **ped, "label": "Pod db (nodeAffinity disktype=nvme) → Pending · 0/3 nodes available", "phase": "Pending"
    }))
    pend_note = MeshBuilder()
    pend_note.add_chamfer_box(1.0, 1.7, 1.35, 0.9, 0.22, 0.06, 0.02)
    parts.append((pend_note, MAT_DENY, "event-failed-scheduling", {
        **ped, "label": "Event FailedScheduling: node(s) didn't match affinity / had untolerated taint"
    }))
    # Scheduler decision edges
    _edge(parts, (0, 0.75, -1.3), (-1.8, 0.28, 0.35), "edge-bind-node-a", MAT_CYAN, ped,
          "bind → node-a (affinity score)", 0.04, 0.45, {"verdict": "bind"})
    _edge(parts, (0, 0.75, -1.3), (0.0, 0.28, 0.35), "edge-bind-node-b", MAT_GOLD, ped,
          "bind → node-b (tolerates taint)", 0.04, 0.4, {"verdict": "bind"})
    _edge(parts, (1.0, 1.25, 1.35), (1.8, 0.1, 0.5), "edge-reject-node-c", MAT_DENY, ped,
          "filtered: NoExecute taint + label mismatch", 0.035, 0.15, {"verdict": "reject"})
    _edge(parts, (0, 0.75, -1.3), (1.0, 1.25, 1.35), "edge-sched-pending", MAT_MUTED, ped,
          "queued: unschedulable", 0.03, 0.2, {"verdict": "pending"})
    lod = MeshBuilder()
    lod.add_box(0, -0.2, 0, 5.0, 0.12, 3.0)
    parts.append((lod, MAT_VOID, "lod1-sched-proxy", {"il": {"lod": 1, "role": "lod-proxy"}}))
    return parts


# ── AWS SAA / CCP spatial track (2026-10-06) ──────────────────────────────
# Naming contract for interactive sims (docs/assets/il-immersive-sims.js):
#   az-a-* / az-b-*  → per-AZ resources (sim tints them on AZ failure)
#   sim-*            → hidden until a sim state reveals them (e.g. ASG surge)
#   gate-<id>-*      → IAM evaluation gates (sim lights the gate that decides)
MAT_AWS_ORANGE = mat("il-aws-orange", (0.96, 0.60, 0.16, 1.0), 0.25, 0.4, (0.22, 0.11, 0.02))


def _rail_frame(parts, cx, cy, cz, sx, sz, name, mat_, ped, label, rail=0.045):
    """Flat rectangular boundary (four rails) — readable VPC/subnet edge that never occludes contents."""
    mb = MeshBuilder()
    hx, hz = sx / 2, sz / 2
    mb.add_box(cx, cy, cz - hz, sx, rail, rail)
    mb.add_box(cx, cy, cz + hz, sx, rail, rail)
    mb.add_box(cx - hx, cy, cz, rail, rail, sz)
    mb.add_box(cx + hx, cy, cz, rail, rail, sz)
    parts.append((mb, mat_, name, {**ped, "label": label}))


def scene_aws_vpc_multi_az() -> list:
    """AWS SAA — VPC across two AZs: IGW → ALB → ASG EC2 (private app subnets) → RDS Multi-AZ (sync standby)."""
    parts = []
    ped = {"il": {"role": "pedagogy", "topic": "aws-vpc-multi-az", "cert": "AWS SAA-C03 / CLF-C02",
                  "domain": "resilient-architectures"}}
    floor = MeshBuilder()
    floor.add_box(0, -0.92, 0.1, 5.8, 0.08, 4.6)
    parts.append((floor, MAT_VOID, "region-floor", {**ped, "label": "Region us-east-1"}))
    _rail_frame(parts, 0, -0.84, 0.1, 5.5, 3.5, "vpc-boundary", MAT_AWS_ORANGE, ped, "VPC 10.0.0.0/16")
    rows = (("public", -1.05, MAT_CYAN, "10.0.{n}.0/24 public (route 0.0.0.0/0 → IGW)"),
            ("app", 0.1, MAT_INK, "10.0.1{n}.0/24 private app (0.0.0.0/0 → NAT)"),
            ("data", 1.2, MAT_INK, "10.0.2{n}.0/24 private data (no internet route)"))
    for az, ax, n in (("a", -1.38, 1), ("b", 1.38, 2)):
        pad = MeshBuilder()
        pad.add_chamfer_box(ax, -0.82, 0.1, 2.5, 0.06, 3.3, 0.02)
        parts.append((pad, MAT_INK, f"az-{az}-pad", {**ped, "label": f"Availability Zone us-east-1{az}", "kind": "AZ"}))
        for row, rz, m, lbl in rows:
            tile = MeshBuilder()
            tile.add_chamfer_box(ax, -0.74, rz, 2.25, 0.07, 0.82, 0.02)
            parts.append((tile, m if row == "public" else MAT_MUTED, f"az-{az}-subnet-{row}",
                          {**ped, "label": lbl.format(n=n), "kind": "Subnet"}))
    # Internet gateway + users outside the VPC
    users = MeshBuilder()
    users.add_sphere(0, 0.55, -2.35, 0.2, 12, 14)
    parts.append((users, MAT_PAPER, "internet-users", {**ped, "label": "Internet clients"}))
    igw = MeshBuilder()
    igw.add_cylinder(0, 0.05, -1.82, 0.26, 0.42, 6)
    parts.append((igw, MAT_AWS_ORANGE, "igw", {**ped, "label": "Internet Gateway (one per VPC, HA by design)"}))
    _edge(parts, (0, 0.5, -2.3), (0, 0.15, -1.85), "edge-users-igw", MAT_PAPER, ped, "HTTPS 443", 0.035, 0.1)
    # ALB spans both public subnets (one node per AZ)
    alb = MeshBuilder()
    alb.add_chamfer_box(0, -0.42, -1.05, 3.9, 0.14, 0.26, 0.02)
    parts.append((alb, MAT_GOLD, "alb", {**ped, "label": "Application Load Balancer (cross-zone, health checks)"}))
    for az, ax in (("a", -1.38), ("b", 1.38)):
        node = MeshBuilder()
        node.add_sphere(ax, -0.2, -1.05, 0.16, 12, 14)
        parts.append((node, MAT_LED, f"az-{az}-alb-node", {**ped, "label": f"ALB node us-east-1{az}"}))
        nat = MeshBuilder()
        nat.add_cylinder(ax + (-0.82 if az == "a" else 0.82), -0.5, -1.05, 0.15, 0.32, 14)
        parts.append((nat, MAT_AWS_ORANGE, f"az-{az}-nat", {**ped, "label": f"NAT gateway (zonal) us-east-1{az}"}))
    _edge(parts, (0, 0.0, -1.8), (-1.38, -0.2, -1.05), "edge-igw-alb-a", MAT_CYAN, ped, "IGW → ALB", 0.035, 0.2)
    _edge(parts, (0, 0.0, -1.8), (1.38, -0.2, -1.05), "edge-igw-alb-b", MAT_CYAN, ped, "IGW → ALB", 0.035, 0.2)
    # ASG boundary across both app subnets
    _rail_frame(parts, 0, -0.62, 0.1, 5.1, 0.95, "asg-boundary", MAT_GOLD, ped,
                "Auto Scaling group (min 2 · desired 4 · max 6) spread across AZs", 0.03)
    for az, ax in (("a", -1.38), ("b", 1.38)):
        for i, dx in enumerate((-0.48, 0.48)):
            ec2 = MeshBuilder()
            ec2.add_chamfer_box(ax + dx, -0.42, 0.1, 0.5, 0.42, 0.42, 0.04)
            parts.append((ec2, MAT_CYAN, f"az-{az}-ec2-{i}", {
                **ped, "label": f"EC2 web-{az}{i} (target healthy)", "kind": "EC2"}))
            _edge(parts, (ax, -0.25, -1.0), (ax + dx, -0.2, 0.05), f"az-{az}-edge-alb-ec2-{i}", MAT_CYAN, ped,
                  "ALB → target :8080", 0.03, 0.15)
        # Hidden surge capacity — revealed when the other AZ fails and the ASG rebalances here
        for i, dz in enumerate((-0.3, 0.3)):
            surge = MeshBuilder()
            surge.add_chamfer_box(ax + (0.0), -0.42, 0.1 + dz, 0.34, 0.3, 0.26, 0.03)
            parts.append((surge, MAT_LED, f"sim-az-{az}-ec2-surge-{i}", {
                **ped, "label": f"ASG replacement instance in us-east-1{az}", "simOnly": True}))
    # RDS Multi-AZ: primary in a, synchronous standby in b
    for az, ax, m, role in (("a", -1.38, MAT_GOLD, "primary (writer)"), ("b", 1.38, MAT_INK, "standby (sync, no reads)")):
        db = MeshBuilder()
        db.add_cylinder(ax, -0.38, 1.2, 0.34, 0.52, 24)
        parts.append((db, m, f"az-{az}-rds", {**ped, "label": f"RDS {role} us-east-1{az}", "kind": "RDS"}))
        ring = MeshBuilder()
        ring.add_cylinder(ax, -0.08, 1.2, 0.36, 0.04, 24, capped=False)
        parts.append((ring, MAT_LED if az == "a" else MAT_MUTED, f"az-{az}-rds-role-ring",
                      {**ped, "label": "writer endpoint" if az == "a" else "standby"}))
        for i, dx in enumerate((-0.48, 0.48)):
            _edge(parts, (ax + dx, -0.3, 0.3), (-1.38, -0.2, 1.05), f"az-{az}-edge-ec2-db-{i}", MAT_INK, ped,
                  "app → RDS endpoint :5432", 0.025, 0.12)
    _edge(parts, (-1.04, -0.38, 1.2), (1.04, -0.38, 1.2), "edge-rds-sync-replication", MAT_GOLD, ped,
          "synchronous replication (Multi-AZ)", 0.04, 0.18)
    endpoint = MeshBuilder()
    endpoint.add_chamfer_box(0, 0.25, 1.75, 1.5, 0.2, 0.06, 0.02)
    parts.append((endpoint, MAT_PAPER, "rds-endpoint-dns", {
        **ped, "label": "mydb.xxxx.us-east-1.rds.amazonaws.com (CNAME flips on failover)"}))
    return parts


def _gate(parts, gx, gid, mat_, ped, label, tablet_label):
    """IAM evaluation gate: two posts + lintel + policy tablet; every mesh prefixed gate-<gid>-."""
    for side, dz in (("l", -0.55), ("r", 0.55)):
        post = MeshBuilder()
        post.add_chamfer_box(gx, -0.25, dz, 0.16, 1.2, 0.16, 0.02)
        parts.append((post, mat_, f"gate-{gid}-post-{side}", {**ped, "label": label}))
    lintel = MeshBuilder()
    lintel.add_chamfer_box(gx, 0.42, 0, 0.2, 0.14, 1.3, 0.02)
    parts.append((lintel, mat_, f"gate-{gid}-lintel", {**ped, "label": label}))
    tablet = MeshBuilder()
    tablet.add_chamfer_box(gx, 0.82, 0, 0.06, 0.42, 0.9, 0.02)
    parts.append((tablet, MAT_PAPER, f"gate-{gid}-policy", {**ped, "label": tablet_label}))


def scene_aws_iam_policy_eval() -> list:
    """AWS IAM policy evaluation — request walks Deny → SCP/RCP → resource policy → identity → boundary → session gates."""
    parts = []
    ped = {"il": {"role": "pedagogy", "topic": "aws-iam-policy-eval", "cert": "AWS SAA-C03 / CLF-C02",
                  "domain": "secure-architectures"}}
    floor = MeshBuilder()
    floor.add_box(0, -0.9, 0, 6.0, 0.08, 3.2)
    parts.append((floor, MAT_VOID, "iam-floor", {**ped, "label": "IAM policy evaluation (single account)"}))
    lane = MeshBuilder()
    lane.add_chamfer_box(-0.1, -0.82, 0, 5.4, 0.06, 0.7, 0.02)
    parts.append((lane, MAT_INK, "iam-request-lane", {**ped, "label": "request context"}))
    req = MeshBuilder()
    req.add_sphere(-2.55, -0.3, 0, 0.24, 14, 16)
    parts.append((req, MAT_PAPER, "iam-request", {
        **ped, "label": "Request: principal=role/app · action=s3:DeleteObject · resource=arn:aws:s3:::prod-bucket/*"}))
    gates = (
        (-1.75, "explicit-deny", MAT_DENY, "1 · Any explicit Deny?", "\"Effect\": \"Deny\" in ANY policy wins"),
        (-0.95, "scp", MAT_AWS_ORANGE, "2 · Organizations SCP / RCP allow?", "SCPs cap the account; never grant"),
        (-0.15, "resource-policy", MAT_GOLD, "3 · Resource-based policy allow?", "bucket policy Principal=arn (same account)"),
        (0.65, "identity-policy", MAT_CYAN, "4 · Identity-based policy allow?", "role / user / group policies"),
        (1.45, "permission-boundary", MAT_LED, "5 · Permissions boundary allow?", "boundary = max, never grants"),
        (2.2, "session-policy", MAT_MUTED, "6 · Session policy allow?", "AssumeRole Policy / federation"),
    )
    prev = (-2.3, -0.3, 0)
    for gx, gid, m, lbl, tab in gates:
        _gate(parts, gx, gid, m, ped, lbl, tab)
        _edge(parts, prev, (gx - 0.12, -0.3, 0), f"flow-to-{gid}", MAT_CYAN, ped, "evaluate next", 0.03, 0.06)
        prev = (gx + 0.12, -0.3, 0)
    # Decision pedestals at the end of the lane
    for dz, did, m, lbl in ((-0.95, "allow", MAT_CYAN, "ALLOW"),
                            (0.0, "implicit-deny", MAT_MUTED, "implicit deny (no matching Allow)"),
                            (0.95, "explicit-deny", MAT_DENY, "EXPLICIT DENY")):
        ped_ = MeshBuilder()
        ped_.add_cylinder(2.75, -0.62, dz, 0.24, 0.36, 20)
        parts.append((ped_, m, f"decision-{did}", {**ped, "label": lbl, "kind": "Decision"}))
        orb = MeshBuilder()
        orb.add_sphere(2.75, -0.3, dz, 0.13, 10, 12)
        parts.append((orb, m, f"decision-{did}-orb", {**ped, "label": lbl}))
    # Deny short-circuit rail: from the deny gate straight to the explicit-deny pedestal
    _edge(parts, (-1.75, 0.55, 0.55), (2.75, -0.2, 0.95), "deny-short-circuit", MAT_DENY, ped,
          "explicit Deny short-circuits evaluation", 0.03, 0.5)
    return parts


def scene_node_troubleshoot() -> list:
    """Worker node cutaway (CKA Troubleshooting 30%) — systemd → kubelet → CRI socket → containerd → CNI conf,
    node lease to the API server, eviction-ranked pods, nodefs gauge, journald pages. Added 2026-10-22."""
    parts = []
    ped = {"il": {"role": "pedagogy", "topic": "node-troubleshoot", "cert": "CKA", "domain": "troubleshooting"}}
    floor = MeshBuilder()
    floor.add_box(0, -0.9, 0, 5.6, 0.08, 3.6)
    parts.append((floor, MAT_VOID, "node-floor", {**ped, "label": "worker node-01 (cutaway)"}))
    chassis = MeshBuilder()
    chassis.add_chamfer_box(-0.35, -0.62, 0.0, 3.9, 0.42, 2.7, 0.05)
    parts.append((chassis, MAT_INK, "node-chassis", {**ped, "label": "Node/node-01", "kind": "Node"}))
    lamp = MeshBuilder()
    lamp.add_sphere(-2.05, 0.05, 1.05, 0.15, 12, 14)
    parts.append((lamp, MAT_LED, "node-ready-lamp", {**ped, "label": "condition Ready", "kind": "NodeCondition"}))
    # systemd supervises the kubelet unit (ring) — the unit drop-in and kubelet config are paper tablets
    ring = MeshBuilder()
    ring.add_cylinder(-1.35, -0.28, -0.35, 0.52, 0.05, 32, capped=False)
    parts.append((ring, MAT_SHIELD, "systemd-ring", {**ped, "label": "systemd (PID 1) supervises kubelet.service"}))
    kubelet = MeshBuilder()
    kubelet.add_cylinder(-1.35, 0.05, -0.35, 0.34, 0.62, 24)
    parts.append((kubelet, MAT_GOLD, "kubelet", {**ped, "label": "kubelet", "kind": "systemd unit", "path": "/usr/bin/kubelet"}))
    kled = MeshBuilder()
    kled.add_sphere(-1.35, 0.46, -0.35, 0.09, 8, 10)
    parts.append((kled, MAT_LED, "kubelet-led", {**ped, "label": "kubelet active (running)"}))
    unit = MeshBuilder()
    unit.add_chamfer_box(-1.35, 0.42, -1.12, 1.05, 0.46, 0.06, 0.02)
    parts.append((unit, MAT_PAPER, "kubelet-unit", {
        **ped, "label": "kubelet.service.d/10-kubeadm.conf · ExecStart=/usr/bin/kubelet …"
    }))
    cfg = MeshBuilder()
    cfg.add_chamfer_box(-2.2, 0.32, -1.12, 0.55, 0.36, 0.06, 0.02)
    parts.append((cfg, MAT_PAPER, "kubelet-config", {**ped, "label": "/var/lib/kubelet/config.yaml (evictionHard)"}))
    # CRI: kubelet → unix socket → containerd → CNI conf
    sock = MeshBuilder()
    sock.add_sphere(-0.25, -0.05, -0.35, 0.11, 10, 12)
    parts.append((sock, MAT_CRYSTAL, "cri-socket", {**ped, "label": "unix:///run/containerd/containerd.sock"}))
    _edge(parts, (-1.0, -0.05, -0.35), (-0.36, -0.05, -0.35), "edge-kubelet-cri", MAT_CYAN, ped, "CRI gRPC", 0.035, 0.05)
    ctr = MeshBuilder()
    ctr.add_cylinder(0.55, -0.02, -0.35, 0.3, 0.5, 20)
    parts.append((ctr, MAT_CYAN, "containerd", {**ped, "label": "containerd (CRI runtime)", "kind": "systemd unit"}))
    _edge(parts, (-0.14, -0.05, -0.35), (0.25, -0.05, -0.35), "edge-cri-containerd", MAT_CYAN, ped, "CRI socket", 0.035, 0.05)
    cni = MeshBuilder()
    cni.add_chamfer_box(1.25, 0.32, -1.05, 0.62, 0.4, 0.06, 0.02)
    parts.append((cni, MAT_PAPER, "cni-conf", {**ped, "label": "/etc/cni/net.d/10-calico.conflist"}))
    plug = MeshBuilder()
    plug.add_cylinder(1.25, -0.2, -0.75, 0.12, 0.3, 12)
    parts.append((plug, MAT_LED, "cni-plugin", {**ped, "label": "/opt/cni/bin (pod sandbox networking)"}))
    _edge(parts, (0.85, -0.05, -0.45), (1.2, -0.12, -0.72), "edge-containerd-cni", MAT_CYAN, ped, "sandbox → CNI ADD", 0.03, 0.08)
    # Pods on the node, left→right in eviction order (BestEffort first)
    pods = [("pod-guaranteed", -0.9, "Guaranteed"), ("pod-burstable", -0.2, "Burstable"),
            ("pod-besteffort-0", 0.5, "BestEffort"), ("pod-besteffort-1", 1.2, "BestEffort")]
    for name, x, qos in pods:
        pod = MeshBuilder()
        pod.add_sphere(x, -0.18, 0.75, 0.19, 12, 14)
        m = MAT_GOLD if qos == "Guaranteed" else (MAT_CYAN if qos == "Burstable" else MAT_MUTED)
        parts.append((pod, m, name, {**ped, "label": f"Pod ({qos})", "kind": "Pod", "qosClass": qos}))
    # nodefs gauge: 3 fill segments always, 2 sim-only segments revealed under DiskPressure
    frame = MeshBuilder()
    frame.add_chamfer_box(1.25, 0.2, 0.35, 0.36, 1.1, 0.3, 0.02)
    parts.append((frame, MAT_SHIELD, "disk-gauge", {**ped, "label": "nodefs (/var/lib) — evictionHard nodefs.available<10%"}))
    for i in range(5):
        seg = MeshBuilder()
        seg.add_box(1.25, -0.24 + i * 0.2, 0.35, 0.26, 0.15, 0.22)
        nm = f"disk-fill-{i}" if i < 3 else f"sim-disk-fill-{i}"
        parts.append((seg, MAT_TAINT if i >= 3 else MAT_CYAN, nm, {
            **ped, "label": f"nodefs used {20 * (i + 1)}%", **({"simOnly": True} if i >= 3 else {})
        }))
    # journald: the evidence stack
    for i in range(3):
        page = MeshBuilder()
        page.add_chamfer_box(-2.2, -0.25 + i * 0.09, 0.2, 0.62, 0.04, 0.45, 0.01)
        parts.append((page, MAT_PAPER, f"journal-page-{i}", {**ped, "label": "journalctl -u kubelet"}))
    # Control plane (remote): API server + node lifecycle controller; kubelet renews its Lease
    api = MeshBuilder()
    api.add_chamfer_box(0.15, 0.95, -1.45, 0.85, 0.5, 0.4, 0.03)
    parts.append((api, MAT_CYAN, "control-plane-api", {**ped, "label": "kube-apiserver (controlplane)"}))
    nlc = MeshBuilder()
    nlc.add_cylinder(1.05, 0.95, -1.45, 0.17, 0.4, 16)
    parts.append((nlc, MAT_GOLD, "node-lifecycle-controller", {
        **ped, "label": "node lifecycle controller (kube-controller-manager)"
    }))
    _edge(parts, (-1.35, 0.5, -0.5), (-0.2, 0.92, -1.4), "edge-node-lease", MAT_LED, ped,
          "Lease kube-node-lease/node-01 renew (~10s) + NodeStatus", 0.035, 0.18)
    flag = MeshBuilder()
    flag.add_cylinder(-2.05, 0.45, 1.05, 0.02, 0.7, 8)
    flag.add_box(-1.88, 0.68, 1.05, 0.32, 0.2, 0.03)
    parts.append((flag, MAT_TAINT, "sim-taint-flag", {
        **ped, "label": "taint node.kubernetes.io/{unreachable|not-ready|disk-pressure}", "simOnly": True
    }))
    lod = MeshBuilder()
    lod.add_box(-0.3, -0.5, 0, 4.6, 0.12, 3.0)
    parts.append((lod, MAT_VOID, "lod1-node-proxy", {"il": {"lod": 1, "role": "lod-proxy"}}))
    return parts


def scene_service_dns() -> list:
    """Service → EndpointSlice → Pod + CoreDNS cutaway (CKA Troubleshooting 30% / Services & Networking).
    Namespace plates shop · kube-system · data; client pod with resolv.conf search path; Service api (VIP, port →
    targetPort tag, selector beads, EndpointSlice tablet, two api pods with containerPort 8080); kube-dns Service →
    CoreDNS replicas + Corefile ConfigMap; namespace egress NetworkPolicy wall; Service db in ns data.
    sim-* parts are revealed only by the rules engine. Added 2026-10-23."""
    parts = []
    ped = {"il": {"role": "pedagogy", "topic": "service-dns", "cert": "CKA", "domain": "troubleshooting"}}
    floor = MeshBuilder()
    floor.add_box(0, -0.9, 0, 6.2, 0.08, 3.8)
    parts.append((floor, MAT_VOID, "dns-floor", {**ped, "label": "cluster (Service + DNS cutaway)"}))
    # Namespace plates
    for name, cx, cz, sx, sz, label in (("ns-shop", -1.55, 0.55, 2.7, 2.2, "Namespace shop"),
                                        ("ns-kube-system", 1.45, -0.85, 2.6, 1.6, "Namespace kube-system"),
                                        ("ns-data", 1.45, 1.0, 2.6, 1.1, "Namespace data")):
        plate = MeshBuilder()
        plate.add_chamfer_box(cx, -0.8, cz, sx, 0.08, sz, 0.03)
        parts.append((plate, MAT_INK, name, {**ped, "label": label, "kind": "Namespace"}))
    # Client pod (web) + its /etc/resolv.conf
    client = MeshBuilder()
    client.add_sphere(-2.45, -0.4, 1.15, 0.24, 12, 14)
    parts.append((client, MAT_CYAN, "client-pod", {**ped, "label": "Pod web (ns shop) — the client", "kind": "Pod"}))
    resolv = MeshBuilder()
    resolv.add_chamfer_box(-2.45, 0.12, 1.45, 0.9, 0.42, 0.05, 0.02)
    parts.append((resolv, MAT_PAPER, "resolv-conf", {
        **ped, "label": "/etc/resolv.conf · nameserver 10.96.0.10 · search shop.svc.cluster.local svc.cluster.local cluster.local · options ndots:5"
    }))
    # Service api: VIP ring, port tag, selector, EndpointSlice tablet, pods
    vip = MeshBuilder()
    vip.add_cylinder(-1.45, -0.55, 0.55, 0.36, 0.14, 28)
    parts.append((vip, MAT_GOLD, "svc-api", {**ped, "label": "Service api · ClusterIP 10.96.88.20:80", "kind": "Service"}))
    port = MeshBuilder()
    port.add_chamfer_box(-1.45, -0.2, 0.55, 0.5, 0.18, 0.18, 0.02)
    parts.append((port, MAT_PAPER, "svc-api-port", {**ped, "label": "port 80 → targetPort (must equal containerPort 8080)"}))
    sel = MeshBuilder()
    sel.add_chamfer_box(-1.45, 0.05, 0.55, 0.42, 0.12, 0.12, 0.02)
    parts.append((sel, MAT_CRYSTAL, "svc-api-selector", {**ped, "label": "selector app=api"}))
    eps = MeshBuilder()
    eps.add_chamfer_box(-1.45, -0.1, -0.15, 0.8, 0.5, 0.06, 0.02)
    parts.append((eps, MAT_PAPER, "endpointslice-api", {
        **ped, "label": "EndpointSlice api-xxxxx (kubernetes.io/service-name=api)", "kind": "EndpointSlice"
    }))
    _edge(parts, (-2.25, -0.4, 1.05), (-1.75, -0.5, 0.65), "edge-client-api", MAT_CYAN, ped, "web → api:80 (via the ClusterIP)", 0.03, 0.08)
    for i, x in enumerate((-0.95, -0.35)):
        pod = MeshBuilder()
        pod.add_sphere(x, -0.45, 1.25, 0.2, 12, 14)
        parts.append((pod, MAT_CYAN, f"api-pod-{i}", {**ped, "label": f"Pod api-{i} (labels app=api)", "kind": "Pod"}))
        cp = MeshBuilder()
        cp.add_box(x, -0.18, 1.25, 0.16, 0.1, 0.16)
        parts.append((cp, MAT_LED, f"container-port-{i}", {**ped, "label": "containerPort 8080 (listening)"}))
        _edge(parts, (-1.2, -0.5, 0.7), (x, -0.45, 1.08), f"edge-svc-pod-{i}", MAT_CYAN, ped, "kube-proxy DNAT → endpoint", 0.03, 0.06)
    kp = MeshBuilder()
    kp.add_chamfer_box(-0.6, -0.68, 0.2, 0.9, 0.08, 0.36, 0.02)
    parts.append((kp, MAT_SHIELD, "kube-proxy-rules", {**ped, "label": "kube-proxy rules (ClusterIP → endpoints; REJECT when none)"}))
    # kube-system: kube-dns Service → CoreDNS replicas, Corefile ConfigMap
    kdns = MeshBuilder()
    kdns.add_cylinder(0.6, -0.55, -0.85, 0.3, 0.14, 24)
    parts.append((kdns, MAT_GOLD, "svc-kube-dns", {**ped, "label": "Service kube-dns · 10.96.0.10:53 UDP/TCP", "kind": "Service"}))
    for i, x in enumerate((1.4, 2.1)):
        cd = MeshBuilder()
        cd.add_cylinder(x, -0.42, -0.95, 0.2, 0.46, 18)
        parts.append((cd, MAT_CYAN, f"coredns-{i}", {**ped, "label": f"Pod coredns-{i} (k8s-app=kube-dns)", "kind": "Pod"}))
        ring = MeshBuilder()
        ring.add_cylinder(x, -0.42, -0.95, 0.3, 0.05, 24, capped=False)
        parts.append((ring, MAT_TAINT, f"sim-crash-ring-{i}", {**ped, "label": "CrashLoopBackOff", "simOnly": True}))
    corefile = MeshBuilder()
    corefile.add_chamfer_box(1.75, 0.15, -1.5, 1.0, 0.5, 0.06, 0.02)
    parts.append((corefile, MAT_PAPER, "corefile", {
        **ped, "label": "ConfigMap coredns · Corefile (.:53 { errors health kubernetes cluster.local … forward . /etc/resolv.conf cache })",
        "kind": "ConfigMap"
    }))
    _edge(parts, (-2.3, -0.2, 1.0), (0.45, -0.5, -0.8), "edge-client-dns", MAT_LED, ped, "DNS query UDP/TCP 53 → kube-dns", 0.03, 0.35)
    # Namespace egress NetworkPolicy wall (between shop and kube-system); sim-only when DNS egress is blocked
    wall = MeshBuilder()
    wall.add_chamfer_box(-0.15, -0.35, -0.45, 0.08, 0.8, 1.2, 0.02)
    parts.append((wall, MAT_DENY, "sim-netpol-wall", {
        **ped, "label": "NetworkPolicy default-deny-egress (ns shop) — no rule to kube-dns:53", "simOnly": True
    }))
    np = MeshBuilder()
    np.add_chamfer_box(-2.55, -0.55, -0.2, 0.55, 0.3, 0.06, 0.02)
    parts.append((np, MAT_SHIELD, "netpol-tablet", {**ped, "label": "NetworkPolicies in ns shop", "kind": "NetworkPolicy"}))
    # ns data: Service db + pod
    db = MeshBuilder()
    db.add_cylinder(1.0, -0.55, 1.0, 0.28, 0.14, 24)
    parts.append((db, MAT_GOLD, "svc-db", {**ped, "label": "Service db (ns data) · db.data.svc.cluster.local:5432", "kind": "Service"}))
    dbp = MeshBuilder()
    dbp.add_cylinder(1.9, -0.45, 1.0, 0.22, 0.42, 18)
    parts.append((dbp, MAT_CYAN, "db-pod", {**ped, "label": "Pod db-0 (ns data)", "kind": "Pod"}))
    _edge(parts, (1.25, -0.5, 1.0), (1.7, -0.45, 1.0), "edge-db-pod", MAT_CYAN, ped, "db → db-0", 0.03, 0.05)
    _edge(parts, (-2.2, -0.45, 1.3), (0.75, -0.5, 1.1), "edge-client-db", MAT_CYAN, ped, "web → db (needs the right name: db.data)", 0.03, 0.3)
    nx = MeshBuilder()
    nx.add_cylinder(-2.95, 0.2, 1.15, 0.02, 0.8, 8)
    nx.add_box(-2.78, 0.48, 1.15, 0.32, 0.2, 0.03)
    parts.append((nx, MAT_DENY, "sim-nxdomain-flag", {**ped, "label": "NXDOMAIN: db.shop.svc.cluster.local", "simOnly": True}))
    lod = MeshBuilder()
    lod.add_box(0, -0.75, 0, 5.6, 0.12, 3.2)
    parts.append((lod, MAT_VOID, "lod1-dns-proxy", {"il": {"lod": 1, "role": "lod-proxy"}}))
    return parts


def scene_cks_pod_security() -> list:
    """CKS security cutaway (Pod Security Admission · securityContext/seccomp · NetworkPolicy default-deny ·
    ServiceAccount least privilege · API audit log). kube-apiserver with its PSA admission gate and audit backend;
    namespace payments (PSA label tablet, payments-api pod in a securityContext shell above a seccomp filter over
    the node kernel, its ServiceAccount token, Secret db-creds, default-deny wall); namespace frontend (allowed
    client) and namespace default (attacker pod); RBAC binding tablet + the cluster-wide Secrets vault.
    sim-* parts are revealed only by the rules engine. Added 2026-10-29 (first CKS asset)."""
    parts = []
    ped = {"il": {"role": "pedagogy", "topic": "cks-pod-security", "cert": "CKS", "domain": "security"}}
    floor = MeshBuilder()
    floor.add_box(0, -0.9, 0, 6.4, 0.08, 4.0)
    parts.append((floor, MAT_VOID, "cks-floor", {**ped, "label": "cluster (CKS security cutaway)"}))
    # Control plane: kube-apiserver, PSA admission gate, audit policy + audit log backend
    cp = MeshBuilder()
    cp.add_chamfer_box(-2.35, -0.8, -1.05, 1.4, 0.08, 1.5, 0.03)
    parts.append((cp, MAT_INK, "control-plane", {**ped, "label": "Control plane (controlplane node)"}))
    api = MeshBuilder()
    api.add_cylinder(-2.55, -0.45, -1.2, 0.34, 0.62, 28)
    parts.append((api, MAT_GOLD, "kube-apiserver", {**ped, "label": "kube-apiserver (authn → authz/RBAC → admission → etcd)", "kind": "Component"}))
    gate = MeshBuilder()
    gate.add_cylinder(-1.85, -0.45, -0.75, 0.3, 0.06, 28, capped=False)
    gate.add_box(-1.85, -0.2, -0.75, 0.62, 0.05, 0.05)
    parts.append((gate, MAT_SHIELD, "psa-gate", {**ped, "label": "PodSecurity admission (built-in) — checks Pods against the namespace's level", "kind": "Admission"}))
    rej = MeshBuilder()
    rej.add_chamfer_box(-1.85, -0.45, -0.75, 0.08, 0.6, 0.6, 0.02)
    parts.append((rej, MAT_DENY, "sim-psa-reject", {**ped, "label": "Forbidden: violates PodSecurity \"restricted:latest\"", "simOnly": True}))
    pol = MeshBuilder()
    pol.add_chamfer_box(-2.95, -0.05, -1.65, 0.7, 0.42, 0.05, 0.02)
    parts.append((pol, MAT_PAPER, "audit-policy", {**ped, "label": "/etc/kubernetes/audit/policy.yaml · Secrets at Metadata (never RequestResponse)", "kind": "AuditPolicy"}))
    log = MeshBuilder()
    for i in range(4):
        log.add_chamfer_box(-2.0, -0.7 + i * 0.09, -1.55, 0.5, 0.07, 0.34, 0.015)
    parts.append((log, MAT_PAPER, "audit-log", {**ped, "label": "--audit-log-path=/var/log/kubernetes/audit/audit.log (log backend)", "kind": "AuditLog"}))
    gap = MeshBuilder()
    gap.add_chamfer_box(-2.0, -0.35, -1.55, 0.62, 0.06, 0.46, 0.02)
    parts.append((gap, MAT_DENY, "sim-audit-gap", {**ped, "label": "No audit backend: --audit-log-path missing → no events written", "simOnly": True}))
    _edge(parts, (-2.3, -0.45, -1.3), (-2.05, -0.5, -1.45), "edge-api-audit", MAT_LED, ped, "audit events → log backend", 0.03, 0.08)
    # Namespace payments
    pay = MeshBuilder()
    pay.add_chamfer_box(0.15, -0.8, 0.35, 2.7, 0.08, 2.3, 0.03)
    parts.append((pay, MAT_INK, "ns-payments", {**ped, "label": "Namespace payments", "kind": "Namespace"}))
    lbl = MeshBuilder()
    lbl.add_chamfer_box(-0.95, -0.45, 1.35, 0.62, 0.36, 0.05, 0.02)
    parts.append((lbl, MAT_PAPER, "psa-label", {**ped, "label": "labels: pod-security.kubernetes.io/enforce=restricted", "kind": "Label"}))
    kern = MeshBuilder()
    kern.add_chamfer_box(0.15, -0.68, 0.35, 1.0, 0.08, 1.0, 0.02)
    parts.append((kern, MAT_MUTED, "node-kernel", {**ped, "label": "node-01 host kernel (shared by every container on the node)", "kind": "Node"}))
    sec = MeshBuilder()
    sec.add_chamfer_box(0.15, -0.58, 0.35, 0.84, 0.03, 0.84, 0.01)
    parts.append((sec, MAT_CRYSTAL, "seccomp-filter", {**ped, "label": "seccompProfile RuntimeDefault (syscall filter, Seccomp: 2)", "kind": "Seccomp"}))
    pod = MeshBuilder()
    pod.add_sphere(0.15, -0.22, 0.35, 0.26, 14, 16)
    parts.append((pod, MAT_CYAN, "payments-pod", {**ped, "label": "Pod payments-api (Deployment, ServiceAccount api-sa)", "kind": "Pod"}))
    shell = MeshBuilder()
    shell.add_cylinder(0.15, -0.22, 0.35, 0.38, 0.5, 28, capped=False)
    parts.append((shell, MAT_SHIELD, "sec-context", {**ped, "label": "securityContext: runAsNonRoot · allowPrivilegeEscalation=false · drop ALL", "kind": "SecurityContext"}))
    flare = MeshBuilder()
    flare.add_cylinder(0.15, -0.45, 0.35, 0.07, 0.62, 12)
    parts.append((flare, MAT_DENY, "sim-privileged-flare", {**ped, "label": "privileged: true — all capabilities + host devices (container ≈ root on the node)", "simOnly": True}))
    tok = MeshBuilder()
    tok.add_chamfer_box(0.75, -0.25, 0.75, 0.22, 0.12, 0.08, 0.02)
    parts.append((tok, MAT_SECRET, "sa-token", {**ped, "label": "projected ServiceAccount token (payments:api-sa)", "kind": "Token"}))
    sec_cm = MeshBuilder()
    sec_cm.add_chamfer_box(0.85, -0.55, -0.35, 0.36, 0.3, 0.2, 0.02)
    parts.append((sec_cm, MAT_SECRET, "secret-db-creds", {**ped, "label": "Secret db-creds (ns payments)", "kind": "Secret"}))
    wall = MeshBuilder()
    wall.add_chamfer_box(1.48, -0.42, 0.35, 0.08, 0.75, 2.1, 0.02)
    parts.append((wall, MAT_SHIELD, "sim-netpol-wall", {**ped, "label": "NetworkPolicy default-deny-ingress (podSelector {} · policyTypes [Ingress])", "simOnly": True}))
    npt = MeshBuilder()
    npt.add_chamfer_box(-0.45, -0.45, 1.35, 0.5, 0.36, 0.05, 0.02)
    parts.append((npt, MAT_SHIELD, "netpol-tablet", {**ped, "label": "NetworkPolicies in ns payments", "kind": "NetworkPolicy"}))
    # frontend + attacker namespaces
    fe = MeshBuilder()
    fe.add_chamfer_box(2.4, -0.8, -0.65, 1.3, 0.08, 1.2, 0.03)
    parts.append((fe, MAT_INK, "ns-frontend", {**ped, "label": "Namespace frontend", "kind": "Namespace"}))
    fpod = MeshBuilder()
    fpod.add_sphere(2.4, -0.45, -0.65, 0.22, 12, 14)
    parts.append((fpod, MAT_CYAN, "frontend-pod", {**ped, "label": "Pod web (ns frontend) — the legitimate client", "kind": "Pod"}))
    df = MeshBuilder()
    df.add_chamfer_box(2.4, -0.8, 1.2, 1.3, 0.08, 1.1, 0.03)
    parts.append((df, MAT_INK, "ns-default", {**ped, "label": "Namespace default", "kind": "Namespace"}))
    apod = MeshBuilder()
    apod.add_sphere(2.4, -0.45, 1.2, 0.22, 12, 14)
    parts.append((apod, MAT_DENY, "attacker-pod", {**ped, "label": "Pod attacker (ns default) — a compromised workload", "kind": "Pod"}))
    _edge(parts, (2.2, -0.45, -0.55), (0.42, -0.25, 0.25), "edge-frontend-api", MAT_CYAN, ped, "web → payments-api:8080", 0.03, 0.12)
    _edge(parts, (2.2, -0.45, 1.1), (0.42, -0.25, 0.45), "edge-attacker-api", MAT_DENY, ped, "attacker → payments-api:8080", 0.03, 0.12)
    # RBAC: binding tablet, cluster-admin crown (sim-only), cluster-wide Secrets vault
    rb = MeshBuilder()
    rb.add_chamfer_box(-0.95, -0.05, -0.7, 0.7, 0.42, 0.05, 0.02)
    parts.append((rb, MAT_PAPER, "rbac-binding", {**ped, "label": "RBAC: what api-sa is bound to (Role in payments vs ClusterRoleBinding)", "kind": "RoleBinding"}))
    crown = MeshBuilder()
    crown.add_cylinder(0.75, -0.05, 0.75, 0.2, 0.08, 18, capped=False)
    parts.append((crown, MAT_DENY, "sim-cluster-admin-crown", {**ped, "label": "ClusterRoleBinding api-sa-admin → cluster-admin", "simOnly": True}))
    vault = MeshBuilder()
    vault.add_chamfer_box(0.6, -0.5, -1.55, 1.3, 0.5, 0.4, 0.03)
    parts.append((vault, MAT_SECRET, "secrets-vault", {**ped, "label": "Secrets in every namespace (kube-system, payments, …)", "kind": "Secret"}))
    _edge(parts, (0.75, -0.2, 0.68), (0.6, -0.35, -1.35), "edge-token-secrets", MAT_DENY, ped, "stolen token → list secrets -A", 0.03, 0.25)
    _edge(parts, (0.0, -0.3, 0.1), (-1.6, -0.45, -0.7), "edge-pod-apiserver", MAT_LED, ped, "Pod create (ReplicaSet controller) → admission", 0.03, 0.15)
    lod = MeshBuilder()
    lod.add_box(0, -0.75, 0, 5.8, 0.12, 3.4)
    parts.append((lod, MAT_VOID, "lod1-cks-proxy", {"il": {"lod": 1, "role": "lod-proxy"}}))
    return parts


def scene_cks_supply_chain() -> list:
    """CKS Supply Chain Security cutaway (20% of the CKS). CI lane: build (Dockerfile on a minimal base) → Trivy
    scanner with its CRITICAL gate → CycloneDX SBOM → cosign key + signature seal → push to the trusted registry
    (registry.example.com, image by tag vs pinned @sha256 digest). An untrusted public registry (docker.io) on the
    side. Admission: kube-apiserver → ValidatingAdmissionPolicy allowed-registries → image-signature verification
    webhook (policy-controller / Kyverno verifyImages style) → namespace payments, payments-api pod.
    sim-* parts are revealed only by the rules engine. Added 2026-11-02 (second CKS asset)."""
    parts = []
    ped = {"il": {"role": "pedagogy", "topic": "cks-supply-chain", "cert": "CKS", "domain": "supply-chain"}}
    floor = MeshBuilder()
    floor.add_box(0, -0.9, 0, 6.6, 0.08, 4.0)
    parts.append((floor, MAT_VOID, "sc-floor", {**ped, "label": "software supply chain (CKS cutaway)"}))
    # CI lane (back row)
    ci = MeshBuilder()
    ci.add_chamfer_box(-1.1, -0.8, -1.35, 3.9, 0.08, 1.0, 0.03)
    parts.append((ci, MAT_INK, "ci-pipeline", {**ped, "label": "CI pipeline (build → scan → SBOM → sign → push)", "kind": "Pipeline"}))
    build = MeshBuilder()
    build.add_chamfer_box(-2.7, -0.55, -1.35, 0.5, 0.42, 0.5, 0.03)
    parts.append((build, MAT_MUTED, "ci-build", {**ped, "label": "docker build — Dockerfile FROM a minimal base (distroless / alpine)", "kind": "Build"}))
    scan = MeshBuilder()
    scan.add_cylinder(-1.85, -0.5, -1.35, 0.26, 0.5, 28)
    parts.append((scan, MAT_CRYSTAL, "trivy-scanner", {**ped, "label": "trivy image --severity CRITICAL --exit-code 1 (CI gate)", "kind": "Scanner"}))
    cve = MeshBuilder()
    cve.add_sphere(-1.85, -0.05, -1.35, 0.14, 10, 12)
    parts.append((cve, MAT_DENY, "sim-cve-flare", {**ped, "label": "CRITICAL CVEs in the image (vulnerable base-image packages)", "simOnly": True}))
    block = MeshBuilder()
    block.add_chamfer_box(-1.45, -0.45, -1.35, 0.06, 0.62, 0.7, 0.02)
    parts.append((block, MAT_DENY, "sim-ci-block", {**ped, "label": "pipeline failed: trivy exit code 1 — nothing pushed, nothing signed", "simOnly": True}))
    sbom = MeshBuilder()
    sbom.add_chamfer_box(-1.0, -0.42, -1.6, 0.42, 0.52, 0.04, 0.02)
    parts.append((sbom, MAT_PAPER, "sbom-doc", {**ped, "label": "SBOM (CycloneDX, trivy --format cyclonedx) — every package + version in the image", "kind": "SBOM"}))
    key = MeshBuilder()
    key.add_cylinder(-0.35, -0.55, -1.35, 0.12, 0.08, 18)
    key.add_box(-0.18, -0.55, -1.35, 0.28, 0.05, 0.06)
    parts.append((key, MAT_SECRET, "cosign-key", {**ped, "label": "cosign.key (CI signing key; cosign.pub is what admission trusts)", "kind": "Key"}))
    seal = MeshBuilder()
    seal.add_cylinder(0.35, -0.5, -1.35, 0.18, 0.05, 24)
    parts.append((seal, MAT_GOLD, "signature-seal", {**ped, "label": "cosign signature over the image digest (stored in the registry as .sig)", "kind": "Signature"}))
    _edge(parts, (-2.45, -0.55, -1.35), (-2.1, -0.5, -1.35), "edge-build-scan", MAT_LED, ped, "image → scanner", 0.03, 0.06)
    _edge(parts, (-1.6, -0.5, -1.35), (0.15, -0.5, -1.35), "edge-scan-sign", MAT_LED, ped, "passed scan → SBOM → sign", 0.03, 0.08)
    # Trusted registry (center right)
    reg = MeshBuilder()
    reg.add_chamfer_box(1.75, -0.8, -1.2, 1.5, 0.08, 1.3, 0.03)
    parts.append((reg, MAT_INK, "registry-trusted", {**ped, "label": "registry.example.com (private, trusted)", "kind": "Registry"}))
    img = MeshBuilder()
    img.add_chamfer_box(1.55, -0.55, -1.2, 0.5, 0.4, 0.5, 0.03)
    parts.append((img, MAT_CYAN, "image-artifact", {**ped, "label": "registry.example.com/payments/api:2.4.1", "kind": "Image"}))
    dig = MeshBuilder()
    dig.add_chamfer_box(2.15, -0.45, -1.2, 0.46, 0.3, 0.04, 0.02)
    parts.append((dig, MAT_PAPER, "digest-pin", {**ped, "label": "@sha256:4f1c…e9a2 — the digest that was scanned and signed", "kind": "Digest"}))
    drift = MeshBuilder()
    drift.add_cylinder(2.15, -0.1, -1.2, 0.16, 0.06, 18, capped=False)
    parts.append((drift, MAT_TAINT, "sim-tag-drift", {**ped, "label": ":2.4.1 is a mutable tag — it can be re-pushed to a different digest", "simOnly": True}))
    unsig = MeshBuilder()
    unsig.add_chamfer_box(1.55, -0.25, -1.2, 0.56, 0.06, 0.56, 0.02)
    parts.append((unsig, MAT_DENY, "sim-unsigned-mark", {**ped, "label": "no cosign signature for this digest (pushed outside CI)", "simOnly": True}))
    _edge(parts, (0.55, -0.5, -1.3), (1.3, -0.55, -1.2), "edge-push", MAT_LED, ped, "push image + signature", 0.03, 0.08)
    # Untrusted public registry (front right)
    pub = MeshBuilder()
    pub.add_chamfer_box(2.55, -0.8, 1.15, 1.2, 0.08, 1.1, 0.03)
    parts.append((pub, MAT_INK, "registry-untrusted", {**ped, "label": "docker.io (public, not on the allow-list)", "kind": "Registry"}))
    uimg = MeshBuilder()
    uimg.add_chamfer_box(2.55, -0.55, 1.15, 0.46, 0.4, 0.46, 0.03)
    parts.append((uimg, MAT_DENY, "untrusted-image", {**ped, "label": "docker.io/payments-tools/api:latest — unknown publisher, unscanned", "kind": "Image"}))
    # Control plane: kube-apiserver + admission chain
    cp = MeshBuilder()
    cp.add_chamfer_box(-1.6, -0.8, 0.55, 2.4, 0.08, 1.2, 0.03)
    parts.append((cp, MAT_INK, "control-plane", {**ped, "label": "Control plane (admission chain)", "kind": "ControlPlane"}))
    api = MeshBuilder()
    api.add_cylinder(-2.4, -0.45, 0.55, 0.3, 0.62, 28)
    parts.append((api, MAT_GOLD, "kube-apiserver", {**ped, "label": "kube-apiserver (authn → authz → mutating → validating admission → etcd)", "kind": "Component"}))
    vap = MeshBuilder()
    vap.add_cylinder(-1.6, -0.45, 0.55, 0.28, 0.06, 28, capped=False)
    vap.add_box(-1.6, -0.2, 0.55, 0.58, 0.05, 0.05)
    parts.append((vap, MAT_SHIELD, "vap-gate", {**ped, "label": "ValidatingAdmissionPolicy allowed-registries (CEL: every image startsWith 'registry.example.com/')", "kind": "Admission"}))
    vdeny = MeshBuilder()
    vdeny.add_chamfer_box(-1.6, -0.45, 0.55, 0.08, 0.56, 0.56, 0.02)
    parts.append((vdeny, MAT_DENY, "sim-vap-deny", {**ped, "label": "denied request: images must come from registry.example.com/", "simOnly": True}))
    sig = MeshBuilder()
    sig.add_cylinder(-0.8, -0.45, 0.55, 0.28, 0.06, 28, capped=False)
    sig.add_box(-0.8, -0.2, 0.55, 0.58, 0.05, 0.05)
    parts.append((sig, MAT_SHIELD, "sig-webhook", {**ped, "label": "image signature verification webhook (cosign.pub; policy-controller / Kyverno verifyImages style)", "kind": "Admission"}))
    sdeny = MeshBuilder()
    sdeny.add_chamfer_box(-0.8, -0.45, 0.55, 0.08, 0.56, 0.56, 0.02)
    parts.append((sdeny, MAT_DENY, "sim-sig-deny", {**ped, "label": "denied: no matching signatures for the image digest", "simOnly": True}))
    # Namespace payments + workload
    ns = MeshBuilder()
    ns.add_chamfer_box(0.75, -0.8, 1.05, 1.7, 0.08, 1.5, 0.03)
    parts.append((ns, MAT_INK, "ns-payments", {**ped, "label": "Namespace payments", "kind": "Namespace"}))
    pod = MeshBuilder()
    pod.add_sphere(0.75, -0.42, 1.05, 0.26, 14, 16)
    parts.append((pod, MAT_CYAN, "payments-pod", {**ped, "label": "Pod payments-api (Deployment)", "kind": "Pod"}))
    vuln = MeshBuilder()
    vuln.add_cylinder(0.75, -0.42, 1.05, 0.36, 0.5, 24, capped=False)
    parts.append((vuln, MAT_DENY, "sim-vuln-halo", {**ped, "label": "running an image that is untrusted, unsigned or carries CRITICAL CVEs", "simOnly": True}))
    _edge(parts, (1.55, -0.55, -0.95), (-2.15, -0.45, 0.4), "edge-registry-api", MAT_CYAN, ped, "pod spec image → admission", 0.03, 0.18)
    _edge(parts, (2.3, -0.55, 0.95), (-2.15, -0.45, 0.7), "edge-untrusted-api", MAT_DENY, ped, "docker.io image → admission", 0.03, 0.2)
    _edge(parts, (-0.55, -0.45, 0.6), (0.5, -0.42, 1.0), "edge-api-pod", MAT_LED, ped, "admitted → ReplicaSet creates the pod → kubelet pulls", 0.03, 0.1)
    lod = MeshBuilder()
    lod.add_box(0, -0.75, 0, 6.0, 0.12, 3.4)
    parts.append((lod, MAT_VOID, "lod1-supply-proxy", {"il": {"lod": 1, "role": "lod-proxy"}}))
    return parts


def scene_cks_runtime_security() -> list:
    """CKS Monitoring, Logging & Runtime Security + AppArmor cutaway. Worker node01 kernel slab with the syscall stream
    tapped by the Falco DaemonSet pod (modern eBPF probe) → falco_rules.local.yaml → alert output (stdout, read with
    kubectl logs). The AppArmor profile k8s-deny-write loaded in the node kernel (aa-status). Namespace payments:
    payments-api pod inside its AppArmor shield over a container rootfs layer (readOnlyRootFilesystem). An attacker
    shell inside the pod, a dropped binary in /usr/local/bin, kube-apiserver + audit log on the side (kubectl exec is
    an API call; commands typed inside the shell are not). sim-* parts are revealed only by the rules engine.
    Added 2026-11-03 (third CKS asset)."""
    parts = []
    ped = {"il": {"role": "pedagogy", "topic": "cks-runtime-security", "cert": "CKS", "domain": "runtime-security"}}
    floor = MeshBuilder()
    floor.add_box(0, -0.9, 0, 6.6, 0.08, 4.0)
    parts.append((floor, MAT_VOID, "rt-floor", {**ped, "label": "runtime security (CKS cutaway)"}))
    # Worker node + kernel (back row)
    node = MeshBuilder()
    node.add_chamfer_box(-0.6, -0.8, -1.25, 4.6, 0.08, 1.2, 0.03)
    parts.append((node, MAT_INK, "node01", {**ped, "label": "worker node01", "kind": "Node"}))
    kern = MeshBuilder()
    kern.add_chamfer_box(-0.6, -0.68, -1.25, 4.2, 0.1, 0.8, 0.03)
    parts.append((kern, MAT_MUTED, "node-kernel", {**ped, "label": "Linux kernel (every process, file open and connect is a syscall)", "kind": "Kernel"}))
    sysc = MeshBuilder()
    sysc.add_cylinder(-1.6, -0.55, -1.25, 0.36, 0.05, 32, capped=False)
    sysc.add_cylinder(-1.6, -0.48, -1.25, 0.26, 0.05, 28, capped=False)
    parts.append((sysc, MAT_LED, "syscall-stream", {**ped, "label": "syscall stream (execve, openat, connect …)", "kind": "Syscalls"}))
    falco = MeshBuilder()
    falco.add_chamfer_box(-2.55, -0.45, -1.25, 0.56, 0.56, 0.56, 0.04)
    parts.append((falco, MAT_GOLD, "falco-ds", {**ped, "label": "Falco DaemonSet pod on node01 (modern eBPF probe, one per node)", "kind": "Falco"}))
    rules = MeshBuilder()
    rules.add_chamfer_box(-2.55, -0.05, -1.55, 0.46, 0.4, 0.04, 0.02)
    parts.append((rules, MAT_PAPER, "falco-rules", {**ped, "label": "/etc/falco/falco_rules.local.yaml (rule: condition + output + priority + enabled)", "kind": "Rules"}))
    feed = MeshBuilder()
    feed.add_chamfer_box(-2.55, -0.55, -0.55, 0.62, 0.18, 0.36, 0.03)
    parts.append((feed, MAT_CRYSTAL, "falco-alerts", {**ped, "label": "alert output: stdout → kubectl logs -n falco ds/falco (or Falcosidekick)", "kind": "Alerts"}))
    flare = MeshBuilder()
    flare.add_sphere(-2.55, 0.18, -1.25, 0.14, 10, 12)
    parts.append((flare, MAT_DENY, "sim-falco-alert", {**ped, "label": "Warning Shell spawned in a container (k8s.ns=payments …)", "simOnly": True}))
    blind = MeshBuilder()
    blind.add_chamfer_box(-2.55, -0.45, -1.25, 0.64, 0.06, 0.64, 0.02)
    parts.append((blind, MAT_TAINT, "sim-falco-blind", {**ped, "label": "nothing is watching: no Falco pod, or the rule is disabled", "simOnly": True}))
    _edge(parts, (-1.95, -0.52, -1.25), (-2.25, -0.45, -1.25), "edge-kernel-falco", MAT_LED, ped, "eBPF probe reads syscalls", 0.03, 0.06)
    _edge(parts, (-2.55, -0.2, -1.0), (-2.55, -0.45, -0.7), "edge-falco-out", MAT_LED, ped, "matched rule → alert", 0.03, 0.06)
    prof = MeshBuilder()
    prof.add_chamfer_box(0.6, -0.5, -1.25, 0.9, 0.3, 0.06, 0.02)
    parts.append((prof, MAT_SHIELD, "apparmor-profile", {**ped, "label": "AppArmor profile k8s-deny-write (apparmor_parser → aa-status: enforce)", "kind": "AppArmor"}))
    miss = MeshBuilder()
    miss.add_chamfer_box(0.6, -0.5, -1.18, 0.96, 0.36, 0.04, 0.02)
    parts.append((miss, MAT_DENY, "sim-apparmor-missing", {**ped, "label": "profile not loaded on node01 → container cannot start (CreateContainerError)", "simOnly": True}))
    # Control plane: kube-apiserver + audit
    api = MeshBuilder()
    api.add_cylinder(1.95, -0.45, -1.25, 0.3, 0.62, 28)
    parts.append((api, MAT_GOLD, "kube-apiserver", {**ped, "label": "kube-apiserver (kubectl exec = a pods/exec API request)", "kind": "Component"}))
    audit = MeshBuilder()
    audit.add_chamfer_box(2.75, -0.5, -1.25, 0.36, 0.5, 0.44, 0.03)
    parts.append((audit, MAT_PAPER, "audit-log", {**ped, "label": "audit.log (records the exec request, never the keystrokes inside it)", "kind": "AuditLog"}))
    rec = MeshBuilder()
    rec.add_sphere(2.75, -0.1, -1.25, 0.1, 8, 10)
    parts.append((rec, MAT_TAINT, "sim-exec-recorded", {**ped, "label": "audit event: create pods/exec (who, when, which pod — not the commands)", "simOnly": True}))
    _edge(parts, (2.25, -0.45, -1.25), (2.55, -0.5, -1.25), "edge-api-audit", MAT_LED, ped, "audit backend", 0.03, 0.05)
    # Namespace payments + workload (front)
    ns = MeshBuilder()
    ns.add_chamfer_box(0.2, -0.8, 1.0, 3.0, 0.08, 1.7, 0.03)
    parts.append((ns, MAT_INK, "ns-payments", {**ped, "label": "Namespace payments", "kind": "Namespace"}))
    rootfs = MeshBuilder()
    rootfs.add_chamfer_box(-0.2, -0.68, 1.0, 1.2, 0.12, 1.0, 0.03)
    parts.append((rootfs, MAT_MUTED, "rootfs-layer", {**ped, "label": "container root filesystem (readOnlyRootFilesystem: true = immutable)", "kind": "RootFS"}))
    pod = MeshBuilder()
    pod.add_sphere(-0.2, -0.3, 1.0, 0.28, 14, 16)
    parts.append((pod, MAT_CYAN, "payments-pod", {**ped, "label": "Pod payments-api", "kind": "Pod"}))
    shield = MeshBuilder()
    shield.add_cylinder(-0.2, -0.3, 1.0, 0.42, 0.62, 28, capped=False)
    parts.append((shield, MAT_SHIELD, "apparmor-shield", {**ped, "label": "securityContext.appArmorProfile: Localhost k8s-deny-write", "kind": "Policy"}))
    shell = MeshBuilder()
    shell.add_sphere(0.95, -0.35, 1.25, 0.16, 10, 12)
    parts.append((shell, MAT_DENY, "sim-attacker-shell", {**ped, "label": "attacker shell inside payments-api (sh)", "simOnly": True}))
    drop = MeshBuilder()
    drop.add_chamfer_box(0.45, -0.55, 0.6, 0.22, 0.22, 0.22, 0.02)
    parts.append((drop, MAT_DENY, "sim-rootfs-write", {**ped, "label": "dropped binary in /usr/local/bin (the write succeeded)", "simOnly": True}))
    wd = MeshBuilder()
    wd.add_chamfer_box(0.45, -0.55, 0.6, 0.06, 0.4, 0.4, 0.02)
    parts.append((wd, MAT_SHIELD, "sim-write-denied", {**ped, "label": "write refused (AppArmor: Permission denied / read-only rootfs)", "simOnly": True}))
    _edge(parts, (0.8, -0.35, 1.2), (0.05, -0.3, 1.0), "edge-shell-pod", MAT_DENY, ped, "shell → process inside the container", 0.03, 0.08)
    _edge(parts, (-0.2, -0.6, 0.6), (-1.5, -0.55, -0.95), "edge-pod-kernel", MAT_LED, ped, "container processes share the node kernel", 0.03, 0.12)
    _edge(parts, (1.2, -0.4, 0.9), (1.85, -0.45, -1.0), "edge-exec-api", MAT_LED, ped, "kubectl exec → API server → kubelet", 0.03, 0.12)
    lod = MeshBuilder()
    lod.add_box(0, -0.75, 0, 6.0, 0.12, 3.4)
    parts.append((lod, MAT_VOID, "lod1-runtime-proxy", {"il": {"lod": 1, "role": "lod-proxy"}}))
    return parts


def scene_cks_cluster_hardening() -> list:
    """CKS Cluster Setup — CIS benchmark (kube-bench) cutaway. Control-plane node with kube-apiserver (+ its static-pod
    manifest and the --profiling flag), etcd with its data directory (/var/lib/etcd, 700), the kubelet with its config file
    (/var/lib/kubelet/config.yaml), its authentication gate (anonymous), authorization gate (Webhook vs AlwaysAllow), the
    :10250 API port and the legacy :10255 read-only port. A kube-bench job reads the config of each component and writes
    PASS / FAIL / WARN; an attacker pod on the pod network probes the kubelet ports. sim-* parts are revealed only by
    the rules engine. Added 2026-11-04 (fourth CKS asset). 2026-11-11: a node01 worker bay (w1-*) with its own kubelet,
    config, gates, ports and kube-bench run, for the multi-node (ssh node01) tasks."""
    parts = []
    ped = {"il": {"role": "pedagogy", "topic": "cks-cluster-hardening", "cert": "CKS", "domain": "cluster-setup"}}
    floor = MeshBuilder()
    floor.add_box(0, -0.9, 0, 6.6, 0.08, 4.0)
    parts.append((floor, MAT_VOID, "ch-floor", {**ped, "label": "CIS benchmark (CKS cutaway)"}))
    cp = MeshBuilder()
    cp.add_chamfer_box(0.0, -0.8, -1.2, 5.6, 0.08, 1.4, 0.03)
    parts.append((cp, MAT_INK, "cp-node", {**ped, "label": "controlplane node (control plane + its own kubelet)", "kind": "Node"}))
    api = MeshBuilder()
    api.add_cylinder(-1.9, -0.45, -1.3, 0.3, 0.62, 28)
    parts.append((api, MAT_GOLD, "kube-apiserver", {**ped, "label": "kube-apiserver (static pod)", "kind": "Component"}))
    man = MeshBuilder()
    man.add_chamfer_box(-1.9, -0.05, -1.75, 0.5, 0.42, 0.04, 0.02)
    parts.append((man, MAT_PAPER, "apiserver-manifest", {**ped, "label": "/etc/kubernetes/manifests/kube-apiserver.yaml (kubelet re-creates the pod on save)", "kind": "Manifest"}))
    prof = MeshBuilder()
    prof.add_sphere(-1.45, -0.15, -1.3, 0.12, 10, 12)
    parts.append((prof, MAT_DENY, "sim-profiling-on", {**ped, "label": "--profiling=true: /debug/pprof exposed (CIS 1.2.15 FAIL)", "simOnly": True}))
    etcd = MeshBuilder()
    etcd.add_cylinder(-0.55, -0.5, -1.3, 0.26, 0.5, 24)
    etcd.add_cylinder(-0.55, -0.18, -1.3, 0.26, 0.08, 24)
    parts.append((etcd, MAT_CRYSTAL, "etcd-db", {**ped, "label": "etcd (every Secret lives here)", "kind": "Component"}))
    edir = MeshBuilder()
    edir.add_chamfer_box(-0.55, -0.7, -1.3, 0.7, 0.1, 0.7, 0.02)
    parts.append((edir, MAT_MUTED, "etcd-dir", {**ped, "label": "/var/lib/etcd (CIS 1.1.11: 700 or stricter)", "kind": "Directory"}))
    eopen = MeshBuilder()
    eopen.add_chamfer_box(-0.55, -0.62, -1.3, 0.78, 0.04, 0.78, 0.02)
    parts.append((eopen, MAT_DENY, "sim-etcd-open", {**ped, "label": "drwxr-xr-x: any local user can read the etcd database", "simOnly": True}))
    kl = MeshBuilder()
    kl.add_chamfer_box(1.05, -0.45, -1.3, 0.6, 0.6, 0.6, 0.05)
    parts.append((kl, MAT_CYAN, "kubelet", {**ped, "label": "kubelet (systemd service; reads its config file only at start)", "kind": "Kubelet"}))
    kcfg = MeshBuilder()
    kcfg.add_chamfer_box(1.05, -0.02, -1.75, 0.5, 0.42, 0.04, 0.02)
    parts.append((kcfg, MAT_PAPER, "kubelet-config", {**ped, "label": "/var/lib/kubelet/config.yaml (authentication, authorization, readOnlyPort)", "kind": "Config"}))
    stale = MeshBuilder()
    stale.add_sphere(1.45, 0.0, -1.3, 0.11, 10, 12)
    parts.append((stale, MAT_TAINT, "sim-stale-config", {**ped, "label": "file edited, kubelet not restarted: the running config is the old one", "simOnly": True}))
    authn = MeshBuilder()
    authn.add_chamfer_box(1.75, -0.45, -0.85, 0.08, 0.5, 0.5, 0.02)
    parts.append((authn, MAT_SHIELD, "authn-gate", {**ped, "label": "authentication: anonymous.enabled=false (CIS 4.2.1) → 401 Unauthorized", "kind": "Policy"}))
    authz = MeshBuilder()
    authz.add_chamfer_box(2.0, -0.45, -0.85, 0.08, 0.5, 0.5, 0.02)
    parts.append((authz, MAT_SHIELD, "authz-gate", {**ped, "label": "authorization.mode: Webhook (CIS 4.2.2) → SubjectAccessReview → 403 Forbidden", "kind": "Policy"}))
    p250 = MeshBuilder()
    p250.add_cylinder(2.35, -0.45, -0.85, 0.12, 0.2, 20)
    parts.append((p250, MAT_LED, "port-10250", {**ped, "label": "kubelet API :10250 (HTTPS: /pods, /exec, /run)", "kind": "Port"}))
    p255 = MeshBuilder()
    p255.add_cylinder(2.35, -0.45, -1.55, 0.12, 0.2, 20)
    parts.append((p255, MAT_MUTED, "port-10255", {**ped, "label": "read-only port :10255 (plain HTTP, no auth; CIS 4.2.4: set readOnlyPort 0)", "kind": "Port"}))
    roo = MeshBuilder()
    roo.add_sphere(2.35, -0.15, -1.55, 0.12, 10, 12)
    parts.append((roo, MAT_DENY, "sim-ro-port-open", {**ped, "label": ":10255 open: pod specs readable with no credentials", "simOnly": True}))
    kopen = MeshBuilder()
    kopen.add_sphere(2.35, -0.1, -0.85, 0.14, 10, 12)
    parts.append((kopen, MAT_DENY, "sim-kubelet-open", {**ped, "label": "200 OK: kubelet API answers (pods listed; /run executes commands)", "simOnly": True}))
    kden = MeshBuilder()
    kden.add_chamfer_box(2.6, -0.45, -0.85, 0.06, 0.56, 0.56, 0.02)
    parts.append((kden, MAT_SHIELD, "sim-kubelet-denied", {**ped, "label": "request refused (401 Unauthorized / 403 Forbidden)", "simOnly": True}))
    _edge(parts, (1.05, -0.45, -1.0), (1.85, -0.45, -0.85), "edge-kubelet-gates", MAT_LED, ped, "request → authn → authz", 0.03, 0.06)
    _edge(parts, (0.75, -0.3, -1.3), (-1.6, -0.3, -1.3), "edge-kubelet-sar", MAT_LED, ped, "Webhook mode asks the API server (SubjectAccessReview)", 0.03, 0.08)
    _edge(parts, (-1.6, -0.5, -1.3), (-0.8, -0.5, -1.3), "edge-api-etcd", MAT_LED, ped, "API server → etcd (mTLS)", 0.03, 0.06)
    # kube-bench + report (front left)
    bench = MeshBuilder()
    bench.add_chamfer_box(-1.6, -0.5, 0.9, 0.7, 0.5, 0.5, 0.05)
    parts.append((bench, MAT_GOLD, "kube-bench", {**ped, "label": "kube-bench (CIS Kubernetes Benchmark checks, run on the node it audits)", "kind": "Scanner"}))
    rep = MeshBuilder()
    rep.add_chamfer_box(-0.6, -0.55, 0.9, 0.6, 0.4, 0.06, 0.02)
    parts.append((rep, MAT_PAPER, "bench-report", {**ped, "label": "report: [PASS] / [FAIL] / [WARN] + remediations + summary", "kind": "Report"}))
    bfail = MeshBuilder()
    bfail.add_sphere(-0.6, -0.2, 0.9, 0.12, 10, 12)
    parts.append((bfail, MAT_DENY, "sim-bench-fail", {**ped, "label": "[FAIL] / [WARN] findings", "simOnly": True}))
    bpass = MeshBuilder()
    bpass.add_chamfer_box(-0.6, -0.55, 0.98, 0.66, 0.46, 0.03, 0.02)
    parts.append((bpass, MAT_SHIELD, "sim-bench-pass", {**ped, "label": "every modelled check [PASS] (a config read, not proof of the running state)", "simOnly": True}))
    _edge(parts, (-1.6, -0.3, 0.65), (-1.9, -0.3, -1.0), "edge-bench-api", MAT_LED, ped, "reads the API server manifest + flags", 0.03, 0.06)
    _edge(parts, (-1.35, -0.4, 0.65), (-0.6, -0.55, -0.95), "edge-bench-etcd", MAT_LED, ped, "stat /var/lib/etcd", 0.03, 0.06)
    _edge(parts, (-1.25, -0.35, 0.75), (1.0, -0.2, -1.6), "edge-bench-kubelet", MAT_LED, ped, "ps -fC kubelet + cat config.yaml", 0.03, 0.06)
    # Pod network + attacker pod (front right)
    pn = MeshBuilder()
    pn.add_chamfer_box(1.7, -0.8, 1.0, 2.4, 0.08, 1.4, 0.03)
    parts.append((pn, MAT_INK, "pod-network", {**ped, "label": "pod network (every pod can reach node ports unless a firewall says otherwise)", "kind": "Network"}))
    att = MeshBuilder()
    att.add_sphere(2.0, -0.45, 1.1, 0.24, 14, 16)
    parts.append((att, MAT_MUTED, "attacker-pod", {**ped, "label": "compromised pod (default ServiceAccount token mounted)", "kind": "Pod"}))
    probe = MeshBuilder()
    probe.add_sphere(2.0, -0.1, 1.1, 0.1, 8, 10)
    parts.append((probe, MAT_DENY, "sim-attacker-probe", {**ped, "label": "curl -sk https://<node>:10250/pods", "simOnly": True}))
    _edge(parts, (2.05, -0.35, 0.85), (2.35, -0.45, -0.7), "edge-probe-kubelet", MAT_DENY, ped, "probe :10250", 0.03, 0.08)
    _edge(parts, (1.85, -0.35, 0.85), (2.3, -0.45, -1.4), "edge-probe-ro", MAT_DENY, ped, "probe :10255", 0.03, 0.08)
    # 2026-11-11: node01 — a worker with its OWN kubelet, config file, gates and ports (multi-node CKS tasks). kube-bench
    # audits only the node it runs on, so a clean report on controlplane says nothing about node01.
    wfl = MeshBuilder()
    wfl.add_box(4.45, -0.9, -0.2, 2.1, 0.08, 3.6)
    parts.append((wfl, MAT_VOID, "w1-floor", {**ped, "label": "node01 (worker) bay"}))
    w1 = MeshBuilder()
    w1.add_chamfer_box(4.45, -0.8, -0.65, 1.9, 0.08, 1.9, 0.03)
    parts.append((w1, MAT_INK, "w1-node", {**ped, "label": "node01 (worker: its own kubelet + config; no API server, no etcd)", "kind": "Node"}))
    wkl = MeshBuilder()
    wkl.add_chamfer_box(3.95, -0.45, -0.9, 0.55, 0.55, 0.55, 0.05)
    parts.append((wkl, MAT_CYAN, "w1-kubelet", {**ped, "label": "node01 kubelet (fixed only from node01: ssh node01)", "kind": "Kubelet"}))
    wcfg = MeshBuilder()
    wcfg.add_chamfer_box(3.95, -0.05, -1.32, 0.46, 0.4, 0.04, 0.02)
    parts.append((wcfg, MAT_PAPER, "w1-kubelet-config", {**ped, "label": "node01:/var/lib/kubelet/config.yaml (a different file from controlplane's)", "kind": "Config"}))
    wst = MeshBuilder()
    wst.add_sphere(4.32, 0.0, -0.9, 0.1, 10, 12)
    parts.append((wst, MAT_TAINT, "sim-w1-stale-config", {**ped, "label": "node01 config edited, its kubelet not restarted", "simOnly": True}))
    wan = MeshBuilder()
    wan.add_chamfer_box(4.5, -0.45, -0.5, 0.08, 0.46, 0.46, 0.02)
    parts.append((wan, MAT_SHIELD, "w1-authn-gate", {**ped, "label": "node01 authentication (anonymous on/off, CIS 4.2.1)", "kind": "Policy"}))
    waz = MeshBuilder()
    waz.add_chamfer_box(4.72, -0.45, -0.5, 0.08, 0.46, 0.46, 0.02)
    parts.append((waz, MAT_SHIELD, "w1-authz-gate", {**ped, "label": "node01 authorization (Webhook vs AlwaysAllow, CIS 4.2.2)", "kind": "Policy"}))
    wp0 = MeshBuilder()
    wp0.add_cylinder(5.02, -0.45, -0.5, 0.11, 0.2, 20)
    parts.append((wp0, MAT_LED, "w1-port-10250", {**ped, "label": "node01 kubelet API :10250 (10.0.0.11)", "kind": "Port"}))
    wp5 = MeshBuilder()
    wp5.add_cylinder(5.02, -0.45, -1.2, 0.11, 0.2, 20)
    parts.append((wp5, MAT_MUTED, "w1-port-10255", {**ped, "label": "node01 read-only port :10255 (plain HTTP, no auth)", "kind": "Port"}))
    wro = MeshBuilder()
    wro.add_sphere(5.02, -0.15, -1.2, 0.11, 10, 12)
    parts.append((wro, MAT_DENY, "sim-w1-ro-port-open", {**ped, "label": "node01 :10255 open: pod specs with no credentials", "simOnly": True}))
    wop = MeshBuilder()
    wop.add_sphere(5.02, -0.1, -0.5, 0.13, 10, 12)
    parts.append((wop, MAT_DENY, "sim-w1-kubelet-open", {**ped, "label": "node01 kubelet API answers 200 (pods listed; /run executes)", "simOnly": True}))
    wdn = MeshBuilder()
    wdn.add_chamfer_box(5.25, -0.45, -0.5, 0.06, 0.52, 0.52, 0.02)
    parts.append((wdn, MAT_SHIELD, "sim-w1-kubelet-denied", {**ped, "label": "node01 refuses (401 Unauthorized / 403 Forbidden)", "simOnly": True}))
    wb = MeshBuilder()
    wb.add_chamfer_box(4.1, -0.55, 0.75, 0.6, 0.42, 0.42, 0.05)
    parts.append((wb, MAT_GOLD, "w1-kube-bench", {**ped, "label": "kube-bench run ON node01 (it audits only the node it runs on)", "kind": "Scanner"}))
    wbf = MeshBuilder()
    wbf.add_sphere(4.1, -0.22, 0.75, 0.11, 10, 12)
    parts.append((wbf, MAT_DENY, "sim-w1-bench-fail", {**ped, "label": "node01 [FAIL] / [WARN] findings", "simOnly": True}))
    _edge(parts, (2.8, -0.7, -1.2), (3.6, -0.7, -0.9), "edge-ssh-w1", MAT_LED, ped, "ssh node01 (kubelet fixes happen on the node that runs it)", 0.03, 0.06)
    _edge(parts, (4.1, -0.4, 0.5), (3.95, -0.3, -1.1), "edge-bench-w1", MAT_LED, ped, "reads node01's kubelet flags + config.yaml", 0.03, 0.06)
    _edge(parts, (2.2, -0.35, 0.95), (4.95, -0.45, -0.35), "edge-probe-w1", MAT_DENY, ped, "probe node01:10250 / :10255", 0.03, 0.08)
    lod = MeshBuilder()
    lod.add_box(0, -0.75, 0, 6.0, 0.12, 3.4)
    parts.append((lod, MAT_VOID, "lod1-hardening-proxy", {"il": {"lod": 1, "role": "lod-proxy"}}))
    lodw = MeshBuilder()
    lodw.add_box(4.45, -0.75, -0.2, 1.9, 0.12, 3.2)
    parts.append((lodw, MAT_VOID, "lod1-hardening-w1-proxy", {"il": {"lod": 1, "role": "lod-proxy"}}))
    return parts


def scene_cks_static_analysis() -> list:
    """CKS Supply Chain Security — static analysis of user workloads (kubesec + KubeLinter) cutaway. A git repo with the
    payments-api.yaml manifest card (privileged, runAsNonRoot, readOnlyRootFilesystem, resources, the secret env var, the
    image tag, and a KubeLinter ignore-check annotation tag); the kubesec scanner with its score gauge and the KubeLinter
    scanner with its report feed a CI gate (set -e vs || true); behind the gate kube-apiserver → namespace payments →
    payments-pod over its container image layer. sim-* parts are revealed only by the rules engine. Added 2026-11-05
    (fifth CKS asset)."""
    parts = []
    ped = {"il": {"role": "pedagogy", "topic": "cks-static-analysis", "cert": "CKS", "domain": "supply-chain-security"}}
    floor = MeshBuilder()
    floor.add_box(0, -0.9, 0, 6.8, 0.08, 4.0)
    parts.append((floor, MAT_VOID, "sa-floor", {**ped, "label": "Static analysis of workloads (CKS cutaway)"}))
    # Git repo + manifest card (left)
    repo = MeshBuilder()
    repo.add_chamfer_box(-2.4, -0.8, 0.0, 1.6, 0.08, 3.0, 0.03)
    parts.append((repo, MAT_INK, "git-repo", {**ped, "label": "payments repo (CI runner checkout)", "kind": "Repo"}))
    card = MeshBuilder()
    card.add_chamfer_box(-2.4, -0.2, 0.0, 1.1, 1.1, 0.05, 0.02)
    parts.append((card, MAT_PAPER, "manifest-file", {**ped, "label": "payments-api.yaml (Deployment)", "kind": "Manifest"}))
    fields = [
        ("field-privileged", 0.22, "securityContext.privileged (kubesec Privileged -30)"),
        ("field-nonroot", 0.08, "securityContext.runAsNonRoot (checked by the kubelet against the image user)"),
        ("field-rootfs", -0.06, "securityContext.readOnlyRootFilesystem"),
        ("field-resources", -0.20, "resources.requests / limits"),
        ("field-secret", -0.34, "env PAYMENTS_API_SECRET: literal value vs secretKeyRef"),
        ("field-image", -0.48, "image tag (:latest is mutable)"),
    ]
    for name, y, label in fields:
        f = MeshBuilder()
        f.add_chamfer_box(-2.4, y, 0.04, 0.9, 0.09, 0.03, 0.01)
        parts.append((f, MAT_MUTED, name, {**ped, "label": label, "kind": "Field"}))
    tag = MeshBuilder()
    tag.add_chamfer_box(-1.75, 0.3, 0.05, 0.22, 0.14, 0.03, 0.01)
    parts.append((tag, MAT_TAINT, "lint-ignore", {**ped, "label": "ignore-check.kube-linter.io/privileged-container (silences one check only)", "kind": "Annotation"}))
    leak = MeshBuilder()
    leak.add_sphere(-1.8, -0.34, 0.12, 0.09, 10, 12)
    parts.append((leak, MAT_DENY, "sim-secret-leak", {**ped, "label": "literal secret in the Deployment spec (readable with get deploy -o yaml, committed to git)", "simOnly": True}))
    # Scanners (centre)
    ks = MeshBuilder()
    ks.add_cylinder(-0.6, -0.5, -0.8, 0.32, 0.6, 28)
    parts.append((ks, MAT_GOLD, "kubesec", {**ped, "label": "kubesec scan (sums rule points; exit 2 when score ≤ 0)", "kind": "Scanner"}))
    gauge = MeshBuilder()
    gauge.add_cylinder(-0.6, -0.1, -0.8, 0.22, 0.06, 24)
    parts.append((gauge, MAT_LED, "kubesec-score", {**ped, "label": "score: Passed (≥ 0) / Failed (< 0)", "kind": "Report"}))
    kcrit = MeshBuilder()
    kcrit.add_sphere(-0.6, 0.08, -0.8, 0.12, 10, 12)
    parts.append((kcrit, MAT_DENY, "sim-kubesec-critical", {**ped, "label": "Failed with a negative score (critical rules outweigh the rest)", "simOnly": True}))
    kl = MeshBuilder()
    kl.add_chamfer_box(-0.6, -0.5, 0.8, 0.6, 0.6, 0.6, 0.05)
    parts.append((kl, MAT_CYAN, "kube-linter", {**ped, "label": "kube-linter lint (one report per failed check; exit 1)", "kind": "Scanner"}))
    rep = MeshBuilder()
    rep.add_chamfer_box(-0.6, -0.05, 0.8, 0.5, 0.3, 0.05, 0.02)
    parts.append((rep, MAT_PAPER, "lint-report", {**ped, "label": "lint report: (check: …, remediation: …)", "kind": "Report"}))
    lfail = MeshBuilder()
    lfail.add_sphere(-0.6, 0.18, 0.8, 0.11, 10, 12)
    parts.append((lfail, MAT_DENY, "sim-lint-fail", {**ped, "label": "Error: found N lint errors", "simOnly": True}))
    _edge(parts, (-1.85, -0.3, -0.1), (-0.9, -0.4, -0.75), "edge-manifest-kubesec", MAT_LED, ped, "file → kubesec", 0.03, 0.06)
    _edge(parts, (-1.85, -0.3, 0.1), (-0.9, -0.4, 0.75), "edge-manifest-linter", MAT_LED, ped, "file → KubeLinter", 0.03, 0.06)
    # CI gate
    ci = MeshBuilder()
    ci.add_chamfer_box(0.75, -0.8, 0.0, 1.0, 0.08, 2.6, 0.03)
    parts.append((ci, MAT_INK, "ci-pipeline", {**ped, "label": "ci/lint.sh (set -e)", "kind": "Pipeline"}))
    gate = MeshBuilder()
    gate.add_chamfer_box(0.75, -0.35, 0.0, 0.12, 0.8, 1.2, 0.03)
    parts.append((gate, MAT_SHIELD, "ci-gate", {**ped, "label": "CI gate: stops on a non-zero scanner exit code (unless || true)", "kind": "Gate"}))
    blk = MeshBuilder()
    blk.add_chamfer_box(0.92, -0.35, 0.0, 0.05, 0.9, 1.3, 0.02)
    parts.append((blk, MAT_SHIELD, "sim-gate-block", {**ped, "label": "job failed: kubectl apply never ran", "simOnly": True}))
    byp = MeshBuilder()
    byp.add_sphere(0.75, 0.2, 0.0, 0.13, 10, 12)
    parts.append((byp, MAT_DENY, "sim-gate-bypass", {**ped, "label": "|| true: findings printed, exit code thrown away, applied anyway", "simOnly": True}))
    _edge(parts, (-0.25, -0.35, -0.7), (0.65, -0.35, -0.2), "edge-scan-gate", MAT_LED, ped, "exit codes → gate", 0.03, 0.06)
    # Cluster (right)
    api = MeshBuilder()
    api.add_cylinder(1.8, -0.45, -1.0, 0.28, 0.6, 28)
    parts.append((api, MAT_GOLD, "kube-apiserver", {**ped, "label": "kube-apiserver (never consults kubesec or KubeLinter)", "kind": "Component"}))
    ns = MeshBuilder()
    ns.add_chamfer_box(2.4, -0.8, 0.5, 1.6, 0.08, 1.8, 0.03)
    parts.append((ns, MAT_INK, "ns-payments", {**ped, "label": "namespace payments", "kind": "Namespace"}))
    img = MeshBuilder()
    img.add_chamfer_box(2.4, -0.68, 0.5, 0.7, 0.12, 0.7, 0.02)
    parts.append((img, MAT_MUTED, "image-layer", {**ped, "label": "container image (:latest runs as root · 1.4.2 USER 65532)", "kind": "Image"}))
    pod = MeshBuilder()
    pod.add_sphere(2.4, -0.3, 0.5, 0.26, 14, 16)
    parts.append((pod, MAT_CYAN, "payments-pod", {**ped, "label": "payments-api pod", "kind": "Pod"}))
    cc = MeshBuilder()
    cc.add_sphere(2.4, 0.05, 0.5, 0.11, 10, 12)
    parts.append((cc, MAT_TAINT, "sim-ccce", {**ped, "label": "CreateContainerConfigError: container has runAsNonRoot and image will run as root", "simOnly": True}))
    flare = MeshBuilder()
    flare.add_sphere(2.4, -0.3, 0.5, 0.34, 12, 14)
    parts.append((flare, MAT_DENY, "sim-privileged-flare", {**ped, "label": "privileged container running (near-unrestricted host access)", "simOnly": True}))
    _edge(parts, (0.85, -0.35, -0.3), (1.55, -0.4, -0.95), "edge-gate-api", MAT_LED, ped, "kubectl apply", 0.03, 0.06)
    _edge(parts, (1.95, -0.45, -0.75), (2.3, -0.35, 0.3), "edge-api-pod", MAT_LED, ped, "rollout → pods", 0.03, 0.06)
    lod = MeshBuilder()
    lod.add_box(0, -0.75, 0, 6.2, 0.12, 3.4)
    parts.append((lod, MAT_VOID, "lod1-static-proxy", {"il": {"lod": 1, "role": "lod-proxy"}}))
    return parts


def scene_cks_sandbox_runtime() -> list:
    """CKS Minimize Microservice Vulnerabilities — sandboxed container runtimes (RuntimeClass + gVisor/runsc) cutaway.
    kube-apiserver with the RuntimeClass card (handler runsc, scheduling.nodeSelector, overhead.podFixed) and the
    Deployment card (runtimeClassName); node01 with containerd (runc and runsc handlers), the gVisor Sentry (a user-space
    kernel) and Gofer under the payments pod, over the host kernel, plus a CPU capacity gauge; node02 with containerd and
    only runc. A syscall stream from the pod goes to the host kernel (runc) or the Sentry (runsc). sim-* parts are revealed
    only by the rules engine. Added 2026-11-06 (sixth CKS asset). 2026-12-09: + the Kata bay — RuntimeClass kata-qemu card
    (with its nodeSelector field) by the API server, and node03 (bare metal, /dev/kvm, labelled katacontainers.io/kata-runtime=true)
    with containerd's kata-qemu handler and a VM (its own kernel) around the pod; sim-no-kvm / sim-kata-pod-n1 on node01 when
    the pod lands where there is no KVM; sim-vm-contained when an exploit only reaches the VM kernel."""
    parts = []
    ped = {"il": {"role": "pedagogy", "topic": "cks-sandbox-runtime", "cert": "CKS", "domain": "minimize-microservice-vulnerabilities"}}
    floor = MeshBuilder()
    floor.add_box(1.2, -0.9, 0, 9.6, 0.08, 4.2)
    parts.append((floor, MAT_VOID, "sr-floor", {**ped, "label": "Sandboxed runtimes (CKS cutaway)"}))
    # Control plane + objects (left)
    api = MeshBuilder()
    api.add_cylinder(-3.0, -0.45, -1.3, 0.28, 0.6, 28)
    parts.append((api, MAT_GOLD, "kube-apiserver", {**ped, "label": "kube-apiserver (RuntimeClass admission controller)", "kind": "Component"}))
    rc = MeshBuilder()
    rc.add_chamfer_box(-2.8, -0.2, -0.1, 1.1, 1.0, 0.05, 0.02)
    parts.append((rc, MAT_PAPER, "runtimeclass", {**ped, "label": "RuntimeClass gvisor (handler: runsc; cluster-scoped; handler is immutable)", "kind": "RuntimeClass"}))
    sel = MeshBuilder()
    sel.add_chamfer_box(-2.8, 0.1, -0.06, 0.9, 0.14, 0.03, 0.01)
    parts.append((sel, MAT_MUTED, "rc-selector", {**ped, "label": "scheduling.nodeSelector: sandbox.gvisor.dev/runtime=gvisor", "kind": "Field"}))
    ovh = MeshBuilder()
    ovh.add_chamfer_box(-2.8, -0.1, -0.06, 0.9, 0.14, 0.03, 0.01)
    parts.append((ovh, MAT_MUTED, "rc-overhead", {**ped, "label": "overhead.podFixed: cpu 250m, memory 120Mi (added to every pod's requests)", "kind": "Field"}))
    miss = MeshBuilder()
    miss.add_sphere(-2.15, 0.25, -0.05, 0.12, 10, 12)
    parts.append((miss, MAT_DENY, "sim-rc-missing", {**ped, "label": "pod rejected: RuntimeClass \"gvisor\" not found", "simOnly": True}))
    dep = MeshBuilder()
    dep.add_chamfer_box(-2.8, -0.2, 1.4, 1.1, 0.9, 0.05, 0.02)
    parts.append((dep, MAT_PAPER, "deploy-card", {**ped, "label": "Deployment payments-api", "kind": "Deployment"}))
    frc = MeshBuilder()
    frc.add_chamfer_box(-2.8, 0.1, 1.44, 0.9, 0.14, 0.03, 0.01)
    parts.append((frc, MAT_MUTED, "field-runtimeclass", {**ped, "label": "spec.template.spec.runtimeClassName: gvisor (immutable on a running pod; roll the Deployment)", "kind": "Field"}))
    freq = MeshBuilder()
    freq.add_chamfer_box(-2.8, -0.12, 1.44, 0.9, 0.14, 0.03, 0.01)
    parts.append((freq, MAT_MUTED, "field-requests", {**ped, "label": "resources.requests.cpu (600m, or 800m in the big variant)", "kind": "Field"}))
    # node01
    n1 = MeshBuilder()
    n1.add_chamfer_box(0.2, -0.82, -0.3, 3.2, 0.08, 3.0, 0.03)
    parts.append((n1, MAT_INK, "node-01", {**ped, "label": "node01 (labelled sandbox.gvisor.dev/runtime=gvisor; 1000m CPU free)", "kind": "Node"}))
    hk = MeshBuilder()
    hk.add_chamfer_box(0.4, -0.7, 0.2, 2.5, 0.12, 1.6, 0.03)
    parts.append((hk, MAT_VOID, "host-kernel", {**ped, "label": "node01 host Linux kernel (one kernel shared by every runc container)", "kind": "Kernel"}))
    ct = MeshBuilder()
    ct.add_cylinder(-0.9, -0.45, -1.3, 0.22, 0.5, 24)
    parts.append((ct, MAT_GOLD, "containerd", {**ped, "label": "containerd (/etc/containerd/config.toml: runtimes.runc, runtimes.runsc; restart to load)", "kind": "Runtime"}))
    hr = MeshBuilder()
    hr.add_chamfer_box(-0.2, -0.5, -1.3, 0.5, 0.4, 0.4, 0.04)
    parts.append((hr, MAT_CYAN, "handler-runc", {**ped, "label": "handler runc (io.containerd.runc.v2): syscalls go straight to the host kernel", "kind": "Handler"}))
    hs = MeshBuilder()
    hs.add_chamfer_box(0.5, -0.5, -1.3, 0.5, 0.4, 0.4, 0.04)
    parts.append((hs, MAT_SHIELD, "handler-runsc", {**ped, "label": "handler runsc (io.containerd.runsc.v1): gVisor", "kind": "Handler"}))
    nrt = MeshBuilder()
    nrt.add_sphere(0.5, -0.1, -1.3, 0.12, 10, 12)
    parts.append((nrt, MAT_DENY, "sim-no-runtime-n1", {**ped, "label": "FailedCreatePodSandBox: no runtime for \"runsc\" is configured (node01)", "simOnly": True}))
    sentry = MeshBuilder()
    sentry.add_chamfer_box(0.9, -0.38, 0.3, 1.2, 0.5, 1.2, 0.06)
    parts.append((sentry, MAT_SHIELD, "sentry", {**ped, "label": "gVisor Sentry: a user-space kernel that serves the pod's syscalls (uname -r: 4.4.0)", "kind": "Sandbox"}))
    gofer = MeshBuilder()
    gofer.add_chamfer_box(1.75, -0.5, 0.3, 0.3, 0.3, 0.5, 0.03)
    parts.append((gofer, MAT_MUTED, "gofer", {**ped, "label": "Gofer: mediates the pod's file access", "kind": "Sandbox"}))
    pod = MeshBuilder()
    pod.add_sphere(0.9, 0.0, 0.3, 0.3, 14, 16)
    parts.append((pod, MAT_CYAN, "payments-pod", {**ped, "label": "payments-api pod", "kind": "Pod"}))
    cap = MeshBuilder()
    cap.add_chamfer_box(-0.9, -0.55, 0.9, 0.3, 0.28, 0.3, 0.03)
    parts.append((cap, MAT_MUTED, "cpu-capacity", {**ped, "label": "node01 allocatable CPU left: 1000m", "kind": "Capacity"}))
    ovs = MeshBuilder()
    ovs.add_chamfer_box(-0.9, -0.3, 0.9, 0.3, 0.14, 0.3, 0.02)
    parts.append((ovs, MAT_TAINT, "sim-overhead-slab", {**ped, "label": "RuntimeClass overhead (250m) counted on top of the pod requests", "simOnly": True}))
    pcpu = MeshBuilder()
    pcpu.add_sphere(-0.9, 0.0, 0.9, 0.13, 10, 12)
    parts.append((pcpu, MAT_DENY, "sim-pending-cpu", {**ped, "label": "Pending: 1 Insufficient cpu (requests + overhead > free)", "simOnly": True}))
    # attacker syscall + outcomes
    poc = MeshBuilder()
    poc.add_chamfer_box(0.9, 0.45, 0.3, 0.2, 0.12, 0.2, 0.02)
    parts.append((poc, MAT_TAINT, "attacker-poc", {**ped, "label": "compromised app running a host-kernel exploit PoC (lab-only, simulated)", "kind": "Attacker"}))
    esc = MeshBuilder()
    esc.add_sphere(0.4, -0.55, 0.2, 0.34, 12, 14)
    parts.append((esc, MAT_DENY, "sim-escape", {**ped, "label": "container escape: the exploit reached the host kernel (root on node01, every neighbour pod exposed)", "simOnly": True}))
    cont = MeshBuilder()
    cont.add_chamfer_box(0.9, -0.1, 0.3, 1.3, 0.04, 1.3, 0.03)
    parts.append((cont, MAT_SHIELD, "sim-contained", {**ped, "label": "contained: the Sentry served the syscall; the host kernel never saw that path", "simOnly": True}))
    _edge(parts, (0.9, -0.2, 0.25), (0.4, -0.62, 0.2), "edge-syscall-host", MAT_LED, ped, "runc: syscalls → host kernel", 0.03, 0.06)
    _edge(parts, (0.9, 0.0, 0.3), (0.9, -0.3, 0.3), "edge-syscall-sentry", MAT_LED, ped, "runsc: syscalls → Sentry", 0.03, 0.06)
    _edge(parts, (-0.2, -0.45, -1.1), (-0.1, -0.2, 0.0), "edge-containerd-runc", MAT_LED, ped, "containerd → runc shim", 0.03, 0.06)
    _edge(parts, (0.1, -0.45, -1.1), (0.7, -0.2, 0.0), "edge-containerd-runsc", MAT_LED, ped, "containerd → runsc shim", 0.03, 0.06)
    _edge(parts, (-2.75, -0.45, -1.2), (-1.1, -0.45, -1.3), "edge-api-containerd", MAT_LED, ped, "kubelet → containerd (CRI): RuntimeClass handler name", 0.03, 0.06)
    _edge(parts, (-2.8, -0.2, 0.15), (-2.8, -0.2, 1.1), "edge-rc-deploy", MAT_LED, ped, "runtimeClassName → RuntimeClass", 0.03, 0.06)
    # node02
    n2 = MeshBuilder()
    n2.add_chamfer_box(3.4, -0.82, 0.0, 1.5, 0.08, 2.4, 0.03)
    parts.append((n2, MAT_INK, "node-02", {**ped, "label": "node02 (no runsc installed, no gVisor label; emptier, so the scheduler likes it)", "kind": "Node"}))
    k2 = MeshBuilder()
    k2.add_chamfer_box(3.4, -0.7, 0.3, 1.2, 0.12, 1.0, 0.03)
    parts.append((k2, MAT_VOID, "node02-kernel", {**ped, "label": "node02 host kernel", "kind": "Kernel"}))
    ct2 = MeshBuilder()
    ct2.add_cylinder(3.4, -0.45, -0.7, 0.18, 0.4, 24)
    parts.append((ct2, MAT_GOLD, "containerd-n2", {**ped, "label": "containerd on node02: runc only", "kind": "Runtime"}))
    ghost = MeshBuilder()
    ghost.add_sphere(3.4, -0.2, 0.3, 0.26, 12, 14)
    parts.append((ghost, MAT_MUTED, "sim-pod-node02", {**ped, "label": "payments-api pod scheduled to node02 (no label required: the scheduler never checks handlers)", "simOnly": True}))
    nrt2 = MeshBuilder()
    nrt2.add_sphere(3.4, 0.2, 0.3, 0.12, 10, 12)
    parts.append((nrt2, MAT_DENY, "sim-no-runtime-n2", {**ped, "label": "FailedCreatePodSandBox: no runtime for \"runsc\" is configured (node02)", "simOnly": True}))
    # Kata bay (2026-12-09): RuntimeClass kata-qemu card + node03 (bare metal with /dev/kvm)
    rck = MeshBuilder()
    rck.add_chamfer_box(-2.8, -0.25, -0.75, 1.1, 0.6, 0.05, 0.02)
    parts.append((rck, MAT_PAPER, "rc-kata", {**ped, "label": "RuntimeClass kata-qemu (handler: kata-qemu, from kata-deploy; overhead cpu 250m, memory 160Mi)", "kind": "RuntimeClass"}))
    rcks = MeshBuilder()
    rcks.add_chamfer_box(-2.8, -0.15, -0.71, 0.9, 0.14, 0.03, 0.01)
    parts.append((rcks, MAT_MUTED, "rc-kata-selector", {**ped, "label": "scheduling.nodeSelector: katacontainers.io/kata-runtime=true (merged at admission)", "kind": "Field"}))
    nokvm = MeshBuilder()
    nokvm.add_sphere(-0.2, 0.25, 0.9, 0.12, 10, 12)
    parts.append((nokvm, MAT_DENY, "sim-no-kvm", {**ped, "label": "FailedCreatePodSandBox on node01: Could not access KVM kernel module (no /dev/kvm on a cloud VM without nested virt)", "simOnly": True}))
    kghost = MeshBuilder()
    kghost.add_sphere(-0.2, -0.05, 0.9, 0.22, 12, 14)
    parts.append((kghost, MAT_MUTED, "sim-kata-pod-n1", {**ped, "label": "Kata pod bound to node01 (stays there until re-created)", "simOnly": True}))
    n3 = MeshBuilder()
    n3.add_chamfer_box(5.2, -0.82, 0.0, 1.6, 0.08, 3.0, 0.03)
    parts.append((n3, MAT_INK, "node-03", {**ped, "label": "node03 (bare metal; labelled katacontainers.io/kata-runtime=true by kata-deploy)", "kind": "Node"}))
    k3 = MeshBuilder()
    k3.add_chamfer_box(5.2, -0.7, 0.4, 1.3, 0.12, 1.4, 0.03)
    parts.append((k3, MAT_VOID, "node03-kernel", {**ped, "label": "node03 host kernel 6.8.0-45-generic (behind the hypervisor)", "kind": "Kernel"}))
    kvm = MeshBuilder()
    kvm.add_chamfer_box(4.6, -0.55, -1.1, 0.3, 0.2, 0.3, 0.03)
    parts.append((kvm, MAT_LED, "kvm-device", {**ped, "label": "/dev/kvm (hardware virtualization: VT-x / AMD-V)", "kind": "Device"}))
    ct3 = MeshBuilder()
    ct3.add_cylinder(5.4, -0.45, -1.1, 0.18, 0.4, 24)
    parts.append((ct3, MAT_GOLD, "containerd-n3", {**ped, "label": "containerd on node03: runc + kata-qemu (io.containerd.kata-qemu.v2)", "kind": "Runtime"}))
    hk3 = MeshBuilder()
    hk3.add_chamfer_box(5.4, -0.1, -1.1, 0.45, 0.3, 0.35, 0.04)
    parts.append((hk3, MAT_SHIELD, "handler-kata", {**ped, "label": "handler kata-qemu: the shim boots one QEMU/KVM VM per pod", "kind": "Handler"}))
    vm = MeshBuilder()
    vm.add_chamfer_box(5.2, -0.3, 0.4, 1.2, 0.7, 1.2, 0.08)
    parts.append((vm, MAT_SHIELD, "kata-vm", {**ped, "label": "Kata VM: the pod's own lightweight virtual machine", "kind": "Sandbox"}))
    vmk = MeshBuilder()
    vmk.add_chamfer_box(5.2, -0.55, 0.4, 1.0, 0.1, 1.0, 0.03)
    parts.append((vmk, MAT_CRYSTAL, "vm-kernel", {**ped, "label": "VM kernel 6.12.28 (uname -r inside the pod)", "kind": "Kernel"}))
    kpod = MeshBuilder()
    kpod.add_sphere(5.2, -0.15, 0.4, 0.24, 14, 16)
    parts.append((kpod, MAT_CYAN, "kata-pod", {**ped, "label": "payments-api pod under kata-qemu", "kind": "Pod"}))
    vmc = MeshBuilder()
    vmc.add_chamfer_box(5.2, 0.1, 0.4, 1.3, 0.04, 1.3, 0.03)
    parts.append((vmc, MAT_SHIELD, "sim-vm-contained", {**ped, "label": "exploit reached the VM kernel only: node03 needs a second, hypervisor bug", "simOnly": True}))
    _edge(parts, (5.4, -0.3, -0.9), (5.2, -0.3, -0.2), "edge-containerd-kata", MAT_LED, ped, "containerd → kata shim → VM", 0.03, 0.06)
    _edge(parts, (5.2, -0.15, 0.4), (5.2, -0.5, 0.4), "edge-syscall-vm", MAT_LED, ped, "kata: syscalls → the VM's own kernel", 0.03, 0.06)
    lod = MeshBuilder()
    lod.add_box(1.2, -0.75, 0, 9.0, 0.12, 3.8)
    parts.append((lod, MAT_VOID, "lod1-sandbox-proxy", {"il": {"lod": 1, "role": "lod-proxy"}}))
    return parts


def scene_cks_image_trust() -> list:
    """CKS Supply Chain Security — image trust: Dockerfile linting (hadolint) → keyless signing (Sigstore: OIDC → Fulcio →
    Rekor) → admission verification by identity (Sigstore policy-controller ClusterImagePolicy). Left: the repo with the
    Dockerfile card (FROM tag, ADD vs COPY, the last USER) and hadolint with its report; the CI runner (GitHub Actions) with
    its lint gate and OIDC token. Centre: Fulcio issuing a 10-minute certificate, the Rekor transparency log, the registry with
    the image and its signature. Right: kube-apiserver → policy-controller webhook with the ClusterImagePolicy card (issuer +
    subject) → namespace payments (policy.sigstore.dev/include label) → the payments-api pod. sim-* parts are revealed only by
    the rules engine. Added 2026-12-09 (seventh CKS asset)."""
    parts = []
    ped = {"il": {"role": "pedagogy", "topic": "cks-image-trust", "cert": "CKS", "domain": "supply-chain-security"}}
    floor = MeshBuilder()
    floor.add_box(0.2, -0.9, 0, 8.0, 0.08, 4.2)
    parts.append((floor, MAT_VOID, "it-floor", {**ped, "label": "Image trust: lint → keyless sign → verify at admission (CKS cutaway)"}))
    # Repo + Dockerfile (left)
    repo = MeshBuilder()
    repo.add_chamfer_box(-3.0, -0.8, 0.0, 1.5, 0.08, 3.2, 0.03)
    parts.append((repo, MAT_INK, "git-repo", {**ped, "label": "acme/payments-api repo", "kind": "Repo"}))
    df = MeshBuilder()
    df.add_chamfer_box(-3.0, -0.2, -0.5, 1.1, 0.9, 0.05, 0.02)
    parts.append((df, MAT_PAPER, "dockerfile", {**ped, "label": "Dockerfile", "kind": "Dockerfile"}))
    for name, y, label in [
        ("df-from", 0.12, "FROM node:22.11-bookworm-slim (DL3007 when it says :latest)"),
        ("df-add", -0.06, "COPY . /app (DL3020 error when it is ADD)"),
        ("df-user", -0.24, "USER 10001 (DL3002 warning when the last USER is root)"),
    ]:
        f = MeshBuilder()
        f.add_chamfer_box(-3.0, y, -0.46, 0.9, 0.12, 0.03, 0.01)
        parts.append((f, MAT_MUTED, name, {**ped, "label": label, "kind": "Field"}))
    hl = MeshBuilder()
    hl.add_cylinder(-3.0, -0.5, 0.9, 0.3, 0.55, 28)
    parts.append((hl, MAT_GOLD, "hadolint", {**ped, "label": "hadolint Dockerfile (default --failure-threshold info: any finding exits 1)", "kind": "Scanner"}))
    lr = MeshBuilder()
    lr.add_chamfer_box(-3.0, -0.05, 0.9, 0.5, 0.3, 0.05, 0.02)
    parts.append((lr, MAT_PAPER, "lint-report", {**ped, "label": "Dockerfile:LINE DLxxxx level: message", "kind": "Report"}))
    lf = MeshBuilder()
    lf.add_sphere(-3.0, 0.2, 0.9, 0.11, 10, 12)
    parts.append((lf, MAT_DENY, "sim-lint-findings", {**ped, "label": "hadolint findings (DL3007 · DL3020 · DL3002)", "simOnly": True}))
    _edge(parts, (-3.0, -0.3, -0.4), (-3.0, -0.4, 0.6), "edge-repo-lint", MAT_LED, ped, "Dockerfile → hadolint", 0.03, 0.06)
    # CI runner
    ci = MeshBuilder()
    ci.add_chamfer_box(-1.5, -0.8, 0.0, 1.0, 0.08, 3.0, 0.03)
    parts.append((ci, MAT_INK, "ci-runner", {**ped, "label": "GitHub Actions: release.yml on refs/heads/main (permissions: id-token: write)", "kind": "Pipeline"}))
    gate = MeshBuilder()
    gate.add_chamfer_box(-1.5, -0.35, 0.9, 0.12, 0.8, 1.0, 0.03)
    parts.append((gate, MAT_SHIELD, "ci-lint-gate", {**ped, "label": "lint gate: the job stops on hadolint's exit code", "kind": "Gate"}))
    byp = MeshBuilder()
    byp.add_sphere(-1.5, 0.2, 0.9, 0.13, 10, 12)
    parts.append((byp, MAT_DENY, "sim-gate-bypass", {**ped, "label": "--failure-threshold error: warnings printed, job passes, image ships as root", "simOnly": True}))
    tok = MeshBuilder()
    tok.add_chamfer_box(-1.5, -0.45, -0.9, 0.4, 0.25, 0.25, 0.03)
    parts.append((tok, MAT_SECRET, "oidc-token", {**ped, "label": "OIDC ID token (issuer https://token.actions.githubusercontent.com; subject = workflow ref)", "kind": "Identity"}))
    _edge(parts, (-2.7, -0.4, 0.9), (-1.6, -0.4, 0.9), "edge-lint-gate", MAT_LED, ped, "exit code → gate", 0.03, 0.06)
    # Sigstore (centre)
    fu = MeshBuilder()
    fu.add_cylinder(0.0, -0.45, -1.2, 0.3, 0.6, 28)
    parts.append((fu, MAT_GOLD, "fulcio-ca", {**ped, "label": "Fulcio CA: issues a code-signing certificate for the OIDC identity", "kind": "CA"}))
    cert = MeshBuilder()
    cert.add_chamfer_box(0.0, 0.05, -1.2, 0.5, 0.3, 0.04, 0.02)
    parts.append((cert, MAT_PAPER, "cert-short-lived", {**ped, "label": "X.509 cert, valid 10 minutes, SAN = https://github.com/acme/payments-api/.github/workflows/release.yml@refs/heads/main", "kind": "Certificate"}))
    cx = MeshBuilder()
    cx.add_sphere(0.3, 0.25, -1.2, 0.09, 10, 12)
    parts.append((cx, MAT_TAINT, "sim-cert-expired", {**ped, "label": "certificate expired (normal after 10 minutes — Rekor's timestamp proves it was valid at signing)", "simOnly": True}))
    rk = MeshBuilder()
    rk.add_chamfer_box(0.0, -0.5, 0.2, 0.9, 0.5, 0.9, 0.05)
    parts.append((rk, MAT_CRYSTAL, "rekor-log", {**ped, "label": "Rekor transparency log (append-only; signed entry timestamp)", "kind": "Log"}))
    rp = MeshBuilder()
    rp.add_sphere(0.0, -0.05, 0.2, 0.12, 10, 12)
    parts.append((rp, MAT_LED, "sim-rekor-proof", {**ped, "label": "inclusion proof + integrated time checked at verify", "simOnly": True}))
    reg = MeshBuilder()
    reg.add_chamfer_box(0.0, -0.6, 1.5, 1.0, 0.3, 0.8, 0.04)
    parts.append((reg, MAT_INK, "registry", {**ped, "label": "registry.example.com/payments/api", "kind": "Registry"}))
    img = MeshBuilder()
    img.add_chamfer_box(-0.2, -0.35, 1.5, 0.35, 0.25, 0.35, 0.03)
    parts.append((img, MAT_CYAN, "image-artifact", {**ped, "label": "image by digest", "kind": "Image"}))
    sig = MeshBuilder()
    sig.add_cylinder(0.25, -0.35, 1.5, 0.14, 0.08, 20)
    parts.append((sig, MAT_SHIELD, "signature-seal", {**ped, "label": "keyless signature + certificate (.sig)", "kind": "Signature"}))
    sf = MeshBuilder()
    sf.add_sphere(0.25, -0.1, 1.5, 0.11, 10, 12)
    parts.append((sf, MAT_DENY, "sim-sig-foreign", {**ped, "label": "signed — but by another identity (another repo's or branch's workflow)", "simOnly": True}))
    _edge(parts, (-1.3, -0.45, -0.9), (-0.3, -0.45, -1.2), "edge-ci-fulcio", MAT_LED, ped, "OIDC token → Fulcio → cert", 0.03, 0.06)
    _edge(parts, (-1.3, -0.45, -0.3), (-0.45, -0.5, 0.2), "edge-ci-rekor", MAT_LED, ped, "signature + cert → Rekor entry", 0.03, 0.06)
    _edge(parts, (-1.3, -0.45, 0.4), (-0.5, -0.5, 1.4), "edge-ci-registry", MAT_LED, ped, "push image + .sig", 0.03, 0.06)
    # Cluster (right)
    api = MeshBuilder()
    api.add_cylinder(1.8, -0.45, -1.2, 0.28, 0.6, 28)
    parts.append((api, MAT_GOLD, "kube-apiserver", {**ped, "label": "kube-apiserver (calls the policy.sigstore.dev webhook)", "kind": "Component"}))
    pc = MeshBuilder()
    pc.add_chamfer_box(2.6, -0.45, -1.2, 0.6, 0.5, 0.5, 0.05)
    parts.append((pc, MAT_SHIELD, "policy-controller", {**ped, "label": "Sigstore policy-controller (validating webhook; opt-in per namespace)", "kind": "Webhook"}))
    cip = MeshBuilder()
    cip.add_chamfer_box(3.4, -0.15, -1.2, 1.0, 0.8, 0.05, 0.02)
    parts.append((cip, MAT_PAPER, "cip-card", {**ped, "label": "ClusterImagePolicy payments-keyless (glob registry.example.com/payments/**)", "kind": "Policy"}))
    cid = MeshBuilder()
    cid.add_chamfer_box(3.4, -0.1, -1.16, 0.85, 0.14, 0.03, 0.01)
    parts.append((cid, MAT_MUTED, "cip-identity", {**ped, "label": "keyless identities: issuer token.actions.githubusercontent.com + exact subject of release.yml@refs/heads/main", "kind": "Field"}))
    loose = MeshBuilder()
    loose.add_sphere(3.95, 0.15, -1.15, 0.1, 10, 12)
    parts.append((loose, MAT_DENY, "sim-identity-loose", {**ped, "label": "subjectRegExp \".*\": any GitHub workflow anywhere is trusted", "simOnly": True}))
    ns = MeshBuilder()
    ns.add_chamfer_box(2.6, -0.8, 0.8, 2.2, 0.08, 2.0, 0.03)
    parts.append((ns, MAT_INK, "ns-payments", {**ped, "label": "namespace payments", "kind": "Namespace"}))
    nl = MeshBuilder()
    nl.add_chamfer_box(1.75, -0.7, 0.0, 0.5, 0.08, 0.2, 0.02)
    parts.append((nl, MAT_TAINT, "ns-include-label", {**ped, "label": "label policy.sigstore.dev/include=true (without it the webhook skips the namespace)", "kind": "Label"}))
    ne = MeshBuilder()
    ne.add_sphere(1.75, -0.4, 0.0, 0.1, 10, 12)
    parts.append((ne, MAT_DENY, "sim-ns-unenforced", {**ped, "label": "policy exists, namespace not opted in: nothing is checked", "simOnly": True}))
    pod = MeshBuilder()
    pod.add_sphere(2.6, -0.35, 0.9, 0.28, 14, 16)
    parts.append((pod, MAT_CYAN, "payments-pod", {**ped, "label": "payments-api pod", "kind": "Pod"}))
    rootf = MeshBuilder()
    rootf.add_sphere(2.6, 0.02, 0.9, 0.1, 10, 12)
    parts.append((rootf, MAT_TAINT, "sim-root-user", {**ped, "label": "image runs as root (the lint warning that the gate let through)", "simOnly": True}))
    bad = MeshBuilder()
    bad.add_sphere(2.6, -0.35, 0.9, 0.36, 12, 14)
    parts.append((bad, MAT_DENY, "sim-admitted-bad", {**ped, "label": "admitted: unsigned or foreign-signed image running", "simOnly": True}))
    den = MeshBuilder()
    den.add_chamfer_box(2.25, -0.35, 0.3, 0.05, 0.8, 0.9, 0.02)
    parts.append((den, MAT_SHIELD, "sim-denied", {**ped, "label": "admission webhook \"policy.sigstore.dev\" denied the request", "simOnly": True}))
    _edge(parts, (2.05, -0.45, -1.2), (2.3, -0.45, -1.2), "edge-api-webhook", MAT_LED, ped, "AdmissionReview → webhook", 0.03, 0.06)
    _edge(parts, (2.4, -0.45, -0.95), (0.5, -0.5, 1.3), "edge-webhook-registry", MAT_LED, ped, "fetch .sig + cert", 0.03, 0.06)
    _edge(parts, (2.4, -0.4, -1.0), (0.45, -0.45, 0.25), "edge-webhook-rekor", MAT_LED, ped, "check Rekor inclusion + time", 0.03, 0.06)
    lod = MeshBuilder()
    lod.add_box(0.2, -0.75, 0, 7.4, 0.12, 3.8)
    parts.append((lod, MAT_VOID, "lod1-trust-proxy", {"il": {"lod": 1, "role": "lod-proxy"}}))
    return parts


SCENES = {
    "lecture-k8s-control-plane.glb": scene_k8s_control_plane,
    "cert-cka.glb": scene_cert_cka,
    "rack-19u.glb": scene_rack_19u,
    "hermetic-monas.glb": scene_hermetic_monas,
    "sim-superlab.glb": scene_sim_superlab,
    "k8s-cluster.glb": scene_k8s_control_plane,  # alias
    "muse-dee-monas.glb": scene_muse_dee_monas,
    "cka-etcd-quorum.glb": scene_cka_etcd_quorum,
    "cni-pod-network.glb": scene_cni_pod_network,
    "rbac-authz-graph.glb": scene_rbac_authz_graph,
    "service-mesh-sidecar.glb": scene_service_mesh_sidecar,
    "storage-csi-pv.glb": scene_storage_csi_pv,
    "ingress-gateway.glb": scene_ingress_gateway,
    "hpa-autoscaling.glb": scene_hpa_autoscaling,
    "network-policy-isolation.glb": scene_network_policy_isolation,
    "secrets-configmaps.glb": scene_secrets_configmaps,
    "scheduling-affinity.glb": scene_scheduling_affinity,
    "aws-vpc-multi-az.glb": scene_aws_vpc_multi_az,
    "aws-iam-policy-eval.glb": scene_aws_iam_policy_eval,
    "node-troubleshoot.glb": scene_node_troubleshoot,
    "service-dns.glb": scene_service_dns,
    "cks-pod-security.glb": scene_cks_pod_security,
    "cks-supply-chain.glb": scene_cks_supply_chain,
    "cks-runtime-security.glb": scene_cks_runtime_security,
    "cks-cluster-hardening.glb": scene_cks_cluster_hardening,
    "cks-static-analysis.glb": scene_cks_static_analysis,
    "cks-sandbox-runtime.glb": scene_cks_sandbox_runtime,
    "cks-image-trust.glb": scene_cks_image_trust,
}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Author Interstitium immersive .glb assets")
    ap.add_argument(
        "--out",
        type=Path,
        default=Path("docs/assets/immersive"),
        help="Output directory for .glb files",
    )
    ap.add_argument("--only", nargs="*", help="Optional subset of filenames")
    args = ap.parse_args(argv)
    out: Path = args.out
    out.mkdir(parents=True, exist_ok=True)
    selected = args.only or list(SCENES.keys())
    written = []
    for name in selected:
        if name not in SCENES:
            print(f"unknown scene: {name}", file=sys.stderr)
            continue
        parts = SCENES[name]()
        extras = {
            "interstitium": {
                "sceneId": name.replace(".glb", ""),
                "authored": "kit-v2",
                "blenderPolish": "scripts/blender_polish_glb.py",
            }
        }
        blob = pack_glb(parts, scene_extras=extras)
        path = out / name
        path.write_bytes(blob)
        magic = blob[:4]
        assert magic == b"glTF", magic
        written.append((name, len(blob), len(parts)))
        print(f"wrote {path} ({len(blob)} bytes, {len(parts)} meshes)")
    return 0 if written else 1


if __name__ == "__main__":
    raise SystemExit(main())
