#!/usr/bin/env python3
"""Animasi penuh "Kenapa Setiap Kali Pak Dullah Mancing, yang
Nyangkut Selalu Sandal?" — 46 shot pack (96,4 dtk @24fps dummy),
Desa Sei Rotan asli (Sungai Timur + Pos Ronda), karakter Tokoh 3D.
Perintah pengguna 1 Jan 2027 render penuh.

Dibangun di atas builder still scene_still_sei_rotan.py (impor modul:
dunia slim + cast + aset mancing), animasi prosedural per-frame pola
Bu Rukmini/Darman. VO agen lain: timing pack dulu; bila
voice/timeline.json muncul (total_frames / shots start_frame /
chunks start_frame) durasi diskala, voice/lipsync.json envelope
dipakai untuk mulut pembicara.

SEMUA paten: wajah bercerita (mata kedip tak serempak, alis, mulut
lubang+lidah tanpa gigi berubah per emosi tiap shot, reaction beat
close emosi puncak, tidak datar), anti-tembus audit frame kunci
tiap shot = gerbang, 10 hukum, gerak fleksibel (limit sendi IK
siku satu arah, pinggul-bahu berlawanan, overlap 1-3 frame,
anticipation+overshoot easing beda), reaction beat + camera shake
seperlunya (tarik/gabus) + shot variation, dialog formasi V
berhadapan tidak saling menutupi, paten render builder (noise/
bump/roughness/AO/directional shadow/coating kinclong, lighting
3 titik, emissive bloom, palette Standard), 6 perintah adegan
(set dressing nyata, toon outline freestyle, practical light pos,
refleksi air Cycles, kabut bawah air, efek penutup sore/fade
kamera), teks papan menyatu panel, air biru bening ikan terlihat
berenang + riak bergerak, joran melengkung senar tegang pelampung
wajar, gabus melompat menggelepar, tertawa tangan ke atas, jalan
melangkah nyata kaki menapak, karakter tidak kembar, Sei Rotan
asli. Perbaikan cacat still: 03 subjek diperbesar (kamera dekat,
cast ramping), 33 gabus besar terang dekat kamera + Dullah tidak
tertutup anak, 38 pajangan dekat aspal minim, foreground
10/26/33 diisi keranjang/ember/rumpun/batu + kamera lebih dekat.

Mode:
  blender -b slim_sei_rotan_mancing.blend --python animasi.py -- total
  blender -b slim_sei_rotan_mancing.blend --python animasi.py -- audit [OUTCSV]
  blender -b slim_sei_rotan_mancing.blend --python animasi.py -- render START END OUTDIR [samples] [lebar]
  blender -b slim_sei_rotan_mancing.blend --python animasi.py -- qa OUTDIR SAMPLES LEBAR FRAME...
  blender -b slim_sei_rotan_mancing.blend --python animasi.py -- stills OUTDIR [samples] [lebar]
Render tes still InstaBox bold-brook-7336 akun utama saja, /tmp mesin.
Render penuh GitHub Actions (paket gh-paket/), bukan di script ini.
"""
import csv
import json
import math
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
for _p in (BASE, os.path.join(BASE, "audit"),
           os.path.expanduser("~/workspace/bu-rukmini-es-batu"),
           os.path.expanduser("~/workspace/audit-anti-tembus"),
           "/tmp/mancing", "/tmp/mancing/audit-anti-tembus"):
    if os.path.isdir(_p):
        sys.path.insert(0, _p)

import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

import karakter_tokoh as KT
import scene_still_sei_rotan as B
try:
    import audit_anti_tembus as AAT
except Exception as _e:
    AAT = None
    print("AUDIT_MODUL_GAGAL", _e, flush=True)

FPS = 24
scene = bpy.context.scene
scene.render.fps = FPS
scene.cycles.adaptive_threshold = 0.04
scene.cycles.max_bounces = 3
rad = math.radians
CAST = B.CAST
cam = B.cam


def _ss(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def _halus5(x):
    x = max(0.0, min(1.0, x))
    return x * x * x * (x * (x * 6 - 15) + 10)


def _lerp(a, b, k):
    return a + (b - a) * k


def _fase(nama):
    return (sum(ord(c) * (i + 3) for i, c in enumerate(nama)) % 97) / 97.0


def _ease_back(x, s=1.9):
    x = max(0.0, min(1.0, x))
    return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2


# ================= WAJAH BERCERITA =================
# emosi -> (mulut KT, miring alis derajat, naik alis xR, asimetri alis)
EMOSI = {
    "senyum": ("senyum", 0, 0.0, 0.0),
    "lega": ("senyum", 6, 0.02, 0.0),
    "kaget": ("kaget", 4, 0.05, 0.0),
    "heran": ("kaget", -6, 0.045, 14.0),   # satu alis naik tinggi
    "tertawa": ("tertawa", 0, 0.035, 0.0),
    "bangga": ("tertawa", -4, 0.03, 0.0),
    "buka": ("buka", 0, 0.01, 0.0),
    "tegang": ("bulat", -14, -0.01, 0.0),  # alis turun menahan napas
    "kecewa": ("marah", 18, 0.01, 0.0),    # mulut lengkung turun, alis sedih
    "sedih": ("menangis", 20, 0.01, 0.0),
    "tutup": ("tutup", 0, 0.0, 0.0),
    "serius": ("tutup", -12, -0.008, 0.0),
}


def set_wajah(k, emosi):
    mulut, miring, naik, asim = EMOSI.get(emosi, EMOSI["senyum"])
    KT.set_ekspresi(k, mulut)  # mulut lubang+lidah, alis dasar KT
    for s, al in k.alis.items():
        m = miring + (asim if s == 1 else -asim * 0.35)
        al.location = Vector(al["dasar"]) + Vector(
            (0, -naik * k.R * 0.5, naik * k.R))
        al.rotation_euler = (0, s * rad(m), 0)


# ================= POSE =================
def _pose(k, jenis, ctx=None):
    """Pose fleksibel; ctx grip joran untuk jenis mancing_*."""
    p = KT.pose_berdiri(k)
    H, w = k.torso_h, k.w

    def L(s, t, siku=None, jari="buka"):
        p["lengan"][s] = (t, siku or (s * 0.7, 0.7, -0.3), jari)

    if jenis.startswith("mancing"):
        g1, g2 = ctx["grip"]
        L(-1, g1, (-0.7, 0.6, -0.5), "kepal")
        L(1, g2, (0.7, 0.6, -0.5), "kepal")
        if jenis == "mancing_duduk":
            p["pinggang"] = (7, 0, -3)
            p["kepala"] = (5, 0, -4)
            p["kaki"] = {s: (90, 88, -2) for s in (-1, 1)}
            p["duduk_z"] = B.SEAT_Z + 0.09
        elif jenis == "mancing_duduk_kaget":
            p["pinggang"] = (-6, 0, 4)
            p["kepala"] = (-8, 5, -8)
            p["kaki"] = {s: (90, 88, -2) for s in (-1, 1)}
            p["duduk_z"] = B.SEAT_Z + 0.09
        elif jenis == "mancing_lempar_ancang":
            p["pinggang"] = (-11, 0, -9)
            p["kepala"] = (-7, 0, 6)
            p["kaki"] = {-1: (14, 16, -4), 1: (-12, 10, 5)}
        elif jenis == "mancing_lempar_ayun":
            p["pinggang"] = (15, 0, 7)
            p["kepala"] = (6, 0, -6)
            p["kaki"] = {-1: (20, 14, -5), 1: (-16, 9, 6)}
        elif jenis == "mancing_tarik":
            p["pinggang"] = (-13, 0, -6)
            p["kepala"] = (-8, 0, 0)
            p["kaki"] = {-1: (22, 15, -6), 1: (-18, 10, 7)}
        elif jenis == "mancing_berdiri":
            p["pinggang"] = (8, 0, -4)
            p["kepala"] = (5, 0, -3)
            p["kaki"] = {-1: (10, 10, -3), 1: (-8, 8, 4)}
        return p
    if jenis == "diam":
        pass
    elif jenis == "dengar":
        for s in (-1, 1):
            L(s, (s * 0.10, -w * 1.05 - 0.10, H * 0.34), (s, 0.3, 0))
        p["pinggang"] = (4, 0, 0)
        p["kepala"] = (5, 4, 0)
    elif jenis == "bicara":
        L(-1, (-0.34, -0.30, H * 0.72))
        L(1, (0.16, -0.38, H * 0.55))
        p["pinggang"] = (7, 0, -5)
        p["kepala"] = (2, 4, 0)
    elif jenis == "bicara2":
        L(-1, (-0.16, -0.38, H * 0.55))
        L(1, (0.34, -0.30, H * 0.72))
        p["pinggang"] = (7, 0, 5)
        p["kepala"] = (2, -4, 0)
    elif jenis == "heran":
        for s in (-1, 1):
            L(s, (s * 0.50, -0.14, H * 0.95), (s, 0.2, -0.4))
        p["pinggang"] = (-5, 0, 0)
        p["kepala"] = (-4, 9, 0)
    elif jenis == "garuk_kepala":
        # satu tangan ke caping/kepala (di luar permukaan), caping miring
        L(1, (0.46, -0.16, H + 0.42), (1, 0.2, -0.7))
        L(-1, (-0.32, -0.20, H * 0.45))
        p["pinggang"] = (3, 0, 6)
        p["kepala"] = (2, 11, 0)
    elif jenis == "kaget_atas":
        for s in (-1, 1):
            L(s, (s * 0.47, -0.30, H + 0.34), (s, 0.3, -0.7))
        p["pinggang"] = (-7, 0, 0)
        p["kepala"] = (-9, 0, 0)
        p["kaki"] = {s: (7, 14, -3) for s in (-1, 1)}
    elif jenis == "tertawa_atas":
        for s in (-1, 1):
            L(s, (s * (0.44 + 0.08 * k.cfg["tinggi"]), -0.24,
                  H + 0.52 + 0.05 * k.cfg["tinggi"]), (s, 0.2, -1))
        p["pinggang"] = (-8, 0, 4)
        p["kepala"] = (-10, 6, 0)
        p["kaki"] = {-1: (6, 10, -4), 1: (-5, 7, 2)}
    elif jenis == "tertawa_atas2":
        for s in (-1, 1):
            L(s, (s * 0.50, -0.20, H + 0.44), (s, 0.2, -1))
        p["pinggang"] = (-4, 0, -4)
        p["kepala"] = (-6, -6, 0)
        p["kaki"] = {-1: (-5, 7, 2), 1: (6, 10, -4)}
    elif jenis == "tertawa_bungkuk":
        return KT.pose_tertawa(k, 34)
    elif jenis == "tertawa_bungkuk2":
        return KT.pose_tertawa(k, 20)
    elif jenis == "tunjuk":
        return KT.pose_menunjuk(k, s=1, samping=0.34)
    elif jenis == "tunjuk_atas":
        L(1, (0.34, -0.40, H + 0.16), (0, 0, -1), "tunjuk")
        L(-1, (-0.32, -0.18, H * 0.45))
        p["pinggang"] = (-4, 0, -5)
        p["kepala"] = (-10, 0, 0)
    elif jenis == "tunjuk_bawah":
        L(1, (0.22, -0.44, H * 0.30), (0.4, 0.4, -0.6), "tunjuk")
        L(-1, (-0.30, -0.18, H * 0.45))
        p["pinggang"] = (15, 0, -6)
        p["kepala"] = (13, 0, 0)
    elif jenis == "bungkuk_ambil":
        L(-1, (-0.30, -0.44, H * 0.05), (-0.8, 0.4, -0.6), "kepal")
        L(1, (0.30, -0.28, H * 0.25), (1, 0.6, -0.4))
        p["pinggang"] = (32, 0, 4)
        p["kepala"] = (13, 0, 0)
        p["kaki"] = {-1: (38, 62, -14), 1: (30, 52, -10)}
    elif jenis == "bawa_sandal":
        L(1, (0.30, -0.34, H * 0.80), (0.8, 0.3, -0.5), "kepal")
        L(-1, (-0.34, -0.16, H * 0.50))
        p["pinggang"] = (5, 0, -4)
        p["kepala"] = (0, -4, 0)
    elif jenis == "hitung":
        L(1, (0.22, -0.44, H * 0.38), (0.4, 0.5, -0.4), "tunjuk")
        L(-1, (-0.14, -0.36, H * 0.62), (-0.6, 0.5, 0), "kepal")
        p["pinggang"] = (16, 0, -5)
        p["kepala"] = (14, 0, 0)
    elif jenis == "lap_keringat":
        L(1, (0.40, -0.30, H + 0.30), (1, 0.2, -0.8))
        L(-1, (-0.34, -0.18, H * 0.40))
        p["pinggang"] = (4, 0, 5)
        p["kepala"] = (4, 8, 0)
    elif jenis == "gulung_celana":
        for s in (-1, 1):
            L(s, (s * 0.20, -0.30, -0.02), (s * 0.6, 0.5, -0.4), "kepal")
        p["pinggang"] = (34, 0, 0)
        p["kepala"] = (15, 0, 0)
        p["kaki"] = {-1: (30, 48, -12), 1: (18, 34, -8)}
    elif jenis == "cuci":
        L(-1, (-0.22, -0.44, H * 0.22), (-0.6, 0.5, -0.4), "kepal")
        L(1, (0.26, -0.42, H * 0.34), (0.6, 0.5, -0.4), "kepal")
        p["pinggang"] = (26, 0, -4)
        p["kepala"] = (15, 0, 0)
        p["kaki"] = {-1: (34, 58, -14), 1: (26, 46, -10)}
    elif jenis == "cuci2":
        L(-1, (-0.26, -0.42, H * 0.34), (-0.6, 0.5, -0.4), "kepal")
        L(1, (0.22, -0.44, H * 0.22), (0.6, 0.5, -0.4), "kepal")
        p["pinggang"] = (26, 0, 4)
        p["kepala"] = (15, 0, 0)
        p["kaki"] = {-1: (26, 46, -10), 1: (34, 58, -14)}
    elif jenis == "angkat_ikan":
        L(1, (0.36, -0.30, H + 0.34), (0.8, 0.2, -0.7), "kepal")
        L(-1, (-0.40, -0.20, H * 0.72), (-1, 0.3, -0.5))
        p["pinggang"] = (-6, 0, -5)
        p["kepala"] = (-8, -5, 0)
        p["kaki"] = {-1: (12, 12, -4), 1: (-10, 9, 5)}
    elif jenis == "tepuk_bahu":
        L(1, (0.44, -0.34, H * 0.86), (0.7, 0.3, -0.5))
        L(-1, (-0.32, -0.18, H * 0.45))
        p["pinggang"] = (6, 0, -6)
        p["kepala"] = (2, -5, 0)
    elif jenis == "angguk":
        p["pinggang"] = (9, 0, 0)
        p["kepala"] = (13, 0, 0)
    elif jenis == "lambai":
        L(1, (0.42, -0.12, H + 0.34), (1, 0, -0.5))
        L(-1, (-0.32, -0.14, H * 0.45))
        p["pinggang"] = (-3, 0, 6)
        p["kepala"] = (-5, -6, 0)
    elif jenis == "lambai2":
        L(1, (0.30, -0.12, H + 0.38), (1, 0, -0.5))
        L(-1, (-0.32, -0.14, H * 0.45))
        p["pinggang"] = (-3, 0, -4)
        p["kepala"] = (-5, 6, 0)
    elif jenis == "foto_gaya":
        L(-1, (-0.42, -0.20, H + 0.20), (-1, 0.2, -0.8))
        L(1, (0.42, -0.20, H + 0.20), (1, 0.2, -0.8))
        p["pinggang"] = (-5, 0, 0)
        p["kepala"] = (-6, 0, 0)
        p["kaki"] = {-1: (8, 12, -4), 1: (-6, 9, 3)}
    elif jenis == "tegang_diam":
        for s in (-1, 1):
            L(s, (s * 0.30, -0.34, H * 0.62), (s, 0.4, -0.5), "kepal")
        p["pinggang"] = (10, 0, 0)
        p["kepala"] = (9, 0, 0)
    elif jenis == "duduk_santai":
        for s in (-1, 1):
            L(s, (s * 0.34, -0.26, H * 0.42), (s, 0.5, -0.4))
        p["pinggang"] = (6, 0, 0)
        p["kepala"] = (4, 0, 0)
        p["kaki"] = {s: (90, 88, -2) for s in (-1, 1)}
        p["duduk_z"] = B.SEAT_Z + 0.09
    return p


# seq: (durasi, jenis, emosi) — reaction beat segmen pertama pendek
SEQ = {
    "diam": [(0.9, "diam", "senyum"), (0.85, "dengar", "senyum")],
    "dengar": [(0.9, "dengar", "senyum"), (0.85, "diam", "senyum")],
    "bicara": [(0.75, "bicara", "senyum"), (0.7, "bicara2", "senyum")],
    "bicara_heran": [(0.6, "heran", "heran"), (0.75, "bicara", "heran")],
    "heran": [(0.55, "heran", "heran"), (0.7, "garuk_kepala", "heran")],
    "kaget": [(0.35, "diam", "senyum"), (0.65, "kaget_atas", "kaget"),
              (0.7, "heran", "kaget")],
    "tertawa_atas": [(0.6, "tertawa_atas", "tertawa"),
                     (0.55, "tertawa_atas2", "tertawa")],
    "tertawa": [(0.65, "tertawa_bungkuk", "tertawa"),
                (0.55, "tertawa_bungkuk2", "tertawa")],
    "tunjuk": [(0.85, "tunjuk", "senyum"), (0.75, "bicara", "senyum")],
    "tunjuk_atas": [(0.8, "tunjuk_atas", "kaget"),
                    (0.75, "tunjuk", "senyum")],
    "tunjuk_bawah": [(0.85, "tunjuk_bawah", "heran"),
                     (0.75, "bicara", "heran")],
    "bungkuk": [(0.8, "bungkuk_ambil", "senyum"),
                (0.7, "bawa_sandal", "senyum")],
    "bawa": [(0.8, "bawa_sandal", "senyum")],
    "hitung": [(0.75, "hitung", "senyum"), (0.7, "tunjuk_bawah", "buka")],
    "lap": [(0.8, "lap_keringat", "lega"), (0.8, "diam", "lega")],
    "gulung": [(0.9, "gulung_celana", "serius"),
               (0.8, "gulung_celana", "senyum")],
    "cuci": [(0.6, "cuci", "senyum"), (0.55, "cuci2", "senyum")],
    "angkat_ikan": [(0.9, "angkat_ikan", "bangga"),
                    (0.8, "angkat_ikan", "tertawa")],
    "tepuk_bahu": [(0.85, "tepuk_bahu", "senyum"),
                   (0.75, "bicara", "senyum")],
    "angguk": [(0.6, "angguk", "senyum"), (0.7, "diam", "senyum")],
    "lambai": [(0.55, "lambai", "tertawa"), (0.5, "lambai2", "tertawa")],
    "foto": [(0.9, "foto_gaya", "tertawa"), (0.8, "foto_gaya", "bangga")],
    "tegang": [(0.9, "tegang_diam", "tegang"),
               (0.85, "tegang_diam", "kaget")],
    "jalan": [(0.8, "diam", "senyum")],
    "jalan_bawa": [(0.8, "bawa_sandal", "senyum")],
    "jalan_tertawa": [(0.8, "diam", "tertawa")],
    "mancing_duduk": [(1.1, "mancing_duduk", "senyum"),
                      (1.0, "mancing_duduk", "lega")],
    "mancing_kaget": [(0.4, "mancing_duduk", "senyum"),
                      (0.8, "mancing_duduk_kaget", "kaget"),
                      (0.9, "mancing_duduk_kaget", "heran")],
    "mancing_berdiri": [(0.9, "mancing_berdiri", "senyum"),
                        (0.85, "mancing_berdiri", "tegang")],
    "mancing_tarik": [(0.5, "mancing_berdiri", "tegang"),
                      (0.8, "mancing_tarik", "kaget"),
                      (0.8, "mancing_tarik", "bangga")],
    "duduk_tertawa": [(0.65, "duduk_santai", "tertawa"),
                      (0.6, "duduk_santai", "bangga")],
}


def _campur_pose(a, b, k):
    hasil = {}
    for kunci in a:
        va, vb = a[kunci], b[kunci]
        if kunci == "lengan":
            hasil[kunci] = {}
            for s in va:
                ta, aa, ja = va[s]
                tb, ab, jb = vb[s]
                hasil[kunci][s] = (
                    tuple(_lerp(ta[i], tb[i], k) for i in range(3)),
                    tuple(_lerp(aa[i], ab[i], k) for i in range(3)),
                    jb if k > 0.5 else ja)
        elif kunci == "kaki":
            hasil[kunci] = {s: tuple(_lerp(va[s][i], vb[s][i], k)
                                     for i in range(3)) for s in va}
        elif isinstance(va, tuple):
            hasil[kunci] = tuple(_lerp(va[i], vb[i], k)
                                 for i in range(len(va)))
        else:
            hasil[kunci] = vb if k > 0.5 else va
    return hasil


def _pose_seq(k, seq_nama, t, ctx=None):
    seq = SEQ[seq_nama]
    total = sum(d for d, _, _ in seq)
    tt = t % total
    acc = 0.0
    for i, (d, jenis, emosi) in enumerate(seq):
        if tt < acc + d or i == len(seq) - 1:
            sisa = acc + d - tt
            jenis2, emosi2 = seq[(i + 1) % len(seq)][1:]
            if sisa < 0.45 and len(seq) > 1:
                u = 1.0 - sisa / 0.45
                if u < 0.18:  # anticipation
                    kk = -0.10 * _halus5(u / 0.18)
                else:  # overshoot easeOutBack, easing beda dari kamera
                    kk = -0.10 + 1.10 * _ease_back((u - 0.18) / 0.82)
                return (_campur_pose(_pose(k, jenis, ctx),
                                     _pose(k, jenis2, ctx), kk),
                        emosi2 if kk > 0.5 else emosi)
            return _pose(k, jenis, ctx), emosi
        acc += d
    return _pose(k, seq[0][1], ctx), seq[0][2]


# ================= JORAN + SENAR DINAMIS =================
# Joran = kurva 7 titik, radius titik menirus; titik diinterpolasi
# antar varian builder (santai/angkat/tarik/lempar) tiap frame.
def _resample(titik, n=7):
    pts = [Vector(p) for p in titik]
    seg = [(pts[i + 1] - pts[i]).length for i in range(len(pts) - 1)]
    total = sum(seg)
    hasil = []
    for j in range(n):
        d = total * j / (n - 1)
        acc = 0.0
        for i, L in enumerate(seg):
            if acc + L >= d or i == len(seg) - 1:
                k = 0.0 if L == 0 else min(1.0, (d - acc) / L)
                hasil.append(pts[i].lerp(pts[i + 1], k))
                break
            acc += L
    return hasil


JORAN_GRIP = {
    "santai": (Vector(B.JORAN_SANTAI[1]), Vector(B.JORAN_SANTAI[2])),
    "angkat": (Vector(B.JORAN_ANGKAT[1]), Vector(B.JORAN_ANGKAT[2])),
    "tarik": (Vector(B.JORAN_TARIK[1]), Vector(B.JORAN_TARIK[2])),
    "lempar": (Vector(B.JORAN_LEMPAR[1]), Vector(B.JORAN_LEMPAR[2])),
}
JORAN_VAR = {
    "sandar_cuci": _resample([(x - 0.55, y + 0.95, z)
                              for x, y, z in B.JORAN_SANDAR]),
    "santai": _resample(B.JORAN_SANTAI[0]),
    "angkat": _resample(B.JORAN_ANGKAT[0]),
    "tarik": _resample(B.JORAN_TARIK[0]),
    "lempar": _resample(B.JORAN_LEMPAR[0]),
    "sandar": _resample(B.JORAN_SANDAR),
}
_joran_cu = bpy.data.curves.new("joran_anim", "CURVE")
_joran_cu.dimensions = "3D"
_joran_cu.bevel_depth = 0.027
_joran_cu.bevel_resolution = 4
_joran_cu.use_fill_caps = True
_sp = _joran_cu.splines.new("POLY")
_sp.points.add(6)
for _i, _p in enumerate(_sp.points):
    _p.radius = _lerp(1.0, 0.30, _i / 6)
_joran_cu.materials.append(B._mat_joran)
JORAN_ANIM = bpy.data.objects.new("joran_anim", _joran_cu)
scene.collection.objects.link(JORAN_ANIM)
# gagang + reel mengikuti genggaman pertama
GAGANG = KT.kapsul("joran_anim_gagang", 0.033, 0.031, 0.34,
                   B._mat_gagang)
REEL = KT.bola("joran_anim_reel", (0.055, 0.035, 0.055),
               B.coating(KT.bahan((0.75, 0.20, 0.16), 0.25, 40, 0.06), 1.0),
               seg=20)
_senar_cu = bpy.data.curves.new("senar_anim", "CURVE")
_senar_cu.dimensions = "3D"
_senar_cu.bevel_depth = 0.0045
_senar_cu.bevel_resolution = 2
_senar_cu.use_fill_caps = True
_ssp = _senar_cu.splines.new("POLY")
_ssp.points.add(2)
_senar_cu.materials.append(B._mat_senar)
SENAR_ANIM = bpy.data.objects.new("senar_anim", _senar_cu)
scene.collection.objects.link(SENAR_ANIM)
B.sembunyi(B.JORAN, True)  # joran still builder tidak dipakai animasi

JORAN_STATE = {"titik_dunia": None, "ujung": None, "grip": None}


def _titik_joran(mode, u, t):
    """Titik lokal pinggang (atau dunia untuk sandar) + grip."""
    if mode in ("sandar", "sandar_cuci"):
        return [Vector(p) for p in JORAN_VAR[mode]], None
    if mode == "santai":
        a, b, k = "santai", "angkat", 0.12 + 0.10 * math.sin(t * 1.7)
    elif mode == "angkat":
        a, b = "santai", "angkat"
        k = _ease_back(_ss(u / 0.38)) if u < 0.38 else \
            1.0 + 0.05 * math.sin(t * 6.0) * math.exp(-(u - 0.38) * 3)
    elif mode == "tarik":
        a, b = "santai", "tarik"
        k = _ss((u - 0.12) / 0.30) + 0.06 * math.sin(t * 14.0) * _ss(u)
    elif mode == "lempar":
        if u < 0.34:  # ancang ke belakang (anticipation)
            a, b, k = "santai", "lempar", _halus5(u / 0.34)
        elif u < 0.52:  # ayun ke depan cepat
            a, b, k = "lempar", "angkat", _ss((u - 0.34) / 0.18)
        else:  # settle ke santai, ujung bergetar (overlap)
            a, b = "angkat", "santai"
            k = _halus5((u - 0.52) / 0.48)
    elif mode == "diam_sandar":
        return [Vector(p) for p in JORAN_VAR["sandar"]], None
    else:
        a, b, k = "santai", "santai", 0.0
    kk = max(-0.15, min(1.15, k))
    titik = [JORAN_VAR[a][i].lerp(JORAN_VAR[b][i], kk) for i in range(7)]
    grip = tuple(JORAN_GRIP[a][j].lerp(JORAN_GRIP[b][j], kk)
                 for j in range(2))
    if mode == "lempar" and u >= 0.52:  # getar ujung sesudah lempar
        titik[6] += Vector((0, 0, 0.05 * math.sin(t * 22.0) *
                            math.exp(-(u - 0.52) * 6)))
        titik[5] += Vector((0, 0, 0.03 * math.sin(t * 22.0 - 0.6) *
                            math.exp(-(u - 0.52) * 6)))
    return titik, grip


def pasang_joran(mode, u, t):
    """Posisikan joran+senar; return (ujung dunia, grip lokal)."""
    if mode == "none":
        for o in (JORAN_ANIM, GAGANG, REEL, SENAR_ANIM):
            o.hide_render = True
        JORAN_STATE.update(titik_dunia=None, ujung=None, grip=None)
        return None, None
    titik, grip = _titik_joran(mode, u, t)
    k = CAST["dullah"]
    if grip is not None:
        # pangkal joran dipendekkan: tidak menembus badan/sabuk/kepala
        titik[0] = titik[0].lerp(titik[1], 0.88)
    bpy.context.view_layer.update()
    if grip is None:
        titik_dunia = titik
        for o in (JORAN_ANIM, GAGANG, REEL):
            o.parent = None
            o.matrix_parent_inverse.identity()
        lokal = titik_dunia
    else:
        for o in (JORAN_ANIM, GAGANG, REEL):
            o.parent = k.pinggang
            o.matrix_parent_inverse.identity()
            o.location = (0, 0, 0)
            o.rotation_euler = (0, 0, 0)
            o.scale = (1, 1, 1)
        lokal = titik
        m = k.pinggang.matrix_world
        titik_dunia = [m @ p for p in titik]
        grip = (tuple(grip[0]), tuple(grip[1]))
    for p, q in zip(_sp.points, lokal):
        p.co = (q.x, q.y, q.z, 1.0)
    d = (lokal[1] - lokal[0])
    GAGANG.location = lokal[0]
    GAGANG.rotation_euler = Vector((0, 0, -1)).rotation_difference(
        d.normalized()).to_euler()
    GAGANG.scale = (1, 1, max(0.2, d.length / 0.34))
    REEL.location = lokal[1] + Vector((0.10, 0.10, -0.17))
    for o in (JORAN_ANIM, GAGANG, REEL):
        o.hide_render = False
    JORAN_STATE.update(titik_dunia=titik_dunia, ujung=titik_dunia[-1],
                       grip=grip)
    return titik_dunia[-1], grip


def pasang_senar_anim(ke, tegang=1.0):
    ujung = JORAN_STATE["ujung"]
    if ujung is None or ke is None:
        SENAR_ANIM.hide_render = True
        return
    ke = Vector(ke)
    mulai = ujung + (ke - ujung).normalized() * 0.05
    tengah = mulai.lerp(ke, 0.5)
    tengah.z -= (1.0 - tegang) * 0.16 * (ke - mulai).length
    for p, q in zip(_ssp.points, (mulai, tengah, ke)):
        p.co = (q.x, q.y, q.z, 1.0)
    SENAR_ANIM.hide_render = False


# ================= PROPS HIDUP =================
# gabus diperbesar + diterangkan (cacat still 33 kecil gelap)
B.GABUS.scale = (1.55, 1.55, 1.55)
for _o in B.GABUS.children_recursive:
    if "_badan" in _o.name or "_kepala" in _o.name:
        _o.data.materials.clear()
        _o.data.materials.append(B.coating(
            KT.bahan((0.48, 0.58, 0.34), 0.28, 9, 0.3, emisi=0.10), 0.95))
# rok khimar: kelim diangkat supaya tidak tenggelam di tanah
for _o in bpy.data.objects:
    if _o.name.startswith(("sari_rok", "lastri_rok")):
        _o.location.z += 0.13
# foreground dressing tambahan (cacat rumput kosong 10/26/33)
B.rumpun_tepi("bunga_fg_barat1", (22.9, -24.9, 0), 1.25)
B.rumpun_tepi("bunga_fg_barat2", (22.7, -20.6, 0), 1.15,
              bunga=(0.98, 0.85, 0.25))
B.rumpun_tepi("bunga_fg_pos", (-1.7, -18.9, 0), 1.1)
KT.bola("batu_fg_barat", (0.34, 0.28, 0.19), B.BATU, None,
        (22.55, -23.65, 0.03), (0, 0, rad(30)), seg=24)
KT.bola("batu_fg_pos", (0.30, 0.25, 0.17), B.BATU, None,
        (-1.9, -14.6, 0.03), (0, 0, rad(70)), seg=24)

_IKAN_BASE = []
for _o in list(B.IKAN_KUMPUL.children):
    _IKAN_BASE.append((_o, tuple(_o.location), tuple(_o.rotation_euler)))
for _o in bpy.data.objects:
    if _o.name in ("pinus.012", "pinus.013"):
        _o.hide_render = True
        _o.hide_viewport = True
        _o.location.y -= 6.0
    if _o.name.startswith("akar_cabang"):
        _o.hide_render = True
        _o.hide_viewport = True
        _o.location.y -= 3.0
    if _o.name.startswith("akar_daun"):
        _o.scale = (0.62, 0.62, 0.62)
        _o.location.z += 0.48
        _o.location.y += 0.55
_DAUN_GOyang = [o for o in bpy.data.objects
                if o.name.startswith(("akar_daun", "bunga_tepi",
                                      "bunga_fg", "bunga_eceng"))]
_ECENG = [o for o in bpy.data.objects if o.name.startswith("bunga_eceng")
          and o.type == "EMPTY"]
_RIAK_TETAP = [o for o in B.RIAK_TETAP.children]


def hidup(tg, bawah_air=False):
    """Ikan berenang, riak bergerak, daun/eceng bergoyang."""
    for i, (o, loc, rot) in enumerate(_IKAN_BASE):
        f = _fase(o.name) * 6.28
        r = 0.16 + 0.10 * math.sin(f)
        o.location = (loc[0] + r * math.cos(tg * 0.55 + f),
                      loc[1] + r * math.sin(tg * 0.55 + f),
                      loc[2] + 0.03 * math.sin(tg * 1.6 + f * 2))
        o.rotation_euler = (rot[0], rot[1] + 0.18 * math.sin(tg * 3.2 + f),
                            rot[2] + 0.35 * math.sin(tg * 0.55 + f + 1.2))
    for i, o in enumerate(_RIAK_TETAP):
        s = 1.0 + 0.16 * math.sin(tg * 1.9 + i * 1.7)
        o.scale = (s, s, 1)
    for i, o in enumerate(_DAUN_GOyang):
        o.rotation_euler.z = 0.02 * math.sin(tg * 1.8 + i * 2.4)
        o.rotation_euler.x = 0.014 * math.sin(tg * 2.3 + i * 1.9)
    for i, o in enumerate(_ECENG):
        o.location.z = 0.055 + 0.012 * math.sin(tg * 2.1 + i * 2.0)
    # tumpukan sandal bergoyang halus di arus
    B.TUMPUKAN.rotation_euler.z = 0.012 * math.sin(tg * 0.9)
    # riak aksi membesar-mengecil berdenyut
    s = 1.0 + 0.22 * math.sin(tg * 3.4)
    B.RIAK_AKSI.scale = (s, s, 1)


# sore: matahari + langit menghangat (shot 42/45/46)
_RAMP_PAGI = None
for _n in B.LANGIT_PAGI.node_tree.nodes:
    if _n.type == "VALTORGB":
        _RAMP_PAGI = _n
_HORIZON_PAGI = tuple(_RAMP_PAGI.color_ramp.elements[0].color)
_ZENITH_PAGI = tuple(_RAMP_PAGI.color_ramp.elements[1].color)


def set_sore(k):
    B.SUN.data.color = tuple(_lerp(a, b, k) for a, b in
                             zip((1.0, 0.92, 0.78), (1.0, 0.62, 0.34)))
    B.SUN.data.energy = _lerp(3.6, 2.7, k)
    _RAMP_PAGI.color_ramp.elements[0].color = tuple(
        _lerp(a, b, k) for a, b in
        zip(_HORIZON_PAGI, (*KT.linear((0.98, 0.62, 0.34))[:3], 1)))
    _RAMP_PAGI.color_ramp.elements[1].color = tuple(
        _lerp(a, b, k) for a, b in
        zip(_ZENITH_PAGI, (*KT.linear((0.30, 0.42, 0.78))[:3], 1)))


# ================= SHOT 46 (pack 96,4 dtk) =================
AKAR = (28.3, -21.6)
SEAT = (24.7, -22.6)
BERDIRI = (24.55, -22.6)
KAM = (20.5, -24.8)  # arah kamera darat (anak tertawa hadap sini)


def S(x, y, hadap, seq, move=None):
    return (x, y, hadap, seq, move)


SHOTS = []


def shot(nama, dur, cast, cam, gerak=((0, 0, 0), (0, 0, 0), 0),
         mode="", speaker=None, shake=0.0, sore=0.0, **params):
    SHOTS.append(dict(nama=nama, dur=dur, cast=cast, cam=cam,
                      gerak=gerak, mode=mode, speaker=speaker,
                      shake=shake, sore=sore, params=params))


DORONG = ((0.35, 0.30, 0.04), (0.10, 0.08, 0.01), 3)
GESER = ((0.55, 0.12, 0.05), (0.35, 0.05, 0.0), 2)
TURUN = ((0.25, 0.20, -0.38), (0.05, 0.05, -0.06), 2)
NAIK = ((-0.45, -0.35, 0.55), (0.05, 0.05, 0.08), -3)

# 1 hook sandal nyangkut close-up, dolly-in
shot("01_hook_sandal", 3.9,
     {"dullah": S(*SEAT, AKAR, "mancing_kaget")},
     ((28.9, -23.9, 1.55), (26.35, -22.35, 1.02), 26),
     ((-0.55, 0.45, -0.05), (-0.15, 0.10, 0.0), 5),
     mode="sandal_gantung", sandal="SANDAL_GANTUNG", joran="angkat",
     audit_cast=[], utama_pos=(26.4, -22.35, 0.9))
# 2 wajah Dullah melongo reaction beat
shot("02_dullah_melongo", 1.5,
     {"dullah": S(*SEAT, (27.6, -21.1), "kaget")},
     ((27.15, -21.05, 1.50), (24.72, -22.58, 1.08), 36),
     DORONG, mode="pelampung_diam", joran="sandar", duduk=True)
# 3 wide tepi sungai — PERBAIKAN: kamera dekat, subjek besar
shot("03_wide_mancing", 2.0,
     {"dullah": S(*SEAT, AKAR, "mancing_duduk")},
     ((26.55, -20.45, 1.55), (24.85, -22.55, 0.88), 16),
     TURUN, mode="pelampung_bob", joran="santai")
# 4 anak-anak datang berlari kecil
shot("04_anak_datang", 2.0,
     {"dullah": S(*SEAT, AKAR, "mancing_duduk"),
      "rian": S(21.6, -20.4, None, "jalan", (2.0, -1.1)),
      "sari": S(21.4, -25.2, None, "jalan", (2.1, 1.3))},
     ((28.35, -20.15, 1.80), (24.6, -22.5, 0.92), 18),
     GESER, mode="pelampung_bob", joran="santai")
# 5 lempar umpan kedua, joran melengkung, pan pelampung
shot("05_lempar_umpan", 1.6,
     {"dullah": S(*BERDIRI, AKAR, "mancing_berdiri"),
      "rian": S(23.7, -21.55, (27.6, -21.6), "tunjuk_atas"),
      "sari": S(23.65, -23.8, (27.6, -21.6), "tertawa_atas")},
     ((27.7, -20.55, 1.70), (25.0, -22.45, 1.0), 19),
     ((0.30, -0.55, 0.05), (0.55, -0.35, 0.0), 2),
     mode="lempar", joran="lempar", pelampung_ke=(28.25, -21.85))
# 6 pelampung bergoyang close-up
shot("06_pelampung_goyang", 2.2,
     {"dullah": S(*SEAT, AKAR, "mancing_duduk")},
     ((29.35, -20.55, 0.85), (28.2, -21.85, 0.12), 42),
     DORONG, mode="pelampung_bob_cu", joran="santai", audit_cast=[],
     utama_pos=(28.25, -21.85, 0.1))
# 7 tarik! joran melengkung keras, shake kecil
shot("07_tarik", 1.5,
     {"dullah": S(*BERDIRI, AKAR, "mancing_tarik"),
      "rian": S(23.7, -21.55, AKAR, "kaget"),
      "sari": S(23.65, -23.8, AKAR, "kaget")},
     ((28.45, -20.3, 1.75), (25.0, -22.5, 0.98), 20),
     DORONG, mode="tarik", joran="tarik", shake=0.012)
# 8 sandal sebelahnya naik
shot("08_sandal_sebelahnya", 2.4,
     {"dullah": S(*SEAT, AKAR, "mancing_kaget"),
      "rian": S(23.30, -21.05, KAM, "tertawa_atas"),
      "sari": S(23.35, -23.95, KAM, "tertawa_atas")},
     ((28.55, -20.45, 1.82), (25.0, -22.55, 0.98), 20),
     ((-0.2, 0.25, 0.10), (0.0, 0.0, 0.06), 2),
     mode="sandal_gantung", sandal="SANDAL_SEBELAH", joran="angkat",
     sandal_tanah=True)
# 9 anak-anak tertawa tangan ke atas
shot("09_anak_tertawa", 1.4,
     {"dullah": S(*SEAT, AKAR, "mancing_kaget"),
      "rian": S(23.42, -21.30, KAM, "tertawa_atas"),
      "sari": S(23.52, -23.72, KAM, "tertawa_atas")},
     ((22.15, -24.75, 1.50), (24.35, -22.75, 0.92), 23),
     DORONG, mode="sandal_gantung", sandal="SANDAL_GANTUNG",
     joran="angkat")
# 10 Bu Lastri datang dialog formasi V — foreground keranjang
shot("10_bu_lastri_dialog", 2.0,
     {"dullah": S(24.55, -22.75, (25.2, -23.95), "bicara_heran"),
      "lastri": S(25.2, -23.95, (23.2, -25.6), "bicara"),
      "rian": S(23.78, -21.72, (25.2, -23.95), "tunjuk")},
     ((22.35, -25.65, 1.55), (24.35, -23.35, 0.95), 23),
     GESER, mode="dialog", joran="sandar", speaker="lastri",
     keranjang=(23.55, -24.75))
# 11 Dullah garuk kepala caping miring reaction
shot("11_garuk_kepala", 1.8,
     {"dullah": S(*SEAT, (27.6, -21.3), "heran"),
      "rian": S(23.20, -21.90, KAM, "tertawa_atas"),
      "sari": S(23.52, -23.72, KAM, "tertawa")},
     ((27.3, -20.9, 1.55), (24.72, -22.58, 1.05), 30),
     DORONG, mode="pelampung_diam", joran="sandar", duduk=True)
# 12 lemparan ketiga lebih jauh, orbit kecil
shot("12_lempar_ketiga", 2.0,
     {"dullah": S(*BERDIRI, AKAR, "mancing_berdiri"),
      "rian": S(23.7, -21.55, (28.6, -20.9), "tunjuk_atas"),
      "sari": S(23.65, -23.8, (28.6, -20.9), "kaget")},
     ((28.7, -24.6, 1.90), (25.2, -22.3, 1.02), 19),
     ((-0.55, 1.15, -0.08), (0.25, 0.45, 0.0), 2),
     mode="lempar", joran="lempar", pelampung_ke=(28.65, -20.95))
# 13 pelampung tenggelam cepat close-up
shot("13_pelampung_tenggelam", 1.6,
     {"dullah": S(*SEAT, AKAR, "mancing_duduk")},
     ((29.7, -19.9, 0.90), (28.6, -20.95, 0.10), 44),
     DORONG, mode="pelampung_tenggelam", joran="santai", audit_cast=[],
     utama_pos=(28.65, -20.95, 0.1))
# 14 sandal anak kecil naik
shot("14_sandal_anak", 2.2,
     {"dullah": S(*SEAT, AKAR, "mancing_kaget"),
      "rian": S(23.45, -20.95, (26.8, -22.4), "tunjuk_atas"),
      "sari": S(23.40, -24.05, KAM, "tertawa_atas")},
     ((28.55, -20.45, 1.82), (25.0, -22.55, 0.98), 19),
     ((-0.2, 0.25, 0.10), (0.0, 0.0, 0.06), 2),
     mode="sandal_gantung", sandal="SANDAL_ANAK", joran="angkat")
# 15 wajah Dullah heran zoom pelan (reaction close)
shot("15_dullah_heran", 1.5,
     {"dullah": S(*SEAT, (27.6, -21.2), "heran")},
     ((27.35, -21.15, 1.48), (24.72, -22.58, 1.10), 34),
     ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0), 9),
     mode="sandal_gantung", sandal="SANDAL_ANAK", joran="sandar",
     duduk=True)
# 16 Rian menunjuk akar pohon
shot("16_rian_tunjuk_akar", 2.4,
     {"dullah": S(*SEAT, (27.9, -21.4), "mancing_duduk"),
      "rian": S(23.95, -19.85, AKAR, "tunjuk")},
     ((28.5, -24.9, 1.78), (25.3, -21.9, 0.85), 20),
     ((0.45, 0.55, -0.15), (0.75, 0.35, -0.25), 3),
     mode="pelampung_bob", joran="santai")
# 17 bawah air: tumpukan sandal di akar, ikan berkumpul
shot("17_bawah_air_akar", 2.6, {},
     ((27.35, -20.35, -0.30), (28.75, -21.85, -0.26), 27),
     ((0.55, -0.45, -0.03), (0.25, -0.25, 0.0), 2),
     mode="bawah_air")
# 18 ikan kecil menghindar dari sandal, tracking bawah air
shot("18_ikan_menghindar", 2.0, {},
     ((27.15, -23.15, -0.28), (28.7, -21.75, -0.26), 27),
     ((0.35, 0.85, 0.02), (0.15, 0.45, 0.0), 2),
     mode="bawah_air")
# 19 Sari dialog: sungainya penuh sandal
shot("19_sari_dialog", 1.8,
     {"sari": S(24.85, -23.85, (23.1, -25.4), "bicara_heran"),
      "dullah": S(24.55, -22.65, (24.85, -23.85), "dengar"),
      "rian": S(23.7, -21.6, (24.85, -23.85), "angguk")},
     ((21.8, -26.15, 1.55), (24.6, -23.3, 0.92), 24),
     GESER, mode="dialog", joran="sandar", speaker="sari")
# 20 Pak RT datang menepuk bahu, formasi V
shot("20_pakrt_datang", 2.2,
     {"pakrt": S(22.95, -20.15, None, "jalan", (0.95, -0.85)),
      "dullah": S(*SEAT, (23.6, -21.2), "mancing_duduk"),
      "rian": S(23.30, -24.25, (23.9, -21.6), "diam"),
      "sari": S(24.85, -24.55, (23.9, -21.6), "diam")},
     ((28.4, -20.2, 1.82), (24.5, -22.4, 0.95), 19),
     GESER, mode="pelampung_bob", joran="santai")
# 21 Pak RT: kita bersihkan sama-sama, angguk semua
shot("21_bersihkan_sama", 2.4,
     {"pakrt": S(24.85, -21.15, (22.6, -24.3), "bicara"),
      "dullah": S(24.45, -23.15, (24.85, -21.15), "angguk"),
      "rian": S(23.30, -23.90, (24.85, -21.15), "angguk"),
      "sari": S(25.35, -24.35, (24.85, -21.15), "angguk"),
      "lastri": S(24.15, -25.00, (24.85, -21.15), "angguk")},
     ((20.85, -26.45, 1.78), (24.45, -23.1, 0.95), 20),
     DORONG, mode="dialog", joran="sandar", speaker="pakrt")
# 22 Dullah gulung celana, turun ke batu tepi
shot("22_gulung_celana", 2.0,
     {"dullah": S(25.15, -22.35, AKAR, "gulung"),
      "rian": S(23.7, -21.6, AKAR, "tunjuk_bawah"),
      "sari": S(23.85, -23.6, AKAR, "diam")},
     ((28.35, -20.35, 1.72), (25.0, -22.45, 0.85), 21),
     TURUN, mode="dialog", joran="sandar")
# 23 tangan mengangkat sandal pertama dari akar close-up
shot("23_angkat_sandal", 1.6,
     {"dullah": S(25.35, -21.95, AKAR, "bungkuk")},
     ((27.95, -24.55, 1.35), (25.75, -21.95, 0.72), 30),
     DORONG, mode="angkat_sandal_tangan", joran="sandar",
     keranjang=(24.3, -23.6))
# 24 anak-anak estafet sandal ke keranjang
shot("24_estafet_sandal", 2.0,
     {"rian": S(24.95, -20.75, None, "jalan_bawa", (-1.45, -2.75)),
      "sari": S(25.35, -24.45, None, "jalan_bawa", (-0.25, 1.35)),
      "dullah": S(25.35, -21.95, AKAR, "bungkuk"),
      "lastri": S(23.90, -24.95, (24.3, -23.6), "hitung")},
     ((21.6, -25.7, 1.72), (24.55, -22.9, 0.90), 20),
     GESER, mode="estafet", joran="sandar", keranjang=(24.3, -23.6))
# 25 Bu Lastri menghitung sandal
shot("25_lastri_hitung", 1.8,
     {"lastri": S(24.85, -24.55, (22.4, -26.2), "hitung"),
      "rian": S(23.65, -23.4, (24.85, -24.55), "dengar"),
      "sari": S(24.7, -23.55, (24.85, -24.55), "dengar")},
     ((21.9, -26.6, 1.55), (24.45, -24.1, 0.88), 24),
     DORONG, mode="dialog", joran="sandar", speaker="lastri",
     keranjang=(24.15, -23.95), isi=True)
# 26 keranjang penuh — PERBAIKAN foreground: kamera dekat rendah
shot("26_keranjang_penuh", 2.2,
     {"dullah": S(*SEAT, (24.35, -23.55), "duduk_tertawa"),
      "lastri": S(24.85, -24.7, KAM, "tunjuk_bawah"),
      "rian": S(23.4, -22.3, KAM, "tertawa_atas"),
      "sari": S(25.45, -23.7, KAM, "tertawa_atas")},
     ((22.5, -25.85, 1.50), (24.35, -23.55, 0.90), 22),
     ((0.45, 0.35, 0.10), (0.10, 0.05, 0.0), 3),
     mode="keranjang_penuh", joran="sandar",
     keranjang=(23.95, -24.1), isi=True, keranjang_skala=1.38)
# 27 Dullah lap keringat senyum reaction
shot("27_lap_keringat", 1.5,
     {"dullah": S(*SEAT, (27.6, -21.3), "lap"),
      "rian": S(23.20, -21.90, KAM, "tertawa"),
      "sari": S(23.52, -23.72, KAM, "tertawa")},
     ((27.3, -20.95, 1.55), (24.72, -22.58, 1.05), 30),
     DORONG, mode="dialog", joran="sandar", duduk=True)
# 28 akar bersih, ikan kembali berkumpul bawah air
shot("28_akar_bersih", 2.4, {},
     ((27.3, -20.3, -0.30), (28.8, -21.9, -0.24), 27),
     ((0.6, -0.5, 0.04), (0.3, -0.3, 0.02), 2),
     mode="bawah_air_bersih")
# 29 Dullah lempar umpan lagi
shot("29_lempar_lagi", 2.0,
     {"dullah": S(*BERDIRI, AKAR, "mancing_berdiri"),
      "rian": S(23.7, -21.55, (28.25, -21.85), "tunjuk_atas"),
      "sari": S(23.65, -23.8, (28.25, -21.85), "tertawa_atas"),
      "lastri": S(23.25, -25.35, AKAR, "diam")},
     ((27.7, -20.55, 1.70), (25.0, -22.45, 1.0), 19),
     ((0.30, -0.55, 0.05), (0.55, -0.35, 0.0), 2),
     mode="lempar", joran="lempar", pelampung_ke=(28.25, -21.85))
# 30 hening pelampung diam, semua menahan napas
shot("30_hening", 1.6,
     {"dullah": S(*SEAT, AKAR, "mancing_duduk"),
      "rian": S(23.45, -21.95, (28.25, -21.85), "tegang"),
      "sari": S(23.65, -23.8, (28.25, -21.85), "tegang")},
     ((28.9, -20.6, 1.35), (26.6, -22.1, 0.55), 24),
     ((0.0, 0.0, 0.0), (0.0, 0.0, 0.0), 6),
     mode="pelampung_diam_tegang", joran="santai")
# 31 pelampung disambar tenggelam close-up
shot("31_disambar", 1.4,
     {"dullah": S(*SEAT, AKAR, "mancing_kaget")},
     ((29.55, -20.35, 0.88), (28.25, -21.85, 0.10), 44),
     DORONG, mode="pelampung_sambar", joran="santai", shake=0.008,
     audit_cast=[], utama_pos=(28.25, -21.85, 0.1))
# 32 joran melengkung besar, Dullah berdiri, shake
shot("32_joran_melengkung", 2.2,
     {"dullah": S(*BERDIRI, AKAR, "mancing_tarik"),
      "rian": S(23.7, -21.55, AKAR, "kaget"),
      "sari": S(23.65, -23.8, AKAR, "kaget"),
      "lastri": S(23.15, -25.45, AKAR, "heran")},
     ((27.65, -20.6, 1.68), (25.0, -22.5, 1.0), 20),
     DORONG, mode="tarik", joran="tarik", shake=0.016)
# 33 gabus besar melompat — PERBAIKAN: gabus besar terang dekat,
#    Dullah tidak tertutup anak, foreground ember/rumpun
shot("33_gabus_melompat", 2.4,
     {"dullah": S(*BERDIRI, AKAR, "mancing_tarik"),
      "rian": S(23.95, -21.60, KAM, "tertawa_atas"),
      "sari": S(23.85, -24.20, KAM, "tertawa_atas")},
     ((25.15, -25.95, 1.50), (25.55, -22.85, 1.02), 21),
     ((0.35, 0.30, 0.14), (0.30, 0.10, 0.10), 2),
     mode="gabus_lompat", joran="tarik", shake=0.010,
     ember=(23.15, -24.35))
# 34 anak-anak sorak tangan ke atas
shot("34_anak_sorak", 1.8,
     {"rian": S(23.65, -21.15, KAM, "tertawa_atas"),
      "sari": S(23.65, -24.05, KAM, "tertawa_atas"),
      "dullah": S(*BERDIRI, AKAR, "mancing_tarik")},
     ((21.3, -25.3, 1.58), (24.45, -22.7, 0.95), 23),
     DORONG, mode="gabus_lompat", joran="tarik")
# 35 Dullah angkat ikan bangga dialog
shot("35_angkat_ikan_bangga", 2.0,
     {"dullah": S(24.55, -22.7, (22.3, -25.2), "angkat_ikan"),
      "rian": S(23.65, -21.6, (24.55, -22.7), "tertawa_atas"),
      "sari": S(23.7, -23.95, (24.55, -22.7), "tertawa_atas")},
     ((21.75, -25.55, 1.60), (24.5, -22.75, 1.0), 23),
     GESER, mode="gabus_tangan", joran="sandar", speaker="dullah")
# 36 ikan masuk ember ekor menggelepar close-up ember
shot("36_ikan_ember", 2.2,
     {"dullah": S(24.75, -22.15, (24.35, -21.45), "bungkuk"),
      "rian": S(23.45, -20.35, (24.35, -21.45), "tunjuk_bawah"),
      "sari": S(23.95, -23.15, (24.35, -21.45), "tertawa")},
     ((21.85, -24.65, 1.38), (24.4, -21.7, 0.55), 25),
     DORONG, mode="gabus_ember", joran="sandar", ember=(24.35, -21.45))
# 37 warga cuci sandal di tepi wide berlapis
shot("37_cuci_sandal", 2.0,
     {"dullah": S(25.35, -21.95, AKAR, "cuci"),
      "lastri": S(25.15, -23.55, AKAR, "cuci"),
      "rian": S(23.65, -20.05, AKAR, "cuci"),
      "sari": S(24.15, -25.05, AKAR, "cuci"),
      "pakrt": S(23.15, -22.65, AKAR, "diam")},
     ((21.7, -25.85, 1.85), (25.0, -22.7, 0.80), 19),
     GESER, mode="cuci", joran="sandar_cuci", keranjang=(24.3, -23.6),
     isi=True)
# 38 sandal pajang pagar pos — PERBAIKAN: dekat, aspal minim,
#    tracking menyusuri pagar
shot("38_pajang_sandal", 2.4,
     {"pakrt": S(-2.55, -15.55, (-3.5, -16.3), "tunjuk"),
      "rian": S(-2.60, -17.55, (-0.6, -19.6), "tertawa_atas")},
     ((-1.55, -18.35, 1.22), (-3.50, -16.70, 0.72), 20),
     ((0.10, 0.95, 0.10), (0.0, 0.75, 0.05), 1),
     mode="pos")
# 39 close-up papan teks menyatu panel
shot("39_papan_pengingat", 2.6,
     {"pakrt": S(-2.62, -18.45, (-3.7, -16.5), "tunjuk"),
      "rian": S(-2.72, -14.95, (-3.7, -16.5), "tunjuk_atas")},
     ((0.15, -15.05, 1.72), (-3.66, -16.55, 1.38), 29),
     ((-0.35, -0.30, 0.02), (0.0, 0.0, 0.0), 4),
     mode="pos", speaker="pakrt", audit_cast=[],
     utama_pos=(-3.66, -16.5, 1.42))
# 40 Pak RT menunjuk papan dialog penutup formasi V
shot("40_pakrt_penutup", 1.8,
     {"pakrt": S(-2.75, -17.85, (-0.4, -19.8), "bicara"),
      "dullah": S(-2.55, -15.25, (-2.75, -17.85), "angguk"),
      "rian": S(-2.30, -16.55, (-2.75, -17.85), "dengar"),
      "sari": S(-2.35, -18.95, (-2.75, -17.85), "dengar")},
     ((-0.15, -20.15, 1.62), (-2.85, -16.95, 1.02), 23),
     GESER, mode="pos", speaker="pakrt")
# 41 foto gaya di depan pos, flash lembut
shot("41_foto_gaya", 2.0,
     {"dullah": S(-2.55, -16.15, (0.8, -16.4), "foto"),
      "rian": S(-2.45, -17.35, (0.8, -16.9), "foto"),
      "sari": S(-2.45, -15.05, (0.8, -15.9), "foto"),
      "pakrt": S(-2.55, -18.45, (0.8, -17.6), "lambai"),
      "lastri": S(-2.60, -13.80, (0.8, -15.2), "foto")},
     ((1.75, -16.55, 1.62), (-2.7, -16.45, 1.0), 22),
     DORONG, mode="pos_flash")
# 42 wide sungai bersih sore, ikan melompat jauh, crane naik
shot("42_sungai_bersih_sore", 2.2,
     {"dullah": S(*SEAT, AKAR, "mancing_duduk"),
      "rian": S(23.7, -21.55, AKAR, "diam"),
      "sari": S(23.65, -23.8, AKAR, "diam")},
     ((28.7, -19.6, 1.85), (24.9, -22.55, 0.90), 17),
     NAIK, mode="sore_ikan_lompat", joran="santai", sore=0.65)
# 43 anak-anak melambai ke kamera
shot("43_anak_melambai", 1.6,
     {"rian": S(23.80, -21.50, KAM, "lambai"),
      "sari": S(23.90, -23.90, KAM, "lambai"),
      "dullah": S(*SEAT, AKAR, "mancing_duduk")},
     ((21.4, -25.35, 1.58), (24.45, -22.7, 0.95), 23),
     DORONG, mode="pelampung_bob", joran="santai", sore=0.45)
# 44 Dullah tertawa mulut lubang lidah (reaction close)
shot("44_dullah_tertawa", 2.0,
     {"dullah": S(*SEAT, (27.6, -21.25), "tertawa"),
      "rian": S(23.15, -22.05, KAM, "tertawa_atas"),
      "sari": S(23.35, -23.55, KAM, "tertawa_atas")},
     ((27.25, -21.0, 1.52), (24.72, -22.58, 1.08), 32),
     DORONG, mode="dialog", joran="sandar", duduk=True, sore=0.55)
# 45 matahari sore di air riak berkilau
shot("45_sore_di_air", 2.4,
     {"dullah": S(*SEAT, AKAR, "mancing_duduk")},
     ((29.6, -24.9, 1.15), (27.6, -21.9, 0.35), 24),
     ((-0.4, 0.55, 0.22), (-0.3, 0.25, 0.05), 2),
     mode="pelampung_bob", joran="santai", sore=1.0,
     audit_cast=[], utama_pos=(28.25, -21.85, 0.1))
# 46 penutup wide desa+sungai fade kamera naik
shot("46_penutup_wide", 2.6,
     {"dullah": S(*SEAT, AKAR, "mancing_duduk"),
      "rian": S(23.7, -21.55, AKAR, "lambai"),
      "sari": S(23.65, -23.8, AKAR, "lambai"),
      "lastri": S(23.25, -25.35, AKAR, "diam"),
      "pakrt": S(23.35, -20.6, AKAR, "diam")},
     ((29.3, -19.2, 2.15), (24.7, -22.6, 0.92), 16),
     NAIK, mode="pelampung_bob", joran="santai", sore=0.85)


# speaker dialog per shot dari voice/lines.json (agen VO); narator
# tidak menggerakkan mulut karakter
_SPEAKER_SHOT = {
    "02": "dullah", "04": "rian", "05": "sari", "07": "dullah",
    "09": ("rian", "sari"), "10": "lastri", "11": "dullah",
    "13": "sari", "15": "dullah", "16": "rian", "19": "sari",
    "20": "pakrt", "21": "pakrt", "22": "dullah", "24": "rian",
    "25": "lastri", "27": "dullah", "30": "sari", "31": "rian",
    "32": "dullah", "34": ("rian", "sari"), "35": "dullah",
    "39": "pakrt", "40": "pakrt", "41": "sari",
    "43": ("rian", "sari"), "44": "dullah",
}
for _sh in SHOTS:
    _sh["speaker"] = _SPEAKER_SHOT.get(_sh["nama"][:2])

# ================= TIMELINE / LIPSYNC =================
def _muat_json(*path):
    for p in path:
        if os.path.exists(p):
            try:
                return json.load(open(p))
            except Exception as e:
                print("JSON_GAGAL", p, e, flush=True)
    return {}


TJ = _muat_json(os.path.join(BASE, "voice", "timeline.json"),
                os.path.join(BASE, "final", "timeline.json"),
                os.path.join(BASE, "timeline.json"))


def timeline():
    hasil = []
    batas = None
    if isinstance(TJ, dict) and isinstance(TJ.get("shots"), list) \
            and len(TJ["shots"]) >= len(SHOTS):
        if "start" in TJ["shots"][0] and "end" in TJ["shots"][0]:
            batas = [(int(round(float(s["start"]) * FPS)) + 1,
                      int(round(float(s["end"]) * FPS)))
                     for s in TJ["shots"][:len(SHOTS)]]
        else:
            batas = [(int(s["start_frame"]), int(s["end_frame"]))
                     for s in TJ["shots"][:len(SHOTS)]]
    elif isinstance(TJ, dict) and isinstance(TJ.get("chunks"), list) \
            and len(TJ["chunks"]) >= len(SHOTS) \
            and (TJ.get("total_frames") or TJ.get("total_frame")):
        ch = sorted(TJ["chunks"], key=lambda c: c.get("line", 0))
        mulai = [int(c["start_frame"]) for c in ch[:len(SHOTS)]]
        total = int(TJ.get("total_frames") or TJ.get("total_frame"))
        batas = [(mulai[i], (mulai[i + 1] - 1 if i + 1 < len(mulai)
                             else total)) for i in range(len(SHOTS))]
    if batas:
        total_vo = 0
        if isinstance(TJ, dict):
            total_vo = int(TJ.get("total_frames")
                           or TJ.get("total_frame")
                           or round(float(TJ.get("total_duration")
                                          or 0) * FPS))
        if total_vo > batas[-1][1]:
            batas[-1] = (batas[-1][0], total_vo)
        for sh, (s0, s1) in zip(SHOTS, batas):
            hasil.append((sh, s0, max(s0, s1)))
        return hasil
    total_vo = 0
    if isinstance(TJ, dict):
        total_vo = int(TJ.get("total_frames") or TJ.get("total_frame")
                       or round(float(TJ.get("total_duration") or 0) * FPS))
    skala = (total_vo / FPS) / sum(s["dur"] for s in SHOTS) \
        if total_vo else 1.0
    f = 1
    for sh in SHOTS:
        n = max(20, int(round(sh["dur"] * skala * FPS)))
        hasil.append((sh, f, f + n - 1))
        f += n
    return hasil


TL = timeline()
TOTAL_FRAME = TL[-1][2]
print("TIMELINE", "voice" if TJ else "pack-96.4dtk",
      "TOTAL_FRAME", TOTAL_FRAME, flush=True)

LIPSYNC = {}
LJ = _muat_json(os.path.join(BASE, "voice", "lipsync.json"),
                os.path.join(BASE, "lipsync.json"))
_SPEAKER = {"Pak Dullah": "dullah", "Dullah": "dullah",
            "Bu Lastri": "lastri", "Lastri": "lastri",
            "Pak RT": "pakrt", "RT": "pakrt", "Rian": "rian",
            "Sari": "sari"}
if isinstance(LJ, dict) and LJ.get("chunks"):
    for c in LJ["chunks"]:
        aktor = _SPEAKER.get(c.get("speaker"))
        if aktor and c.get("envelope"):
            digit = "".join(str(min(9, int(round(float(v) * 9))))
                            for v in c["envelope"])
            LIPSYNC.setdefault(aktor, []).append(
                (float(c.get("start_s", 0)), digit))
WORDS = []  # (aktor, mulai, akhir) dari words[] timeline final
if isinstance(TJ, dict) and isinstance(TJ.get("shots"), list):
    for _s in TJ["shots"]:
        _spk = str(_s.get("speaker", ""))
        _aktor = [_SPEAKER.get(x.strip()) for x in _spk.split("+")]
        for _a in _aktor:
            if _a:
                for _w in _s.get("words", []):
                    WORDS.append((_a, float(_w["start"]),
                                  float(_w["end"])))
print("LIPSYNC_MODE", "voice-words" if WORDS else
      "voice-envelope" if LIPSYNC else "placeholder-pulsa-dialog",
      "kata", len(WORDS), flush=True)


def amp_lipsync(nama, tg, shot):
    for aktor, mulai, akhir in WORDS:
        if aktor == nama and mulai <= tg <= akhir:
            suku = abs(math.sin((tg - mulai) * 2 * math.pi * 3.8))
            return 0.35 + 0.65 * suku
    if WORDS:
        return 0.0
    for mulai, digit in LIPSYNC.get(nama, ()):
        i = int((tg - mulai) * FPS)
        if 0 <= i < len(digit):
            return int(digit[i]) / 9.0
    if LIPSYNC:
        return 0.0
    sp = shot["speaker"]
    if sp == nama or (isinstance(sp, tuple) and nama in sp):
        # placeholder sampai VO jadi
        fasa = _fase(nama + shot["nama"]) * 6.28
        kata = 0.5 + 0.5 * math.sin(tg * 2 * math.pi * 0.9 + fasa)
        if kata < 0.22:
            return 0.0
        suku = abs(math.sin(tg * 2 * math.pi * 3.6 + fasa)) ** 1.4
        return min(1.0, 0.18 + 0.82 * suku) * _ss((kata - 0.22) / 0.3)
    return 0.0


# ================= SIAPKAN FRAME =================
_cast_terakhir = [None]


def _tampil_cast(cast):
    kunci = frozenset(cast)
    if kunci == _cast_terakhir[0]:
        return
    _cast_terakhir[0] = kunci
    for n, k in CAST.items():
        B.sembunyi(k.root, n not in cast)
        for o in k.root.children_recursive:
            if "rongga" in o.name:
                o.hide_render = True
        if n not in cast:
            k.root.location = (60.0, 60.0, 0.0)


def _reset_props(sh):
    scene.world = B.LANGIT_PAGI
    B.KABUT_AIR.hide_render = True
    B.AIR_LAMPU.hide_render = True
    B.PERMUKAAN_BAWAH.hide_render = True
    B.BACKDROP_AIR.hide_render = True
    if B._air:
        B._air.hide_render = False
    B.sembunyi(B.TUMPUKAN, False)
    for o in B.DINAMIS:
        B.sembunyi(o, True)
    B.sembunyi(B.KERANJANG, False)
    B.sembunyi(B.ISI_KERANJANG, not sh["params"].get("isi"))
    B.sembunyi(B.EMBER, False)
    B.sembunyi(B.BATU_DUDUK, False)
    kx, ky = sh["params"].get("keranjang", (25.7, -26.05))
    B.KERANJANG.location = (kx, ky, 0)
    B.KERANJANG.rotation_euler = (0, 0, 0)
    ks = sh["params"].get("keranjang_skala", 1.0)
    B.KERANJANG.scale = (ks, ks, ks)
    ex, ey = sh["params"].get("ember", (24.35, -21.45))
    B.BATU_DUDUK.location = (24.5, -20.7, 0)
    B.EMBER.location = (ex, ey, 0)
    B.EMBER.scale = (1, 1, 1)
    B.GABUS.scale = (1.55, 1.55, 1.55)
    set_sore(sh["sore"])


def _sandal_gantung(obj, ujung, u, t, panjang0=1.30, panjang1=0.74,
                    yaw=115):
    panjang = _lerp(panjang0, panjang1, _ease_back(_ss(u / 0.42)))
    ayun = 0.10 * math.sin(t * 3.1) * (0.4 + 0.6 * _ss(u))
    pusat = Vector(ujung) + Vector((0.05 + ayun * 0.4, -0.03 + ayun,
                                    -panjang))
    obj.location = tuple(pusat)
    obj.rotation_euler = (rad(78) + 0.14 * math.sin(t * 3.1 - 0.5),
                          rad(6), rad(yaw) + 0.10 * math.sin(t * 2.3))
    B.sembunyi(obj, False)
    B.TETES.location = tuple(pusat + Vector((0, 0, -0.22 -
                                             0.10 * ((t * 1.4) % 1))))
    B.sembunyi(B.TETES, False)
    B.RIAK_AKSI.location = (pusat.x, pusat.y, 0.062)
    B.sembunyi(B.RIAK_AKSI, False)
    return pusat + Vector((0, 0, 0.17))


def _pelampung_pos(sh, u, t, ujung):
    mode = sh["mode"]
    base = Vector((*sh["params"].get("pelampung_ke", (28.25, -21.85)),
                   0.075))
    if mode == "lempar":
        ke = base
        if u < 0.45:
            pos = Vector(ujung) + Vector((0.05, -0.02, -0.55))
            tegang = 0.85
        else:
            k = _ss((u - 0.45) / 0.40)
            awal = Vector((26.9, -21.95, 1.85))
            pos = awal.lerp(ke, k)
            pos.z = _lerp(awal.z, ke.z, k) + 0.85 * math.sin(math.pi * k)
            tegang = 0.35 + 0.55 * k
            if k >= 1.0:
                pos.z += 0.02 * math.sin(t * 7.0)
                B.RIAK_AKSI.location = (ke.x, ke.y, 0.062)
                B.sembunyi(B.RIAK_AKSI, False)
        B.PELAMPUNG.rotation_euler = (rad(28) * (1 - _ss(u)), 0,
                                      rad(18) * (1 - _ss(u)))
        return pos, tegang
    pos = base.copy()
    if mode in ("pelampung_bob", "pelampung_bob_cu", "sore_ikan_lompat"):
        pos.z += 0.022 * math.sin(t * 3.3) + 0.010 * math.sin(t * 5.7)
        B.PELAMPUNG.rotation_euler = (rad(11) * math.sin(t * 2.9),
                                      rad(8) * math.sin(t * 3.7), 0)
        B.RIAK_AKSI.location = (pos.x, pos.y, 0.062)
        B.sembunyi(B.RIAK_AKSI, False)
        return pos, 0.55
    if mode == "pelampung_tenggelam":
        celup = _ss((u - 0.42) / 0.16) * (1 - _ss((u - 0.68) / 0.20))
        pos.z -= 0.17 * celup
        B.PELAMPUNG.rotation_euler = (rad(16) * celup, 0, 0)
        B.RIAK_AKSI.location = (pos.x, pos.y, 0.062)
        B.sembunyi(B.RIAK_AKSI, celup <= 0.02)
        return pos, 0.6 + 0.4 * celup
    if mode == "pelampung_sambar":
        celup = _ss((u - 0.48) / 0.10)
        pos.z -= 0.24 * celup
        pos.x += 0.18 * celup
        B.PELAMPUNG.rotation_euler = (rad(34) * celup, 0, rad(-12) * celup)
        B.PERCIKAN.location = (base.x, base.y, 0.06)
        B.sembunyi(B.PERCIKAN, celup <= 0.05)
        B.RIAK_AKSI.location = (base.x, base.y, 0.062)
        B.sembunyi(B.RIAK_AKSI, False)
        return pos, 1.0
    # diam / tegang: hampir tidak bergerak (reaction beat hening)
    pos.z += 0.006 * math.sin(t * 2.2)
    B.PELAMPUNG.rotation_euler = (rad(4) * math.sin(t * 2.0), 0, 0)
    return pos, 0.7


def _props(sh, u, t, ujung):
    mode, prm = sh["mode"], sh["params"]
    senar_ke, tegang = None, 0.8
    if mode == "sandal_gantung":
        obj = getattr(B, prm["sandal"])
        senar_ke = _sandal_gantung(obj, ujung, u, t)
        tegang = 1.0
        if prm.get("sandal_tanah"):
            B.SANDAL_TANAH.location = (24.08, -23.42, 0.035)
            B.SANDAL_TANAH.rotation_euler = (0, 0, rad(38))
            B.sembunyi(B.SANDAL_TANAH, False)
    elif mode.startswith("pelampung") or mode in ("lempar",
                                                   "sore_ikan_lompat"):
        pos, tegang = _pelampung_pos(sh, u, t, ujung)
        B.PELAMPUNG.location = tuple(pos)
        B.sembunyi(B.PELAMPUNG, False)
        senar_ke = pos + Vector((0, 0, 0.10))
        if mode == "sore_ikan_lompat":  # ikan melompat jauh latar
            o = _IKAN_BASE[-1][0]
            k = (t * 0.45) % 1.0
            o.location = (29.9 - 0.7 * k, -19.7 + 0.5 * k,
                          -0.05 + 0.75 * math.sin(math.pi * k))
            o.rotation_euler = (rad(-38) * math.cos(math.pi * k), 0,
                                rad(-55))
            B.sembunyi(o, False)
    elif mode == "tarik":
        senar_ke = Vector((28.3, -21.7, 0.03))
        tegang = 1.0
        B.RIAK_AKSI.location = (28.3, -21.7, 0.062)
        B.sembunyi(B.RIAK_AKSI, False)
        B.PERCIKAN.location = (28.3, -21.7, 0.06)
        B.PERCIKAN.scale = (0.7, 0.7, 0.7)
        B.sembunyi(B.PERCIKAN, u < 0.25)
    elif mode == "gabus_lompat":
        k = _ss(u / 0.78)
        p0 = Vector((27.85, -22.05, 0.02))
        p1 = Vector((25.55, -22.35, 0.42))
        pos = p0.lerp(p1, k)
        pos.z = _lerp(p0.z, p1.z, k) + 1.85 * math.sin(math.pi * k)
        gelepar = math.sin(t * 17.0) * (0.25 + 0.55 * _ss((u - 0.7) / 0.3))
        B.GABUS.location = tuple(pos)
        B.GABUS.rotation_euler = (rad(-48) * math.cos(math.pi * k) +
                                  gelepar * 0.5, rad(16) + gelepar * 0.4,
                                  rad(-68) + gelepar)
        B.sembunyi(B.GABUS, False)
        senar_ke = pos + Vector((0.10, 0.05, 0.34))
        tegang = 1.0
        B.PERCIKAN.location = (27.85, -22.05, 0.06)
        B.PERCIKAN.scale = (1.25, 1.25, 1.25)
        B.sembunyi(B.PERCIKAN, u > 0.55)
        B.RIAK_AKSI.location = (27.85, -22.05, 0.062)
        B.sembunyi(B.RIAK_AKSI, False)
        B.TETES.location = tuple(pos + Vector((0, 0, -0.45)))
        B.sembunyi(B.TETES, False)
    elif mode == "gabus_tangan":
        bpy.context.view_layer.update()
        tangan = CAST["dullah"].tangan[1].matrix_world.translation
        B.GABUS.location = tuple(tangan + Vector((0.10, -0.05, -0.28)))
        B.GABUS.rotation_euler = (rad(24) + 0.30 * math.sin(t * 13.0),
                                  rad(10), rad(-24) +
                                  0.35 * math.sin(t * 15.0))
        B.sembunyi(B.GABUS, False)
    elif mode == "gabus_ember":
        ex, ey = prm.get("ember", (24.35, -21.45))
        B.GABUS.location = (ex, ey, 0.52 + 0.05 * math.sin(t * 9.0))
        B.GABUS.rotation_euler = (rad(58) + 0.38 * math.sin(t * 14.0),
                                  rad(8), rad(20) +
                                  0.30 * math.sin(t * 11.0))
        B.GABUS.scale = (0.95, 0.95, 0.95)
        B.sembunyi(B.GABUS, False)
        B.PERCIKAN.location = (ex, ey, 0.42)
        B.PERCIKAN.scale = (0.55, 0.55, 0.55)
        B.sembunyi(B.PERCIKAN, False)
    elif mode in ("angkat_sandal_tangan", "estafet"):
        bpy.context.view_layer.update()
        siapa = "dullah" if mode == "angkat_sandal_tangan" else "rian"
        tangan = CAST[siapa].tangan[-1].matrix_world.translation
        _hd = CAST[siapa].root.rotation_euler.z
        _fwd = Vector((math.sin(_hd), -math.cos(_hd), 0))
        B.SANDAL_ANGKAT.location = tuple(
            tangan + _fwd * 0.34 + Vector((0, 0, -0.08)))
        B.SANDAL_ANGKAT.rotation_euler = (rad(70) +
                                          0.10 * math.sin(t * 4.0),
                                          rad(-8), rad(96))
        B.sembunyi(B.SANDAL_ANGKAT, False)
        B.TETES.location = tuple(Vector(B.SANDAL_ANGKAT.location) +
                                 Vector((0, 0, -0.22)))
        B.sembunyi(B.TETES, False)
        B.RIAK_AKSI.location = (B.SANDAL_ANGKAT.location.x,
                                B.SANDAL_ANGKAT.location.y, 0.062)
        B.sembunyi(B.RIAK_AKSI, False)
        B.sembunyi(B.ISI_KERANJANG, False)
        if mode == "estafet":
            tangan2 = CAST["sari"].tangan[1].matrix_world.translation
            _hd2 = CAST["sari"].root.rotation_euler.z
            _fwd2 = Vector((math.sin(_hd2), -math.cos(_hd2), 0))
            B.SANDAL_ANAK.location = tuple(
                tangan2 + _fwd2 * 0.30 + Vector((0, 0, -0.08)))
            B.SANDAL_ANAK.rotation_euler = (rad(64), rad(6), rad(80))
            B.sembunyi(B.SANDAL_ANAK, False)
    elif mode == "cuci":
        for i, (obj, x, y) in enumerate((
                (B.SANDAL_ANGKAT, 26.15, -22.15),
                (B.SANDAL_SEBELAH, 26.0, -23.35),
                (B.SANDAL_ANAK, 25.55, -21.2))):
            obj.location = (x + 0.07 * math.sin(t * 6.0 + i * 2.1), y,
                            0.10 + 0.03 * math.sin(t * 8.0 + i))
            obj.rotation_euler = (rad(55) + 0.2 * math.sin(t * 6.0 + i),
                                  0, rad(70 + i * 25))
            B.sembunyi(obj, False)
        B.PERCIKAN.location = (26.05, -22.6, 0.06)
        B.PERCIKAN.scale = (0.8, 0.8, 0.8)
        B.sembunyi(B.PERCIKAN, False)
        B.RIAK_AKSI.location = (26.1, -22.6, 0.062)
        B.sembunyi(B.RIAK_AKSI, False)
    elif mode in ("bawah_air", "bawah_air_bersih"):
        scene.world = B.LANGIT_AIR
        B.AIR_LAMPU.hide_render = False
        B.PERMUKAAN_BAWAH.hide_render = False
        B.BACKDROP_AIR.hide_render = False
        if B._air:
            B._air.hide_render = True
        for o in (B.KERANJANG, B.EMBER, B.BATU_DUDUK):
            B.sembunyi(o, True)
        if mode == "bawah_air_bersih":
            B.sembunyi(B.TUMPUKAN, True)
    elif mode in ("pos", "pos_flash"):
        for o in (B.KERANJANG, B.EMBER, B.BATU_DUDUK):
            B.sembunyi(o, True)
    elif mode == "keranjang_penuh":
        pass
    else:  # dialog: pelampung diam di air, senar dari joran sandar
        pos, tegang = _pelampung_pos(
            dict(sh, mode="pelampung_diam"), u, t, ujung)
        B.PELAMPUNG.location = tuple(pos)
        B.sembunyi(B.PELAMPUNG, False)
        senar_ke = pos + Vector((0, 0, 0.10))
    pasang_senar_anim(senar_ke, tegang)


def siapkan(f):
    sh, s0, s1 = next(x for x in TL if x[1] <= f <= x[2])
    u = (f - s0) / max(1, (s1 - s0))
    t = (f - s0) / FPS
    tg = f / FPS
    scene.frame_set(f)
    _reset_props(sh)
    _tampil_cast(sh["cast"])
    hidup(tg)
    # grip joran sebelum pose Dullah
    joran_mode = sh["params"].get("joran", "none")
    if sh["mode"] in ("pos", "pos_flash", "bawah_air",
                      "bawah_air_bersih"):
        joran_mode = "none"
    grip = None
    if joran_mode not in ("none", "sandar", "sandar_cuci"):
        _, _g = _titik_joran(joran_mode, u, t)
        # target pergelangan digeser ke badan supaya telapak
        # membungkus joran, bukan menembusnya
        grip = (tuple(_g[0] + Vector((0, 0.055, -0.01))),
                tuple(_g[1] + Vector((0, 0.055, -0.01))))
    duduk = set()
    for n, (x, y, hadap, seq, move) in sh["cast"].items():
        k = CAST[n]
        ue = 0.15 * u + 0.85 * _halus5(u)
        if move:
            x += move[0] * ue
            y += move[1] * ue
            heading = math.degrees(math.atan2(move[0], -move[1]))
            k.root.location = (x, y, 0.0)
            k.root.rotation_euler = (0, 0, rad(heading))
        else:
            k.root.location = (x, y, 0.0)
            if hadap is not None:
                KT.hadapkan(k, hadap)
        ctx = {"grip": grip} if (n == "dullah" and grip) else None
        t_aktor = t + _fase(n) * 0.73
        if seq.startswith("jalan") and move:
            dist = math.hypot(move[0], move[1])
            ayun = 27 if n in ("rian", "sari") else 21
            p = KT.pose_jalan(k, 2 * math.pi * dist * ue / 0.52, ayun)
            if seq == "jalan_bawa":
                p["lengan"] = _pose(k, "bawa_sandal")["lengan"]
                p["pinggang"] = _pose(k, "bawa_sandal")["pinggang"]
            emosi = "tertawa" if seq == "jalan_tertawa" else "senyum"
        else:
            p, emosi = _pose_seq(k, seq, t_aktor, ctx)
        # napas hidup + pinggul-bahu berlawanan halus (overlap)
        p["pinggang"] = (p["pinggang"][0] +
                         1.1 * math.sin(tg * 1.9 + _fase(n) * 6.28),
                         p["pinggang"][1],
                         p["pinggang"][2] +
                         1.4 * math.sin(tg * 1.35 + _fase(n) * 6.28))
        p["kepala"] = (p["kepala"][0],
                       p["kepala"][1] +
                       1.6 * math.sin(tg * 1.35 + _fase(n) * 6.28 - 0.55),
                       p["kepala"][2])
        if p.get("duduk_z") is not None or (n == "dullah" and sh["params"].get("duduk")):
            duduk.add(n)
            if p.get("duduk_z") is None:
                p["duduk_z"] = B.SEAT_Z + 0.09
                p["kaki"] = {s: (90, 88, -2) for s in (-1, 1)}
            arah = Vector((math.sin(k.root.rotation_euler.z),
                           -math.cos(k.root.rotation_euler.z), 0))
            B.BATU_DUDUK.location = (x - arah.x * 0.25,
                                     y - arah.y * 0.25, 0)
            B.BATU_DUDUK.rotation_euler = (0, 0, k.root.rotation_euler.z)
        KT.terapkan_pose(k, p)
        # wajah bercerita + kedip tak serempak + lipsync pembicara
        set_wajah(k, emosi)
        kedip = ((tg + 0.7 + _fase(n) * 3.7) % 3.4) < 0.12
        for s in (-1, 1):
            k.mata[s].scale = (1, 1, 0.10 if kedip else 1.0)
        amp = amp_lipsync(n, tg, sh)
        if amp > 0.03 and emosi not in ("tertawa", "kaget", "bangga"):
            KT.atur_mulut(k, {"buka": amp,
                              "senyum": max(0.0, 0.7 - amp)})
    ujung, _ = pasang_joran(joran_mode, u, t)
    _props(sh, u, t, ujung)
    # kamera: gerak termotivasi easing halus + shake seperlunya
    loc, target, lens = sh["cam"]
    dpos, dtgt, dlens = sh["gerak"]
    e = 0.15 * u + 0.85 * _halus5(u)
    pos = Vector(loc) + Vector(dpos) * e
    tgt = Vector(target) + Vector(dtgt) * e
    pos += Vector((0.005 * math.sin(tg * 2.1), 0.0,
                   0.004 * math.sin(tg * 2.7 + 1.3)))
    if sh["shake"]:
        a = sh["shake"] * (0.35 + 0.65 * _ss(u))
        pos += Vector((a * math.sin(tg * 23.0), a * 0.6 *
                       math.sin(tg * 19.0 + 1.0),
                       a * math.sin(tg * 27.0 + 2.0)))
    B.kamera(tuple(pos), tuple(tgt), lens + dlens * e)
    if sh["params"].get("audit_cast", None) != [] and sh["cast"]:
        # safe-zone kepala paten: kamera mundur secukupnya sampai
        # semua kepala cast di dalam x 0,075-0,865 / y 0,34-0,89
        for _ in range(6):
            bpy.context.view_layer.update()
            xmin, xmax, ymin, ymax = 9.9, -9.9, 9.9, -9.9
            for n in sh["cast"]:
                kepala = CAST[n].mesh_kepala
                sudut = []
                for c in kepala.bound_box:
                    q = kepala.matrix_world @ Vector(c)
                    ndc = world_to_camera_view(scene, cam, q)
                    if ndc.z >= 0:
                        sudut.append(ndc)
                if not sudut:
                    continue
                cx = sum(v.x for v in sudut) / len(sudut)
                cy = sum(v.y for v in sudut) / len(sudut)
                for ndc in sudut:
                    ex = cx + (ndc.x - cx) * 1.14
                    ey = cy + (ndc.y - cy) * 1.10
                    xmin, xmax = min(xmin, ex), max(xmax, ex)
                    ymin, ymax = min(ymin, ey), max(ymax, ey)
            if xmin >= 0.075 and xmax <= 0.865 and ymin >= 0.34 \
                    and ymax <= 0.89:
                break
            pos = tgt + (pos - tgt) * 1.15
            B.kamera(tuple(pos), tuple(tgt), lens + dlens * e)
    if sh["mode"] == "pos_flash":  # flash foto lembut di u~0,72
        kilat = math.exp(-((u - 0.72) * 14) ** 2)
        B.FILL.data.energy = 55 + 420 * kilat
    else:
        B.FILL.data.energy = 55
    bpy.context.view_layer.update()
    return sh, u, duduk


def _saring(temuan):
    sisa, disaring = B.saring_genGGaman(temuan)
    akhir = []
    for who, msg in sisa:
        rendah = msg.lower()
        if "joran_anim" in rendah and (
                who == "dullah_root" or "joran_anim_gagang" in rendah):
            disaring.append((who, msg))
        elif "lengan_bawah" in rendah and any(
                p in rendah for p in ("joran", "senar", "sandal",
                                      "keranjang", "gabus",
                                      "pelampung")):
            disaring.append((who, msg))
        else:
            akhir.append((who, msg))
    return akhir, disaring


# ================= AUDIT =================
def audit(out_csv=None, hanya=None):
    import statistics
    dur = [(s1 - s0 + 1) / FPS for _, s0, s1 in TL]
    print(f"RITME shot={len(dur)} median={statistics.median(dur):.2f} "
          f"min={min(dur):.2f} maks={max(dur):.2f} "
          f"total={TOTAL_FRAME / FPS:.2f}s frame={TOTAL_FRAME}",
          flush=True)
    baris = []
    total_temuan = 0
    margin_min, margin_shot = 9.9, None
    kaki_buruk = []
    for sh, s0, s1 in TL:
        if hanya and sh["nama"][:2] not in hanya:
            continue
        temuan_shot = []
        for frac in (0.25, 0.65):
            f = int(s0 + frac * (s1 - s0))
            _, u, duduk = siapkan(f)
            audit_cast = sh["params"].get("audit_cast", list(sh["cast"]))
            if AAT is not None and audit_cast:
                mentah = AAT.audit_shot(
                    karakter=[CAST[n].root.name for n in audit_cast],
                    kamera=cam,
                    duduk={CAST[n].root.name for n in duduk},
                    jarak_maks=2.0, label=sh["nama"])
                sisa, disaring = _saring(mentah)
                temuan_shot += [(f, w, m) for w, m in sisa]
                print(f"AUDIT {sh['nama']} f{f} u{u:.2f} "
                      f"mentah={len(mentah)} genggaman={len(disaring)} "
                      f"temuan={len(sisa)}", flush=True)
                for w, m in sisa:
                    print(f"  TEMUAN {w}: {m}", flush=True)
            # kaki menapak (yang tidak duduk)
            for n in sh["cast"]:
                if n in duduk:
                    continue
                zmin = min((o.matrix_world @ Vector(c)).z
                           for o in CAST[n].sepatu.values()
                           for c in o.bound_box)
                if zmin < -0.015 or zmin > 0.03:
                    kaki_buruk.append((sh["nama"], f, n, round(zmin, 3)))
        total_temuan += len(temuan_shot)
        # framing subjek utama frame tengah
        f = (s0 + s1) // 2
        siapkan(f)
        if sh["params"].get("utama_pos"):
            pusat = Vector(sh["params"]["utama_pos"])
            tinggi = 0.35
        elif sh["cast"]:
            n0 = next(iter(sh["cast"]))
            pusat = CAST[n0].root.matrix_world.translation.copy()
            tinggi = 1.55
        else:
            pusat, tinggi = Vector((28.6, -21.7, -0.25)), 0.7
        margin = 9.9
        for tp in (pusat + Vector((0, 0, 0.02)),
                   pusat + Vector((0, 0, tinggi))):
            ndc = world_to_camera_view(scene, cam, tp)
            if ndc.z < 0:
                margin = -1.0
            else:
                margin = min(margin, ndc.x, 1 - ndc.x, ndc.y, 1 - ndc.y)
        if margin < margin_min:
            margin_min, margin_shot = margin, sh["nama"]
        print(f"FRAMING {sh['nama']} margin_ndc={margin:.3f} "
              f"temuan_shot={len(temuan_shot)}", flush=True)
        baris.append([sh["nama"], s0, s1, len(temuan_shot),
                      "; ".join(f"f{f} {w}: {m}"
                                for f, w, m in temuan_shot)])
    print(f"AUDIT_ANTI_TEMBUS_TOTAL temuan={total_temuan} "
          f"(2 frame kunci x 46 shot)", flush=True)
    print(f"AUDIT_KAKI buruk={len(kaki_buruk)} {kaki_buruk[:10]}",
          flush=True)
    print(f"MARGIN_NDC_MIN {margin_min:.3f} {margin_shot}", flush=True)
    if out_csv:
        with open(out_csv, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["shot", "frame_awal", "frame_akhir", "temuan",
                        "detail"])
            w.writerows(baris)
        print("AUDIT_CSV", out_csv, flush=True)
    return total_temuan


# ================= RENDER =================
def render(f0, f1, outdir, samples=16, lebar=1080):
    scene.cycles.samples = samples
    scene.render.resolution_x = lebar
    scene.render.resolution_y = int(lebar * 16 / 9)
    scene.render.resolution_percentage = 100
    os.makedirs(outdir, exist_ok=True)
    print("TOTAL_FRAME", TOTAL_FRAME, "RENDER", f0, f1,
          "samples", samples, "lebar", lebar, flush=True)
    for f in range(f0, min(f1, TOTAL_FRAME) + 1):
        sh, u, _ = siapkan(f)
        scene.render.filepath = os.path.join(outdir, f"f{f:05d}.png")
        bpy.ops.render.render(write_still=True)
        print("FRAME", f, sh["nama"], flush=True)


args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if args and args[0] == "render":
    render(int(args[1]), int(args[2]), args[3],
           int(args[4]) if len(args) > 4 else 16,
           int(args[5]) if len(args) > 5 else 1080)
elif args and args[0] == "qa":
    for fr in [int(x) for x in args[4:]]:
        render(fr, fr, args[1], int(args[2]), int(args[3]))
elif args and args[0] == "stills":
    _out = args[1]
    _samples = int(args[2]) if len(args) > 2 else 16
    _lebar = int(args[3]) if len(args) > 3 else 720
    _hanya = set(args[4].split(",")) if len(args) > 4 else None
    os.makedirs(_out, exist_ok=True)
    for sh, s0, s1 in TL:
        if _hanya and sh["nama"][:2] not in _hanya:
            continue
        if os.path.exists(os.path.join(_out, sh["nama"] + ".png")):
            print("STILL_LEWAT", sh["nama"], flush=True)
            continue
        render((s0 + s1) // 2, (s0 + s1) // 2, _out, _samples, _lebar)
        os.rename(os.path.join(_out, f"f{(s0 + s1) // 2:05d}.png"),
                  os.path.join(_out, sh["nama"] + ".png"))
        print("STILL", sh["nama"], flush=True)
elif args and args[0] == "audit":
    audit(args[1] if len(args) > 1 else
          os.path.join(BASE, "audit-animasi.csv"),
          set(args[2].split(",")) if len(args) > 2 else None)
elif args and args[0] == "total":
    print("TOTAL_FRAME", TOTAL_FRAME, "SHOT", len(TL), "DETIK",
          round(TOTAL_FRAME / FPS, 2), "TIMELINE",
          "voice" if TJ else "pack", flush=True)
    for sh, s0, s1 in TL:
        print("SHOTRANGE", sh["nama"], s0, s1, flush=True)
print("ANIMASI_SELESAI", flush=True)
