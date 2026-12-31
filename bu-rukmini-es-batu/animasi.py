#!/usr/bin/env python3
"""Kenapa Bu Rukmini Malah Jual Es Batu Saat Hujan?
Slot 1 Jan 2027 11:30 WIB @qennanmusic, Desa Sei Rotan warung
(5,-6)+jalan depan, 17 baris naskah ChatGPT, ~48 shot vertikal
9:16 @24fps hard cut 2-3,5 dtk, kamera kata pemicu close-up
es/box/kantong/kulkas mati/ikan-ayam-sayur/warung minuman/
hujan-genangan.
Karakter SEMUA preset Tokoh 3D kita (karakter_tokoh.py =
karakter_v2 kursi plastik + hijab khimar/rok): mulut lubang+
lidah tanpa gigi, mata bawah tepi hijab/poni, tangan tidak
tembus kepala, Rukmini hijab ungu+celemek persegi, tetangga
hijab biru muda (tidak kembar), pendukung 4 warga beda pakaian
berimprovisasi bekerja (angkut kantong es, payung, pedagang
ikan/ayam, warung minuman).
Aset Claude runtime: kode-claude/box_es_warung.buat_box_es +
hujan_adaptasi.buat_hujan (adaptasi hujan_desa ke scene desa:
genangan biru bening riak, tetes+percikan, payung warung,
tetesan awning; file asli tidak diubah).
SEMUA paten: 5 istilah (bahan karakter/prop + material Claude:
Procedural Noise/Bump/Roughness/AO/Directional Shadow matahari
sudut kecil) + Coating es/kulkas kinclong (kain/hijab/kulit
kusam) + Lighting 3 titik (matahari mendung key + fill area +
rim area) + Emissive Bloom lampu warung (compositor glare) +
palette Standard; 6 perintah adegan (0 kotak polos: set
dressing nyata, 1 ukuran nyata, 2 toon outline ~3px solidify
karakter/prop utama + bayangan, 3 practical light lampu
warung, 4 planar reflection genangan/jalan basah Cycles fisik,
5 volumetric tipis kabut hujan, 6 efek penutup zoom-out +
lampu menyala lagi); reaction beat + camera shake ringan +
shot variation; gerak fleksibel lebay cekatan pose-to-pose
0,45 dtk anticipation/overshoot; 10 hukum; kaki menapak paten
z tanah (tapak karakter), tiang listrik utuh pangkal-kabel
atau keluar frame (sembunyi per shot), objek tidak bergeser
sendiri, dialog berhadapan mata lawan kedip tidak serempak.
Mode (pola Darman):
  blender -b slim_desa_rukmini.blend --python animasi.py -- render START END OUTDIR [samples] [lebar]
  blender -b slim_desa_rukmini.blend --python animasi.py -- qa OUTDIR SAMPLES LEBAR FRAME...
  blender -b slim_desa_rukmini.blend --python animasi.py -- audit
  blender -b slim_desa_rukmini.blend --python animasi.py -- total
Timeline dummy bobot per baris bila voice/timeline.json belum
ada; bila ada (chunks start_frame) + voice/lipsync.json
envelope dipakai. VO/render penuh/jadwal BUKAN di script ini.
Still SAJA InstaBox bold-brook-7336 akun utama.
"""
import json, math, os, random, sys
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

BASE = os.path.dirname(os.path.abspath(__file__))
for _p in (BASE, os.path.join(BASE, "kode-claude"),
           "~/workspace/audit-anti-tembus", "/data/home/audit-anti-tembus"):
    sys.path.insert(0, os.path.expanduser(_p))
import karakter_tokoh as KT
import box_es_warung as BES
import hujan_adaptasi as HJ
try:
    import audit_anti_tembus as AAT
except Exception as _e:
    AAT = None
    print("AUDIT_MODUL_GAGAL", _e, flush=True)

FPS = 24
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.04
scene.cycles.max_bounces = 3
scene.cycles.use_denoising = True
scene.cycles.use_light_tree = False
scene.render.use_persistent_data = True
scene.view_settings.view_transform = 'Standard'
scene.render.fps = FPS
scene.render.resolution_x = 720
scene.render.resolution_y = 1280
KT.bloom(scene)  # Emissive Bloom lampu warung
# toon outline ~3px perintah adegan 2: Freestyle silhouette
scene.render.use_freestyle = True
_vl = bpy.context.view_layer; _vl.use_freestyle = True
_fs = _vl.freestyle_settings; _fs.mode = 'SCRIPT'
try:
    _ls = _fs.linesets.active or _fs.linesets.new('outline')
    _ls.select_silhouette = True; _ls.select_border = True
    _ls.select_crease = False; _ls.select_edge_mark = False
    _ls.linestyle.color = (0.02, 0.02, 0.02)
    _ls.linestyle.thickness = 2.4
except Exception as _e:
    print('FREESTYLE_GAGAL', _e)

def _ss(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def _halus5(x):
    x = max(0.0, min(1.0, x)); return x * x * x * (x * (x * 6 - 15) + 10)
def _lerp(a, b, k): return a + (b - a) * k
def _fase(nama):
    return (sum(ord(c) * (i + 3) for i, c in enumerate(nama)) % 97) / 97.0

# ---------- langit mendung hujan + lighting 3 titik ----------
w = bpy.data.worlds.new("RukminiMendung"); scene.world = w
w.use_nodes = True
nt = w.node_tree; nt.nodes.clear()
geo = nt.nodes.new('ShaderNodeNewGeometry')
sep = nt.nodes.new('ShaderNodeSeparateXYZ')
nt.links.new(geo.outputs['Incoming'], sep.inputs[0])
ramp = nt.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position = 0.42
ramp.color_ramp.elements[0].color = (0.72, 0.76, 0.82, 1)
ramp.color_ramp.elements[1].position = 0.78
ramp.color_ramp.elements[1].color = (0.30, 0.42, 0.62, 1)
mid = ramp.color_ramp.elements.new(0.60); mid.color = (0.52, 0.62, 0.78, 1)
mz = nt.nodes.new('ShaderNodeMath'); mz.operation = 'MULTIPLY_ADD'
mz.inputs[1].default_value = -0.5; mz.inputs[2].default_value = 0.5
nt.links.new(sep.outputs['Z'], mz.inputs[0])
nt.links.new(mz.outputs[0], ramp.inputs[0])
bg = nt.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = 1.25
nt.links.new(ramp.outputs[0], bg.inputs[0])
out = nt.nodes.new('ShaderNodeOutputWorld')
nt.links.new(bg.outputs[0], out.inputs[0])
# volumetric tipis kabut hujan (perintah adegan 5)
vol = nt.nodes.new('ShaderNodeVolumePrincipled')
vol.inputs['Density'].default_value = 0.0012
vol.inputs['Color'].default_value = (0.75, 0.82, 0.92, 1)
# volume dunia dilepas: langit hitam; volumetric light = bloom lampu

SUN = None
for o in bpy.data.objects:
    if o.type == 'LIGHT' and o.data.type == 'SUN':
        SUN = o
if SUN is None:
    SUN = bpy.data.objects.new("RUK_Matahari",
                               bpy.data.lights.new("RUK_Matahari", 'SUN'))
    scene.collection.objects.link(SUN)
SUN.hide_render = False
SUN.data.energy = 4.2; SUN.data.color = (0.92, 0.95, 1.0)
SUN.data.angle = math.radians(2.5)  # Directional Shadow tegas
SUN.rotation_euler = Vector((-0.45, 0.35, -0.82)).normalized(
    ).to_track_quat("-Z", "Y").to_euler()
def _lampu_area(nama, pos, target, energi, warna, ukuran):
    la = bpy.data.lights.new(nama, 'AREA')
    la.energy, la.color, la.size = energi, warna, ukuran
    ob = bpy.data.objects.new(nama, la)
    scene.collection.objects.link(ob); ob.location = pos
    ob.rotation_euler = (Vector(target) - Vector(pos)
                         ).to_track_quat('-Z', 'Y').to_euler()
    return ob
_lampu_area("RUK_Fill", (13.5, -12, 3.2), (9, -7, 0.9), 90,
            (0.70, 0.80, 1.0), 3.0)
_lampu_area("RUK_Rim", (13.0, -2.5, 3.6), (9, -7, 1.0), 170,
            (0.80, 0.88, 1.0), 1.6)
# practical light lampu warung (emissive + point, kedip saat padam)
_m_lampu = KT.bahan((1.0, 0.72, 0.30), 0.4, bump=0, emisi=2.6, ao=False)
LAMPU_BOLA = KT.bola("RUK_lampu_warung", (0.09, 0.09, 0.11), _m_lampu,
                     None, (9.25, -5.85, 2.05))
KT.garis("RUK_tiang_lampu", [(9.25, -5.85, 0.0), (9.25, -5.85, 2.0)],
         0.035, KAYU_TUA if 'KAYU_TUA' in dir() else
         KT.bahan((0.32, 0.19, 0.09), 0.85, 18, 0.35))
LAMPU = bpy.data.objects.new("RUK_LampuWarung",
                             bpy.data.lights.new("RUK_LampuWarung", 'POINT'))
scene.collection.objects.link(LAMPU)
LAMPU.location = (9.25, -6.05, 1.98)
LAMPU.data.energy = 26; LAMPU.data.color = (1.0, 0.72, 0.38)
LAMPU.data.shadow_soft_size = 0.25

cam = bpy.data.objects.get("Kamera_AM") or bpy.data.objects.new(
    "Kamera_AM", bpy.data.cameras.new("Kamera_AM"))
if cam.name not in scene.collection.objects:
    scene.collection.objects.link(cam)
scene.camera = cam; cam.data.clip_end = 400; cam.data.clip_start = 0.02
cam.data.sensor_fit = 'AUTO'

# ---------- sembunyikan aset cerita lain / jauh / AM lama ----------
for o in bpy.data.objects:
    if o.name.startswith("AM_"):
        o.hide_render = True
    if "kunang" in o.name.lower():
        o.hide_render = True
    if o.name.split('.')[0] == "gigi":
        o.hide_render = True
for c in bpy.data.collections:
    if c.name.startswith("Aset_") and c.name not in (
            "Aset_Listrik_Desa", "Aset_Ramai_Desa"):
        for o in c.objects:
            o.hide_render = True

# ---------- karakter preset Tokoh 3D ----------
CAST_CFG = {
 "rukmini": (dict(nama="rukmini", kulit=(0.95, 0.72, 0.54),
     rambut="botak", warna_kaos=(0.05, 0.55, 0.55),
     celana=(0.35, 0.20, 0.10), sepatu=(0.45, 0.15, 0.35),
     gemuk=1.08, tinggi=0.98),
     ((0.48, 0.08, 0.52), (0.42, 0.24, 0.10), (0.96, 0.88, 0.70),
      (0.96, 0.94, 0.88))),
 "tetangga": (dict(nama="tetangga", kulit=(0.88, 0.62, 0.44),
     rambut="botak", warna_kaos=(0.92, 0.45, 0.62),
     celana=(0.10, 0.35, 0.18), sepatu=(0.15, 0.15, 0.45),
     gemuk=0.94, tinggi=1.02),
     ((0.35, 0.68, 0.95), (0.08, 0.42, 0.22), (0.98, 0.82, 0.25),
      None)),
 "ikan": (dict(nama="ikan", kulit=(0.82, 0.56, 0.38),
     rambut="pendek", pakaian="kemeja_hijau",
     celana=(0.30, 0.20, 0.12), sepatu=(0.12, 0.10, 0.08),
     gemuk=1.0, tinggi=1.04), None),
 "ayam": (dict(nama="ayam", kulit=(0.92, 0.68, 0.50),
     rambut="botak", warna_kaos=(0.95, 0.50, 0.10),
     celana=(0.12, 0.20, 0.55), sepatu=(0.55, 0.12, 0.12),
     gemuk=1.02, tinggi=0.96),
     ((0.10, 0.55, 0.25), (0.14, 0.24, 0.62), (0.95, 0.95, 0.92),
      None)),
 "minuman": (dict(nama="minuman", kulit=(0.86, 0.60, 0.42),
     rambut="belah", penutup="topi_gelap",
     warna_kaos=(0.95, 0.62, 0.08), celana=(0.14, 0.14, 0.16),
     sepatu=(0.10, 0.30, 0.55), gemuk=0.92, tinggi=1.0), None),
 "warga": (dict(nama="warga", kulit=(0.90, 0.66, 0.48),
     rambut="botak", warna_kaos=(0.78, 0.14, 0.16),
     celana=(0.16, 0.14, 0.18), sepatu=(0.30, 0.18, 0.10),
     gemuk=0.98, tinggi=0.99),
     ((0.94, 0.88, 0.74), (0.18, 0.16, 0.20), (0.92, 0.90, 0.86),
      None)),
}
KAR = {}
for _n, (_cfg, _hijab) in CAST_CFG.items():
    _k = KT.buat_karakter(_cfg)
    if _hijab:
        KT.pakai_hijab_rok(_k, *_hijab)
    for _s in (-1, 1):
        _k.alis[_s].name = _cfg['nama'] + "_alis_teks"
    KAR[_n] = _k
print("CAST_TOKOH", sorted(KAR), flush=True)

# ---------- props set dressing nyata ----------
def _mat_alpha(nama, rgb, alpha, rough=0.15, coat=0.0):
    m = bpy.data.materials.new(nama); m.use_nodes = True
    bs = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'][0]
    bs.inputs["Base Color"].default_value = (*KT.linear(rgb)[:3], 1)
    bs.inputs["Roughness"].default_value = rough
    bs.inputs["Alpha"].default_value = alpha
    if coat and "Coat Weight" in bs.inputs:
        bs.inputs["Coat Weight"].default_value = coat
        bs.inputs["Coat Roughness"].default_value = 0.05
    m.surface_render_method = 'DITHERED'
    return m
KAYU = KT.bahan((0.45, 0.28, 0.14), 0.8, 18, 0.35)
KAYU_TUA = KT.bahan((0.32, 0.19, 0.09), 0.85, 18, 0.35)
ES_MAT = _mat_alpha("RUK_es_batu", (0.82, 0.93, 1.0), 0.92, 0.08, 1.0)
PLASTIK = _mat_alpha("RUK_plastik_es", (0.88, 0.95, 1.0), 0.20, 0.12, 0.8)
def meja(nama, x, y, lebar=1.5, dalam=0.7, tinggi=0.58):
    r = bpy.data.objects.new(nama, None)
    scene.collection.objects.link(r); r.location = (x, y, 0)
    KT._kotak(nama + "_atas", (lebar, dalam, 0.06), KAYU, r,
              (0, 0, tinggi - 0.03))
    for sx in (-1, 1):
        for sy in (-1, 1):
            KT._kotak(nama + "_kaki", (0.07, 0.07, tinggi - 0.06),
                      KAYU_TUA, r, (sx * (lebar/2 - 0.08),
                                     sy * (dalam/2 - 0.08),
                                     (tinggi - 0.06) / 2))
    return r
MEJA_BOX = meja("RUK_meja_box", 9.25, -6.62, 1.6, 0.75, 0.58)
MEJA_IKAN = meja("RUK_meja_ikan", 11.45, -6.85, 1.7, 0.8, 0.62)
MEJA_AYAM = meja("RUK_meja_ayam", 6.55, -7.05, 1.6, 0.8, 0.62)
# box es Claude di meja (tutup buka/tutup per mode shot)
BOX_ES = BES.buat_box_es(lokasi=(9.25, -6.62, 0.58), skala=1.18)
BOX_ES.rotation_euler.z = math.radians(-8)
BOX_ES["buka_tutup"] = 1.0
# kantong es: besar (diangkut) + kecil berderet (pecahan jualan)
def kantong_es(nama, skala=1.0):
    r = bpy.data.objects.new(nama, None)
    scene.collection.objects.link(r)
    KT.bola(nama + "_plastik", (0.23, 0.18, 0.22), PLASTIK, r,
            (0, 0, 0.21))
    rng = random.Random(hash(nama) % 999)
    for i in range(9):
        KT._kotak(nama + f"_es{i}", (0.11, 0.09, 0.10), ES_MAT, r,
                  (rng.uniform(-0.09, 0.09), rng.uniform(-0.06, 0.06),
                   0.10 + 0.09 * (i // 3)),
                  (rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4),
                   rng.uniform(0, 3)))
    KT.lathe(nama + "_ikat", [(0.40, 0.075, 0.06), (0.46, 0.045, 0.038),
                              (0.50, 0.07, 0.055)],
             PLASTIK, r, tutup=False, tebal=0.006)
    KT.lathe(nama + "_tali", [(0.435, 0.052, 0.044), (0.465, 0.050, 0.042)],
             KT.bahan((0.85, 0.15, 0.15), 0.6, 60, 0.1), r,
             tutup=False, tebal=0.005)
    r.scale = (skala, skala, skala)
    return r
KANTONG_BESAR = kantong_es("RUK_kantong_besar", 1.25)
KANTONG_KECIL = [kantong_es(f"RUK_kantong_kecil{i}", 0.55)
                 for i in range(5)]
for i, kk in enumerate(KANTONG_KECIL):
    kk.location = (8.70 + i * 0.30, -6.82, 0.58)
# kulkas mati: badan + pintu ajar + isi ikan/ayam/sayur + lampu mati
def kulkas(nama, x, y, yaw=0, skala=1.0):
    r = bpy.data.objects.new(nama, None)
    scene.collection.objects.link(r)
    r.location = (x, y, 0); r.rotation_euler.z = math.radians(yaw)
    r.scale = (skala, skala, skala)
    badan = KT.bahan((0.88, 0.90, 0.92), 0.28, 60, 0.06)
    # coating kinclong kulkas basah hujan
    _bs = [n for n in badan.node_tree.nodes
           if n.type == 'BSDF_PRINCIPLED'][0]
    if "Coat Weight" in _bs.inputs:
        _bs.inputs["Coat Weight"].default_value = 0.7
        _bs.inputs["Coat Roughness"].default_value = 0.06
    KT._kotak(nama + "_badan", (0.72, 0.62, 1.55), badan, r,
              (0, 0, 0.80))
    gelap = KT.bahan((0.16, 0.20, 0.24), 0.9, 40, 0.1)
    KT._kotak(nama + "_rongga", (0.60, 0.05, 1.38), gelap, r,
              (0, -0.30, 0.82))
    for i, z in enumerate((0.42, 0.82, 1.20)):
        KT._kotak(nama + f"_rak{i}", (0.56, 0.34, 0.03),
                  KT.bahan((0.75, 0.82, 0.88), 0.4, 60, 0.05), r,
                  (0, -0.16, z))
    pintu = bpy.data.objects.new(nama + "_pintu_pivot", None)
    scene.collection.objects.link(pintu)
    pintu.parent = r; pintu.location = (-0.36, -0.31, 0)
    pintu.rotation_euler.z = math.radians(-78)  # ajar lebar, isi terlihat
    KT._kotak(nama + "_pintu", (0.72, 0.06, 1.50), badan, pintu,
              (0.36, -0.03, 0.80))
    KT._kotak(nama + "_gagang", (0.05, 0.05, 0.55),
              KT.bahan((0.55, 0.58, 0.62), 0.3, 80, 0.05), pintu,
              (0.66, -0.09, 0.95))
    # lampu kulkas (mati/kedip per chunk)
    m_lk = KT.bahan((1.0, 0.95, 0.80), 0.4, bump=0, emisi=0.0, ao=False)
    KT.bola(nama + "_lampu", (0.05, 0.03, 0.04), m_lk, r,
            (0.22, -0.30, 1.42))
    return r, m_lk
KULKAS, KULKAS_LAMPU_MAT = kulkas("RUK_kulkas_mati", 7.72, -6.18, 10)
KULKAS_MINUMAN, _ = kulkas("RUK_kulkas_minuman", 13.50, -6.30, -12, 0.82)
# ikan / ayam / sayur (bentuk nyata sederhana, set dressing)
def ikan(nama, parent, loc, yaw=0, skala=1.0):
    r = bpy.data.objects.new(nama, None)
    scene.collection.objects.link(r); r.parent = parent
    r.location = loc; r.rotation_euler.z = math.radians(yaw)
    r.scale = (skala, skala, skala)
    perak = KT.bahan((0.72, 0.80, 0.88), 0.22, 70, 0.08)
    _bs = [n for n in perak.node_tree.nodes
           if n.type == 'BSDF_PRINCIPLED'][0]
    if "Coat Weight" in _bs.inputs:
        _bs.inputs["Coat Weight"].default_value = 0.9
    KT.bola(nama + "_badan", (0.30, 0.075, 0.10), perak, r, (0, 0, 0.09))
    KT.bola(nama + "_ekor", (0.11, 0.02, 0.13), perak, r,
            (-0.36, 0, 0.10), (0, math.radians(18), 0))
    KT.bola(nama + "_mata", (0.028, 0.02, 0.028),
            KT.bahan((0.02, 0.02, 0.02), 0.2, bump=0, ao=False), r,
            (0.22, -0.065, 0.13))
    return r
def ayam(nama, parent, loc, yaw=0, skala=1.0):
    r = bpy.data.objects.new(nama, None)
    scene.collection.objects.link(r); r.parent = parent
    r.location = loc; r.rotation_euler.z = math.radians(yaw)
    r.scale = (skala, skala, skala)
    kulit_ayam = KT.bahan((0.96, 0.78, 0.52), 0.55, 70, 0.12)
    KT.bola(nama + "_badan", (0.20, 0.15, 0.16), kulit_ayam, r,
            (0, 0, 0.16))
    for s in (-1, 1):
        KT.bola(nama + "_paha", (0.09, 0.08, 0.14), kulit_ayam, r,
                (s * 0.16, -0.05, 0.20), (0, s * math.radians(35), 0))
        KT.kapsul(nama + "_kaki", 0.025, 0.02, 0.16,
                  KT.bahan((0.92, 0.62, 0.25), 0.6, 70, 0.1), r,
                  (s * 0.22, -0.05, 0.30), (0, s * math.radians(50), 0))
    return r
def sayur(nama, parent, loc, warna=(0.16, 0.62, 0.20)):
    r = bpy.data.objects.new(nama, None)
    scene.collection.objects.link(r); r.parent = parent
    r.location = loc
    hijau = KT.bahan(warna, 0.75, 45, 0.3)
    rng = random.Random(hash(nama) % 999)
    for i in range(7):
        KT.bola(nama + f"_daun{i}", (0.10, 0.05, 0.16), hijau, r,
                (rng.uniform(-0.08, 0.08), rng.uniform(-0.05, 0.05),
                 0.14), (rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5),
                        rng.uniform(0, 3)))
    return r
# isi kulkas + meja ikan/ayam
ikan("RUK_ikan_kulkas", KULKAS, (0, -0.36, 0.86), 8, 0.8)
ayam("RUK_ayam_kulkas", KULKAS, (-0.08, -0.34, 0.44), -15, 0.85)
sayur("RUK_sayur_kulkas", KULKAS, (0.16, -0.34, 1.22))
KT._kotak("RUK_nampan_ikan", (1.45, 0.62, 0.07),
          KT.bahan((0.25, 0.45, 0.75), 0.45, 60, 0.1), MEJA_IKAN,
          (0, 0, 0.66))
for i in range(4):
    ikan(f"RUK_ikan_meja{i}", MEJA_IKAN,
         (-0.48 + (i % 2) * 0.85, -0.14 + (i // 2) * 0.30, 0.70),
         (-8, 12, 5, -14)[i], 0.95)
KT.bola("RUK_es_serut_ikan", (0.55, 0.28, 0.10), ES_MAT, MEJA_IKAN,
        (0.1, 0, 0.68))
KT._kotak("RUK_nampan_ayam", (1.4, 0.62, 0.07),
          KT.bahan((0.80, 0.30, 0.12), 0.5, 60, 0.1), MEJA_AYAM,
          (0, 0, 0.66))
ayam("RUK_ayam_meja0", MEJA_AYAM, (-0.38, -0.05, 0.70), 20)
ayam("RUK_ayam_meja1", MEJA_AYAM, (0.28, 0.10, 0.70), -30, 0.9)
sayur("RUK_sayur_meja", MEJA_AYAM, (0.55, -0.18, 0.70),
      (0.45, 0.78, 0.22))
# gerobak warung minuman: botol warna + gelas + sedotan
GEROBAK = meja("RUK_gerobak_minuman", 12.55, -7.45, 1.5, 0.7, 0.78)
for i, wrn in enumerate(((0.85, 0.15, 0.15), (0.98, 0.55, 0.08),
                         (0.15, 0.65, 0.25), (0.15, 0.40, 0.90),
                         (0.85, 0.30, 0.65))):
    bx = -0.55 + i * 0.27
    KT.lathe(f"RUK_botol_minuman{i}",
             [(0.0, 0.055, 0.055), (0.20, 0.058, 0.058),
              (0.27, 0.025, 0.025), (0.33, 0.025, 0.025)],
             _mat_alpha(f"RUK_minuman{i}", wrn, 0.75, 0.08, 0.9),
             GEROBAK, loc=(bx, 0.12, 0.78))
    KT.lathe(f"RUK_gelas{i}",
             [(0.0, 0.045, 0.045), (0.13, 0.058, 0.058)],
             _mat_alpha(f"RUK_gelas_mat{i}", wrn, 0.55, 0.08, 0.9),
             GEROBAK, loc=(bx, -0.18, 0.78), tutup=False, tebal=0.004)
    KT.garis(f"RUK_sedotan{i}", [(bx, -0.18, 0.86),
                                 (bx + 0.05, -0.20, 1.02)], 0.008,
             KT.bahan(wrn, 0.5, 60, 0.05), GEROBAK)
# payung tangan warga (kanopi + gagang, mengikuti tangan)
PAYUNG_TANGAN = bpy.data.objects.new("RUK_payung_tangan", None)
scene.collection.objects.link(PAYUNG_TANGAN)
KT.lathe("RUK_payung_tangan_kanopi",
         [(0.52, 0.62, 0.62), (0.62, 0.45, 0.45), (0.74, 0.16, 0.16),
          (0.80, 0.02, 0.02)],
         KT.bahan((0.85, 0.16, 0.20), 0.55, 40, 0.15),
         PAYUNG_TANGAN, tutup=False, tebal=0.008)
KT.garis("RUK_payung_tangan_gagang", [(0, 0, -0.25), (0, 0, 0.82)],
         0.016, KT.bahan((0.25, 0.25, 0.28), 0.35, 80, 0.05),
         PAYUNG_TANGAN)
# hujan Claude adaptasi: genangan/payung warung/tetes di scene desa
HJ.buat_hujan(area=(9.0, 7.0), intensitas=1.15, frame=1,
              pusat=(9.0, -6.9, 0.0))
HJ.pasang_handler()

# ---------- tiang listrik utuh atau keluar frame (pola Darman) ----------
TIANG_GRUP = []
for _o in bpy.data.objects:
    if _o.type == 'EMPTY' and _o.name.startswith("tiang_listrik_"):
        _anak = list(_o.children_recursive)
        _top = 7.2
        for _c in _anak:
            if _c.type == 'MESH' and "batang" in _c.name:
                _top = max((_c.matrix_world @ Vector(_v)).z
                           for _v in _c.bound_box)
        TIANG_GRUP.append((_o.name, _anak,
                           (_o.location.x, _o.location.y, _top)))
_trafo = bpy.data.objects.get("trafo_listrik")
if _trafo:
    TIANG_GRUP.append(("trafo_listrik",
                       list(_trafo.children_recursive) +
                       [o for o in bpy.data.objects
                        if "trafo_listrik" in o.name
                        and o.type == 'MESH'],
                       (3.23, -2.0, 6.43)))
KABEL_KURVA = [o for o in bpy.data.objects
               if o.type == 'CURVE' and o.name.startswith("kabel_")]
for _o in bpy.data.objects:
    if _o.name.startswith(("meter_listrik", "isolator_dinding",
                           "kabel_turun", "pipa_sambungan")):
        _o.hide_render = True
print("TIANG_GRUP", [(n, round(x, 1), round(y, 1), round(t, 1))
                     for n, _a, (x, y, t) in TIANG_GRUP],
      "KABEL", len(KABEL_KURVA), flush=True)
def _sembunyi(o, val):
    if o.hide_render != val:
        o.hide_render = val
def kamera_anim(gerak, u, loc, target, lens, tg=0.0):
    e = 0.15 * u + 0.85 * _halus5(u)
    dpos, dtgt, dlens = gerak
    pos = Vector(loc) + Vector(dpos) * e
    tgt = Vector(target) + Vector(dtgt) * e
    # camera shake ringan paten (tangan manusia, bukan goyang liar)
    pos += Vector((0.006 * math.sin(tg * 2.1), 0.0,
                   0.005 * math.sin(tg * 2.7 + 1.3)))
    cam.location = pos
    cam.data.lens = lens + dlens * e
    cam.rotation_euler = (tgt - pos).to_track_quat('-Z', 'Y').to_euler()
    return pos, tgt
_TIANG_CACHE = {}
def _terapkan_tiang(nama_shot, loc, target, lens, gerak):
    if nama_shot not in _TIANG_CACHE:
        sembunyi = set()
        for u in (0.0, 0.5, 1.0):
            pos, tgt = kamera_anim(gerak, u, loc, target, lens)
            bpy.context.view_layer.update()
            arah = (tgt - pos).normalized()
            for nama_t, _anak, (tx, ty, top) in TIANG_GRUP:
                sudut = [Vector((tx - 0.85, ty, 0.0)),
                         Vector((tx + 0.85, ty, 0.0)),
                         Vector((tx - 0.85, ty, top)),
                         Vector((tx + 0.85, ty, top))]
                if all((p - pos).dot(arah) <= 0 for p in sudut):
                    continue
                ndc = [world_to_camera_view(scene, cam, p)
                       for p in sudut if (p - pos).dot(arah) > 0]
                masuk = (max(p.x for p in ndc) > -0.18 and
                         min(p.x for p in ndc) < 1.18 and
                         max(p.y for p in ndc) > -0.05 and
                         min(p.y for p in ndc) < 1.05)
                utuh = len(ndc) == 4 and all(
                    0.01 <= p.x <= 0.99 and 0.01 <= p.y <= 0.99
                    for p in ndc)
                if masuk and not utuh:
                    sembunyi.add(nama_t)
        if "tiang_listrik_utama_3" in sembunyi:
            sembunyi.add("trafo_listrik")
        _TIANG_CACHE[nama_shot] = sembunyi
    sembunyi = _TIANG_CACHE[nama_shot]
    for nama_t, anak, _xyz in TIANG_GRUP:
        for o in anak:
            _sembunyi(o, nama_t in sembunyi)
    for o in KABEL_KURVA:
        _sembunyi(o, bool(sembunyi))
    return sembunyi
_cast_terakhir = [None]
def hanya(cast):
    kunci = frozenset(cast)
    if kunci == _cast_terakhir[0]:
        return
    _cast_terakhir[0] = kunci
    for n, k in KAR.items():
        on = n in cast
        for x in [k.root] + list(k.root.children_recursive):
            if "rongga" in x.name:
                x.hide_render = True
                continue
            _sembunyi(x, not on)
        if not on:
            k.root.location = (60.0, 60.0, 0.0)

# ---------- pose fleksibel lebay cekatan ----------
def _pose(k, jenis):
    p = KT.pose_berdiri(k)
    H, w = k.torso_h, k.w
    def L(s, t, siku=None, jari='buka'):
        p['lengan'][s] = (t, siku or (s * 0.7, 0.7, 0), jari)
    if jenis == "diam":
        pass
    elif jenis == "dengar":
        for s in (-1, 1):
            L(s, (s * 0.10, -w * 1.05 - 0.10, H * 0.34), (s, 0.3, 0))
        p['pinggang'] = (4, 0, 0); p['kepala'] = (5, 0, 0)
    elif jenis == "bicara":
        L(-1, (-0.34, -0.30, H * 0.72)); L(1, (0.16, -0.38, H * 0.55))
        p['pinggang'] = (7, 0, -5); p['kepala'] = (2, 4, 0)
    elif jenis == "bicara2":
        L(-1, (-0.16, -0.38, H * 0.55)); L(1, (0.34, -0.30, H * 0.72))
        p['pinggang'] = (7, 0, 5); p['kepala'] = (2, -4, 0)
    elif jenis == "heran":
        for s in (-1, 1):
            L(s, (s * 0.50, -0.14, H * 0.95), (s, 0.2, -0.4))
        p['pinggang'] = (-5, 0, 0); p['kepala'] = (-4, 8, 0)
    elif jenis == "kaget":
        q = KT.pose_tangan_ke_kepala(k)  # tangan di luar permukaan
        q['pinggang'] = (-10, 0, 0)
        return q
    elif jenis == "tertawa":
        return KT.pose_tertawa(k, 34)
    elif jenis == "tertawa2":
        return KT.pose_tertawa(k, 20)
    elif jenis == "tunjuk":
        return KT.pose_menunjuk(k, s=1, samping=0.35)
    elif jenis == "tunjuk_box":
        L(1, (0.20, -0.42, H * 0.30), (0.4, 0.4, -0.6), 'tunjuk')
        L(-1, (-0.30, -0.18, H * 0.45))
        p['pinggang'] = (14, 0, -6); p['kepala'] = (12, 0, 0)
    elif jenis == "angkut":
        for s in (-1, 1):
            L(s, (s * 0.17, -0.40, H * 0.52), (s * 0.8, 0.5, 0), 'kepal')
        p['pinggang'] = (10, 0, 0); p['kepala'] = (6, 0, 0)
        p['kaki'] = {s: (10, 20, 0) for s in (-1, 1)}
    elif jenis == "ambil_es":
        for s in (-1, 1):
            L(s, (s * 0.20, -0.44, H * 0.18), (s * 0.6, 0.6, 0), 'kepal')
        p['pinggang'] = (26, 0, 0); p['kepala'] = (14, 0, 0)
        p['kaki'] = {s: (16, 34, 0) for s in (-1, 1)}
    elif jenis == "serah_es":
        for s in (-1, 1):
            L(s, (s * 0.18, -0.46, H * 0.78), (s * 0.5, 0.4, 0), 'kepal')
        p['pinggang'] = (12, 0, 0); p['kepala'] = (4, 0, 0)
    elif jenis == "payung":
        L(1, (0.24, -0.30, H * 1.05), (0.8, 0.3, 0), 'kepal')
        L(-1, (-0.34, -0.16, H * 0.55))
        p['pinggang'] = (3, 0, 4); p['kepala'] = (-6, 0, 0)
    elif jenis == "kerja":
        L(-1, (-0.24, -0.42, H * 0.28), (-0.5, 0.6, 0))
        L(1, (0.28, -0.40, H * 0.42), (0.5, 0.6, 0))
        p['pinggang'] = (20, 0, -4); p['kepala'] = (16, 0, 0)
    elif jenis == "kerja2":
        L(-1, (-0.28, -0.40, H * 0.42), (-0.5, 0.6, 0))
        L(1, (0.24, -0.42, H * 0.28), (0.5, 0.6, 0))
        p['pinggang'] = (20, 0, 4); p['kepala'] = (16, 0, 0)
    elif jenis == "tuang":
        L(1, (0.30, -0.36, H * 0.95), (0.6, 0.4, 0), 'kepal')
        L(-1, (-0.20, -0.40, H * 0.40), (-0.5, 0.6, 0), 'kepal')
        p['pinggang'] = (12, 0, -6); p['kepala'] = (10, 0, 0)
    elif jenis == "tepuk":
        for s in (-1, 1):
            L(s, (s * 0.09, -0.42, H * 0.85), (s * 0.7, 0.3, 0))
        p['pinggang'] = (6, 0, 0); p['kepala'] = (-4, 0, 0)
    elif jenis == "tepuk2":
        for s in (-1, 1):
            L(s, (s * 0.26, -0.36, H * 0.80), (s * 0.7, 0.3, 0))
        p['pinggang'] = (3, 0, 0); p['kepala'] = (-2, 0, 0)
    elif jenis == "lambai":
        L(1, (0.42, -0.12, H * 1.55), (1, 0, -0.5))
        L(-1, (-0.32, -0.14, H * 0.45))
        p['pinggang'] = (-3, 0, 6); p['kepala'] = (-5, -6, 0)
    elif jenis == "semangat":
        for s in (-1, 1):
            L(s, (s * 0.40, -0.14, H * 1.50), (s, 0, -0.5))
        p['pinggang'] = (-8, 0, 0); p['kepala'] = (-12, 0, 0)
        p['kaki'] = {s: (8, 16, 0) for s in (-1, 1)}
    elif jenis == "menggigil":
        for s in (-1, 1):
            L(s, (-s * 0.20, -w * 0.95 - 0.08, H * 0.72), (s, 0.4, 0))
        p['pinggang'] = (14, 0, 0); p['kepala'] = (12, 6, 0)
        p['kaki'] = {s: (8, 18, 0) for s in (-1, 1)}
    elif jenis == "hitung":
        L(1, (0.22, -0.44, H * 0.38), (0.4, 0.5, -0.4), 'tunjuk')
        L(-1, (-0.14, -0.36, H * 0.62), (-0.6, 0.5, 0), 'kepal')
        p['pinggang'] = (16, 0, -5); p['kepala'] = (14, 0, 0)
    return p
# seq: (durasi segmen, jenis pose, ekspresi) reaction beat di awal
SEQ = {
 "diam": [(0.9, "diam", "senyum"), (0.85, "dengar", "senyum")],
 "dengar": [(0.9, "dengar", "senyum"), (0.85, "diam", "senyum")],
 "bicara": [(0.75, "bicara", "senyum"), (0.7, "bicara2", "senyum")],
 "bicara_heran": [(0.75, "heran", "kaget"), (0.7, "bicara", "kaget")],
 "heran": [(0.7, "heran", "kaget"), (0.65, "kaget", "kaget")],
 "kaget": [(0.4, "diam", "senyum"), (0.8, "kaget", "kaget"),
           (0.7, "heran", "kaget")],
 "tertawa": [(0.65, "tertawa", "tertawa"), (0.55, "tertawa2", "tertawa")],
 "tunjuk": [(0.85, "tunjuk", "senyum"), (0.75, "bicara", "senyum")],
 "tunjuk_box": [(0.85, "tunjuk_box", "senyum"), (0.75, "bicara", "senyum")],
 "angkut": [(0.8, "angkut", "senyum"), (0.75, "angkut", "senyum")],
 "ambil_es": [(0.7, "ambil_es", "senyum"), (0.65, "angkut", "senyum")],
 "serah_es": [(0.85, "serah_es", "senyum"), (0.75, "bicara", "senyum")],
 "payung": [(0.9, "payung", "senyum"), (0.85, "payung", "kaget")],
 "kerja": [(0.6, "kerja", "senyum"), (0.55, "kerja2", "senyum")],
 "tuang": [(0.7, "tuang", "senyum"), (0.65, "kerja", "senyum")],
 "tepuk": [(0.5, "tepuk", "tertawa"), (0.45, "tepuk2", "tertawa")],
 "lambai": [(0.7, "lambai", "senyum"), (0.6, "bicara", "senyum")],
 "semangat": [(0.75, "semangat", "tertawa"), (0.65, "tepuk", "tertawa")],
 "menggigil": [(0.55, "menggigil", "kaget"), (0.5, "menggigil", "kaget")],
 "hitung": [(0.75, "hitung", "senyum"), (0.7, "tunjuk_box", "senyum")],
 "jalan_angkut": [(0.8, "angkut", "senyum")],
 "jalan_payung": [(0.8, "payung", "senyum")],
 "jalan": [(0.8, "diam", "senyum")],
}
def _campur_pose(a, b, k):
    hasil = {}
    for kunci in a:
        va, vb = a[kunci], b[kunci]
        if kunci == 'lengan':
            hasil[kunci] = {}
            for s in va:
                ta, aa, ja = va[s]; tb, ab, jb = vb[s]
                hasil[kunci][s] = (
                    tuple(_lerp(ta[i], tb[i], k) for i in range(3)),
                    tuple(_lerp(aa[i], ab[i], k) for i in range(3)),
                    jb if k > 0.5 else ja)
        elif kunci == 'kaki':
            hasil[kunci] = {s: tuple(_lerp(va[s][i], vb[s][i], k)
                                     for i in range(3)) for s in va}
        elif isinstance(va, tuple):
            hasil[kunci] = tuple(_lerp(va[i], vb[i], k)
                                 for i in range(len(va)))
        else:
            hasil[kunci] = vb if k > 0.5 else va
    return hasil
def _pose_seq(k, seq_nama, t):
    seq = SEQ[seq_nama]
    total = sum(d for d, _, _ in seq)
    tt = t % total
    acc = 0.0
    for i, (d, jenis, expr) in enumerate(seq):
        if tt < acc + d or i == len(seq) - 1:
            sisa = acc + d - tt
            jenis2, expr2 = seq[(i + 1) % len(seq)][1:]
            if sisa < 0.45 and len(seq) > 1:
                _u = 1.0 - sisa / 0.45
                if _u < 0.18:  # anticipation
                    kk = -0.10 * _halus5(_u / 0.18)
                else:          # overshoot easeOutBack lebay
                    _v = (_u - 0.18) / 0.82
                    kk = -0.10 + 1.10 * (1 + 2.2 * (_v - 1) ** 3
                                         + 1.2 * (_v - 1) ** 2)
                return (_campur_pose(_pose(k, jenis), _pose(k, jenis2), kk),
                        expr2 if kk > 0.5 else expr)
            return _pose(k, jenis), expr
        acc += d
    return _pose(k, seq[0][1]), seq[0][2]

# ---------- shot + staging ----------
SHOTS = []
def shot(nama, chunk, cast, loc, target, lens, gerak, bobot,
         utama, mode=None):
    SHOTS.append((nama, chunk, set(cast), loc, target, lens,
                  gerak, bobot, utama, mode or {}))
def M(box_buka=1.0, kantong="meja", payung=False, lampu="nyala"):
    return {"box_buka": box_buka, "kantong": kantong,
            "payung": payung, "lampu": lampu}
DORONG = ((0.20, 0.28, 0.03), (0.03, 0.05, 0.01), 3)
DORONG_CU = ((0.08, 0.14, 0.02), (0, 0.02, 0), 4)
GESER = ((0.55, 0.10, 0.05), (0.35, 0.05, 0), 2)
WIDE = ((13.0, -12.6, 2.25), (9.0, -6.95, 0.85), 28)
DIALOG = ((12.7, -11.9, 2.0), (9.2, -7.25, 0.95), 30)
CU_RUK = ((10.7, -10.3, 1.6), (8.62, -7.42, 1.15), 36)
CU_TET = ((12.2, -10.5, 1.6), (9.92, -7.42, 1.15), 36)
CU_BOX = ((10.45, -9.15, 1.55), (9.25, -6.62, 0.88), 40)
CU_KULKAS = ((9.05, -9.65, 1.45), (7.72, -6.22, 0.88), 38)
CU_IKAN = ((10.55, -9.7, 1.5), (11.45, -6.85, 0.78), 38)
CU_AYAM = ((8.70, -9.50, 1.55), (6.55, -7.05, 0.78), 38)
CU_MINUM = ((12.35, -10.1, 1.5), (12.58, -7.42, 0.92), 38)
CU_GENANG = ((11.0, -11.3, 1.4), (9.35, -8.60, 0.72), 42)
def SH(nama, chunk, cast, kam, gerak, bobot, utama, mode=None):
    shot(nama, chunk, cast, kam[0], kam[1], kam[2], gerak, bobot,
         utama, mode)
# 1 hook hujan deras, Rukmini angkut es
SH("01a_hook_hujan_angkut_wide", 1, {"rukmini", "tetangga", "warga", "ikan"},
   WIDE, DORONG, 2.7, "rukmini", M(kantong="tangan_rukmini", payung=True))
SH("01b_kantong_es_tangan_cu", 1, {"rukmini"}, CU_RUK, DORONG_CU, 2.0,
   "kantong", M(kantong="tangan_rukmini"))
SH("01c_genangan_hujan_cu", 1, {"warga"}, CU_GENANG, DORONG_CU, 1.9,
   "genangan", M(payung=True))
# 2 tetangga heran
SH("02a_dialog_heran", 2, {"tetangga", "rukmini"}, DIALOG, DORONG, 2.5,
   "tetangga", M(kantong="tangan_rukmini"))
SH("02b_tetangga_bicara_cu", 2, {"tetangga"}, CU_TET, DORONG_CU, 1.9,
   "tetangga")
SH("02c_rukmini_dengar_reaksi", 2, {"rukmini"}, CU_RUK, DORONG_CU, 1.6,
   "rukmini", M(kantong="tangan_rukmini"))
# 3 Rukmini: justru cepat habis
SH("03a_dialog_jawab", 3, {"rukmini", "tetangga"}, DIALOG, DORONG, 2.2,
   "rukmini")
SH("03b_rukmini_bicara_cu", 3, {"rukmini"}, CU_RUK, DORONG_CU, 1.7,
   "rukmini")
SH("03c_box_es_cu", 3, {"rukmini"}, CU_BOX, DORONG_CU, 1.8, "box")
# 4 narator melongo
SH("04a_tetangga_melongo_cu", 4, {"tetangga"}, CU_TET, DORONG_CU, 2.0,
   "tetangga")
SH("04b_warga_heran_kerja_wide", 4, {"tetangga", "ikan", "ayam", "warga"},
   WIDE, GESER, 2.4, "tetangga", M(payung=True))
SH("04c_hujan_genangan_cu", 4, set(), CU_GENANG, DORONG_CU, 1.7,
   "genangan")
# 5 tetangga: tahu kapan matahari keluar?
SH("05a_dialog_tunjuk_langit", 5, {"tetangga", "rukmini"}, DIALOG,
   DORONG, 2.2, "tetangga")
SH("05b_tetangga_tanya_cu", 5, {"tetangga"}, CU_TET, DORONG_CU, 1.7,
   "tetangga")
SH("05c_rukmini_senyum_reaksi", 5, {"rukmini"}, CU_RUK, DORONG_CU, 1.5,
   "rukmini")
# 6 Rukmini tertawa, lihat warung
SH("06a_dialog_tertawa", 6, {"rukmini", "tetangga"}, DIALOG, DORONG, 2.3,
   "rukmini")
SH("06b_rukmini_tertawa_cu", 6, {"rukmini"}, CU_RUK, DORONG_CU, 1.7,
   "rukmini")
SH("06c_tunjuk_warung_wide", 6, {"rukmini", "ikan", "ayam", "minuman"},
   WIDE, GESER, 2.2, "rukmini")
# 7 narator listrik padam
SH("07a_kulkas_mati_cu", 7, {"ayam"}, CU_KULKAS, DORONG_CU, 2.4,
   "kulkas", M(lampu="kedip"))
SH("07b_lampu_warung_padam_wide", 7, {"rukmini", "tetangga", "warga"},
   WIDE, DORONG, 2.4, "rukmini", M(lampu="padam", payung=True))
SH("07c_isi_kulkas_ikan_ayam_cu", 7, set(),
   ((9.25, -9.35, 1.4), (7.72, -6.20, 0.85), 42), DORONG_CU, 1.9,
   "kulkas", M(lampu="padam"))
# 8 Rukmini: kulkas mati, es penyelamat
SH("08a_rukmini_tunjuk_kulkas", 8, {"rukmini", "tetangga"},
   ((11.6, -11.7, 2.0), (8.4, -7.1, 0.95), 30), DORONG, 2.7,
   "rukmini", M(lampu="padam"))
SH("08b_kulkas_isi_cu", 8, set(), CU_KULKAS, DORONG_CU, 2.0, "kulkas",
   M(lampu="padam"))
SH("08c_rukmini_jelas_cu", 8, {"rukmini"}, CU_RUK, DORONG_CU, 1.9,
   "rukmini", M(lampu="kedip"))
# 9 tetangga: bukan buat minuman?
SH("09a_dialog_minuman", 9, {"tetangga", "rukmini"}, DIALOG, DORONG,
   2.0, "tetangga", M(lampu="padam"))
SH("09b_tetangga_tanya_cu", 9, {"tetangga"}, CU_TET, DORONG_CU, 1.6,
   "tetangga", M(lampu="padam"))
SH("09c_warung_minuman_cu", 9, {"minuman"}, CU_MINUM, DORONG_CU, 1.8,
   "minuman", M(lampu="padam"))
# 10 Rukmini: pedagang ikan/ayam butuh es
SH("10a_serah_es_pedagang_ikan", 10, {"rukmini", "ikan"},
   ((13.2, -11.9, 2.0), (10.45, -7.25, 0.95), 30), DORONG, 2.6,
   "rukmini", M(kantong="serah_ikan", lampu="padam"))
SH("10b_meja_ikan_es_cu", 10, {"ikan"}, CU_IKAN, DORONG_CU, 2.0, "ikan",
   M(lampu="padam"))
SH("10c_meja_ayam_sayur_cu", 10, {"ayam"}, CU_AYAM, DORONG_CU, 2.0,
   "ayam", M(lampu="padam"))
# 11 narator warung minuman ikut beli
SH("11a_minuman_beli_es", 11, {"rukmini", "minuman"},
   ((13.6, -12.1, 2.0), (11.1, -7.35, 0.95), 29), DORONG, 2.5, "minuman",
   M(kantong="serah_minuman", lampu="kedip"))
SH("11b_gelas_minuman_cu", 11, {"minuman"}, CU_MINUM, DORONG_CU, 1.9,
   "minuman", M(lampu="padam"))
SH("11c_ramai_warung_wide", 11, {"rukmini", "ikan", "ayam", "minuman",
   "warga"}, WIDE, GESER, 2.3, "rukmini",
   M(payung=True, lampu="padam"))
# 12 tetangga: kirain kolam renang
SH("12a_dialog_kolam_renang", 12, {"tetangga", "rukmini"}, DIALOG,
   DORONG, 2.5, "tetangga", M(kantong="tangan_rukmini"))
SH("12b_rukmini_bolak_balik", 12, {"rukmini", "warga"},
   ((13.4, -13.0, 2.4), (9.2, -7.15, 0.9), 27), GESER, 2.3, "rukmini",
   M(kantong="tangan_rukmini", payung=True))
SH("12c_tetangga_tertawa_cu", 12, {"tetangga"}, CU_TET, DORONG_CU, 1.8,
   "tetangga")
# 13 Rukmini modal Rp20rb -> Rp50rb
SH("13a_kantong_besar_hitung_cu", 13, {"rukmini"},
   ((10.35, -9.95, 1.5), (9.35, -7.10, 0.85), 38), DORONG_CU, 2.6,
   "kantong", M(kantong="meja"))
SH("13b_bungkus_kecil_deret_cu", 13, {"rukmini"}, CU_BOX, DORONG_CU,
   2.2, "box")
SH("13c_rukmini_modal_cu", 13, {"rukmini"}, CU_RUK, DORONG_CU, 2.0,
   "rukmini")
# 14 tetangga omzet
SH("14a_dialog_omzet", 14, {"tetangga", "rukmini"}, DIALOG, DORONG, 2.4,
   "tetangga")
SH("14b_tetangga_kagum_cu", 14, {"tetangga"}, CU_TET, DORONG_CU, 1.8,
   "tetangga")
SH("14c_box_hujan_wide", 14, {"rukmini", "tetangga", "warga"}, WIDE,
   DORONG, 2.0, "box", M(payung=True))
# 15 Rukmini: usaha jangan ikut dingin
SH("15a_dialog_semangat", 15, {"rukmini", "tetangga"}, DIALOG, DORONG,
   2.5, "rukmini")
SH("15b_rukmini_semangat_cu", 15, {"rukmini"}, CU_RUK, DORONG_CU, 1.9,
   "rukmini")
SH("15c_pendukung_tepuk_wide", 15, {"rukmini", "ikan", "ayam",
   "minuman", "warga"}, WIDE, GESER, 2.1, "rukmini", M(payung=True))
# 16 narator tetangga ikut tertawa membeli
SH("16a_tetangga_beli_es", 16, {"tetangga", "rukmini"}, DIALOG, DORONG,
   2.4, "tetangga", M(kantong="serah_tetangga"))
SH("16b_grup_tertawa_wide", 16, {"rukmini", "tetangga", "ikan", "ayam",
   "warga"}, WIDE, DORONG, 2.4, "tetangga", M(payung=True))
SH("16c_tangan_ambil_es_box_cu", 16, {"tetangga"}, CU_BOX, DORONG_CU,
   1.9, "box")
# 17 CTA tetangga ke kamera + penutup lampu menyala
SH("17a_grup_lambai_wide", 17, {"rukmini", "tetangga", "ikan", "ayam",
   "minuman", "warga"}, WIDE, DORONG, 2.4, "tetangga", M(payung=True))
SH("17b_tetangga_cta_cu", 17, {"tetangga"},
   ((11.3, -10.6, 1.6), (9.95, -7.45, 1.15), 36), DORONG_CU, 2.2,
   "tetangga")
SH("17c_penutup_zoom_out_hujan", 17, {"rukmini", "tetangga", "warga"},
   WIDE, ((1.3, -1.9, 1.25), (0.1, 0.4, 0.1), -4), 2.4, "rukmini",
   M(payung=True))
N_CHUNK = 17

def S(x, y, heading, seq, move=None):
    return (x, y, heading, seq, move)
R_D = S(8.40, -7.45, 55, "bicara"); T_D = S(10.10, -7.45, -55, "dengar")
R_L = S(8.40, -7.45, 55, "dengar"); T_B = S(10.10, -7.45, -55, "bicara_heran")
IKAN_KERJA = S(11.45, -5.85, 8, "kerja")
AYAM_KERJA = S(6.55, -6.00, -8, "kerja")
MINUM_KERJA = S(12.55, -6.40, 5, "tuang")
WARGA_PAYUNG = S(10.85, -8.45, -25, "payung")
STAGE = {
 "01a_hook_hujan_angkut_wide": {
    "rukmini": S(8.15, -8.25, 95, "jalan_angkut", (1.15, 0.55)),
    "tetangga": S(10.15, -7.65, -80, "menggigil"),
    "warga": WARGA_PAYUNG, "ikan": IKAN_KERJA},
 "01b_kantong_es_tangan_cu": {"rukmini": S(8.40, -7.45, 35, "angkut")},
 "01c_genangan_hujan_cu": {
    "warga": S(8.55, -8.85, 100, "jalan_payung", (1.5, 0.15))},
 "02a_dialog_heran": {"tetangga": T_B, "rukmini": S(8.40, -7.45, 55, "angkut")},
 "02b_tetangga_bicara_cu": {"tetangga": S(10.10, -7.45, -18, "bicara_heran")},
 "02c_rukmini_dengar_reaksi": {"rukmini": S(8.40, -7.45, 55, "angkut")},
 "03a_dialog_jawab": {"rukmini": R_D, "tetangga": T_D},
 "03b_rukmini_bicara_cu": {"rukmini": R_D},
 "03c_box_es_cu": {"rukmini": S(8.40, -7.45, 55, "tunjuk_box")},
 "04a_tetangga_melongo_cu": {"tetangga": S(10.10, -7.45, -20, "kaget")},
 "04b_warga_heran_kerja_wide": {
    "tetangga": S(10.10, -7.45, -40, "heran"), "ikan": IKAN_KERJA,
    "ayam": AYAM_KERJA, "warga": WARGA_PAYUNG},
 "04c_hujan_genangan_cu": {},
 "05a_dialog_tunjuk_langit": {
    "tetangga": S(10.10, -7.45, -55, "tunjuk"), "rukmini": R_L},
 "05b_tetangga_tanya_cu": {"tetangga": S(10.10, -7.45, -20, "bicara")},
 "05c_rukmini_senyum_reaksi": {"rukmini": R_L},
 "06a_dialog_tertawa": {
    "rukmini": S(8.40, -7.45, 60, "tertawa"),
    "tetangga": S(10.10, -7.45, -55, "heran")},
 "06b_rukmini_tertawa_cu": {"rukmini": S(8.40, -7.45, 55, "tertawa")},
 "06c_tunjuk_warung_wide": {
    "rukmini": S(8.40, -7.45, 80, "tunjuk"), "ikan": IKAN_KERJA,
    "ayam": AYAM_KERJA, "minuman": MINUM_KERJA},
 "07a_kulkas_mati_cu": {"ayam": S(6.85, -7.25, 35, "heran")},
 "07b_lampu_warung_padam_wide": {
    "rukmini": S(8.40, -7.45, 30, "kaget"),
    "tetangga": S(10.10, -7.45, -45, "kaget"), "warga": WARGA_PAYUNG},
 "07c_isi_kulkas_ikan_ayam_cu": {},
 "08a_rukmini_tunjuk_kulkas": {
    "rukmini": S(8.40, -7.45, 18, "tunjuk_box"),
    "tetangga": S(10.10, -7.45, 18, "dengar")},
 "08b_kulkas_isi_cu": {},
 "08c_rukmini_jelas_cu": {"rukmini": R_D},
 "09a_dialog_minuman": {"tetangga": T_B, "rukmini": R_L},
 "09b_tetangga_tanya_cu": {"tetangga": S(10.10, -7.45, -18, "bicara_heran")},
 "09c_warung_minuman_cu": {"minuman": MINUM_KERJA},
 "10a_serah_es_pedagang_ikan": {
    "rukmini": S(9.85, -7.45, 60, "serah_es"),
    "ikan": S(11.35, -7.35, -60, "serah_es")},
 "10b_meja_ikan_es_cu": {"ikan": IKAN_KERJA},
 "10c_meja_ayam_sayur_cu": {"ayam": AYAM_KERJA},
 "11a_minuman_beli_es": {
    "rukmini": S(10.65, -7.65, 60, "serah_es"),
    "minuman": S(12.25, -7.55, -60, "serah_es")},
 "11b_gelas_minuman_cu": {"minuman": MINUM_KERJA},
 "11c_ramai_warung_wide": {
    "rukmini": S(8.40, -7.45, 45, "bicara"), "ikan": IKAN_KERJA,
    "ayam": AYAM_KERJA, "minuman": MINUM_KERJA, "warga": WARGA_PAYUNG},
 "12a_dialog_kolam_renang": {
    "tetangga": S(10.10, -7.45, -55, "tertawa"),
    "rukmini": S(8.40, -7.45, 55, "angkut")},
 "12b_rukmini_bolak_balik": {
    "rukmini": S(7.85, -8.05, 95, "jalan_angkut", (1.6, 0.45)),
    "warga": WARGA_PAYUNG},
 "12c_tetangga_tertawa_cu": {"tetangga": S(10.10, -7.45, -20, "tertawa")},
 "13a_kantong_besar_hitung_cu": {"rukmini": S(8.40, -7.45, 55, "hitung")},
 "13b_bungkus_kecil_deret_cu": {"rukmini": S(8.40, -7.45, 55, "hitung")},
 "13c_rukmini_modal_cu": {"rukmini": R_D},
 "14a_dialog_omzet": {"tetangga": S(10.10, -7.45, -55, "bicara"),
                      "rukmini": R_L},
 "14b_tetangga_kagum_cu": {"tetangga": S(10.10, -7.45, -20, "heran")},
 "14c_box_hujan_wide": {"rukmini": R_D, "tetangga": T_D,
                        "warga": WARGA_PAYUNG},
 "15a_dialog_semangat": {"rukmini": S(8.40, -7.45, 65, "semangat"),
                         "tetangga": T_D},
 "15b_rukmini_semangat_cu": {"rukmini": S(8.40, -7.45, 55, "semangat")},
 "15c_pendukung_tepuk_wide": {
    "rukmini": S(8.40, -7.45, 35, "semangat"), "ikan": IKAN_KERJA,
    "ayam": S(6.55, -6.35, -8, "tepuk"),
    "minuman": S(12.55, -6.75, 5, "tepuk"), "warga": WARGA_PAYUNG},
 "16a_tetangga_beli_es": {
    "tetangga": S(10.10, -7.45, -55, "serah_es"),
    "rukmini": S(8.40, -7.45, 55, "serah_es")},
 "16b_grup_tertawa_wide": {
    "rukmini": S(8.40, -7.45, 45, "tertawa"),
    "tetangga": S(10.10, -7.45, -45, "tertawa"), "ikan": IKAN_KERJA,
    "ayam": AYAM_KERJA, "warga": WARGA_PAYUNG},
 "16c_tangan_ambil_es_box_cu": {
    "tetangga": S(8.85, -7.35, 35, "ambil_es")},
 "17a_grup_lambai_wide": {
    "rukmini": S(8.35, -7.55, 18, "lambai"),
    "tetangga": S(9.85, -7.55, -10, "lambai"),
    "ikan": S(11.45, -6.15, 8, "lambai"),
    "ayam": S(6.55, -6.35, -8, "lambai"),
    "minuman": S(12.55, -6.75, 5, "lambai"), "warga": WARGA_PAYUNG},
 "17b_tetangga_cta_cu": {"tetangga": S(10.10, -7.45, 0, "bicara")},
 "17c_penutup_zoom_out_hujan": {
    "rukmini": S(8.40, -7.45, 25, "lambai"),
    "tetangga": S(10.10, -7.45, -15, "lambai"), "warga": WARGA_PAYUNG},
}

# ---------- timeline dummy / voice ----------
def _timeline_json():
    for tj in (os.path.join(BASE, "voice", "timeline.json"),
               os.path.join(BASE, "timeline.json")):
        if os.path.exists(tj):
            try:
                return json.load(open(tj))
            except Exception as e:
                print("TIMELINE_JSON_GAGAL", e, flush=True)
                return {}
    return {}
TJ = _timeline_json()
def _slot_chunk():
    if not isinstance(TJ, dict) or not TJ.get("chunks"):
        mulai = TJ.get("mulai_beat") or [] if isinstance(TJ, dict) else []
        total = TJ.get("total_frame") or 0 if isinstance(TJ, dict) else 0
        if len(mulai) < N_CHUNK or not total:
            return None
        batas = [1] + [max(2, int(round(float(m) * FPS)))
                       for m in mulai[1:N_CHUNK]] + [int(total) + 1]
        return {i + 1: (batas[i], batas[i + 1] - 1)
                for i in range(N_CHUNK)}
    ch = sorted(TJ["chunks"], key=lambda c: c["line"])
    total = int(TJ.get("total_frames") or TJ.get("total_frame") or 0)
    if len(ch) < N_CHUNK or not total:
        return None
    batas = [1] + [int(c["start_frame"]) for c in ch[1:N_CHUNK]] \
        + [total + 1]
    return {i + 1: (batas[i], batas[i + 1] - 1)
            for i in range(N_CHUNK)}
def timeline():
    slot = _slot_chunk()
    hasil = []
    if slot:
        for chunk in range(1, N_CHUNK + 1):
            grup = [x for x in SHOTS if x[1] == chunk]
            s0, s1 = slot[chunk]
            skala = ((s1 - s0 + 1) / FPS) / sum(x[7] for x in grup)
            f = s0
            for i, x in enumerate(grup):
                n = s1 - f + 1 if i == len(grup) - 1 else \
                    max(24, int(round(x[7] * skala * FPS)))
                hasil.append(x[:7] + (f, f + n - 1) + x[8:])
                f += n
        return hasil
    f = 1  # dummy bobot per baris/shot
    for x in SHOTS:
        n = max(24, int(round(x[7] * FPS)))
        hasil.append(x[:7] + (f, f + n - 1) + x[8:])
        f += n
    return hasil
TL = {x[0]: (x[7], x[8]) for x in timeline()}
TOTAL_FRAME = timeline()[-1][8]
TOTAL_DETIK = TOTAL_FRAME / FPS
DIALOG = {"tetangga": [2, 5, 9, 12, 14, 17],
          "rukmini": [3, 6, 8, 10, 13, 15]}
CHUNK_AKTOR = {2: "tetangga", 3: "rukmini", 5: "tetangga",
               6: "rukmini", 8: "rukmini", 9: "tetangga",
               10: "rukmini", 12: "tetangga", 13: "rukmini",
               14: "tetangga", 15: "rukmini", 17: "tetangga"}
LIPSYNC = {}
LIPSYNC_MODE = "placeholder-pulsa-dialog"
def _muat_lipsync():
    global LIPSYNC, LIPSYNC_MODE
    lj = os.path.join(BASE, "voice", "lipsync.json")
    if not os.path.exists(lj):
        lj = os.path.join(BASE, "lipsync.json")
    if not os.path.exists(lj):
        return
    try:
        data = json.load(open(lj))
        hasil = {}
        if isinstance(data, dict) and data.get("chunks"):
            for c in data["chunks"]:
                aktor = {"Bu Rukmini": "rukmini", "Rukmini": "rukmini",
                         "Tetangga": "tetangga",
                         "Bu Tetangga": "tetangga"}.get(c.get("speaker"))
                if aktor:
                    digit = "".join(str(min(9, int(round(
                        float(v) * 9)))) for v in c["envelope"])
                    hasil.setdefault(aktor, []).append(
                        (float(c["start_s"]), digit))
            if hasil:
                LIPSYNC = hasil
                LIPSYNC_MODE = "voice/lipsync.json-envelope"
                return
        for k, v in data.items():
            if k in KAR:
                hasil.setdefault(k, []).extend(
                    (float(a), str(b)) for a, b in v)
        if hasil:
            LIPSYNC = hasil
            LIPSYNC_MODE = "lipsync.json"
    except Exception as e:
        print("LIPSYNC_JSON_GAGAL", e, flush=True)
_muat_lipsync()
print("LIPSYNC_MODE", LIPSYNC_MODE, "TIMELINE",
      "voice" if _slot_chunk() else "dummy-bobot", flush=True)
def amp_lipsync(nama, tg):
    for mulai, digit in LIPSYNC.get(nama, ()):
        i = int((tg - mulai) * FPS)
        if 0 <= i < len(digit):
            return int(digit[i]) / 9.0
    if LIPSYNC:
        return 0.0
    for nama_shot, chunk, cast, *_ in SHOTS:
        if CHUNK_AKTOR.get(chunk) == nama and nama in cast:
            s0, s1 = TL[nama_shot]
            if s0 / FPS <= tg < (s1 + 1) / FPS:
                fasa = _fase(nama + nama_shot) * 6.28
                kata = 0.5 + 0.5 * math.sin(tg * 2 * math.pi * 0.9 + fasa)
                if kata < 0.22:
                    return 0.0
                suku = abs(math.sin(tg * 2 * math.pi * 3.6 + fasa)) ** 1.4
                return min(1.0, 0.18 + 0.82 * suku) * _ss((kata - 0.22) / 0.3)
    return 0.0

# ---------- manusia + props per frame ----------
HAND_POS = {}
def manusia_update(nama_shot, cast, u, t, tg):
    stage = STAGE.get(nama_shot, {})
    for n in cast:
        k = KAR[n]
        x, y, heading, seq, move = stage[n]
        ue = 0.15 * u + 0.85 * _halus5(u)
        if move:
            x += move[0] * ue; y += move[1] * ue
            heading = math.degrees(math.atan2(move[0], -move[1]))
        k.root.location = (x, y, 0.0)
        k.root.rotation_euler = (0, 0, math.radians(heading))
        t_aktor = t + _fase(n) * 0.73
        if seq.startswith("jalan"):
            dist = math.hypot(move[0], move[1]) if move else 0
            ayun = 17 if n in ("rukmini", "tetangga", "ayam", "warga") \
                else 26
            p = KT.pose_jalan(k, 2 * math.pi * dist * ue / 0.55, ayun)
            jenis = {"jalan_angkut": "angkut",
                     "jalan_payung": "payung"}.get(seq)
            if jenis:
                p['lengan'] = _pose(k, jenis)['lengan']
                p['pinggang'] = _pose(k, jenis)['pinggang']
            expr = "senyum"
        else:
            p, expr = _pose_seq(k, seq, t_aktor)
            if seq == "menggigil":  # getar dingin hidup
                p['pinggang'] = (p['pinggang'][0],
                                 p['pinggang'][1] + 2.5 * math.sin(tg * 22),
                                 p['pinggang'][2])
        KT.terapkan_pose(k, p)  # tapak: sol tepat z tanah
        # kedip tidak serempak + mata ke lawan (heading dialog)
        kedip = ((tg + 0.7 + _fase(n) * 3.7) % 3.4) < 0.12
        for s in (-1, 1):
            k.mata[s].scale = (1, 1, 0.10 if kedip else 1.0)
        amp = amp_lipsync(n, tg) if n in DIALOG else 0.0
        KT.set_ekspresi(k, expr)
        if amp > 0.03 and expr not in ("tertawa", "kaget"):
            KT.atur_mulut(k, {'buka': amp, 'senyum': max(0.0, 0.7 - amp)})
        bpy.context.view_layer.update()
        HAND_POS[n] = {s: tuple(k.tangan[s].matrix_world.translation)
                       for s in (-1, 1)}
def _tampil_root(root, on):
    for x in [root] + list(root.children_recursive):
        _sembunyi(x, not on)
def props_update(nama_shot, chunk, mode, u, tg):
    BOX_ES["buka_tutup"] = mode.get("box_buka", 1.0)
    BOX_ES.update_tag()
    # kantong besar: di tangan / serah di tengah / di meja
    km = mode.get("kantong", "meja")
    if km == "tangan_rukmini" and "rukmini" in HAND_POS:
        hx, hy, hz = HAND_POS["rukmini"][1]
        hx2, hy2, hz2 = HAND_POS["rukmini"][-1]
        _hd = KAR["rukmini"].root.rotation_euler.z
        KANTONG_BESAR.location = ((hx + hx2) / 2 + 0.24 * math.sin(_hd),
                                  (hy + hy2) / 2 - 0.24 * math.cos(_hd),
                                  (hz + hz2) / 2 - 0.46)
        KANTONG_BESAR.rotation_euler = (0.06 * math.sin(tg * 2.2), 0,
                                        0.05 * math.sin(tg * 1.7))
    elif km.startswith("serah_"):
        lain = km.split("_", 1)[1]
        if "rukmini" in HAND_POS and lain in HAND_POS:
            a = Vector(HAND_POS["rukmini"][1])
            b = Vector(HAND_POS[lain][-1])
            tengah = a.lerp(b, _halus5(u))
            KANTONG_BESAR.location = (tengah.x, tengah.y - 0.04,
                                      tengah.z - 0.40)
            KANTONG_BESAR.rotation_euler = (0, 0, 0.04 * math.sin(tg * 2))
    else:
        KANTONG_BESAR.location = (9.78, -7.08, 0.58)
        KANTONG_BESAR.rotation_euler = (0, 0, 0.3)
    # payung tangan mengikuti tangan kanan warga
    _tampil_root(PAYUNG_TANGAN, bool(mode.get("payung")))
    if mode.get("payung") and "warga" in HAND_POS:
        hx, hy, hz = HAND_POS["warga"][1]
        PAYUNG_TANGAN.location = (hx, hy, hz + 0.22)
        PAYUNG_TANGAN.rotation_euler = (math.radians(7), 0,
                                        math.radians(-9))
    # lampu warung + kulkas: nyala / padam / kedip listrik
    lm = mode.get("lampu", "nyala")
    if lm == "nyala":
        energi, emisi = 26, 2.6
    elif lm == "padam":
        energi, emisi = 0, 0.02
    else:
        nyala = (math.sin(tg * 31) + math.sin(tg * 17.3)) > 0.4
        energi, emisi = (20, 2.2) if nyala else (0, 0.02)
    LAMPU.data.energy = energi
    _bs = [n for n in _m_lampu.node_tree.nodes
           if n.type == 'BSDF_PRINCIPLED'][0]
    _bs.inputs["Emission Strength"].default_value = emisi
    _bsk = [n for n in KULKAS_LAMPU_MAT.node_tree.nodes
            if n.type == 'BSDF_PRINCIPLED'][0]
    _bsk.inputs["Emission Strength"].default_value = \
        1.8 if lm == "nyala" else (emisi * 0.7 if lm == "kedip" else 0.0)
    _hf = int(round(tg * FPS))
    if _hf != props_update._hujan_frame:  # cache: audit panggil berulang
        props_update._hujan_frame = _hf
        HJ.perbarui(_hf)  # hujan/genangan deterministik

props_update._hujan_frame = -1
GOYANG = []
for o in bpy.data.objects:
    if o.type != 'MESH' or o.hide_render or o.name.startswith(
            ("RUK_", "BES_", "rukmini", "tetangga", "ikan", "ayam",
             "minuman", "warga")):
        continue
    nm = o.name.lower()
    if not any(kk in nm for kk in ("pohon", "kelapa", "padi",
                                   "rumpun", "grass", "flower",
                                   "semak")):
        continue
    p0 = o.matrix_world.translation
    if (p0.x - 5) ** 2 + (p0.y + 6) ** 2 > 18 ** 2:
        continue
    pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
    ukuran = max(max(q[i] for q in pts) - min(q[i] for q in pts)
                 for i in range(3))
    if ukuran > 7.0:
        continue
    GOYANG.append((o, tuple(o.rotation_euler),
                   0.014 if ukuran > 2.5 else 0.022))
GOYANG = GOYANG[:220]
print("GOYANG pohon/rumput hujan", len(GOYANG), flush=True)
def hidup(tg):
    for idx, (o, base, amp) in enumerate(GOYANG):
        fase = idx * 2.39996
        hembus = 0.7 + 0.3 * math.sin(tg * 0.6 + fase * 0.13)
        g = (math.sin(tg * 1.9 + fase) * amp
             + math.sin(tg * 3.4 + fase * 1.7) * amp * 0.4) * hembus
        o.rotation_euler = (base[0] + g, base[1] + g * 0.7,
                            base[2] + g * 0.35)

def siapkan(f, tl, aktif=[None], frame_set=True, ringan=False):
    nama, chunk, cast, loc, target, lens, gerak, s0, s1, utama, \
        mode = next(x for x in tl if x[7] <= f <= x[8])
    if frame_set:
        scene.frame_set(f)
    if nama != aktif[0]:
        aktif[0] = nama
        print("SHOT", nama, s0, s1, flush=True)
    u = (f - s0) / max(1, (s1 - s0)); t = (f - s0) / FPS
    tg = f / FPS
    hanya(cast)
    manusia_update(nama, cast, u, t, tg)
    if not ringan:
        props_update(nama, chunk, mode, u, tg)
        hidup(tg)
    pos, tgt = kamera_anim(gerak, u, loc, target, lens, tg)
    _terapkan_tiang(nama, loc, target, lens, gerak)
    pos, tgt = kamera_anim(gerak, u, loc, target, lens, tg)
    if ringan:
        return nama, chunk, cast, pos, tgt, utama, u
    # rumput tepat di depan lensa / kaki aktor menutup frame
    kaki = [Vector((STAGE[nama][n][0], STAGE[nama][n][1], 0))
            for n in cast if n in STAGE.get(nama, {})]
    for o, _base, _amp in GOYANG:
        if o.name.startswith(("grass", "flower")):
            p = o.matrix_world.translation
            dekat = (p.x - pos.x) ** 2 + (p.y - pos.y) ** 2 < 1.44 or \
                any((p.x - k.x) ** 2 + (p.y - k.y) ** 2 < 0.16
                    for k in kaki)
            _sembunyi(o, dekat)
    return nama, chunk, cast, pos, tgt, utama, u

def render(f0, f1, outdir, samples=16, lebar=720):
    scene.cycles.samples = samples
    scene.render.resolution_x = lebar
    scene.render.resolution_y = int(lebar * 16 / 9)
    os.makedirs(outdir, exist_ok=True)
    tl = timeline(); total = tl[-1][8]
    print("TOTAL_FRAME", total, "TIMELINE",
          "voice" if _slot_chunk() else "dummy-bobot",
          "LIPSYNC_MODE", LIPSYNC_MODE, flush=True)
    aktif = [None]
    for f in range(f0, min(f1, total) + 1):
        nama = siapkan(f, tl, aktif)[0]
        scene.render.filepath = os.path.join(outdir, f"f{f:05d}.png")
        bpy.ops.render.render(write_still=True)
        print("FRAME", f, nama, flush=True)

# ---------- audit ----------
UTAMA_OBJEK = {
    "box": (Vector((9.25, -6.62, 0.58)), 0.55, 0.42),
    "kantong": (Vector((8.90, -7.20, 0.45)), 0.75, 0.30),
    "kulkas": (Vector((7.72, -6.22, 0.0)), 1.55, 0.40),
    "ikan": (Vector((11.45, -6.85, 0.55)), 0.45, 0.75),
    "ayam": (Vector((6.55, -7.05, 0.55)), 0.45, 0.75),
    "minuman": (Vector((12.55, -7.42, 0.70)), 0.50, 0.70),
    "genangan": (Vector((9.35, -8.75, 0.0)), 0.12, 0.95),
}
_LOG = []
def _log(*a):
    s = " ".join(str(x) for x in a)
    _LOG.append(s); print(s, flush=True)
def audit():
    import statistics
    tl = timeline(); aktif = [None]
    dur = {x[0]: (x[8] - x[7] + 1) / FPS for x in tl}
    vals = sorted(dur.values())
    _log(f"RITME shot={len(vals)} median={statistics.median(vals):.2f} "
         f"min={vals[0]:.2f} maks={vals[-1]:.2f} total={TOTAL_DETIK:.2f}s "
         f"frame={TOTAL_FRAME}")
    for x in tl:
        _log("SHOTRANGE", x[0], x[7], x[8], x[1])
    temuan_total = []
    margin_min, margin_terburuk = 9.9, None
    for x in tl:
        nama, cast, utama = x[0], x[2], x[9]
        f = (x[7] + x[8]) // 2
        siapkan(f, tl, aktif)
        bpy.context.view_layer.update()
        if AAT is not None and cast:
            try:
                t_ = AAT.audit_shot(
                    karakter=[KAR[n].root.name for n in sorted(cast)],
                    kamera=cam, jarak_maks=1.8, label=nama)
            except Exception as e:
                t_ = [("audit-error", str(e))]
            temuan_total += [(nama, a, b) for a, b in t_]
            _log("AUDIT_TEMBUS", nama, len(t_), t_[:6])
        if utama in UTAMA_OBJEK:
            pusat, tinggi, lebar = UTAMA_OBJEK[utama]
            pusat = pusat.copy()
        elif utama in KAR:
            pusat = KAR[utama].root.matrix_world.translation.copy()
            tinggi, lebar = 1.62, 0.34
        else:
            pusat = None
        if pusat is not None:
            arah = cam.location - pusat; arah.z = 0
            if arah.length:
                arah.normalize()
            sisi = Vector((-arah.y, arah.x, 0))
            margin = 9.9
            for tp in (pusat + Vector((0, 0, 0.02)),
                       pusat + Vector((0, 0, tinggi)),
                       pusat + sisi * lebar + Vector((0, 0, tinggi * 0.55)),
                       pusat - sisi * lebar + Vector((0, 0, tinggi * 0.55))):
                ndc = world_to_camera_view(scene, cam, tp)
                margin = min(margin, ndc.x, 1 - ndc.x, ndc.y, 1 - ndc.y)
                if ndc.z < 0:
                    margin = -1.0
            if margin < margin_min:
                margin_min, margin_terburuk = margin, nama
            _log(f"FRAMING {nama} utama={utama} margin_ndc={margin:.3f}")
    _log("AUDIT_TEMBUS_TOTAL", len(temuan_total))
    for t_ in temuan_total:
        _log("  TEMUAN", t_)
    _log(f"MARGIN_NDC_MIN {margin_min:.3f} {margin_terburuk}")
    for nama, a, b in (("02a_dialog_heran", "tetangga", "rukmini"),
                       ("03a_dialog_jawab", "rukmini", "tetangga"),
                       ("10a_serah_es_pedagang_ikan", "rukmini", "ikan"),
                       ("16a_tetangga_beli_es", "tetangga", "rukmini")):
        s0, s1 = TL[nama]; siapkan((s0 + s1) // 2, tl, aktif)
        pa = KAR[a].root.location; pb = KAR[b].root.location
        ha = KAR[a].root.rotation_euler.z
        hadap = Vector((math.sin(ha), -math.cos(ha)))
        ke = Vector((pb.x - pa.x, pb.y - pa.y)).normalized()
        _log(f"DIALOG_HADAP {nama} {a}->{b} dot={hadap.dot(ke):.2f}")
    # kaki menapak paten: sol sepatu terendah per cast
    kaki_buruk = []
    for x in tl:
        for fr in (x[7], (x[7] + x[8]) // 2, x[8]):
            siapkan(fr, tl, aktif, ringan=True)
            bpy.context.view_layer.update()
            for n in sorted(x[2]):
                zmin = min((o.matrix_world @ Vector(c)).z
                           for o in KAR[n].sepatu.values()
                           for c in o.bound_box)
                if zmin < -0.015 or zmin > 0.025:
                    kaki_buruk.append((x[0], fr, n, round(zmin, 3)))
    _log("AUDIT_KAKI_MENAPAK buruk", len(kaki_buruk), kaki_buruk[:12])
    # prop diam tidak bergeser sendiri dalam shot
    diam = [MEJA_BOX, MEJA_IKAN, MEJA_AYAM, GEROBAK, KULKAS,
            KULKAS_MINUMAN, BOX_ES] + KANTONG_KECIL
    gerak_maks, terburuk = 0.0, None
    for x in tl[::3]:
        awal = None
        for fr in (x[7], (x[7] + x[8]) // 2, x[8]):
            siapkan(fr, tl, aktif); bpy.context.view_layer.update()
            kini = [tuple(o.matrix_world.translation) for o in diam]
            if awal is None:
                awal = kini
            else:
                for o, a, b in zip(diam, awal, kini):
                    dd = (Vector(b) - Vector(a)).length
                    if dd > gerak_maks:
                        gerak_maks, terburuk = dd, (x[0], o.name)
    _log(f"AUDIT_PROP_DIAM gerak_maks={gerak_maks:.4f}m {terburuk}")
    for x in tl:
        sembunyi = _TIANG_CACHE.get(x[0], set())
        _log("AUDIT_TIANG", x[0], "sembunyi",
             sorted(sembunyi) if sembunyi else "-")
    lompat = []
    for a, b in zip(tl, tl[1:]):
        for n in a[2] & b[2]:
            pa = STAGE.get(a[0], {}).get(n)
            pb = STAGE.get(b[0], {}).get(n)
            if pa and pb:
                dd = math.hypot(pb[0] - pa[0], pb[1] - pa[1])
                if dd > 1.6:
                    lompat.append((a[0], b[0], n, round(dd, 2)))
    _log("AUDIT_POSISI_LOMPAT_GT1.6M", len(lompat), lompat[:12])
    hashes = []
    for f in range(1, TOTAL_FRAME + 1):
        nama, chunk, cast, pos, tgt, utama, u = siapkan(
            f, tl, aktif, frame_set=False, ringan=True)
        bagian = [tuple(round(v, 4) for v in cam.location),
                  tuple(round(v, 4) for v in cam.rotation_euler)]
        for n in sorted(cast):
            k = KAR[n]
            bagian.append(tuple(round(v, 4) for v in k.root.location))
            bagian.append(tuple(round(v, 4)
                                for v in k.pinggang.rotation_euler))
            bagian.append(tuple(round(v, 4)
                                for v in k.bahu[1].rotation_euler))
        hashes.append(hash(tuple(bagian)))
    diam_n = sum(1 for a, b in zip(hashes, hashes[1:]) if a == b)
    _log(f"FRAME_DIAM {diam_n}/{len(hashes)-1} = "
         f"{diam_n/max(1,len(hashes)-1)*100:.2f}%")
    _log("LIPSYNC_MODE", LIPSYNC_MODE)
    for n, chunks in DIALOG.items():
        aktif_frame = sum(1 for f in range(1, TOTAL_FRAME + 1)
                          if amp_lipsync(n, f / FPS) > 0.07)
        _log(f"LIPSYNC {n} chunk={chunks} frame_aktif={aktif_frame}")
    _log(f"AUDIT_TOTAL_FRAME {TOTAL_FRAME} SHOT {len(tl)} "
         f"DETIK {TOTAL_DETIK:.2f} TIMELINE "
         f"{'voice' if _slot_chunk() else 'dummy-bobot'}")
    qa_dir = os.path.join(BASE, "qa")
    os.makedirs(qa_dir, exist_ok=True)
    with open(os.path.join(qa_dir, "audit-animasi.log"), "w") as fh:
        fh.write("\n".join(_LOG) + "\n")
    print("AUDIT_LOG", os.path.join(qa_dir, "audit-animasi.log"),
          flush=True)

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if args and args[0] == "render":
    render(int(args[1]), int(args[2]), args[3],
           int(args[4]) if len(args) > 4 else 16,
           int(args[5]) if len(args) > 5 else 720)
elif args and args[0] == "stills":
    # still frame tengah tiap shot: stills OUTDIR [samples] [lebar]
    _out = args[1]
    scene.cycles.samples = int(args[2]) if len(args) > 2 else 16
    _lebar = int(args[3]) if len(args) > 3 else 720
    scene.render.resolution_x = _lebar
    scene.render.resolution_y = int(_lebar * 16 / 9)
    os.makedirs(_out, exist_ok=True)
    _tl = timeline(); _aktif = [None]
    for _x in _tl:
        if os.path.exists(os.path.join(_out, _x[0] + ".png")):
            print("STILL_LEWAT", _x[0], flush=True); continue
        _f = (_x[7] + _x[8]) // 2
        siapkan(_f, _tl, _aktif)
        scene.render.filepath = os.path.join(_out, _x[0] + ".png")
        bpy.ops.render.render(write_still=True)
        print("STILL", _x[0], _f, flush=True)
elif args and args[0] == "qa":
    for fr in [int(x) for x in args[4:]]:
        render(fr, fr, args[1], int(args[2]), int(args[3]))
elif args and args[0] == "audit":
    audit()
elif args and args[0] == "total":
    tl = timeline()
    print("TOTAL_FRAME", tl[-1][8], "SHOT", len(tl), "DETIK",
          round(TOTAL_DETIK, 2), "TIMELINE",
          "voice" if _slot_chunk() else "dummy-bobot",
          "LIPSYNC_MODE", LIPSYNC_MODE)
    for x in tl:
        print("SHOTRANGE", x[0], x[7], x[8], x[1])
print("ANIMASI_SELESAI")

