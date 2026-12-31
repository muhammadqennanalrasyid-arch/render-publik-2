# -*- coding: utf-8 -*-
"""
HUJAN DESA INDONESIA - satu file, Blender 4.5 s.d. 5.3
Satuan nyata: 1 unit = 1 meter. Tidak memakai Action.fcurves sama sekali.

CARA PAKAI
  GUI      : tab Scripting > Open hujan_desa.py > Run Script, lalu tekan Spasi.
  Terminal : blender -b -P hujan_desa.py -- --render //hasil/ --mulai 1 --akhir 72
             (opsi tambahan: --mesin CYCLES --sampel 64 --lebar 1280)
  Python   : buat_hujan(area=(7.0, 6.0), intensitas=1.0, frame=1)

Semua objek dibuat di scene terpisah "HujanDesa"; scene lama Anda tidak disentuh.
Objek: tanah basah, genangan, tetes, percikan, atap seng (+ 4 tiang penyangga),
tetesan atap, payung warung, serta kamera, 3 lampu, dan probe pantulan.
"""
import math
import random
import sys

import bmesh
import bpy
import numpy as np
from bpy.app.handlers import persistent
from mathutils import Vector
from mathutils.bvhtree import BVHTree

# ============================ PENGATURAN ============================
NAMA_SCENE = "HujanDesa"
MESIN = "EEVEE"            # "EEVEE" (cepat) atau "CYCLES" (paling realistis)
FPS = 24
SEED = 7

KEC_HUJAN = 7.5            # m/s, kecepatan terminal tetes besar
TINGGI_AWAN = 4.6          # m, tinggi awal tetes
SHUTTER = 1.0 / 60.0       # s, menentukan panjang garis motion blur
LEBAR_TETES = 0.0045       # m
TETES_PER_M2 = 80          # pada intensitas 1.0
G = 9.81

MUKA_AIR = -0.004          # m, tinggi muka genangan
DALAM_GENANGAN = 0.028     # m
# (x, y, radius_x, radius_y, fase bentuk)
GENANGAN = [
    (0.15, -1.55, 0.95, 0.60, 0.3),
    (-1.40, 0.02, 0.80, 0.27, 1.9),     # di bawah talang atap
    (-2.15, -1.60, 0.60, 0.42, 4.1),
    (2.00, -0.95, 0.72, 0.46, 2.7),
]

# Atap seng gelombang
ATAP_X = (-2.85, -0.15)
ATAP_Y = (0.10, 1.95)
ATAP_Z = (2.12, 2.48)      # depan (rendah), belakang (tinggi)
GEL_JARAK = 0.076          # m, jarak antar gelombang
GEL_AMP = 0.009            # m
SENG_TEBAL = 0.002
TIANG_ATAP = True
R_TIANG = 0.04

# Payung warung
PAYUNG_XY = (1.55, 0.65)
PAYUNG_R = 1.10
PAYUNG_PUNCAK = 2.38
PAYUNG_TEPI = 1.95
PAYUNG_SISI = 8
# ====================================================================

_DATA = {}      # cache scene (objek, BVH, partikel)


def acak(*kunci):
    """Angka acak deterministik: frame yang sama selalu menghasilkan hal sama."""
    return random.Random(":".join(map(str, (SEED,) + kunci)))


# -------------------------- util mesh --------------------------
def buat_objek(nama, verts, faces, mats, koleksi, halus=False, mat_idx=None):
    me = bpy.data.meshes.new(nama)
    isi_mesh(me, verts, faces, halus)
    for m in mats:
        me.materials.append(m)
    if mat_idx is not None:
        me.polygons.foreach_set("material_index", mat_idx)
    ob = bpy.data.objects.new(nama, me)
    koleksi.objects.link(ob)
    return ob


def isi_mesh(me, verts, faces, halus=True):
    me.clear_geometry()              # slot material tetap ada
    me.from_pydata(verts, [], faces)
    if halus and faces:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()


def silinder(p0, p1, r, sisi=12):
    p0, p1 = Vector(p0), Vector(p1)
    z = (p1 - p0).normalized()
    x = z.orthogonal().normalized()
    y = z.cross(x)
    v = []
    for p in (p0, p1):
        for i in range(sisi):
            a = 2 * math.pi * i / sisi
            v.append(p + x * math.cos(a) * r + y * math.sin(a) * r)
    f = [(i, (i + 1) % sisi, sisi + (i + 1) % sisi, sisi + i) for i in range(sisi)]
    f.append(tuple(range(sisi - 1, -1, -1)))
    f.append(tuple(range(sisi, 2 * sisi)))
    return v, f


def gabung(daftar):
    verts, faces = [], []
    for v, f in daftar:
        n = len(verts)
        verts += [tuple(p) for p in v]
        faces += [tuple(i + n for i in ff) for ff in f]
    return verts, faces


def template_bola(subdiv=1):
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=1.0)
    bm.verts.ensure_lookup_table()
    v = [tuple(p.co) for p in bm.verts]
    f = [tuple(p.index for p in ff.verts) for ff in bm.faces]
    bm.free()
    return v, f


# -------------------------- material ---------------------------
def set_input(node, nama, nilai):
    if nama in node.inputs:
        node.inputs[nama].default_value = nilai


def material(nama):
    m = bpy.data.materials.get(nama) or bpy.data.materials.new(nama)
    if bpy.app.version < (5, 0, 0):
        m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m, nt, bsdf


def noise(nt, skala, detail=4.0, vektor=None, empat_d=False):
    n = nt.nodes.new("ShaderNodeTexNoise")
    if empat_d:
        n.noise_dimensions = "4D"
    n.inputs["Scale"].default_value = skala
    n.inputs["Detail"].default_value = detail
    if vektor is None:
        vektor = nt.nodes.new("ShaderNodeNewGeometry").outputs["Position"]
    nt.links.new(vektor, n.inputs["Vector"])
    return n


def ramp(nt, sumber, stops):
    r = nt.nodes.new("ShaderNodeValToRGB")
    el = r.color_ramp.elements
    el[0].position, el[0].color = stops[0]
    el[1].position, el[1].color = stops[-1]
    for pos, col in stops[1:-1]:
        el.new(pos).color = col
    nt.links.new(sumber, r.inputs[0])
    return r.outputs[0]


def peta(nt, sumber, dari, ke):
    n = nt.nodes.new("ShaderNodeMapRange")
    n.inputs[1].default_value, n.inputs[2].default_value = dari
    n.inputs[3].default_value, n.inputs[4].default_value = ke
    nt.links.new(sumber, n.inputs[0])
    return n.outputs[0]


def bump(nt, bsdf, tinggi, kekuatan, jarak):
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = kekuatan
    b.inputs["Distance"].default_value = jarak
    nt.links.new(tinggi, b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])


def pakai_ao(nt, bsdf, warna, jarak=0.25):
    """Warna dasar x Ambient Occlusion."""
    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = jarak
    kali = nt.nodes.new("ShaderNodeVectorMath")
    kali.operation = "SCALE"
    nt.links.new(warna, kali.inputs[0])
    nt.links.new(peta(nt, ao.outputs["AO"], (0, 1), (0.25, 1)), kali.inputs["Scale"])
    nt.links.new(kali.outputs[0], bsdf.inputs["Base Color"])


def mat_tanah():
    m, nt, b = material("HD_TanahBasah")
    n1 = noise(nt, 1.6, 8.0).outputs[0]
    warna = ramp(nt, n1, [(0.32, (0.055, 0.030, 0.016, 1)),
                          (0.52, (0.125, 0.072, 0.038, 1)),
                          (0.72, (0.200, 0.128, 0.070, 1))])
    # atribut "basah": 1 di tepi genangan -> lebih gelap dan mengilap
    at = nt.nodes.new("ShaderNodeAttribute")
    at.attribute_name = "basah"
    basah = at.outputs[2]
    gelap = nt.nodes.new("ShaderNodeVectorMath")
    gelap.operation = "SCALE"
    nt.links.new(warna, gelap.inputs[0])
    nt.links.new(peta(nt, basah, (0, 1), (1.0, 0.5)), gelap.inputs["Scale"])
    pakai_ao(nt, b, gelap.outputs[0])
    # roughness map: tanah kusam, tepi basah lebih licin
    kasar = nt.nodes.new("ShaderNodeMath")
    kasar.operation = "SUBTRACT"
    nt.links.new(peta(nt, noise(nt, 3.5, 3.0).outputs[0], (0.35, 0.65), (0.62, 0.9)),
                 kasar.inputs[0])
    nt.links.new(peta(nt, basah, (0, 1), (0.0, 0.45)), kasar.inputs[1])
    nt.links.new(kasar.outputs[0], b.inputs["Roughness"])
    nt.links.new(peta(nt, basah, (0, 1), (0.12, 1.0)), b.inputs["Coat Weight"])
    set_input(b, "Coat Roughness", 0.06)
    set_input(b, "Coat IOR", 1.33)
    bump(nt, b, noise(nt, 28.0, 6.0).outputs[0], 0.7, 0.02)
    return m


def mat_air():
    m, nt, b = material("HD_AirBiru")
    set_input(b, "Base Color", (0.22, 0.60, 0.96, 1))
    set_input(b, "Emission Color", (0.03, 0.17, 0.42, 1))
    set_input(b, "Emission Strength", 0.22)
    set_input(b, "IOR", 1.333)
    set_input(b, "Transmission Weight", 0.92)
    # roughness map: air sangat kinclong
    nt.links.new(peta(nt, noise(nt, 2.0, 2.0).outputs[0], (0.3, 0.7), (0.005, 0.035)),
                 b.inputs["Roughness"])
    set_input(b, "Coat Weight", 0.5)
    set_input(b, "Coat Roughness", 0.01)
    n = noise(nt, 14.0, 1.0, empat_d=True)
    n.name = "riak_halus"
    bump(nt, b, n.outputs[0], 0.12, 0.012)
    if hasattr(m, "use_raytrace_refraction"):
        m.use_raytrace_refraction = True
    return m


def mat_seng():
    m, nt, b = material("HD_Seng")
    n = noise(nt, 4.0, 8.0).outputs[0]
    warna = ramp(nt, n, [(0.45, (0.36, 0.40, 0.43, 1)),
                         (0.60, (0.27, 0.29, 0.30, 1)),
                         (0.72, (0.20, 0.08, 0.03, 1))])     # karat tipis
    pakai_ao(nt, b, warna, 0.08)
    set_input(b, "Metallic", 0.85)
    nt.links.new(peta(nt, n, (0.4, 0.75), (0.22, 0.65)), b.inputs["Roughness"])
    set_input(b, "Coat Weight", 0.8)
    set_input(b, "Coat Roughness", 0.04)
    bump(nt, b, noise(nt, 60.0).outputs[0], 0.25, 0.004)
    return m


def mat_noise(nama, c1, c2, skala, rough, coat, bump_skala):
    m, nt, b = material(nama)
    n = noise(nt, skala, 6.0).outputs[0]
    pakai_ao(nt, b, ramp(nt, n, [(0.35, (*c1, 1)), (0.65, (*c2, 1))]), 0.15)
    nt.links.new(peta(nt, n, (0.35, 0.65), rough), b.inputs["Roughness"])
    set_input(b, "Coat Weight", coat)
    set_input(b, "Coat Roughness", 0.05)
    bump(nt, b, noise(nt, bump_skala).outputs[0], 0.35, 0.004)
    return m


def mat_tetes():
    m, nt, b = material("HD_TetesHujan")
    set_input(b, "Base Color", (0.75, 0.86, 1.0, 1))
    set_input(b, "Roughness", 0.04)
    set_input(b, "IOR", 1.333)
    set_input(b, "Alpha", 0.55)
    set_input(b, "Emission Color", (0.55, 0.68, 0.85, 1))
    set_input(b, "Emission Strength", 0.35)
    return m


# -------------------------- bentuk dasar -----------------------
def jarak_genangan(x, y):
    """Jarak ternormalisasi (<1 = di dalam) untuk tiap genangan."""
    hasil = []
    for cx, cy, rx, ry, fase in GENANGAN:
        u, v = (x - cx) / rx, (y - cy) / ry
        t = np.arctan2(v, u)
        tepi = 1 + 0.12 * np.sin(3 * t + fase) + 0.07 * np.sin(5 * t + 2 * fase)
        hasil.append(np.hypot(u, v) / tepi)
    return np.array(hasil)


def geo_tanah(lebar, dalam, sel=0.025):
    nx, ny = int(lebar / sel) + 1, int(dalam / sel) + 1
    X, Y = np.meshgrid(np.linspace(-lebar / 2, lebar / 2, nx),
                       np.linspace(-dalam / 2, dalam / 2, ny))
    d = jarak_genangan(X, Y).min(axis=0)
    kasar = (np.sin(7.3 * X + 1.7 * np.sin(4.1 * Y)) * np.sin(6.7 * Y + np.sin(5.3 * X))
             + 0.5 * np.sin(17 * X + 3) * np.sin(19 * Y + 1))
    s = np.clip((d - 1.0) / 0.45, 0, 1)
    s = s * s * (3 - 2 * s)
    Z = np.where(d < 1, -DALAM_GENANGAN * (1 - d * d), s * (0.004 + 0.0025 * kasar))
    basah = np.clip(1 - (d - 1.0) / 0.55, 0, 1)
    verts = np.stack([X, Y, Z], axis=-1).reshape(-1, 3).tolist()
    faces = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i)
             for j in range(ny - 1) for i in range(nx - 1)]
    return verts, faces, basah.ravel().astype(np.float32)


def z_atap(x, y):
    t = (y - ATAP_Y[0]) / (ATAP_Y[1] - ATAP_Y[0])
    return (ATAP_Z[0] + (ATAP_Z[1] - ATAP_Z[0]) * t
            + GEL_AMP * math.sin(2 * math.pi * (x - ATAP_X[0]) / GEL_JARAK))


def geo_atap():
    lebar = ATAP_X[1] - ATAP_X[0]
    nx, ny = int(lebar / GEL_JARAK * 10) + 1, 9
    verts = []
    for lapis in (0.0, -SENG_TEBAL):
        for j in range(ny):
            y = ATAP_Y[0] + (ATAP_Y[1] - ATAP_Y[0]) * j / (ny - 1)
            for i in range(nx):
                x = ATAP_X[0] + lebar * i / (nx - 1)
                verts.append((x, y, z_atap(x, y) + lapis))
    n = nx * ny
    faces = []
    for j in range(ny - 1):
        for i in range(nx - 1):
            a = j * nx + i
            q = (a, a + 1, a + nx + 1, a + nx)
            faces.append(q)
            faces.append(tuple(k + n for k in reversed(q)))
    keliling = ([i for i in range(nx)] + [j * nx + nx - 1 for j in range(1, ny)]
                + [(ny - 1) * nx + i for i in range(nx - 2, -1, -1)]
                + [j * nx for j in range(ny - 2, 0, -1)])
    for k, a in enumerate(keliling):
        c = keliling[(k + 1) % len(keliling)]
        faces.append((c, a, a + n, c + n))
    return verts, faces


def geo_tiang():
    bagian = []
    for x in (ATAP_X[0] + 0.15, ATAP_X[1] - 0.15):
        for y in (ATAP_Y[0] + 0.22, ATAP_Y[1] - 0.15):
            atas = z_atap(ATAP_X[0], y - R_TIANG) - GEL_AMP - SENG_TEBAL - 0.001
            bagian.append(silinder((x, y, -0.02), (x, y, atas), R_TIANG))
    return gabung(bagian)


def titik_payung(k, s, z_geser=0.0):
    a = 2 * math.pi * (k + 0.5) / PAYUNG_SISI
    return (PAYUNG_XY[0] + math.cos(a) * PAYUNG_R * s,
            PAYUNG_XY[1] + math.sin(a) * PAYUNG_R * s,
            PAYUNG_PUNCAK - (PAYUNG_PUNCAK - PAYUNG_TEPI) * s ** 1.35 + z_geser)


def geo_kanopi():
    verts, faces, idx = [], [], []
    ring = 8
    for k in range(PAYUNG_SISI):
        for lapis in (0.0, -0.004):
            awal = len(verts)
            verts.append(titik_payung(k, 0.0, lapis))
            for r in range(1, ring + 1):
                a = Vector(titik_payung(k, r / ring, lapis))
                b = Vector(titik_payung(k + 1, r / ring, lapis))
                for j in range(5):
                    verts.append(tuple(a.lerp(b, j / 4)))
            baru = [(awal, awal + 1 + j, awal + 2 + j) for j in range(4)]
            for r in range(ring - 1):
                p = awal + 1 + r * 5
                baru += [(p + j, p + 5 + j, p + 6 + j, p + 1 + j) for j in range(4)]
            if lapis < 0:
                baru = [tuple(reversed(f)) for f in baru]
            faces += baru
            idx += [k % 2] * len(baru)
    return verts, faces, idx


def geo_rangka():
    px, py = PAYUNG_XY
    bagian = [silinder((px, py, 0.08), (px, py, PAYUNG_PUNCAK - 0.02), 0.022),
              silinder((px, py, PAYUNG_PUNCAK - 0.004), (px, py, PAYUNG_PUNCAK + 0.07), 0.014)]
    for k in range(PAYUNG_SISI):
        titik = [titik_payung(k, s, -0.012) for s in (0.05, 0.35, 0.68, 0.99)]
        bagian += [silinder(titik[i], titik[i + 1], 0.006, 6) for i in range(3)]
        bagian.append(silinder((px, py, 1.55), titik_payung(k, 0.55, -0.016), 0.005, 6))
    return gabung(bagian)


def geo_alas():
    px, py = PAYUNG_XY
    return silinder((px, py, -0.02), (px, py, 0.09), 0.22, 32)


# -------------------------- genangan ---------------------------
def geo_air(g, ring=56, seg=128):
    cx, cy, rx, ry, fase = GENANGAN[g]
    t = np.linspace(0, 2 * math.pi, seg, endpoint=False)
    tepi = 1 + 0.12 * np.sin(3 * t + fase) + 0.07 * np.sin(5 * t + 2 * fase)
    d = np.linspace(0, 1, ring + 1)[1:]
    X = cx + rx * np.outer(d, tepi * np.cos(t))
    Y = cy + ry * np.outer(d, tepi * np.sin(t))
    xy = np.vstack([[cx, cy], np.stack([X, Y], axis=-1).reshape(-1, 2)])
    nd = np.concatenate([[0.0], np.repeat(d, seg)])
    faces = [(0, 1 + j, 1 + (j + 1) % seg) for j in range(seg)]
    for r in range(ring - 1):
        a = 1 + r * seg
        faces += [(a + j, a + seg + j, a + seg + (j + 1) % seg, a + (j + 1) % seg)
                  for j in range(seg)]
    co = np.column_stack([xy, np.full(len(xy), MUKA_AIR)])
    return co, faces, nd


def riak(air, benturan, t):
    co, nd = air["co"], air["nd"]
    z = np.zeros(len(co))
    for x, y, t0, amp in sorted(benturan, key=lambda b: -b[2])[:180]:
        umur = t - t0
        muka = 0.22 * umur + 0.008                     # radius gelombang
        r = np.hypot(co[:, 0] - x, co[:, 1] - y)
        dekat = np.abs(r - muka) < 0.09
        s = r[dekat] - muka
        z[dekat] += (amp * math.exp(-3.2 * umur) * np.exp(-(s / 0.035) ** 2)
                     * np.cos(2 * math.pi * s / 0.055))
    # pudar di tepi & dibatasi, supaya tidak menembus tanah
    z = np.clip(z * np.clip((0.93 - nd) / 0.18, 0, 1), -0.0035, 0.0035)
    co[:, 2] = MUKA_AIR + z
    me = air["ob"].data
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    me.update()


# -------------------------- tumbukan ---------------------------
def genangan_di(x, y):
    d = jarak_genangan(x, y)
    g = int(np.argmin(d))
    return g if d[g] < 0.93 else -1


def jatuh_ke(x, y, z_mulai):
    """Permukaan pertama di bawah (x, y, z_mulai) -> (z, genangan, normal)."""
    lok, nor, _, _ = _DATA["bvh"].ray_cast(Vector((x, y, z_mulai)), Vector((0, 0, -1)))
    if lok is None:
        return 0.0, -1, Vector((0, 0, 1))
    z = lok.z
    g = genangan_di(x, y) if z < 0.05 else -1
    if g >= 0 and z < MUKA_AIR:
        return MUKA_AIR, g, Vector((0, 0, 1))
    if nor.z < 0:
        nor = -nor
    return z, -1, nor


def hindari_tiang(x, y, r):
    for tx, ty, tr in _DATA["tiang"]:
        dx, dy = x - tx, y - ty
        j = math.hypot(dx, dy)
        if j < tr + r:
            k = (tr + r) / max(j, 1e-6)
            return tx + dx * k, ty + dy * k
    return x, y


class Kumpulan:
    def __init__(self):
        self.v, self.f = [], []

    def tambah(self, tmpl, pos, sx, sz):
        tv, tf = tmpl
        n = len(self.v)
        x, y, z = pos
        self.v += [(x + a * sx, y + b * sx, z + c * sz) for a, b, c in tv]
        self.f += [tuple(i + n for i in f) for f in tf]

    def garis(self, x, y, bawah, atas):
        n, w = len(self.v), LEBAR_TETES / 2
        t = bawah + min(w * 1.5, (atas - bawah) * 0.4)
        self.v += [(x, y, bawah), (x + w, y, t), (x, y + w, t),
                   (x - w, y, t), (x, y - w, t), (x, y, atas)]
        for i in range(4):
            a, b = n + 1 + i, n + 1 + (i + 1) % 4
            self.f += [(n, b, a), (n + 5, a, b)]


def percikan(kum, kunci, x, y, z, normal, umur, jumlah, kuat):
    """Butiran balistik yang tidak pernah turun di bawah permukaan."""
    rnd = acak("p", *kunci)
    for k in range(jumlah):
        arah = rnd.uniform(0, 2 * math.pi)
        vh = rnd.uniform(0.18, 0.65) * kuat
        vz = rnd.uniform(0.55, 1.35) * kuat
        r = rnd.uniform(0.0022, 0.0045) * (1 - umur * 2.5)
        if r <= 0.0006:
            continue
        px = x + (math.cos(arah) * vh + normal.x * 0.25) * umur
        py = y + (math.sin(arah) * vh + normal.y * 0.25) * umur
        px, py = hindari_tiang(px, py, r)
        pz = z + 0.006 + vz * umur - 0.5 * G * umur * umur
        lantai = jatuh_ke(px, py, z + 0.22)[0]
        if pz >= lantai + r:
            kum.tambah(_DATA["bola"], (px, py, pz), r, r)


# -------------------------- simulasi ---------------------------
def kolom_hujan(i, n):
    """Posisi & titik tumbuk tetes ke-i pada siklus ke-n (di-cache)."""
    kunci = (i, n)
    c = _DATA["cache"].get(kunci)
    if c is None:
        rnd = acak("h", i, n)
        lebar, dalam = _DATA["area"]
        x = rnd.uniform(-lebar / 2 + 0.03, lebar / 2 - 0.03)
        y = rnd.uniform(-dalam / 2 + 0.03, dalam / 2 - 0.03)
        x, y = hindari_tiang(x, y, 0.012)
        z, g, nor = jatuh_ke(x, y, TINGGI_AWAN)
        c = _DATA["cache"][kunci] = (x, y, z, g, nor, rnd.uniform(0.85, 1.15))
    return c


def perbarui(frame):
    t = frame / FPS
    hujan, cipr, tetes = Kumpulan(), Kumpulan(), Kumpulan()
    benturan = [[] for _ in GENANGAN]
    periode = TINGGI_AWAN / KEC_HUJAN + 0.04

    for i in range(_DATA["jumlah"]):
        geser = _DATA["fase"][i] * periode
        n0 = math.floor((t + geser) / periode)
        for mundur in range(3):                        # siklus lama: percikan/riak
            n = n0 - mundur
            u = t + geser - n * periode
            x, y, z, g, nor, kv = kolom_hujan(i, n)
            v = KEC_HUJAN * kv
            t_tumbuk = (TINGGI_AWAN - z) / v
            umur = u - t_tumbuk
            if mundur == 0:
                bawah = max(TINGGI_AWAN - v * u, z + 0.001)
                atas = min(TINGGI_AWAN - v * u + v * SHUTTER, TINGGI_AWAN + 0.1)
                if atas - bawah > 0.006:
                    hujan.garis(x, y, bawah, atas)
            if umur >= 0:
                if umur < 0.16:
                    percikan(cipr, (i, n), x, y, z, nor, umur, 5 if g < 0 else 3, 1.0)
                if g >= 0 and umur < 0.9:
                    benturan[g].append((x, y, t - umur, 0.0016))

    # tetesan talang seng dan ujung payung
    for k, (x, y, z0, per, geser) in enumerate(_DATA["sumber"]):
        z, g, nor = _DATA["tumbuk_sumber"][k]
        t_jatuh = math.sqrt(2 * (z0 - z) / G)
        n0 = math.floor((t + geser) / per)
        for mundur in range(int(1.6 / per) + 2):
            n = n0 - mundur
            u = t + geser - n * per                    # waktu sejak lepas
            if mundur == 0:                            # butir berikutnya menggantung
                r = 0.0015 + 0.0025 * (u / per)
                atas = z0 + 0.004                      # puncak butir di bawah bibir
                tetes.tambah(_DATA["bola"], (x, y, atas - r * 1.35), r, r * 1.35)
            if u < t_jatuh:
                pz = z0 - 0.5 * G * u * u
                sz = min(0.004 + G * u * SHUTTER * 0.5, (pz - z) * 0.9, z0 + 0.004 - pz + 0.004)
                if sz > 0.001:
                    tetes.tambah(_DATA["bola"], (x, y, pz), 0.0036, sz)
            else:
                umur = u - t_jatuh
                if umur < 0.2:
                    percikan(cipr, ("s", k, n), x, y, z, nor, umur, 7, 1.15)
                if g >= 0 and umur < 0.9:
                    benturan[g].append((x, y, t - umur, 0.0030))

    for nama, kum in (("hujan", hujan), ("percik", cipr), ("tetes", tetes)):
        isi_mesh(_DATA["ob"][nama].data, kum.v, kum.f, True)
    for air, b in zip(_DATA["air"], benturan):
        riak(air, b, t)
    w = _DATA["mat_air"].node_tree.nodes["riak_halus"].inputs["W"]
    w.default_value = t * 1.3


# -------------------------- scene ------------------------------
def arahkan(ob, target):
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat("-Z", "Y").to_euler()


def lampu(kol, nama, jenis, pos, target, energi, warna, ukuran):
    la = bpy.data.lights.new(nama, jenis)
    la.energy, la.color, la.use_shadow = energi, warna, True
    if jenis == "SUN":
        la.angle = ukuran
    else:
        la.size = ukuran
    ob = bpy.data.objects.new(nama, la)
    ob.location = pos
    arahkan(ob, target)
    kol.objects.link(ob)


def atur_mesin(sc):
    if MESIN.upper() == "CYCLES":
        sc.render.engine = "CYCLES"
        sc.cycles.samples = 96
        sc.cycles.use_denoising = True
        sc.cycles.transparent_max_bounces = 24
        return
    sc.render.engine = "BLENDER_EEVEE" if bpy.app.version >= (5, 0, 0) else "BLENDER_EEVEE_NEXT"
    ee = sc.eevee
    for nama, nilai in (("taa_render_samples", 64), ("use_raytracing", True),
                        ("use_shadows", True)):
        if hasattr(ee, nama):
            setattr(ee, nama, nilai)


def bangun(area, intensitas):
    lama = bpy.data.scenes.get(NAMA_SCENE)
    sc = bpy.data.scenes.new(NAMA_SCENE + "_baru")
    if bpy.context.window:
        bpy.context.window.scene = sc
    if lama:                                     # bersihkan hasil run sebelumnya
        for ob in list(lama.collection.all_objects):
            data = ob.data
            bpy.data.objects.remove(ob)
            if data is not None and data.users == 0:
                bpy.data.batch_remove([data])
        if lama.world:
            bpy.data.worlds.remove(lama.world)
        bpy.data.scenes.remove(lama)
    sc.name = NAMA_SCENE
    kol = sc.collection
    lebar, dalam = area

    tanah_v, tanah_f, basah = geo_tanah(lebar, dalam)
    tanah = buat_objek("TanahBasah", tanah_v, tanah_f, [mat_tanah()], kol, True)
    attr = tanah.data.attributes.new("basah", "FLOAT", "POINT")
    attr.data.foreach_set("value", basah)

    seng = mat_seng()
    atap_v, atap_f = geo_atap()
    buat_objek("AtapSeng", atap_v, atap_f, [seng], kol)
    padat = [(tanah_v, tanah_f), (atap_v, atap_f)]
    tiang = []
    if TIANG_ATAP:
        kayu = mat_noise("HD_KayuBasah", (0.05, 0.022, 0.008), (0.17, 0.08, 0.03),
                         9.0, (0.3, 0.6), 0.5, 45.0)
        v, f = geo_tiang()
        buat_objek("TiangAtap", v, f, [kayu], kol)
        padat.append((v, f))
        tiang = [(x, y, R_TIANG) for x in (ATAP_X[0] + 0.15, ATAP_X[1] - 0.15)
                 for y in (ATAP_Y[0] + 0.22, ATAP_Y[1] - 0.15)]

    merah = mat_noise("HD_KainMerah", (0.42, 0.012, 0.01), (0.55, 0.025, 0.018),
                      5.0, (0.28, 0.45), 0.9, 220.0)
    putih = mat_noise("HD_KainPutih", (0.66, 0.64, 0.58), (0.80, 0.79, 0.73),
                      5.0, (0.28, 0.45), 0.9, 220.0)
    logam = mat_noise("HD_BesiBasah", (0.07, 0.08, 0.09), (0.16, 0.17, 0.18),
                      8.0, (0.18, 0.4), 0.8, 90.0)
    batu = mat_noise("HD_BetonBasah", (0.09, 0.09, 0.085), (0.21, 0.20, 0.18),
                     12.0, (0.45, 0.75), 0.4, 70.0)
    v, f, idx = geo_kanopi()
    buat_objek("PayungKanopi", v, f, [merah, putih], kol, False, idx)
    padat.append((v, f))
    for nama, (v2, f2), m in (("PayungRangka", geo_rangka(), logam),
                              ("PayungAlas", geo_alas(), batu)):
        buat_objek(nama, v2, f2, [m], kol)
        padat.append((v2, f2))
    tiang += [(PAYUNG_XY[0], PAYUNG_XY[1], 0.022)]

    air_mat = mat_air()
    air = []
    for g in range(len(GENANGAN)):
        co, f, nd = geo_air(g)
        ob = buat_objek(f"Genangan_{g + 1}", co.tolist(), f, [air_mat], kol, True)
        ob.visible_shadow = False                # agar dasar genangan tetap terang
        air.append({"ob": ob, "co": co, "nd": nd})

    tm = mat_tetes()
    dinamis = {}
    for kunci, nama in (("hujan", "TetesHujan"), ("percik", "Percikan"), ("tetes", "TetesanAtap")):
        dinamis[kunci] = buat_objek(nama, [], [], [tm], kol)
        dinamis[kunci].visible_shadow = False

    v, f = gabung(padat)
    bvh = BVHTree.FromPolygons([Vector(p) for p in v], f)

    # sumber tetesan: lembah gelombang di bibir depan atap + 8 ujung payung
    rnd = acak("sumber")
    sumber = []
    cepat = min(max(intensitas, 0.2), 3.0)
    k = 0
    while True:
        x = ATAP_X[0] + GEL_JARAK * (k + 0.75)       # sin = -1
        k += 1
        if x > ATAP_X[1] - 0.01:
            break
        y = ATAP_Y[0] - 0.004
        z0 = z_atap(x, ATAP_Y[0]) - SENG_TEBAL - 0.006
        per = rnd.uniform(0.35, 1.0) / cepat
        sumber.append((x, y, z0, per, rnd.uniform(0, per)))
    for k in range(PAYUNG_SISI):
        x, y, z = titik_payung(k, 1.006)
        per = rnd.uniform(0.3, 0.7) / cepat
        sumber.append((x, y, z - 0.014, per, rnd.uniform(0, per)))

    _DATA.clear()
    _DATA.update(area=area, intensitas=intensitas, ob=dinamis, air=air, mat_air=air_mat,
                 bvh=bvh, tiang=tiang, sumber=sumber, cache={}, bola=template_bola(1),
                 jumlah=int(TETES_PER_M2 * lebar * dalam * intensitas))
    _DATA["fase"] = [acak("f", i).random() for i in range(_DATA["jumlah"])]
    _DATA["tumbuk_sumber"] = [jatuh_ke(x, y, z0 - 0.001) for x, y, z0, _, _ in sumber]

    # kamera
    cam = bpy.data.cameras.new("Kamera")
    cam.lens = 40
    co = bpy.data.objects.new("Kamera", cam)
    co.location = (0.25, -7.2, 3.0)
    arahkan(co, (-0.1, 0.0, 0.95))
    kol.objects.link(co)
    sc.camera = co

    # lighting 3 titik: key (matahari, bayangan terarah), fill, rim
    lampu(kol, "Key", "SUN", (-4, -3, 6), (0, 0, 0), 2.4, (1.0, 0.93, 0.82), math.radians(3))
    lampu(kol, "Fill", "AREA", (4.0, -3.5, 2.8), (0, 0, 0.8), 70, (0.60, 0.74, 1.0), 3.0)
    lampu(kol, "Rim", "AREA", (3.8, 3.6, 3.6), (0, 0, 0.9), 190, (0.75, 0.85, 1.0), 1.6)

    # langit mendung: sumber cahaya ambien dan pantulan
    w = bpy.data.worlds.new("HD_LangitMendung")
    if bpy.app.version < (5, 0, 0):
        w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    keluar = nt.nodes.new("ShaderNodeOutputWorld")
    bg = nt.nodes.new("ShaderNodeBackground")
    arah = nt.nodes.new("ShaderNodeTexCoord").outputs["Generated"]
    awan = noise(nt, 2.2, 6.0, arah).outputs[0]
    nt.links.new(ramp(nt, awan, [(0.35, (0.17, 0.22, 0.29, 1)),
                                 (0.68, (0.55, 0.64, 0.74, 1))]), bg.inputs["Color"])
    bg.inputs["Strength"].default_value = 0.85
    nt.links.new(bg.outputs[0], keluar.inputs["Surface"])
    sc.world = w

    atur_mesin(sc)

    # planar reflection (EEVEE); Cycles memantulkan secara fisik tanpa probe
    if MESIN.upper() != "CYCLES":
        pr = bpy.data.lightprobes.new("PantulanDatar", "PLANE")
        pr.influence_distance = 0.06
        po = bpy.data.objects.new("PantulanDatar", pr)
        po.location = (0, 0, MUKA_AIR)
        po.scale = (lebar / 2, dalam / 2, 1.0)
        kol.objects.link(po)

    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.render.resolution_x, sc.render.resolution_y = 1920, 1080
    sc.render.fps = FPS
    sc.render.use_lock_interface = True      # aman saat render animasi dengan handler
    sc.frame_start, sc.frame_end = 1, 120
    return sc


# -------------------------- API utama --------------------------
def buat_hujan(area=(7.0, 6.0), intensitas=1.0, frame=1):
    """
    area       : (lebar X, kedalaman Y) meter, atau satu angka. Minimal 6.4 x 5.0
                 supaya atap, payung, dan genangan muat.
    intensitas : 0.1 gerimis, 1.0 deras, 2.0 sangat deras.
    frame      : frame animasi; hasil deterministik, boleh loncat acak.
    """
    if isinstance(area, (int, float)):
        area = (area, area)
    area = (max(float(area[0]), 6.4), max(float(area[1]), 5.0))
    intensitas = min(max(float(intensitas), 0.0), 3.0)
    sc = bpy.data.scenes.get(NAMA_SCENE)
    if (sc is None or _DATA.get("area") != area or _DATA.get("intensitas") != intensitas):
        sc = bangun(area, intensitas)
    if sc.frame_current != frame:
        sc.frame_set(frame)
    perbarui(frame)
    return sc


@persistent
def hujan_desa_handler(scene, *_):
    if scene.name == NAMA_SCENE and _DATA:
        perbarui(scene.frame_current)


def pasang_handler():
    daftar = bpy.app.handlers.frame_change_pre
    for h in list(daftar):
        if h.__name__ == "hujan_desa_handler":
            daftar.remove(h)
    daftar.append(hujan_desa_handler)


def utama():
    global MESIN
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--render", help="folder keluaran PNG")
    p.add_argument("--mulai", type=int, default=1)
    p.add_argument("--akhir", type=int, default=1)
    p.add_argument("--mesin", default=MESIN)
    p.add_argument("--sampel", type=int)
    p.add_argument("--lebar", type=int, default=1920)
    p.add_argument("--intensitas", type=float, default=1.0)
    a = p.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    MESIN = a.mesin

    pasang_handler()
    sc = buat_hujan(area=(7.0, 6.0), intensitas=a.intensitas, frame=a.mulai)
    if a.sampel:
        if MESIN.upper() == "CYCLES":
            sc.cycles.samples = a.sampel
        else:
            sc.eevee.taa_render_samples = a.sampel
    sc.render.resolution_x = a.lebar
    sc.render.resolution_y = a.lebar * 9 // 16
    if a.render:
        for f in range(a.mulai, a.akhir + 1):
            sc.frame_set(f)                  # handler memperbarui hujan
            sc.render.filepath = f"{a.render.rstrip('/')}/hujan_{f:04d}.png"
            bpy.ops.render.render(write_still=True, scene=sc.name)


if __name__ == "__main__":
    utama()
