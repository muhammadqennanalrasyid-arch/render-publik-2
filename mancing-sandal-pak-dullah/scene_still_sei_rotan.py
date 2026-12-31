#!/usr/bin/env python3
"""Still revisi mancing Pak Dullah — LOKASI SEI ROTAN + KARAKTER TOKOH 3D.

Perintah pengguna 31 Des 2026 21:14 WIB: "Lokasi di sei rotan, dengan
karakter dari tokoh 3D kita". Menggantikan still blocky lama di stills/
(bukan acuan lagi). 14 shot kunci pack 46 shot/96,4 dtk:
01 hook sandal, 02 Dullah melongo, 03 wide mancing, 05 lempar umpan,
08 sandal sebelahnya, 09 anak tertawa, 10 Bu Lastri dialog,
14 sandal anak, 17 bawah air akar, 23 angkat sandal,
26 keranjang penuh, 33 gabus melompat, 38 pajang sandal,
39 papan pengingat. Belum VO/render penuh.

Dunia asli: slim_sei_rotan_mancing.blend (salinan ramping
desa_gaya_asalmula.blend, lihat slim_mancing.py) — Sungai Timur
x27..33, Jembatan Beton (30,-29) tegak lurus di atas sungai, Pos
Ronda asli (-4.6,-16.5). Mancing di tepi barat sungai dekat jembatan
(y~-22.6, jembatan+rumah_10+pinus+kelapa/sawit seberang latar
berlapis); shot 38/39 di pos ronda asli. Blend dunia asli TIDAK
diubah; penduduk lama (AM_*) dibuang dari salinan slim saja.

Karakter SEMUA preset Tokoh 3D kita (karakter_tokoh.py buat_karakter
+ pakai_hijab_rok): mulut lubang+lidah tanpa gigi, mata bawah
poni/tepi hijab, hijab khimar tutup leher/pundak/kerah/dada + rok
motif, tangan tidak tembus kepala, tidak kembar. Pak Dullah caping
bambu+kemeja hijau+celana panjang cokelat, Bu Lastri hijab tosca rok
batik, Pak RT peci hitam kemeja biru celana panjang, Rian kaos kuning
celana panjang, Sari hijab pink rok motif.

Aset baru (tercatat LOKATIONS.md desa-tetap, bagian aset mancing
sandal): akar pohon tumbang menjulur ke sungai + tumpukan sandal
hanyut bawah air + ikan berkumpul, joran melengkung+senar
tegang+pelampung, sandal jepit sol+tali Y terbaca, keranjang, ember,
gabus, pagar bambu pos ronda + sandal pajangan berderet, papan
"JANGAN BUANG SAMPAH KE SUNGAI" teks menyatu seukuran panel.
Di scene still saja (dunia asli tidak diubah): air sungai diganti
biru bening alpha + dasar sungai diturunkan ke z-0.55 supaya ikan/
sandal bawah air terlihat (air asli hijau keruh, dasar z0.02);
tanah_desa diganti patch tanah tepi/seberang/pos supaya bidang tanah
z0 tidak memotong sungai yang diperdalam.

PATEN: anti-tembus audit audit_anti_tembus.audit_shot frame kunci
tiap shot (air bukan collider; genggaman joran/sandal/keranjang =
sentuhan sah, disaring dari temuan tapi jumlah mentah dilaporkan),
10 hukum dunia, paten render (bahan() noise/bump/roughness/AO +
matahari sudut kecil directional shadow + coating benda kinclong
saja, lighting 3 titik, palette Standard, emissive bloom bohlam pos),
6 perintah adegan (set dressing ukuran nyata, toon outline freestyle
~2.4px, practical light bohlam pos), air biru bening ikan+riak,
tertawa tangan ke atas mulut lubang lidah, dialog formasi V
berhadapan, kaki menapak, subjek tidak terpotong tepi, latar
berlapis tidak kosong, daun gumpalan lunak bukan bilah kaku,
foreground air berisi riak/ikan/batu/tanaman tepi, shot 17 kamera
benar-benar di dalam air.

Mode:
  blender -b slim_sei_rotan_mancing.blend --python scene_still_sei_rotan.py -- audit [OUTDIR]
  blender -b slim_sei_rotan_mancing.blend --python scene_still_sei_rotan.py -- render SHOT[,SHOT] OUTDIR [SAMPLES] [SKALA%]
Render still InstaBox bold-brook-7336 akun utama saja, ke /tmp mesin.
"""
import csv
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

BASE = os.path.dirname(os.path.abspath(__file__))
for _p in (BASE, os.path.join(BASE, "audit"),
           os.path.expanduser("~/workspace/bu-rukmini-es-batu"),
           "/tmp/mancing", os.path.expanduser("~/workspace/audit-anti-tembus"),
           "/tmp/mancing/audit-anti-tembus"):
    sys.path.insert(0, _p)
import karakter_tokoh as KT
try:
    import audit_anti_tembus as AAT
except Exception as _e:  # audit wajib; gagal keras supaya tidak diam-diam
    raise RuntimeError(f"modul audit anti-tembus gagal dimuat: {_e}")

rad = math.radians
scene = bpy.context.scene

# ================= RENDER + PATEN =================
scene.render.engine = 'CYCLES'
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.03
scene.cycles.max_bounces = 4
scene.cycles.use_denoising = True
scene.cycles.use_light_tree = False
scene.render.use_persistent_data = True
scene.view_settings.view_transform = 'Standard'  # palette Standard
scene.render.resolution_x, scene.render.resolution_y = 720, 1280
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
KT.bloom(scene)  # emissive bloom bohlam pos
scene.render.use_freestyle = True  # toon outline perintah adegan 2
_vl = bpy.context.view_layer
_vl.use_freestyle = True
_fs = _vl.freestyle_settings
_fs.mode = 'SCRIPT'
try:
    _ls = _fs.linesets.active or _fs.linesets.new('outline')
    _ls.select_silhouette = True
    _ls.select_border = True
    _ls.select_crease = False
    _ls.select_edge_mark = False
    _ls.linestyle.color = (0.02, 0.02, 0.02)
    _ls.linestyle.thickness = 2.4
except Exception as _e:
    print('FREESTYLE_GAGAL', _e, flush=True)


def langit(zenith, horizon, kuat=0.95):
    w = bpy.data.worlds.new("MancingLangit")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    geo = nt.nodes.new('ShaderNodeNewGeometry')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(geo.outputs['Incoming'], sep.inputs[0])
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.46
    ramp.color_ramp.elements[0].color = (*KT.linear(horizon)[:3], 1)
    ramp.color_ramp.elements[1].position = 0.82
    ramp.color_ramp.elements[1].color = (*KT.linear(zenith)[:3], 1)
    mz = nt.nodes.new('ShaderNodeMath')
    mz.operation = 'MULTIPLY_ADD'
    mz.inputs[1].default_value = -0.5
    mz.inputs[2].default_value = 0.5
    nt.links.new(sep.outputs['Z'], mz.inputs[0])
    nt.links.new(mz.outputs[0], ramp.inputs[0])
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.inputs[1].default_value = kuat
    nt.links.new(ramp.outputs[0], bg.inputs[0])
    out = nt.nodes.new('ShaderNodeOutputWorld')
    nt.links.new(bg.outputs[0], out.inputs[0])
    return w


LANGIT_PAGI = langit((0.22, 0.52, 0.95), (0.86, 0.93, 0.98), 0.95)
LANGIT_AIR = langit((0.08, 0.48, 0.80), (0.16, 0.62, 0.88), 1.5)
scene.world = LANGIT_PAGI

# matahari pagi dari timur, sudut kecil = directional shadow tegas
SUN = bpy.data.objects.get("Matahari_Hangat")
if SUN is None:
    SUN = bpy.data.objects.new("Matahari_Hangat",
                               bpy.data.lights.new("Matahari_Hangat", 'SUN'))
    scene.collection.objects.link(SUN)
SUN.hide_render = False
SUN.data.energy = 3.6
SUN.data.color = (1.0, 0.92, 0.78)
SUN.data.angle = rad(0.8)
SUN.rotation_euler = Vector((-0.72, 0.26, -0.85)).normalized(
).to_track_quat('-Z', 'Y').to_euler()


def lampu_area(nama, energi, warna, ukuran):
    la = bpy.data.lights.new(nama, 'AREA')
    la.energy, la.color, la.size = energi, warna, ukuran
    ob = bpy.data.objects.new(nama, la)
    scene.collection.objects.link(ob)
    return ob


FILL = lampu_area("Mancing_Fill", 55, (0.75, 0.85, 1.0), 3.0)
RIM = lampu_area("Mancing_Rim", 130, (1.0, 0.90, 0.72), 1.6)
AIR_LAMPU = bpy.data.objects.new(
    "Mancing_CahayaAir",
    bpy.data.lights.new("Mancing_CahayaAir", 'POINT'))
scene.collection.objects.link(AIR_LAMPU)
AIR_LAMPU.location = (28.7, -20.9, -0.02)
AIR_LAMPU.data.energy = 105
AIR_LAMPU.data.color = (0.55, 0.85, 1.0)
AIR_LAMPU.data.shadow_soft_size = 0.4
AIR_LAMPU.hide_render = True

cam = bpy.data.objects.get("Kamera_AM") or bpy.data.objects.new(
    "Kamera_AM", bpy.data.cameras.new("Kamera_AM"))
if cam.name not in scene.collection.objects:
    scene.collection.objects.link(cam)
scene.camera = cam
cam.data.clip_end = 400
cam.data.clip_start = 0.02
cam.data.sensor_fit = 'AUTO'

# sembunyikan penduduk lama / lampu malam / aset pengganggu frame
for o in bpy.data.objects:
    ln = o.name.lower()
    if o.name.startswith("AM_") or "kunang" in ln \
            or o.name.split('.')[0] == "gigi":
        o.hide_render = True
    if o.type == 'LIGHT' and o.name.startswith(("RM_cahaya", "WL_", "SL_")):
        o.hide_render = True
_pos_lampu = bpy.data.objects.get("RM_cahaya_pos")
if _pos_lampu:  # practical light bohlam pos ronda
    _pos_lampu.hide_render = False
    _pos_lampu.data.energy = 7


# ================= MATERIAL BANTU =================
def coating(mat, kuat=0.9):
    for n in mat.node_tree.nodes:
        if n.type == 'BSDF_PRINCIPLED' and 'Coat Weight' in n.inputs:
            n.inputs['Coat Weight'].default_value = kuat
            n.inputs['Coat Roughness'].default_value = 0.06
    return mat


def mat_alpha(nama, rgb, alpha, rough=0.12, coat=0.0, emisi=0.0):
    m = bpy.data.materials.new(nama)
    m.use_nodes = True
    bs = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    bs.inputs["Base Color"].default_value = (*KT.linear(rgb)[:3], 1)
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Alpha"].default_value = alpha
    if coat and "Coat Weight" in bs.inputs:
        bs.inputs["Coat Weight"].default_value = coat
        bs.inputs["Coat Roughness"].default_value = 0.05
    if emisi:
        bs.inputs["Emission Color"].default_value = (*KT.linear(rgb)[:3], 1)
        bs.inputs["Emission Strength"].default_value = emisi
    m.surface_render_method = 'DITHERED'
    return m


KAYU = KT.bahan((0.45, 0.28, 0.14), 0.8, 18, 0.35)
KAYU_TUA = KT.bahan((0.32, 0.19, 0.09), 0.85, 18, 0.35)
BAMBU = KT.bahan((0.72, 0.58, 0.32), 0.7, 22, 0.3)
BATU = KT.bahan((0.52, 0.53, 0.55), 0.9, 14, 0.5)
PASIR = KT.bahan((0.78, 0.68, 0.46), 0.95, 26, 0.45)
DAUN = KT.bahan((0.16, 0.48, 0.18), 0.85, 30, 0.4)
DAUN_MUDA = KT.bahan((0.30, 0.62, 0.22), 0.85, 30, 0.4)
PUTIH = KT.bahan((0.96, 0.95, 0.92), 0.5, 60, 0.08)


# ================= BENTUK BANTU =================
def root_kosong(nama, parent=None, loc=(0, 0, 0), rot=(0, 0, 0)):
    e = bpy.data.objects.new(nama, None)
    e.empty_display_size = 0.08
    return KT.pasang(e, parent, loc, rot)


def tabung(nama, p1, p2, r1, r2, mat, parent=None):
    """Batang membulat p1->p2 (mesh, bukan curve)."""
    a, b = Vector(p1), Vector(p2)
    d = b - a
    ob = KT.kapsul(nama, r1, r2, d.length, mat, parent, tuple(a))
    ob.rotation_euler = Vector((0, 0, -1)).rotation_difference(
        d.normalized()).to_euler()
    return ob


def rantai(nama, titik, r_awal, r_akhir, mat, parent=None):
    n = len(titik) - 1
    obs = []
    for i in range(n):
        ra = r_awal + (r_akhir - r_awal) * i / n
        rb = r_awal + (r_akhir - r_awal) * (i + 1) / n
        obs.append(tabung(f"{nama}_{i}", titik[i], titik[i + 1],
                          ra, rb, mat, parent))
    return obs


def kotak(nama, ukuran, mat, parent, loc, rot=(0, 0, 0)):
    return KT._kotak(nama, ukuran, mat, parent, loc, rot)


def bidang(nama, x0, x1, y0, y1, z, mat):
    vs = [(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)]
    me = bpy.data.meshes.new(nama)
    me.from_pydata(vs, [], [(0, 1, 2, 3)])
    me.update()
    uv = me.uv_layers.new(name="UV")
    for loop in me.loops:
        v = vs[loop.vertex_index]
        uv.data[loop.index].uv = (v[0] * 0.22, v[1] * 0.22)
    return KT.jadi_objek(nama, me, mat, None, (0, 0, 0), (0, 0, 0))


def sembunyi(root, ya=True):
    for o in [root] + list(root.children_recursive):
        o.hide_render = ya
        o.hide_viewport = ya


# ================= TANAH + SUNGAI DIPERDALAM (scene still) =================
_tanah_asli = bpy.data.objects.get("tanah_desa")
_mat_rumput = None
if _tanah_asli and _tanah_asli.data.materials:
    _mat_rumput = _tanah_asli.data.materials[0]
    _tanah_asli.hide_render = True
if _mat_rumput is None:
    _mat_rumput = KT.bahan((0.30, 0.58, 0.22), 0.95, 8, 0.45)
for _tl in bpy.data.objects:
    if _tl.name.startswith("tanah_luar"):
        _tl.hide_render = True
bidang("tanah_tepi_barat_sungai", 8.5, 27.0, -42, -6, -0.01, _mat_rumput)
bidang("tanah_seberang_timur_sungai", 33.0, 50, -42, -6, -0.01, _mat_rumput)
bidang("tanah_pos_ronda_desa", -20, 8.5, -32, -2, -0.012, _mat_rumput)
# dasar sungai diturunkan + dinding tebing bawah air + batu/rumput dasar
_dasar_asli = bpy.data.objects.get("dasar_sungai")
if _dasar_asli:
    _dasar_asli.hide_render = True
bidang("dasar_sungai_mancing", 27.0, 33.0, -42, -6, -0.55, PASIR)
kotak("dinding_tebing_barat", (0.25, 36, 0.56),
      KT.bahan((0.38, 0.32, 0.20), 0.95, 16, 0.5), None, (26.95, -24, -0.28))
kotak("dinding_tebing_timur", (0.25, 36, 0.56),
      KT.bahan((0.38, 0.32, 0.20), 0.95, 16, 0.5), None, (33.05, -24, -0.28))
# air biru bening (ganti material hijau keruh di scene still saja)
_air = bpy.data.objects.get("air_sungai")
MAT_AIR = mat_alpha("Mancing_AirBiruBening", (0.10, 0.55, 0.85), 0.52,
                    rough=0.38, coat=0.12)
if _air:
    _air.data.materials.clear()
    _air.data.materials.append(MAT_AIR)
    _air.hide_render = False
    _air.visible_shadow = False

for _tb in bpy.data.objects:
    if _tb.name.startswith("tebing_sungai"):
        _tb.data.materials.clear()
        _tb.data.materials.append(KT.bahan((0.36, 0.44, 0.22), 0.95, 0.55, 0.22))

# ================= ASET: SANDAL JEPIT =================
def sandal(nama, warna_sol, warna_tali, skala=1.0, parent=None,
           loc=(0, 0, 0), rot=(0, 0, 0)):
    """Sandal jepit bentuk terbaca: sol lonjong + tali Y + garis tapak.
    Depan (ujung jari) = -Y, tali di +Z."""
    s = skala
    r = root_kosong(nama, parent, loc, rot)
    sol = coating(KT.bahan(warna_sol, 0.35, 40, 0.12), 0.7)
    tali = coating(KT.bahan(warna_tali, 0.4, 40, 0.1), 0.7)

    def ratakan(v):
        v.z = max(v.z, -0.55)
    KT.bola(nama + "_sol", (0.064 * s, 0.152 * s, 0.026 * s), sol, r,
            (0, 0, 0), ubah=ratakan, seg=36)
    KT.bola(nama + "_sol_depan", (0.058 * s, 0.075 * s, 0.024 * s), sol, r,
            (0, -0.085 * s, 0.002 * s), ubah=ratakan, seg=28)
    # tali Y: tiang jari -> cabang -> dua sisi sol
    KT.garis(nama + "_tali_tiang",
             [(0, -0.105 * s, 0.01 * s), (0, -0.055 * s, 0.072 * s)],
             0.013 * s, tali, r)
    for sd in (-1, 1):
        KT.garis(nama + "_tali_sisi",
                 [(0, -0.055 * s, 0.072 * s),
                  (sd * 0.038 * s, -0.005 * s, 0.058 * s),
                  (sd * 0.058 * s, 0.045 * s, 0.012 * s)],
                 0.013 * s, tali, r)
    # garis tapak bawah sol (terbaca saat tergantung)
    for i, yy in enumerate((-0.09, -0.03, 0.03, 0.09)):
        KT.garis(nama + f"_tapak{i}",
                 [(-0.042 * s, yy * s, -0.020 * s),
                  (0.042 * s, yy * s, -0.020 * s)],
                 0.006 * s, tali, r)
    return r


# ================= ASET: IKAN =================
def ikan(nama, warna, skala=1.0, parent=None, loc=(0, 0, 0),
         rot=(0, 0, 0), gabus=False):
    """Ikan badan lonjong + ekor/sirip + mata. Kepala = -Y."""
    s = skala
    r = root_kosong(nama, parent, loc, rot)
    badan = coating(KT.bahan(warna, 0.3, 9 if gabus else 30,
                             0.35 if gabus else 0.15), 0.9)
    sirip = coating(KT.bahan(tuple(min(1, c * 1.35 + 0.08) for c in warna),
                             0.4, 30, 0.15), 0.7)
    KT.bola(nama + "_badan", (0.082 * s, 0.30 * s, 0.115 * s), badan, r,
            (0, 0, 0), seg=36)
    KT.bola(nama + "_kepala", (0.088 * s, 0.13 * s, 0.105 * s), badan, r,
            (0, -0.24 * s, -0.005 * s), seg=28)
    # ekor kipas pipih + sirip punggung + sirip dada
    KT.bola(nama + "_ekor", (0.016 * s, 0.13 * s, 0.16 * s), sirip, r,
            (0, 0.36 * s, 0.01 * s), (rad(-8), 0, 0), seg=20)
    KT.bola(nama + "_sirip_punggung", (0.014 * s, 0.20 * s, 0.075 * s),
            sirip, r, (0, 0.03 * s, 0.13 * s), (rad(10), 0, 0), seg=20)
    for sd in (-1, 1):
        KT.bola(nama + "_sirip_dada", (0.07 * s, 0.10 * s, 0.014 * s),
                sirip, r, (sd * 0.10 * s, -0.13 * s, -0.05 * s),
                (0, sd * rad(35), sd * rad(-25)), seg=16)
        KT.bola(nama + "_mata", (0.020 * s, 0.020 * s, 0.020 * s),
                KT.bahan((0.03, 0.03, 0.03), 0.15, bump=0, ao=False), r,
                (sd * 0.072 * s, -0.30 * s, 0.035 * s), seg=14)
    # mulut melengkung
    KT.garis(nama + "_mulut",
             [(-0.045 * s, -0.345 * s, -0.03 * s),
              (0, -0.365 * s, -0.045 * s),
              (0.045 * s, -0.345 * s, -0.03 * s)],
             0.008 * s, KT.bahan((0.25, 0.12, 0.10), 0.6), r)
    if gabus:  # corak belang gabus: pita gelap melintang
        gelap = KT.bahan((0.16, 0.20, 0.12), 0.4, 20, 0.2)
        for i, yy in enumerate((-0.12, 0.02, 0.16)):
            KT.lathe(nama + f"_belang{i}",
                     [(-0.10 * s, 0.086 * s, 0.118 * s),
                      (0.10 * s, 0.086 * s, 0.118 * s)],
                     gelap, r, (0, yy * s, 0), tebal=0.004)
            bpy.data.objects[nama + f"_belang{i}"].rotation_euler = (
                rad(90), 0, 0)
    return r


# ================= ASET: KERANJANG + EMBER + PELAMPUNG =================
def keranjang(nama, loc):
    r = root_kosong(nama, None, loc)
    anyam = KT.bahan((0.68, 0.50, 0.26), 0.85, 34, 0.4)
    anyam_gelap = KT.bahan((0.50, 0.35, 0.17), 0.85, 34, 0.4)
    KT.lathe(nama + "_badan",
             [(0.02, 0.20, 0.20), (0.16, 0.25, 0.25), (0.32, 0.30, 0.30),
              (0.42, 0.32, 0.32)],
             anyam, r, tutup=False, tebal=0.014)
    for i, (z, rr) in enumerate(((0.10, 0.235), (0.24, 0.28), (0.42, 0.325))):
        KT.lathe(nama + f"_ikat{i}", [(z, rr, rr), (z + 0.035, rr, rr)],
                 anyam_gelap, r, tutup=False, tebal=0.008)
    KT.lathe(nama + "_alas", [(0.0, 0.20, 0.20), (0.03, 0.21, 0.21)],
             anyam_gelap, r)
    # gagang lengkung
    pts = [(0.30 * math.cos(rad(a)), 0, 0.42 + 0.30 * math.sin(rad(a)))
           for a in range(0, 181, 18)]
    KT.garis(nama + "_gagang", pts, 0.018, anyam_gelap, r)
    return r


def ember(nama, loc):
    r = root_kosong(nama, None, loc)
    plastik = coating(KT.bahan((0.10, 0.38, 0.85), 0.3, 40, 0.1), 0.9)
    KT.lathe(nama + "_badan",
             [(0.02, 0.17, 0.17), (0.20, 0.21, 0.21), (0.38, 0.25, 0.25)],
             plastik, r, tutup=False, tebal=0.012)
    KT.lathe(nama + "_bibir", [(0.36, 0.255, 0.255), (0.40, 0.26, 0.26)],
             plastik, r, tutup=False, tebal=0.008)
    KT.lathe(nama + "_air_ember", [(0.30, 0.225, 0.225),
                                   (0.32, 0.23, 0.23)],
             mat_alpha("Mancing_AirEmber", (0.15, 0.55, 0.85), 0.75,
                       rough=0.05, coat=1.0), r)
    pts = [(0.24 * math.cos(rad(a)), 0, 0.38 + 0.22 * math.sin(rad(a)))
           for a in range(15, 166, 15)]
    KT.garis(nama + "_gagang", pts, 0.010,
             KT.bahan((0.35, 0.35, 0.38), 0.4, 40, 0.1), r)
    return r


def pelampung(nama):
    r = root_kosong(nama)
    merah = coating(KT.bahan((0.92, 0.14, 0.10), 0.25, 40, 0.06), 1.0)
    KT.bola(nama + "_badan", (0.045, 0.045, 0.065), PUTIH, r, seg=24)
    KT.lathe(nama + "_atas", [(0.005, 0.046, 0.046), (0.05, 0.030, 0.030),
                              (0.068, 0.004, 0.004)], merah, r)
    tabung(nama + "_antena", (0, 0, 0.05), (0, 0, 0.16), 0.006, 0.004,
           merah, r)
    return r


def riak(nama, loc, radius, alpha=0.55):
    pts = [(radius * math.cos(rad(a)), radius * math.sin(rad(a)), 0)
           for a in range(0, 361, 15)]
    return KT.garis(nama, pts, 0.010,
                    mat_alpha(nama + "_mat", (0.85, 0.96, 1.0), alpha,
                              rough=0.05, emisi=0.25), None, loc)


def rumpun_tepi(nama, loc, skala=1.0, bunga=(0.95, 0.55, 0.75)):
    """Tanaman tepi sungai: gumpalan daun lunak + bunga kecil
    (bukan bilah kaku menembus frame)."""
    r = root_kosong(nama, None, loc)
    for i, (dx, dy, dz, rr) in enumerate((
            (0, 0, 0.16, 0.20), (0.16, 0.08, 0.12, 0.15),
            (-0.15, 0.06, 0.13, 0.16), (0.05, -0.14, 0.11, 0.14),
            (-0.06, -0.12, 0.18, 0.13))):
        KT.bola(f"{nama}_daun{i}",
                (rr * skala, rr * 0.85 * skala, rr * 0.62 * skala),
                DAUN if i % 2 else DAUN_MUDA, r,
                (dx * skala, dy * skala, dz * skala), seg=20)
    mat_b = KT.bahan(bunga, 0.6, 40, 0.1)
    for i, (dx, dy, dz) in enumerate(((0.10, -0.10, 0.30),
                                      (-0.14, -0.04, 0.28),
                                      (0.02, 0.14, 0.32))):
        KT.bola(f"{nama}_bunga{i}", (0.035 * skala,) * 3, mat_b, r,
                (dx * skala, dy * skala, dz * skala), seg=12)
    return r


# permukaan air dari bawah (shot 17 saja)
PERMUKAAN_BAWAH = bidang("permukaan_air_bawah", 27.0, 33.0, -30, -14,
                         0.04, mat_alpha("Mancing_PermukaanBawah",
                                         (0.55, 0.86, 1.0), 0.58,
                                         rough=0.05, coat=0.4, emisi=1.15))
PERMUKAAN_BAWAH.hide_render = True
BACKDROP_AIR = kotak("backdrop_bawah_air", (0.06, 18, 1.6),
                     mat_alpha("Mancing_BackdropAir", (0.16, 0.55, 0.88),
                               0.92, rough=0.4, emisi=0.85),
                     None, (32.7, -21.8, -0.15))
BACKDROP_AIR.hide_render = True
for _i, (_x, _y, _r) in enumerate(((28.5, -21.7, 0.7), (28.5, -21.7, 1.15),
                                   (29.6, -20.4, 0.55), (27.9, -23.2, 0.6))):
    _o = riak(f"riak_permukaan_bawah_{_i}", (_x, _y, 0.03), _r, 0.8)
    _o.parent = PERMUKAAN_BAWAH

# ================= SET SUNGAI: AKAR POHON TUMBANG =================
# batang miring dari tepi barat masuk air, akar menjulur ke sungai
AKAR = root_kosong("akar_pohon_tumbang")
_kulit = KT.bahan((0.36, 0.24, 0.14), 0.9, 16, 0.55)
_kulit_gelap = KT.bahan((0.26, 0.17, 0.10), 0.9, 16, 0.55)
rantai("akar_batang",
       [(24.9, -20.35, 0.55), (25.9, -20.75, 0.42), (26.9, -21.15, 0.30),
        (27.9, -21.50, 0.20), (28.7, -21.75, 0.12)],
       0.30, 0.16, _kulit, AKAR)
# pangkal akar di tepi tanah
for i, (dx, dy) in enumerate(((0.5, 0.45), (0.55, -0.4), (-0.45, 0.5),
                              (-0.5, -0.45), (0.1, 0.65))):
    rantai(f"akar_pangkal{i}",
           [(24.9, -20.35, 0.50), (24.9 + dx * 0.6, -20.35 + dy * 0.6, 0.22),
            (24.9 + dx, -20.35 + dy, 0.02)],
           0.13, 0.05, _kulit_gelap, AKAR)
# akar menjulur di dalam air (titik misteri tumpukan sandal)
for i, (ex, ey, ez) in enumerate(((29.3, -20.9, -0.38), (29.5, -21.7, -0.42),
                                  (29.2, -22.4, -0.36), (28.6, -22.7, -0.30),
                                  (28.9, -20.4, -0.28))):
    rantai(f"akar_air{i}",
           [(28.55, -21.68, 0.10), ((28.55 + ex) / 2, (-21.68 + ey) / 2, -0.12),
            (ex, ey, ez)],
           0.085, 0.035, _kulit_gelap, AKAR)
# cabang ke atas + gumpalan daun lunak (tidak bilah kaku)
rantai("akar_cabang", [(26.2, -20.9, 0.42), (26.0, -20.55, 1.05),
                       (25.7, -20.3, 1.55)], 0.11, 0.05, _kulit, AKAR)
rantai("akar_cabang2", [(27.3, -21.3, 0.28), (27.5, -20.95, 0.85),
                        (27.8, -20.75, 1.25)], 0.09, 0.04, _kulit, AKAR)
for i, (x, y, z, rr) in enumerate(((24.55, -20.05, 1.92, 0.44),
                                   (24.20, -20.85, 1.45, 0.30),
                                   (24.30, -19.80, 2.08, 0.30),
                                   (24.80, -19.90, 1.84, 0.26),
                                   (24.15, -20.70, 1.40, 0.30))):
    KT.bola(f"akar_daun{i}", (rr, rr * 0.85, rr * 0.66),
            DAUN if i % 2 else DAUN_MUDA, AKAR, (x, y, z), seg=24)

# tumpukan sandal hanyut bawah air di akar + ikan berkumpul
TUMPUKAN = root_kosong("tumpukan_sandal_bawah_air")
TUMPUKAN.scale = (1.28, 1.28, 1.28)
TUMPUKAN.location = (-7.98, 6.08, 0.10)
_warna_sandal = [((0.10, 0.35, 0.90), (0.95, 0.90, 0.75)),
                 ((0.92, 0.20, 0.16), (0.98, 0.85, 0.20)),
                 ((0.15, 0.70, 0.30), (0.95, 0.95, 0.92)),
                 ((0.98, 0.80, 0.10), (0.85, 0.20, 0.45)),
                 ((0.55, 0.25, 0.80), (0.95, 0.90, 0.75)),
                 ((0.95, 0.50, 0.10), (0.15, 0.30, 0.70)),
                 ((0.95, 0.45, 0.65), (0.98, 0.95, 0.90)),
                 ((0.10, 0.70, 0.75), (0.92, 0.20, 0.16))]
_pos_tumpuk = [(28.45, -21.35, -0.34, 20), (28.85, -21.85, -0.30, -35),
               (28.25, -22.05, -0.28, 65), (28.95, -21.30, -0.22, 110),
               (28.55, -21.65, -0.16, -80), (28.15, -21.55, -0.20, 150),
               (29.05, -22.15, -0.26, 40), (28.65, -22.30, -0.18, -120)]
for i, ((x, y, z, yaw), (sol, tali)) in enumerate(
        zip(_pos_tumpuk, _warna_sandal)):
    sandal(f"sandal_hanyut_{i}", sol, tali, 1.05, TUMPUKAN, (x, y, z),
           (rad(72), rad(8 if i % 2 else -10), rad(yaw)))

IKAN_KUMPUL = root_kosong("ikan_berkumpul_akar")
IKAN_KUMPUL.scale = (1.08, 1.08, 1.08)
IKAN_KUMPUL.location = (-1.92, 1.46, 0.02)
for i, (x, y, z, yaw, sk) in enumerate((
        (29.35, -20.85, -0.20, 35, 0.42), (29.55, -21.55, -0.26, -20, 0.5),
        (29.25, -22.35, -0.18, 70, 0.38), (28.05, -20.75, -0.24, 120, 0.45),
        (27.75, -22.45, -0.22, -55, 0.4), (30.1, -21.15, -0.30, 10, 0.55),
        (30.3, -22.0, -0.24, -40, 0.46), (28.7, -20.35, -0.16, 95, 0.36))):
    ikan(f"ikan_kecil_{i}", (0.55, 0.72, 0.78) if i % 2 else (0.85, 0.62, 0.25),
         sk, IKAN_KUMPUL, (x, y, z), (0, 0, rad(yaw)))
# ikan kecil foreground air (foreground tidak kosong)
for i, (x, y, yaw) in enumerate(((27.6, -24.6, 25), (28.4, -25.3, -30),
                                 (27.9, -19.3, 60), (29.2, -18.6, -15))):
    ikan(f"ikan_foreground_{i}", (0.60, 0.75, 0.80), 0.4, IKAN_KUMPUL,
         (x, y, -0.20), (0, 0, rad(yaw)))

# batu tepi + tanaman tepi + eceng gondok + riak tetap
for i, (x, y, z, rr) in enumerate(((26.35, -24.9, 0.02, 0.34),
                                   (26.5, -19.6, 0.02, 0.28),
                                   (27.45, -23.6, -0.06, 0.30),
                                   (27.3, -20.15, -0.08, 0.24),
                                   (32.55, -22.8, -0.05, 0.32),
                                   (25.9, -26.3, 0.0, 0.26))):
    KT.bola(f"batu_tepi_sungai_{i}", (rr, rr * 0.82, rr * 0.55), BATU,
            None, (x, y, z), (0, 0, rad(i * 47)), seg=24)
rumpun_tepi("bunga_tepi_barat1", (25.75, -24.35, 0), 1.1)
rumpun_tepi("bunga_tepi_barat2", (25.85, -19.05, 0), 0.95,
            bunga=(0.98, 0.85, 0.25))
rumpun_tepi("bunga_tepi_timur1", (33.55, -21.4, 0), 1.2,
            bunga=(0.95, 0.45, 0.35))
rumpun_tepi("bunga_tepi_timur2", (33.45, -25.6, 0), 1.0)
for i, (x, y) in enumerate(((27.55, -25.9), (32.35, -19.9), (27.7, -17.8))):
    r = root_kosong(f"bunga_eceng_{i}", None, (x, y, 0.055))
    for j, (dx, dy) in enumerate(((0, 0), (0.22, 0.1), (-0.2, 0.12),
                                  (0.08, -0.2))):
        KT.bola(f"bunga_eceng_{i}_daun{j}", (0.16, 0.14, 0.035),
                DAUN_MUDA, r, (dx, dy, 0.01), seg=16)
    KT.bola(f"bunga_eceng_{i}_bunga", (0.05, 0.05, 0.07),
            KT.bahan((0.72, 0.55, 0.95), 0.6, 40, 0.1), r, (0, 0, 0.09),
            seg=12)
RIAK_TETAP = root_kosong("riak_sungai_tetap")
for i, (x, y, rr) in enumerate(((28.5, -21.7, 0.55), (28.5, -21.7, 0.95),
                                (27.8, -24.9, 0.4), (29.6, -19.2, 0.5),
                                (30.8, -23.4, 0.65), (28.1, -18.2, 0.35))):
    o = riak(f"riak_tetap_{i}", (x, y, 0.062), rr, 0.4)
    o.parent = RIAK_TETAP

# batu duduk Pak Dullah + keranjang + ember (posisi per shot digeser)
BATU_DUDUK = root_kosong("bangku_batu_mancing", None, (24.7, -22.6, 0))
KT.lathe("bangku_batu_mancing_atas",
         [(0.01, 0.28, 0.28), (0.07, 0.24, 0.24), (0.13, 0.24, 0.24),
          (0.16, 0.29, 0.29)], BATU, BATU_DUDUK)
SEAT_Z = 0.16  # kaki chibi pendek: pinggul duduk z0.25, sepatu menapak
KERANJANG = keranjang("keranjang_sandal", (24.55, -24.45, 0))
# isi keranjang: sandal warna-warni menyembul (shot 26 penuh)
ISI_KERANJANG = root_kosong("isi_keranjang_sandal", KERANJANG)
for i, ((sol, tali), (x, y, z, yaw, miring)) in enumerate(zip(
        _warna_sandal,
        [(-0.12, -0.08, 0.40, 15, 55), (0.13, -0.05, 0.42, -30, 62),
         (-0.05, 0.14, 0.44, 80, 48), (0.10, 0.12, 0.38, 140, 58),
         (0.0, -0.16, 0.46, -95, 52), (-0.16, 0.05, 0.36, 45, 66),
         (0.17, 0.08, 0.44, -150, 50), (0.02, 0.02, 0.52, 10, 70)])):
    sandal(f"sandal_keranjang_{i}", sol, tali, 1.0, ISI_KERANJANG,
           (x, y, z), (rad(miring), 0, rad(yaw)))
EMBER = ember("ember_ikan", (24.35, -21.45, 0))

# properti dinamis per shot
SANDAL_GANTUNG = sandal("sandal_gantung_biru", (0.10, 0.35, 0.90),
                        (0.95, 0.90, 0.75), 1.55)
SANDAL_SEBELAH = sandal("sandal_sebelahnya_biru", (0.10, 0.35, 0.90),
                        (0.95, 0.90, 0.75), 1.45)
SANDAL_ANAK = sandal("sandal_anak_pink", (0.95, 0.45, 0.65),
                     (0.98, 0.95, 0.90), 0.98)
SANDAL_TANAH = sandal("sandal_pertama_di_tanah", (0.10, 0.35, 0.90),
                      (0.95, 0.90, 0.75), 1.15)
SANDAL_ANGKAT = sandal("sandal_diangakat_akar", (0.92, 0.20, 0.16),
                       (0.98, 0.85, 0.20), 1.35)
GABUS = ikan("ikan_gabus_besar", (0.34, 0.42, 0.26), 2.1, gabus=True)
PELAMPUNG = pelampung("pelampung_mancing")
PELAMPUNG.scale = (1.45, 1.45, 1.45)
TETES = root_kosong("tetes_air_sandal")
_mat_tetes = mat_alpha("Mancing_TetesAir", (0.55, 0.85, 1.0), 0.8,
                       rough=0.03, coat=1.0, emisi=0.15)
for i, (dx, dy, dz, rr) in enumerate(((0, 0, -0.16, 0.028),
                                      (0.05, -0.06, -0.34, 0.022),
                                      (-0.04, 0.05, -0.52, 0.018),
                                      (0.02, 0.10, -0.72, 0.015),
                                      (-0.02, -0.11, -0.90, 0.012))):
    KT.bola(f"tetes_air_{i}", (rr, rr, rr * 1.5), _mat_tetes, TETES,
            (dx, dy, dz), seg=12)
RIAK_AKSI = root_kosong("riak_aksi")
for i, rr in enumerate((0.28, 0.52, 0.82)):
    o = riak(f"riak_aksi_{i}", (0, 0, 0.012 * i), rr, 0.65)
    o.parent = RIAK_AKSI
PERCIKAN = root_kosong("percikan_air_gabus")
for i in range(14):
    a = rad(i * 360 / 14)
    rr = 0.30 + (i % 3) * 0.13
    KT.bola(f"percikan_air_{i}", (0.030, 0.030, 0.055), _mat_tetes,
            PERCIKAN,
            (rr * math.cos(a), rr * math.sin(a), 0.10 + (i % 4) * 0.09),
            seg=10)

# volume kabut biru bawah air (hanya shot 17)
_vol_mat = bpy.data.materials.new("Mancing_KabutAir")
_vol_mat.use_nodes = True
_vnt = _vol_mat.node_tree
_vnt.nodes.clear()
_vol = _vnt.nodes.new('ShaderNodeVolumePrincipled')
_vol.inputs['Density'].default_value = 0.014
_vol.inputs['Color'].default_value = (*KT.linear((0.12, 0.50, 0.78))[:3], 1)
_vol.inputs['Emission Strength'].default_value = 0.52
_vol.inputs['Emission Color'].default_value = (*KT.linear((0.10, 0.45, 0.75))[:3], 1)
_vout = _vnt.nodes.new('ShaderNodeOutputMaterial')
_vnt.links.new(_vol.outputs[0], _vout.inputs['Volume'])
KABUT_AIR = kotak("kabut_bawah_air", (5.6, 11, 0.58), _vol_mat, None,
                  (30.0, -21.8, -0.25))
KABUT_AIR.hide_render = True


# ================= SET POS RONDA: PAGAR + PAPAN + PAJANGAN =================
# Pos ronda asli (-4.6,-16.5): lantai x-5.45..-3.75 y-17.6..-15.4,
# tiang timur x-3.85, papan lama x-3.78 z1.83..2.27 menghadap jalan.
POS_SET = root_kosong("pagar_papan_pos_ronda")
# pagar bambu di sisi timur/depan pos (aset baru)
for i, yy in enumerate((-17.55, -16.5, -15.45)):
    tabung(f"pagar_pos_tiang{i}", (-3.48, yy, -0.05), (-3.48, yy, 1.02),
           0.045, 0.04, BAMBU, POS_SET)
    KT.lathe(f"pagar_pos_buku{i}", [(0.30, 0.052, 0.052),
                                    (0.36, 0.052, 0.052)],
             KAYU_TUA, POS_SET, (-3.48, yy, 0), tutup=False, tebal=0.006)
for i, zz in enumerate((0.94, 0.48)):
    tabung(f"pagar_pos_rail{i}", (-3.48, -17.62, zz), (-3.48, -15.38, zz),
           0.035, 0.035, BAMBU, POS_SET)
# sandal pajangan berderet tergantung di rail atas, sol menghadap jalan
_MAT_HADAP_TIMUR = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0),
                           (0, 0, 0, 1)))
for i in range(5):
    sol, tali = _warna_sandal[i % len(_warna_sandal)]
    for j, dy in enumerate((-0.10, 0.10)):
        yy = -17.28 + i * 0.40 + dy
        s = sandal(f"sandal_pajangan_{i}_{j}", sol, tali, 1.12, POS_SET)
        s.matrix_world = Matrix.Translation((-3.40, yy, 0.60)) @ \
            _MAT_HADAP_TIMUR
        # tali gantung melingkari rail
        KT.garis(f"sandal_pajangan_{i}_{j}_gantung",
                 [(-3.40, yy, 0.78), (-3.46, yy, 0.96), (-3.54, yy, 0.90)],
                 0.011, KT.bahan(tali, 0.4, 40, 0.1), POS_SET)
# papan pengingat: panel putih bingkai kayu di muka timur pos,
# teks menyatu seukuran panel, utuh tidak terpotong
PAPAN = root_kosong("papan_pengingat_sungai", POS_SET, (-3.70, -16.5, 1.42))
kotak("papan_pengingat_panel", (0.055, 1.62, 0.86), PUTIH, PAPAN, (0, 0, 0))
for i, (dy, dz, uk) in enumerate(((0, 0.46, (0.075, 1.74, 0.09)),
                                  (0, -0.46, (0.075, 1.74, 0.09)),
                                  (-0.855, 0, (0.075, 0.09, 1.0)),
                                  (0.855, 0, (0.075, 0.09, 1.0)))):
    kotak(f"papan_pengingat_bingkai{i}", uk, KAYU_TUA, PAPAN, (0, dy, dz))
for i, dy in enumerate((-0.62, 0.62)):  # braket ke tiang pos
    kotak(f"papan_pengingat_braket{i}", (0.22, 0.06, 0.06), KAYU_TUA,
          PAPAN, (-0.13, dy, 0.30))
_mat_teks = KT.bahan((0.06, 0.38, 0.22), 0.55, 60, 0.05)
_mat_teks_merah = KT.bahan((0.82, 0.12, 0.10), 0.55, 60, 0.05)
for i, (baris, zz, ukuran, mat) in enumerate((
        ("JANGAN BUANG", 0.24, 0.185, _mat_teks_merah),
        ("SAMPAH KE", -0.02, 0.185, _mat_teks),
        ("SUNGAI", -0.28, 0.24, _mat_teks))):
    cu = bpy.data.curves.new(f"teks_papan_{i}", 'FONT')
    cu.body = baris
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.size = ukuran
    cu.extrude = 0.010
    cu.bevel_depth = 0.002
    cu.materials.append(mat)
    ob = bpy.data.objects.new(f"teks_papan_{i}", cu)
    scene.collection.objects.link(ob)
    ob.matrix_world = Matrix.Translation((-3.665, -16.5, 1.42 + zz)) @ \
        _MAT_HADAP_TIMUR
rumpun_tepi("bunga_tepi_pos1", (-3.15, -18.15, 0), 1.0)
rumpun_tepi("bunga_tepi_pos2", (-3.2, -14.85, 0), 0.9,
            bunga=(0.98, 0.85, 0.25))


# ================= KARAKTER TOKOH 3D =================
def buat_cast():
    cast = {}
    dullah = KT.buat_karakter(dict(
        nama="dullah", kulit=(0.84, 0.58, 0.40), rambut="botak",
        kumis=True, jenggot=True, warna_kumis=(0.92, 0.92, 0.90),
        pakaian="kemeja_hijau", celana=(0.36, 0.24, 0.14),
        sepatu=(0.25, 0.16, 0.09), gemuk=1.08, tinggi=0.97,
        ekspresi="senyum"))
    # caping bambu lebar (penutup preset tidak punya caping)
    caping_mat = KT.bahan((0.78, 0.62, 0.34), 0.8, 26, 0.35)
    caping = KT.lathe(
        "dullah_caping",
        [(0.0, 0.80, 0.80), (0.07, 0.63, 0.63), (0.17, 0.36, 0.36),
         (0.25, 0.14, 0.14), (0.29, 0.03, 0.03)],
        caping_mat, dullah.kepala,
        (0, 0.03, dullah.pusat + dullah.R * 0.40), tebal=0.012)
    caping.rotation_euler = (rad(-7), 0, rad(3))  # depan terangkat
    for i, (zz, rr) in enumerate(((0.045, 0.71), (0.12, 0.49))):
        ring = KT.lathe(f"dullah_caping_anyam{i}",
                        [(zz, rr, rr), (zz + 0.025, rr - 0.035, rr - 0.035)],
                        KAYU_TUA, dullah.kepala,
                        (0, 0.03, dullah.pusat + dullah.R * 0.40),
                        tutup=False, tebal=0.006)
        ring.rotation_euler = (rad(-7), 0, rad(3))
    cast["dullah"] = dullah

    lastri = KT.buat_karakter(dict(
        nama="lastri", kulit=(0.93, 0.68, 0.50), rambut="botak",
        warna_kaos=(0.05, 0.50, 0.50), celana=(0.35, 0.20, 0.10),
        sepatu=(0.45, 0.15, 0.35), gemuk=1.12, tinggi=0.96,
        ekspresi="senyum"))
    KT.pakai_hijab_rok(lastri, (0.10, 0.70, 0.68), (0.45, 0.26, 0.12),
                       (0.96, 0.88, 0.70))
    cast["lastri"] = lastri

    rt = KT.buat_karakter(dict(
        nama="pakrt", kulit=(0.88, 0.62, 0.44), rambut="pendek",
        warna_rambut=(0.08, 0.06, 0.05), warna_kaos=(0.16, 0.32, 0.72),
        celana=(0.18, 0.18, 0.22), sepatu=(0.10, 0.09, 0.08),
        gemuk=1.0, tinggi=1.03, ekspresi="senyum"))
    peci = KT.lathe(
        "pakrt_peci",
        [(0.0, 0.405, 0.385), (0.17, 0.385, 0.365), (0.24, 0.32, 0.30),
         (0.27, 0.05, 0.05)],
        KT.bahan((0.07, 0.07, 0.09), 0.85, 60, 0.2), rt.kepala,
        (0, 0.03, rt.pusat + rt.R * 0.56), tebal=0.010)
    peci.rotation_euler = (rad(-3), rad(4), 0)
    for i, zz in enumerate((0.16, 0.27, 0.36)):  # kancing kemeja biru
        KT.bola(f"pakrt_kancing{i}", (0.016, 0.012, 0.016), PUTIH,
                rt.pinggang, (0, -rt.w * 0.88, zz))
    cast["pakrt"] = rt

    rian = KT.buat_karakter(dict(
        nama="rian", kulit=(0.90, 0.64, 0.46), rambut="jabrik",
        warna_rambut=(0.10, 0.07, 0.05), warna_kaos=(0.98, 0.80, 0.10),
        celana=(0.16, 0.30, 0.62), sepatu=(0.75, 0.16, 0.14),
        gemuk=0.90, tinggi=0.74, skala_kepala=0.86, ekspresi="senyum"))
    cast["rian"] = rian

    sari = KT.buat_karakter(dict(
        nama="sari", kulit=(0.96, 0.74, 0.56), rambut="botak",
        warna_kaos=(0.95, 0.55, 0.70), celana=(0.30, 0.18, 0.45),
        sepatu=(0.85, 0.30, 0.55), gemuk=0.92, tinggi=0.70,
        skala_kepala=0.86, ekspresi="senyum"))
    KT.pakai_hijab_rok(sari, (0.96, 0.45, 0.65), (0.38, 0.22, 0.62),
                       (0.98, 0.90, 0.95))
    # rok preset ukuran dewasa: kecilkan untuk anak supaya tidak menyapu tanah
    for o in bpy.data.objects:
        if o.name.startswith("sari_rok"):
            o.scale = (0.70, 0.70, 0.76)
    cast["sari"] = sari

    for k in cast.values():
        for s in (-1, 1):
            k.alis[s].name = k.cfg['nama'] + "_alis_teks"
    return cast


CAST = buat_cast()
print("CAST_TOKOH", sorted(CAST), flush=True)


# ================= POSE =================
def pose(k, lengan=None, pinggang=(0, 0, 0), kepala=(0, 0, 0), kaki=None,
         duduk_z=None):
    p = KT.pose_berdiri(k)
    if lengan:
        p['lengan'].update(lengan)
    if kaki:
        p['kaki'].update(kaki)
    p['pinggang'] = pinggang
    p['kepala'] = kepala
    if duduk_z is not None:
        p['duduk_z'] = duduk_z
    return p


def T(x, y, z, gaya='kepal', siku=None):
    return ((x, y, z), siku or (0, 0.6, -0.5), gaya)


def tangan_atas(k):
    H = k.torso_h
    return {s: T(s * (0.34 + 0.10 * k.cfg['tinggi']), -0.26, H + 0.10 + 0.06 * k.cfg['tinggi'],
                 'buka', (s, 0.2, -1)) for s in (-1, 1)}


def menunjuk(k, s=1, tinggi_z=None):
    H = k.torso_h
    return {s: T(s * 0.32, -0.36, tinggi_z if tinggi_z is not None else H,
                 'tunjuk', (0, 0, -1))}


def tempat(k, x, y, hadap=None, yaw=None, z=0.0):
    k.root.location = (x, y, z)
    if hadap is not None:
        KT.hadapkan(k, hadap)
    elif yaw is not None:
        k.root.rotation_euler.z = rad(yaw)
    bpy.context.view_layer.update()


def terapkan(k, p, ekspresi=None):
    KT.terapkan_pose(k, p)
    if ekspresi:
        KT.set_ekspresi(k, ekspresi)
    bpy.context.view_layer.update()


# ================= JORAN + SENAR =================
JORAN = root_kosong("joran_mancing")
_mat_joran = coating(KT.bahan((0.16, 0.30, 0.22), 0.3, 40, 0.08), 0.9)
_mat_gagang = KT.bahan((0.55, 0.38, 0.20), 0.8, 30, 0.3)
_mat_senar = mat_alpha("Mancing_Senar", (0.92, 0.96, 1.0), 0.85,
                       rough=0.2, emisi=0.35)
_senar_ob = None


def bangun_joran(titik_lokal, parent):
    """Joran melengkung dari titik lokal (ruang pinggang Dullah) atau
    titik dunia bila parent None. Return titik ujung (ruang sama)."""
    global _senar_ob
    for o in list(JORAN.children_recursive):
        bpy.data.objects.remove(o, do_unlink=True)
    JORAN.parent = parent
    JORAN.location = (0, 0, 0)
    JORAN.rotation_euler = (0, 0, 0)
    rantai("joran_batang", titik_lokal, 0.026, 0.008, _mat_joran, JORAN)
    # gagang + reel dekat genggaman pertama
    tabung("joran_gagang", titik_lokal[0], titik_lokal[1], 0.032, 0.030,
           _mat_gagang, JORAN)
    g = Vector(titik_lokal[1])
    KT.bola("joran_reel", (0.055, 0.035, 0.055),
            coating(KT.bahan((0.75, 0.20, 0.16), 0.25, 40, 0.06), 1.0),
            JORAN, tuple(g + Vector((0.02, 0.03, -0.075))), seg=20)
    if _senar_ob is not None:
        bpy.data.objects.remove(_senar_ob, do_unlink=True)
        _senar_ob = None
    bpy.context.view_layer.update()
    return Vector(titik_lokal[-1])


def ujung_joran_dunia(titik_lokal):
    return CAST["dullah"].pinggang.matrix_world @ Vector(titik_lokal)


def pasang_senar(dari, ke):
    global _senar_ob
    if _senar_ob is not None:
        bpy.data.objects.remove(_senar_ob, do_unlink=True)
    mulai = Vector(dari) + (Vector(ke) - Vector(dari)).normalized() * 0.09
    _senar_ob = KT.garis("senar_mancing", [tuple(mulai), tuple(ke)], 0.0045,
                         _mat_senar)
    return _senar_ob


# varian joran ruang pinggang: (titik, genggaman s=-1, genggaman s=1)
JORAN_SANTAI = ([(-0.22, 0.14, 0.0), (-0.12, -0.28, 0.24),
                 (0.04, -0.34, 0.34), (0.34, -0.95, 0.78),
                 (0.58, -1.45, 1.08), (0.76, -1.95, 1.24)],
                (-0.12, -0.28, 0.24), (0.04, -0.34, 0.34))
JORAN_ANGKAT = ([(-0.24, 0.10, 0.06), (-0.13, -0.27, 0.34),
                 (0.05, -0.35, 0.48), (0.36, -0.92, 0.92),
                 (0.54, -1.34, 1.18), (0.66, -1.72, 1.32),
                 (0.72, -1.98, 1.26)],
                (-0.13, -0.27, 0.34), (0.05, -0.33, 0.48))
JORAN_LEMPAR = ([(-0.06, -0.34, 0.10), (-0.20, -0.18, 0.52),
                 (0.10, -0.20, 0.58), (0.28, 0.45, 1.15),
                 (0.42, 1.05, 1.55), (0.52, 1.65, 1.78)],
                (-0.20, -0.18, 0.52), (0.10, -0.20, 0.58))
JORAN_TARIK = ([(-0.24, 0.10, 0.02), (-0.13, -0.27, 0.32),
                (0.05, -0.33, 0.46), (0.32, -0.90, 0.98),
                (0.55, -1.38, 1.24), (0.80, -1.92, 1.26)],
               (-0.13, -0.27, 0.32), (0.05, -0.33, 0.46))
JORAN_SANDAR = [(24.95, -23.30, 0.04), (25.35, -23.12, 0.42),
                (25.85, -22.92, 0.85), (26.45, -22.68, 1.18),
                (27.05, -22.48, 1.34)]  # titik dunia, bersandar batu


def dullah_mancing(varian, duduk=False, pinggang=(6, 0, 0),
                   kepala=(4, 0, 0), kaki=None):
    titik, g1, g2 = varian
    k = CAST["dullah"]
    lengan = {-1: T(*g1, siku=(-0.7, 0.6, -0.5)),
              1: T(*g2, siku=(0.7, 0.6, -0.5))}
    if duduk:
        p = pose(k, lengan, pinggang, kepala,
                 kaki or {s: (90, 88, -2) for s in (-1, 1)},
                 duduk_z=SEAT_Z + 0.09)
    else:
        p = pose(k, lengan, pinggang, kepala, kaki)
    terapkan(k, p)
    bangun_joran(titik, k.pinggang)
    return ujung_joran_dunia(titik[-1])


# ================= SHOT =================
DINAMIS = [SANDAL_GANTUNG, SANDAL_SEBELAH, SANDAL_ANAK, SANDAL_TANAH,
           SANDAL_ANGKAT, GABUS, PELAMPUNG, TETES, RIAK_AKSI, PERCIKAN]
SEAT = (24.7, -22.6)
AKAR_TITIK = (28.3, -21.6)


def reset():
    global _senar_ob
    scene.world = LANGIT_PAGI
    KABUT_AIR.hide_render = True
    AIR_LAMPU.hide_render = True
    PERMUKAAN_BAWAH.hide_render = True
    BACKDROP_AIR.hide_render = True
    if _air:
        _air.hide_render = False
    for k in CAST.values():
        sembunyi(k.root, True)
    for o in DINAMIS:
        sembunyi(o, True)
    sembunyi(JORAN, False)
    sembunyi(KERANJANG, False)
    sembunyi(ISI_KERANJANG, True)
    sembunyi(EMBER, False)
    sembunyi(BATU_DUDUK, False)
    KERANJANG.location = (24.55, -24.45, 0)
    KERANJANG.rotation_euler = (0, 0, 0)
    KERANJANG.scale = (1, 1, 1)
    EMBER.location = (24.35, -21.45, 0)
    if _senar_ob is not None:
        bpy.data.objects.remove(_senar_ob, do_unlink=True)
        _senar_ob = None


def tampil(*nama):
    for n in nama:
        sembunyi(CAST[n].root, False)
    return list(nama)


def kamera(loc, target, lens):
    cam.location = loc
    cam.data.lens = lens
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat(
        '-Z', 'Y').to_euler()
    # lighting 3 titik mengikuti subjek: fill sisi kamera, rim belakang
    arah = (Vector(target) - Vector(loc)).normalized()
    samping = arah.cross(Vector((0, 0, 1))).normalized()
    FILL.location = Vector(loc) + samping * 1.6 + Vector((0, 0, 1.4))
    FILL.rotation_euler = (Vector(target) - FILL.location).to_track_quat(
        '-Z', 'Y').to_euler()
    RIM.location = Vector(target) + arah * 3.2 + Vector((0, 0, 2.6))
    RIM.rotation_euler = (Vector(target) - RIM.location).to_track_quat(
        '-Z', 'Y').to_euler()
    bpy.context.view_layer.update()


def gantung_sandal(obj, ujung, panjang=0.85, yaw=115):
    pusat = Vector(ujung) + Vector((0.05, -0.03, -panjang))
    obj.location = tuple(pusat)
    obj.rotation_euler = (rad(78), rad(6), rad(yaw))
    sembunyi(obj, False)
    TETES.location = tuple(pusat + Vector((0, 0, -0.20)))
    sembunyi(TETES, False)
    RIAK_AKSI.location = (pusat.x, pusat.y, 0.062)
    sembunyi(RIAK_AKSI, False)
    pasang_senar(ujung, pusat + Vector((0, 0, 0.17)))
    return pusat


def duduk_dullah(x, y, hadap):
    k = CAST["dullah"]
    tempat(k, x, y, hadap=hadap)
    arah = Vector((hadap[0] - x, hadap[1] - y, 0)).normalized()
    BATU_DUDUK.location = (x - arah.x * 0.25, y - arah.y * 0.25, 0)
    BATU_DUDUK.rotation_euler = (0, 0, k.root.rotation_euler.z)
    bpy.context.view_layer.update()


def anak_tertawa(nama, x, y, hadap):
    k = CAST[nama]
    tempat(k, x, y, hadap=hadap)
    terapkan(k, pose(k, tangan_atas(k), (-7, 0, 4 if nama == "rian" else -4),
                     (-9, 6 if nama == "rian" else -6, 0),
                     kaki={-1: (6, 10, -4), 1: (-5, 7, 2)}), "tertawa")


def shot01():
    cast = tampil("dullah")
    k = CAST["dullah"]
    duduk_dullah(*SEAT, AKAR_TITIK)
    ujung = dullah_mancing(JORAN_ANGKAT, duduk=True, kepala=(2, 0, -8))
    KT.set_ekspresi(k, "kaget")
    gantung_sandal(SANDAL_GANTUNG, ujung, 0.80)
    kamera((29.45, -23.65, 1.52), (26.55, -22.35, 1.0), 27)
    return cast, ["dullah"]


def shot02():
    cast = tampil("dullah")
    k = CAST["dullah"]
    duduk_dullah(*SEAT, AKAR_TITIK)
    terapkan(k, pose(k, {s: T(s * 0.47, -0.31, k.torso_h + 0.30, 'buka', (s, 0.3, -0.7)) for s in (-1, 1)},
                     (-4, 0, 0), (-5, 0, 0),
                     kaki={s: (90, 88, -2) for s in (-1, 1)},
                     duduk_z=SEAT_Z + 0.09), "kaget")
    bangun_joran(JORAN_SANDAR, None)
    PELAMPUNG.location = (27.55, -22.35, 0.075)
    PELAMPUNG.rotation_euler = (rad(12), 0, 0)
    sembunyi(PELAMPUNG, False)
    pasang_senar(Vector(JORAN_SANDAR[-1]), Vector((27.55, -22.35, 0.16)))
    RIAK_AKSI.location = (27.55, -22.35, 0.062)
    sembunyi(RIAK_AKSI, False)
    kamera((27.55, -21.15, 1.56), (24.72, -22.58, 1.16), 40)
    return cast, ["dullah"]


def shot03():
    cast = tampil("dullah", "rian", "sari", "lastri", "pakrt")
    k = CAST["dullah"]
    duduk_dullah(*SEAT, AKAR_TITIK)
    ujung = dullah_mancing(JORAN_SANTAI, duduk=True)
    KT.set_ekspresi(k, "senyum")
    PELAMPUNG.location = (28.25, -21.85, 0.075)
    PELAMPUNG.rotation_euler = (rad(10), rad(6), 0)
    sembunyi(PELAMPUNG, False)
    pasang_senar(ujung, Vector((28.25, -21.85, 0.16)))
    RIAK_AKSI.location = (28.25, -21.85, 0.062)
    sembunyi(RIAK_AKSI, False)
    r = CAST["rian"]
    tempat(r, 23.55, -21.30, hadap=AKAR_TITIK)
    terapkan(r, pose(r, menunjuk(r, 1), (7, 0, 0), (5, 0, 0)), "senyum")
    s = CAST["sari"]
    tempat(s, 23.85, -23.50, hadap=AKAR_TITIK)
    terapkan(s, pose(s, {-1: T(-0.30, -0.26, s.torso_h - 0.04, 'buka',
                               (-1, 0.3, -0.6))},
                     (5, 0, -3), (4, -5, 0)), "senyum")
    la = CAST["lastri"]
    tempat(la, 23.45, -24.50, hadap=AKAR_TITIK)
    terapkan(la, pose(la, {1: T(0.34, -0.30, la.torso_h - 0.02, 'buka',
                                (1, 0.3, -0.6))},
                      (4, 0, 3), (3, 4, 0)), "senyum")
    rt = CAST["pakrt"]
    tempat(rt, 23.20, -20.55, hadap=AKAR_TITIK)
    terapkan(rt, pose(rt), "senyum")
    kamera((28.65, -19.95, 2.32), (24.80, -22.60, 0.90), 11)
    return cast, ["dullah"]


def shot05():
    cast = tampil("dullah", "rian", "sari")
    BATU_DUDUK.location = (24.50, -20.70, 0)
    k = CAST["dullah"]
    tempat(k, 24.55, -22.60, hadap=AKAR_TITIK)
    ujung = dullah_mancing(JORAN_LEMPAR, pinggang=(-9, 0, -7),
                           kepala=(-6, 0, 0),
                           kaki={-1: (16, 12, -4), 1: (-13, 8, 5)})
    KT.set_ekspresi(k, "buka")
    PELAMPUNG.location = (27.65, -21.65, 1.62)
    PELAMPUNG.rotation_euler = (rad(35), 0, rad(20))
    sembunyi(PELAMPUNG, False)
    pasang_senar(ujung, Vector((27.65, -21.65, 1.70)))
    r = CAST["rian"]
    tempat(r, 23.70, -21.60, hadap=(27.65, -21.65))
    terapkan(r, pose(r, menunjuk(r, 1, r.torso_h + 0.10), (-5, 0, 0),
                     (-10, 0, 0)), "kaget")
    s = CAST["sari"]
    tempat(s, 23.65, -23.80, hadap=(27.65, -21.65))
    terapkan(s, pose(s, tangan_atas(s), (-5, 0, -3), (-9, -5, 0)), "senyum")
    kamera((28.85, -20.15, 1.92), (25.15, -22.45, 1.02), 18)
    return cast, []


def shot08():
    cast = tampil("dullah", "rian", "sari")
    k = CAST["dullah"]
    duduk_dullah(*SEAT, AKAR_TITIK)
    ujung = dullah_mancing(JORAN_ANGKAT, duduk=True, kepala=(0, 6, -10))
    KT.set_ekspresi(k, "kaget")
    gantung_sandal(SANDAL_SEBELAH, ujung, 0.62, yaw=102)
    SANDAL_TANAH.location = (24.08, -23.42, 0.035)
    SANDAL_TANAH.rotation_euler = (0, 0, rad(38))
    sembunyi(SANDAL_TANAH, False)
    anak_tertawa("rian", 23.85, -21.70, (20.5, -24.5))
    anak_tertawa("sari", 23.85, -23.55, (20.5, -25.0))
    kamera((28.75, -20.55, 1.86), (25.0, -22.55, 0.98), 20)
    return cast, ["dullah"]


def shot09():
    cast = tampil("dullah", "rian", "sari")
    k = CAST["dullah"]
    duduk_dullah(*SEAT, AKAR_TITIK)
    ujung = dullah_mancing(JORAN_ANGKAT, duduk=True, kepala=(2, 0, -14))
    KT.set_ekspresi(k, "kaget")
    gantung_sandal(SANDAL_GANTUNG, ujung, 0.85)
    anak_tertawa("rian", 23.72, -21.68, (19.8, -23.8))
    anak_tertawa("sari", 23.82, -23.38, (19.8, -24.6))
    kamera((20.05, -22.40, 1.70), (24.70, -22.70, 0.92), 21)
    return cast, ["dullah"]


def shot10():
    cast = tampil("dullah", "lastri", "rian")
    BATU_DUDUK.location = (24.65, -20.85, 0)
    k = CAST["dullah"]
    tempat(k, 24.55, -22.75, hadap=(25.20, -23.95))
    terapkan(k, pose(k, {-1: T(-0.34, -0.30, k.torso_h + 0.02, 'buka',
                               (-1, 0.3, -0.6)),
                         1: T(0.30, -0.26, 0.10, 'buka', (1, 0.6, -0.4))},
                     (5, 0, 5), (3, 0, 0)), "kaget")
    bangun_joran(JORAN_SANDAR, None)
    la = CAST["lastri"]
    tempat(la, 25.20, -23.95, hadap=(23.0, -25.8))
    terapkan(la, pose(la, {1: T(0.34, -0.34, la.torso_h + 0.04, 'tunjuk',
                                (0, 0, -1)),
                           -1: T(-0.40, -0.10, 0.16, 'kepal',
                                 (-1, 0.6, -0.4))},
                      (7, 0, -4), (2, -4, 0)), "buka")
    KERANJANG.location = (24.05, -23.85, 0)
    r = CAST["rian"]
    tempat(r, 23.78, -21.72, hadap=(25.20, -23.95))
    terapkan(r, pose(r, menunjuk(r, -1), (6, 0, 0), (5, 0, 0)), "senyum")
    kamera((20.55, -27.25, 1.86), (24.10, -23.60, 0.96), 19)
    return cast, []


def shot14():
    cast = tampil("dullah", "rian", "sari")
    k = CAST["dullah"]
    duduk_dullah(*SEAT, AKAR_TITIK)
    ujung = dullah_mancing(JORAN_ANGKAT, duduk=True, kepala=(-3, 9, -6))
    KT.set_ekspresi(k, "kaget")
    gantung_sandal(SANDAL_ANAK, ujung, 0.60, yaw=128)
    r = CAST["rian"]
    tempat(r, 23.55, -21.30, hadap=(26.8, -22.4))
    terapkan(r, pose(r, menunjuk(r, 1, r.torso_h + 0.08), (-4, 0, 0),
                     (-8, 0, 0)), "tertawa")
    anak_tertawa("sari", 24.05, -23.60, (20.8, -20.5))
    kamera((28.75, -20.55, 1.86), (25.0, -22.55, 0.98), 16)
    return cast, ["dullah"]


def shot17():
    scene.world = LANGIT_AIR
    KABUT_AIR.hide_render = True
    AIR_LAMPU.hide_render = False
    sembunyi(KERANJANG, True)
    sembunyi(EMBER, True)
    sembunyi(BATU_DUDUK, True)
    sembunyi(JORAN, True)
    PERMUKAAN_BAWAH.hide_render = False
    BACKDROP_AIR.hide_render = False
    if _air:
        _air.hide_render = True
    kamera((27.55, -20.55, -0.32), (28.70, -21.80, -0.24), 28)
    return [], []


def shot23():
    cast = tampil("dullah")
    k = CAST["dullah"]
    tempat(k, 25.35, -21.95, hadap=AKAR_TITIK)
    terapkan(k, pose(k, {-1: T(-0.30, -0.42, 0.34, 'kepal',
                               (-0.8, 0.4, -0.6)),
                         1: T(0.30, -0.28, 0.0, 'buka', (1, 0.6, -0.4))},
                     (30, 0, 4), (12, 0, 0),
                     kaki={-1: (72, 108, -24), 1: (58, 96, -18)}),
             "senyum")
    bangun_joran(JORAN_SANDAR, None)
    bpy.context.view_layer.update()
    tangan = k.tangan[-1].matrix_world.translation
    SANDAL_ANGKAT.location = tuple(tangan + Vector((0.28, 0.10, -0.22)))
    SANDAL_ANGKAT.rotation_euler = (rad(70), rad(-8), rad(96))
    sembunyi(SANDAL_ANGKAT, False)
    TETES.location = tuple(Vector(SANDAL_ANGKAT.location) +
                           Vector((0, 0, -0.20)))
    sembunyi(TETES, False)
    RIAK_AKSI.location = (SANDAL_ANGKAT.location.x,
                          SANDAL_ANGKAT.location.y, 0.062)
    sembunyi(RIAK_AKSI, False)
    KERANJANG.location = (24.30, -23.60, 0)
    sembunyi(ISI_KERANJANG, False)
    kamera((27.85, -24.75, 1.38), (25.70, -21.95, 0.74), 32)
    return cast, []


def shot26():
    cast = tampil("dullah", "lastri", "rian", "sari")
    KERANJANG.location = (23.95, -24.10, 0)
    KERANJANG.scale = (1.38, 1.38, 1.38)
    sembunyi(ISI_KERANJANG, False)
    k = CAST["dullah"]
    duduk_dullah(*SEAT, (24.35, -23.55))
    terapkan(k, pose(k, {-1: T(-0.38, -0.22, k.torso_h + 0.30, 'buka',
                               (-1, 0.2, -0.8))},
                     (4, 0, -4), (-4, 5, 0),
                     kaki={s: (90, 88, -2) for s in (-1, 1)},
                     duduk_z=SEAT_Z + 0.09), "tertawa")
    bangun_joran(JORAN_SANDAR, None)
    la = CAST["lastri"]
    tempat(la, 24.85, -24.70, hadap=(21.5, -26.5))
    terapkan(la, pose(la, {1: T(0.36, -0.34, la.torso_h - 0.06, 'tunjuk',
                                (0, 0, -1))},
                      (9, 0, -4), (10, -4, 0)), "buka")
    anak_tertawa("rian", 23.40, -22.30, (20.8, -25.5))
    s = CAST["sari"]
    tempat(s, 25.45, -23.70, hadap=(21.5, -26.5))
    terapkan(s, pose(s, tangan_atas(s), (-5, 0, -3), (-8, -5, 0)), "tertawa")
    kamera((20.65, -26.35, 1.92), (24.35, -23.60, 0.92), 18)
    return cast, ["dullah"]


def shot33():
    cast = tampil("dullah", "rian", "sari")
    BATU_DUDUK.location = (24.40, -20.80, 0)
    k = CAST["dullah"]
    tempat(k, 24.55, -22.60, hadap=AKAR_TITIK)
    ujung = dullah_mancing(JORAN_TARIK, pinggang=(-11, 0, -5),
                           kepala=(-7, 0, 0),
                           kaki={-1: (20, 14, -6), 1: (-16, 9, 7)})
    KT.set_ekspresi(k, "buka")
    GABUS.location = (26.70, -23.35, 1.52)
    GABUS.rotation_euler = (rad(-42), rad(14), rad(-72))
    sembunyi(GABUS, False)
    pasang_senar(ujung, Vector((26.55, -23.40, 1.78)))
    PERCIKAN.location = (26.70, -23.35, 0.06)
    sembunyi(PERCIKAN, False)
    RIAK_AKSI.location = (26.70, -23.35, 0.062)
    sembunyi(RIAK_AKSI, False)
    TETES.location = (26.70, -23.35, 1.20)
    sembunyi(TETES, False)
    anak_tertawa("rian", 23.72, -21.58, (20.5, -24.8))
    anak_tertawa("sari", 23.65, -23.85, (20.5, -25.3))
    kamera((20.45, -25.95, 1.92), (25.90, -22.30, 1.04), 19)
    return cast, []


def _sembunyi_set_sungai():
    sembunyi(KERANJANG, True)
    sembunyi(EMBER, True)
    sembunyi(BATU_DUDUK, True)
    sembunyi(JORAN, True)


def shot38():
    cast = tampil("pakrt", "rian", "sari")
    _sembunyi_set_sungai()
    rt = CAST["pakrt"]
    tempat(rt, -2.50, -15.05, hadap=(-3.6, -16.2))
    terapkan(rt, pose(rt, {1: T(0.36, -0.34, rt.torso_h + 0.02, 'buka',
                                (1, 0.2, -0.7))},
                      (4, 0, 3), (3, 3, 0)), "senyum")
    k = CAST["dullah"]
    tempat(k, -2.42, -19.52, hadap=(-3.6, -16.8))
    terapkan(k, pose(k, {-1: T(-0.36, -0.30, k.torso_h, 'buka',
                               (-1, 0.3, -0.6))},
                     (5, 0, -4), (2, -4, 0)), "tertawa")
    r = CAST["rian"]
    tempat(r, -2.25, -17.62, hadap=(-0.5, -15.0))
    terapkan(r, pose(r, tangan_atas(r), (-6, 0, 3), (-8, 5, 0)), "tertawa")
    s = CAST["sari"]
    tempat(s, -2.32, -18.68, hadap=(-0.5, -16.0))
    terapkan(s, pose(s, tangan_atas(s), (-6, 0, -3), (-8, -5, 0)), "tertawa")
    kamera((0.55, -13.95, 1.82), (-3.65, -16.65, 1.0), 14)
    return cast, []


def shot39():
    cast = tampil("pakrt")
    _sembunyi_set_sungai()
    rt = CAST["pakrt"]
    tempat(rt, -2.32, -17.62, hadap=(-3.70, -16.50))
    terapkan(rt, pose(rt, menunjuk(rt, 1, rt.torso_h + 0.14), (5, 0, 4),
                      (0, 0, -12)), "buka")
    r = CAST["rian"]
    tempat(r, -2.48, -16.95, hadap=(-3.70, -16.50))
    terapkan(r, pose(r, menunjuk(r, -1, r.torso_h + 0.10), (-3, 0, 0),
                     (-9, 0, 0)), "senyum")
    kamera((1.30, -14.65, 1.86), (-3.55, -16.95, 1.24), 22)
    return cast, []


SHOTS = {
    "01": ("01_hook_sandal", shot01),
    "02": ("02_dullah_melongo", shot02),
    "03": ("03_wide_mancing", shot03),
    "05": ("05_lempar_umpan", shot05),
    "08": ("08_sandal_sebelahnya", shot08),
    "09": ("09_anak_tertawa", shot09),
    "10": ("10_bu_lastri_dialog", shot10),
    "14": ("14_sandal_anak", shot14),
    "17": ("17_bawah_air_akar", shot17),
    "23": ("23_angkat_sandal", shot23),
    "26": ("26_keranjang_penuh", shot26),
    "33": ("33_gabus_melompat", shot33),
    "38": ("38_pajang_sandal", shot38),
    "39": ("39_papan_pengingat", shot39),
}

# genggaman = sentuhan sah (perintah tugas): tangan/jari vs joran,
# senar, sandal yang dipegang, keranjang, gabus disaring dari temuan,
# tetapi jumlah mentah tetap dilaporkan apa adanya.
_BAGIAN_TANGAN = ("tangan", "telapak", "jari", "jempol", "pergelangan")
_PROPERTI_GENGGAM = ("joran", "senar", "sandal", "keranjang", "gabus",
                     "pelampung")


def saring_genGGaman(temuan):
    sisa, disaring = [], []
    for who, msg in temuan:
        rendah = msg.lower()
        if any(b in rendah for b in _BAGIAN_TANGAN) and \
                any(p in rendah for p in _PROPERTI_GENGGAM):
            disaring.append((who, msg))
        else:
            sisa.append((who, msg))
    return sisa, disaring


def audit_satu(kode):
    nama, fn = SHOTS[kode]
    reset()
    cast, duduk = fn()
    bpy.context.view_layer.update()
    if cast:
        mentah = AAT.audit_shot(
            karakter=[CAST[n].root.name for n in cast], kamera=cam,
            duduk={CAST[n].root.name for n in duduk}, label=nama)
    else:
        mentah = []
        print(f"AUDIT_ANTI_TEMBUS {nama} tanpa karakter di frame "
              f"(kamera bawah air) temuan=0", flush=True)
    sisa, disaring = saring_genGGaman(mentah)
    print(f"AUDIT_SHOT {nama} cast={cast} mentah={len(mentah)} "
          f"genggaman_sah={len(disaring)} temuan={len(sisa)}", flush=True)
    for who, msg in disaring:
        print(f"  GENGGAMAN_SAH {who}: {msg}", flush=True)
    for who, msg in sisa:
        print(f"  TEMUAN {who}: {msg}", flush=True)
    return nama, mentah, disaring, sisa


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    mode = argv[0] if argv else "audit"
    if mode == "audit":
        outdir = argv[1] if len(argv) > 1 else BASE
        os.makedirs(outdir, exist_ok=True)
        baris = []
        total = 0
        for kode in SHOTS:
            nama, mentah, disaring, sisa = audit_satu(kode)
            total += len(sisa)
            baris.append([nama, len(mentah), len(disaring), len(sisa),
                          "; ".join(f"{w}: {m}" for w, m in sisa)])
        with open(os.path.join(outdir, "audit-sei-rotan.csv"), "w",
                  newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["shot", "temuan_mentah", "genggaman_sah",
                        "temuan", "detail"])
            w.writerows(baris)
        print(f"AUDIT_TOTAL temuan={total} csv={outdir}/audit-sei-rotan.csv",
              flush=True)
    elif mode == "render":
        kode_list = argv[1].split(",") if len(argv) > 1 and argv[1] != "all" \
            else list(SHOTS)
        outdir = argv[2] if len(argv) > 2 else os.path.join(
            BASE, "stills-sei-rotan")
        samples = int(argv[3]) if len(argv) > 3 else 24
        skala = int(argv[4]) if len(argv) > 4 else 100
        os.makedirs(outdir, exist_ok=True)
        scene.cycles.samples = samples
        scene.render.resolution_percentage = skala
        for kode in kode_list:
            nama, mentah, disaring, sisa = audit_satu(kode)
            scene.render.filepath = os.path.join(outdir, nama + ".png")
            bpy.ops.render.render(write_still=True)
            print(f"RENDER_SELESAI {nama} samples={samples} skala={skala} "
                  f"temuan={len(sisa)} -> {scene.render.filepath}",
                  flush=True)
    else:
        raise RuntimeError(f"mode tidak dikenal: {mode}")


if __name__ == "__main__":
    main()
