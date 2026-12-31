# -*- coding: utf-8 -*-
"""
Box es warung Indonesia + es balok + kantong es batu + sendok es.
Blender 4.5 sampai 5.x. Satuan meter (ukuran nyata).

Cara pakai : buka di Text Editor lalu Run Script, atau
             blender --python box_es_warung.py
Buka/tutup : pilih BES_Root > Object Properties > Custom Properties
             "buka_tutup" (0 = tertutup, 1 = terbuka penuh).
"""

import bpy
import bmesh
import math
import random
from mathutils import Vector, Matrix, noise

PREFIX = "BES_"

# ---------------------------------------------------------------------------
# DIMENSI UTAMA (meter). Posisi isi box dihitung dari angka-angka ini.
# ---------------------------------------------------------------------------
LEBAR = 0.66          # sumbu X, sisi luar badan
DALAM = 0.42          # sumbu Y, sisi luar badan
TINGGI = 0.34         # tinggi badan tanpa tutup
TEBAL = 0.035         # tebal dinding berinsulasi
LANTAI = 0.040        # tinggi lantai rongga dari dasar
RADIUS = 0.055        # radius sudut luar
TEBAL_TUTUP = 0.055
SUMBAT = 0.022        # bagian tutup yang masuk ke rongga
CELAH = 0.003         # jarak aman antar benda
SUDUT_BUKA = 105.0    # derajat

DALAM_X = LEBAR / 2 - TEBAL     # setengah lebar rongga
DALAM_Y = DALAM / 2 - TEBAL     # setengah kedalaman rongga


# ---------------------------------------------------------------------------
# HELPER MESH
# ---------------------------------------------------------------------------
def buat_objek(nama, verts, faces, mat, parent, koleksi, sudut_tajam=40.0):
    """Membuat objek mesh, merapikan normal, dan memasang parent."""
    me = bpy.data.meshes.new(PREFIX + nama)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()

    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()

    for p in me.polygons:
        p.use_smooth = True
    me.set_sharp_from_angle(angle=math.radians(sudut_tajam))
    me.materials.append(mat)

    ob = bpy.data.objects.new(PREFIX + nama, me)
    koleksi.objects.link(ob)
    ob.parent = parent
    return ob


def cincin(hx, hy, r, z, n=8):
    """Titik keliling persegi bersudut bulat pada ketinggian z."""
    r = max(0.001, min(r, hx - 0.001, hy - 0.001))
    pusat = [(hx - r, hy - r, 0), (-hx + r, hy - r, 90),
             (-hx + r, -hy + r, 180), (hx - r, -hy + r, 270)]
    titik = []
    for cx, cy, awal in pusat:
        for i in range(n + 1):
            a = math.radians(awal + 90 * i / n)
            titik.append(Vector((cx + r * math.cos(a), cy + r * math.sin(a), z)))
    return titik


def loft(daftar_cincin, tutup_awal=True, tutup_akhir=True):
    """Menyambung cincin-cincin menjadi satu permukaan."""
    n = len(daftar_cincin[0])
    verts = [v for c in daftar_cincin for v in c]
    faces = []
    for k in range(len(daftar_cincin) - 1):
        a, b = k * n, (k + 1) * n
        for i in range(n):
            j = (i + 1) % n
            faces.append((a + i, a + j, b + j, b + i))
    if tutup_awal:
        faces.append(tuple(reversed(range(n))))
    if tutup_akhir:
        akhir = (len(daftar_cincin) - 1) * n
        faces.append(tuple(range(akhir, akhir + n)))
    return verts, faces


def data_kotak_bulat(sx, sy, sz, r, seg=14, kasar=0.0, seed=0):
    """
    Kotak bersudut bulat. Gangguan permukaan hanya ke ARAH DALAM,
    sehingga mesh tidak pernah keluar dari ukuran sx, sy, sz.
    """
    h = Vector((sx / 2, sy / 2, sz / 2))
    r = min(r, min(h) * 0.9)
    geser = Vector((seed * 3.17, seed * 1.73, seed * 5.11))
    verts, faces, peta = [], [], {}

    def titik(i, j, k):
        kunci = (i, j, k)
        if kunci not in peta:
            p = Vector(((2 * i / seg - 1) * h.x,
                        (2 * j / seg - 1) * h.y,
                        (2 * k / seg - 1) * h.z))
            inti = Vector([max(-h[a] + r, min(h[a] - r, p[a])) for a in range(3)])
            arah = (p - inti).normalized()
            q = inti + arah * r
            if kasar > 0:
                d = abs(noise.noise(q * 38.0 + geser))
                q -= arah * d * kasar
            peta[kunci] = len(verts)
            verts.append(q)
        return peta[kunci]

    for sumbu in range(3):
        for sisi in (0, seg):
            u, v = [a for a in range(3) if a != sumbu]
            for a in range(seg):
                for b in range(seg):
                    quad = []
                    for da, db in ((0, 0), (1, 0), (1, 1), (0, 1)):
                        idx = [0, 0, 0]
                        idx[sumbu], idx[u], idx[v] = sisi, a + da, b + db
                        quad.append(titik(*idx))
                    faces.append(tuple(quad))
    return verts, faces


def kotak(nama, ukuran, posisi, r, mat, parent, koleksi,
          rot_z=0.0, kasar=0.0, seg=10, seed=0):
    """Objek kotak bulat pada posisi tertentu."""
    verts, faces = data_kotak_bulat(*ukuran, r, seg, kasar, seed)
    ob = buat_objek(nama, verts, faces, mat, parent, koleksi, 60.0)
    ob.location = posisi
    ob.rotation_euler.z = rot_z
    return ob


def tabung_jalur(nama, jalur, radius, mat, parent, koleksi, n=14):
    """Tabung mengikuti daftar titik (untuk pegangan, karet, engsel)."""
    jalur = [Vector(p) for p in jalur]
    cincin_list = []
    normal = None
    for i, p in enumerate(jalur):
        t = (jalur[min(i + 1, len(jalur) - 1)] - jalur[max(i - 1, 0)]).normalized()
        if normal is None:
            normal = t.orthogonal().normalized()
        else:
            normal = (normal - t * normal.dot(t)).normalized()
        b = t.cross(normal)
        cincin_list.append([p + (normal * math.cos(2 * math.pi * k / n)
                                 + b * math.sin(2 * math.pi * k / n)) * radius
                            for k in range(n)])
    verts, faces = loft(cincin_list)
    return buat_objek(nama, verts, faces, mat, parent, koleksi, 50.0)


def empty(nama, parent, koleksi, posisi=(0, 0, 0)):
    ob = bpy.data.objects.new(PREFIX + nama, None)
    koleksi.objects.link(ob)
    ob.empty_display_size = 0.05
    ob.parent = parent
    ob.location = posisi
    return ob


# ---------------------------------------------------------------------------
# HELPER MATERIAL (semua prosedural)
# ---------------------------------------------------------------------------
def buat_material(nama, warna_a, warna_b, kasar_min, kasar_max,
                  skala_noise=30.0, bump=0.2, jarak_bump=0.002,
                  coat=0.0, transmisi=0.0, alpha=1.0, ior=1.45,
                  metalik=0.0, ao_jarak=0.05):
    mat = bpy.data.materials.new(PREFIX + nama)
    if bpy.app.version < (5, 0, 0):   # di 5.x node selalu aktif
        mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new

    keluaran = N("ShaderNodeOutputMaterial")
    bsdf = N("ShaderNodeBsdfPrincipled")
    koordinat = N("ShaderNodeTexCoord")

    # Noise besar: variasi warna dan roughness
    n_besar = N("ShaderNodeTexNoise")
    n_besar.inputs["Scale"].default_value = skala_noise
    n_besar.inputs["Detail"].default_value = 5.0
    L(koordinat.outputs["Object"], n_besar.inputs["Vector"])

    # Noise halus: detail bump
    n_halus = N("ShaderNodeTexNoise")
    n_halus.inputs["Scale"].default_value = skala_noise * 6.0
    n_halus.inputs["Detail"].default_value = 3.0
    L(koordinat.outputs["Object"], n_halus.inputs["Vector"])

    ramp = N("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.35
    ramp.color_ramp.elements[0].color = (*warna_a, 1.0)
    ramp.color_ramp.elements[1].position = 0.68
    ramp.color_ramp.elements[1].color = (*warna_b, 1.0)
    L(n_besar.outputs["Fac"], ramp.inputs["Fac"])

    # Ambient Occlusion menggelapkan celah
    ao = N("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = ao_jarak
    L(ramp.outputs["Color"], ao.inputs["Color"])
    L(ao.outputs["Color"], bsdf.inputs["Base Color"])

    # Roughness map prosedural
    peta = N("ShaderNodeMapRange")
    peta.inputs["From Min"].default_value = 0.35
    peta.inputs["From Max"].default_value = 0.65
    peta.inputs["To Min"].default_value = kasar_min
    peta.inputs["To Max"].default_value = kasar_max
    L(n_besar.outputs["Fac"], peta.inputs["Value"])
    L(peta.outputs["Result"], bsdf.inputs["Roughness"])

    tonjol = N("ShaderNodeBump")
    tonjol.inputs["Strength"].default_value = bump
    tonjol.inputs["Distance"].default_value = jarak_bump
    L(n_halus.outputs["Fac"], tonjol.inputs["Height"])
    L(tonjol.outputs["Normal"], bsdf.inputs["Normal"])

    bsdf.inputs["Metallic"].default_value = metalik
    bsdf.inputs["IOR"].default_value = ior
    bsdf.inputs["Alpha"].default_value = alpha
    bsdf.inputs["Transmission Weight"].default_value = transmisi
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = 0.03
    L(bsdf.outputs["BSDF"], keluaran.inputs["Surface"])

    mat.diffuse_color = (*warna_b, alpha)
    return mat


def semua_material():
    return {
        "badan": buat_material("Plastik_Biru", (0.008, 0.11, 0.33), (0.012, 0.16, 0.44),
                               0.38, 0.62, 14, 0.25),
        "dalam": buat_material("Plastik_Putih", (0.63, 0.66, 0.67), (0.70, 0.73, 0.74),
                               0.42, 0.66, 18, 0.18),
        "oranye": buat_material("Plastik_Oranye", (0.75, 0.14, 0.008), (0.85, 0.21, 0.012),
                                0.35, 0.58, 25, 0.2),
        "es": buat_material("Es_Basah", (0.72, 0.90, 0.98), (0.97, 0.99, 1.0),
                            0.02, 0.24, 22, 0.45, 0.003,
                            coat=1.0, transmisi=0.68, ior=1.31, ao_jarak=0.02),
        "kantong": buat_material("Kantong_Plastik", (0.70, 0.78, 0.82), (0.85, 0.90, 0.92),
                                 0.22, 0.48, 28, 0.6, 0.004,
                                 alpha=0.26, ior=1.46, ao_jarak=0.01),
        "karet": buat_material("Karet_Gelang", (0.45, 0.015, 0.01), (0.62, 0.03, 0.015),
                               0.55, 0.75, 120, 0.15, 0.0005),
        "logam": buat_material("Aluminium_Sendok", (0.46, 0.48, 0.50), (0.68, 0.70, 0.72),
                               0.24, 0.46, 45, 0.12, 0.001, metalik=1.0),
    }


# ---------------------------------------------------------------------------
# BADAN BOX: satu cangkang tertutup (luar -> bibir -> rongga)
# ---------------------------------------------------------------------------
def buat_badan(root, M, kol):
    hx, hy = LEBAR / 2, DALAM / 2
    ri = RADIUS - TEBAL * 0.55

    luar = [
        cincin(hx - 0.020, hy - 0.020, RADIUS - 0.012, 0.000),
        cincin(hx - 0.010, hy - 0.010, RADIUS - 0.005, 0.004),
        cincin(hx - 0.006, hy - 0.006, RADIUS - 0.003, 0.016),
        cincin(hx, hy, RADIUS, TINGGI - 0.040),
        cincin(hx + 0.006, hy + 0.006, RADIUS + 0.005, TINGGI - 0.032),
        cincin(hx + 0.006, hy + 0.006, RADIUS + 0.005, TINGGI - 0.006),
        cincin(hx + 0.001, hy + 0.001, RADIUS, TINGGI),
    ]
    dalam = [
        cincin(DALAM_X + 0.004, DALAM_Y + 0.004, ri + 0.004, TINGGI),
        cincin(DALAM_X, DALAM_Y, ri, TINGGI - 0.006),
        cincin(DALAM_X, DALAM_Y, ri, LANTAI + 0.012),
        cincin(DALAM_X - 0.003, DALAM_Y - 0.003, ri - 0.003, LANTAI + 0.003),
        cincin(DALAM_X - 0.012, DALAM_Y - 0.012, ri - 0.010, LANTAI),
    ]
    verts, faces = loft(luar + dalam)
    badan = buat_objek("Badan", verts, faces, M["badan"], root, kol, 50.0)

    # Rongga dalam memakai plastik putih (material kedua)
    badan.data.materials.append(M["dalam"])
    for p in badan.data.polygons:
        c = p.center
        if abs(c.x) <= DALAM_X + 0.0045 and abs(c.y) <= DALAM_Y + 0.0045 and c.z >= LANTAI - 0.001:
            p.material_index = 1

    # Pegangan samping kiri dan kanan, di luar dinding
    for s, sisi in ((-1, "Kiri"), (1, "Kanan")):
        x0, x1 = s * (hx + 0.001), s * (hx + 0.034)
        z = TINGGI - 0.095
        jalur = [(x0, -0.090, z), (s * (hx + 0.022), -0.090, z), (x1, -0.072, z),
                 (x1, -0.035, z), (x1, 0.035, z), (x1, 0.072, z),
                 (s * (hx + 0.022), 0.090, z), (x0, 0.090, z)]
        tabung_jalur("Pegangan_" + sisi, jalur, 0.010, M["oranye"], root, kol)
        for y, huruf in ((-0.090, "A"), (0.090, "B")):
            kotak(f"Dudukan_{sisi}_{huruf}", (0.016, 0.038, 0.038),
                  (s * (hx + 0.003), y, z), 0.005, M["badan"], root, kol)

    # Pengait depan (bagian badan) dan sumbat pembuangan air
    kotak("Kait_Badan", (0.085, 0.014, 0.020), (0, -hy - 0.007, TINGGI - 0.072),
          0.005, M["badan"], root, kol)
    tabung_jalur("Sumbat_Air", [(hx - 0.007, -0.11, 0.055), (hx + 0.012, -0.11, 0.055)],
                 0.017, M["oranye"], root, kol, 20)
    return badan


# ---------------------------------------------------------------------------
# TUTUP + ENGSEL
# ---------------------------------------------------------------------------
def buat_tutup(root, M, kol):
    hx, hy = LEBAR / 2 + 0.006, DALAM / 2 + 0.006
    sumbu_y = DALAM / 2 + 0.014      # sumbu engsel di belakang badan
    sumbu_z = TINGGI + 0.004

    pivot = empty("Pivot_Engsel", root, kol, (0, sumbu_y, sumbu_z))
    geser = Vector((0, -sumbu_y, -sumbu_z))    # koordinat box -> lokal pivot
    dasar = TINGGI + 0.0008

    profil = [(0.004, 0.000), (0.000, 0.004), (0.000, TEBAL_TUTUP - 0.022),
              (0.004, TEBAL_TUTUP - 0.012), (0.013, TEBAL_TUTUP - 0.004),
              (0.026, TEBAL_TUTUP), (0.048, TEBAL_TUTUP),
              (0.054, TEBAL_TUTUP - 0.007)]
    rings = [cincin(hx - i, hy - i, RADIUS + 0.006 - i * 0.6, dasar + z) for i, z in profil]
    verts, faces = loft(rings)
    buat_objek("Tutup", [v + geser for v in verts], faces, M["dalam"], pivot, kol, 50.0)

    # Sumbat insulasi yang masuk ke rongga saat tertutup
    sx, sy = DALAM_X - 0.004, DALAM_Y - 0.004
    ri = RADIUS - TEBAL * 0.55
    rings = [cincin(sx - 0.006, sy - 0.006, ri - 0.006, dasar - SUMBAT),
             cincin(sx, sy, ri, dasar - SUMBAT + 0.006),
             cincin(sx, sy, ri, dasar + 0.001)]
    verts, faces = loft(rings)
    buat_objek("Tutup_Sumbat", [v + geser for v in verts], faces, M["dalam"], pivot, kol)

    # Lidah pengunci di depan
    kotak("Kait_Tutup", (0.070, 0.010, 0.066),
          Vector((0, -hy - 0.0105, TINGGI - 0.017)) + geser,
          0.0045, M["oranye"], pivot, kol)
    kotak("Kait_Sambungan", (0.070, 0.012, 0.014),
          Vector((0, -hy - 0.004, TINGGI + 0.012)) + geser,
          0.004, M["oranye"], pivot, kol)

    # Engsel: ruas badan dan ruas tutup berselang-seling, tidak bertumpuk
    for s, sisi in ((-1, "Kiri"), (1, "Kanan")):
        cx = s * 0.19
        for dx, huruf in ((-0.027, "A"), (0.027, "B")):
            x = cx + dx
            tabung_jalur(f"Engsel_Badan_{sisi}_{huruf}",
                         [(x - 0.012, sumbu_y, sumbu_z), (x + 0.012, sumbu_y, sumbu_z)],
                         0.007, M["oranye"], root, kol)
            kotak(f"Daun_Badan_{sisi}_{huruf}", (0.024, 0.012, 0.030),
                  (x, DALAM / 2 + 0.009, TINGGI - 0.017), 0.003, M["oranye"], root, kol)
        tabung_jalur(f"Engsel_Tutup_{sisi}",
                     [Vector((cx - 0.0135, sumbu_y, sumbu_z)) + geser,
                      Vector((cx + 0.0135, sumbu_y, sumbu_z)) + geser],
                     0.007, M["oranye"], pivot, kol)
        kotak(f"Daun_Tutup_{sisi}", (0.026, 0.009, 0.008),
              Vector((cx, sumbu_y - 0.004, sumbu_z + 0.007)) + geser,
              0.002, M["oranye"], pivot, kol)
    return pivot


def pasang_kontrol_tutup(root, pivot):
    """Custom property 'buka_tutup' + driver ke rotasi engsel."""
    root["buka_tutup"] = 1.0
    root.id_properties_ui("buka_tutup").update(
        min=0.0, max=1.0, soft_min=0.0, soft_max=1.0,
        description="0 = tertutup, 1 = terbuka")
    fc = pivot.driver_add("rotation_euler", 0)
    drv = fc.driver
    drv.type = 'SCRIPTED'
    var = drv.variables.new()
    var.name = "b"
    var.type = 'SINGLE_PROP'
    var.targets[0].id = root
    var.targets[0].data_path = '["buka_tutup"]'
    # Ekspresi sederhana: tetap jalan walau Auto Run Scripts dimatikan
    drv.expression = f"-b * {math.radians(SUDUT_BUKA):.6f}"


def animasi_tutup(root, frame_awal=1, durasi=30):
    """Opsional: animasi tertutup -> terbuka -> tertutup."""
    jeda = durasi
    for frame, nilai in ((frame_awal, 0.0), (frame_awal + durasi, 1.0),
                         (frame_awal + durasi + jeda, 1.0),
                         (frame_awal + 2 * durasi + jeda, 0.0)):
        root["buka_tutup"] = nilai
        root.keyframe_insert(data_path='["buka_tutup"]', frame=frame)


# ---------------------------------------------------------------------------
# ISI BOX: ES BALOK (sisi kiri rongga)
# ---------------------------------------------------------------------------
def buat_es_balok(root, M, kol):
    lebar, panjang, tinggi = 0.100, 0.260, 0.100
    x1 = -DALAM_X + 0.010 + lebar / 2
    x2 = x1 + lebar + CELAH * 2
    z = LANTAI + CELAH / 3 + tinggi / 2
    kotak("Es_Balok_1", (lebar, panjang, tinggi), (x1, 0.000, z), 0.012,
          M["es"], root, kol, kasar=0.004, seg=24, seed=1)
    kotak("Es_Balok_2", (lebar, panjang, tinggi), (x2, 0.008, z), 0.012,
          M["es"], root, kol, kasar=0.004, seg=24, seed=2)
    atas = 0.090
    z_atas = z + tinggi / 2 + CELAH / 3 + atas / 2
    kotak("Es_Balok_3", (lebar, 0.230, atas), ((x1 + x2) / 2, -0.010, z_atas), 0.012,
          M["es"], root, kol, rot_z=math.radians(9), kasar=0.004, seg=24, seed=3)


# ---------------------------------------------------------------------------
# ISI BOX: KANTONG PLASTIK ES BATU (tengah)
# ---------------------------------------------------------------------------
def buat_kantong(root, M, kol, x=0.045, y=0.0):
    rng = random.Random(7)
    wadah = empty("Kantong_Grup", root, kol, (x, y, LANTAI + 0.001))

    # Profil: (setengah lebar, setengah dalam, radius sudut, tinggi, kerutan)
    profil = [
        (0.052, 0.090, 0.036, 0.000, 0.000),
        (0.066, 0.104, 0.040, 0.008, 0.001),
        (0.070, 0.110, 0.040, 0.030, 0.003),
        (0.070, 0.110, 0.040, 0.070, 0.004),
        (0.070, 0.109, 0.040, 0.110, 0.003),
        (0.068, 0.106, 0.040, 0.142, 0.003),
        (0.055, 0.082, 0.038, 0.166, 0.005),
        (0.033, 0.044, 0.028, 0.186, 0.006),
        (0.011, 0.012, 0.010, 0.202, 0.001),
        (0.009, 0.009, 0.008, 0.214, 0.000),
        (0.018, 0.020, 0.014, 0.228, 0.004),
        (0.030, 0.036, 0.018, 0.246, 0.008),
    ]
    rings = []
    for k, (hx, hy, r, z, kerut) in enumerate(profil):
        c = cincin(hx, hy, r, z, n=14)
        for i, v in enumerate(c):
            arah = Vector((v.x, v.y, 0)).normalized()
            d = abs(noise.noise(Vector((v.x * 55, v.y * 55, z * 40 + 2.3))))
            v -= arah * min(d * kerut * 1.6, hx * 0.3)     # hanya ke dalam
            if k >= 10:                                    # ujung plastik bergerigi
                v.z += math.sin(i * 1.3) * 0.006
        rings.append(c)
    verts, faces = loft(rings, tutup_awal=True, tutup_akhir=False)
    buat_objek("Kantong_Plastik", verts, faces, M["kantong"], wadah, kol, 35.0)

    # Karet gelang pengikat: dua lilitan di leher kantong
    for n, z in enumerate((0.206, 0.211)):
        jalur = [(0.0118 * math.cos(a), 0.0118 * math.sin(a), z + 0.0015 * math.sin(a * 2 + n))
                 for a in (2 * math.pi * i / 36 for i in range(38))]
        tabung_jalur(f"Karet_{n + 1}", jalur, 0.0024, M["karet"], wadah, kol, 8)

    # Es kristal di dalam kantong (grid, jadi tidak saling menembus)
    s, jarak, nomor = 0.030, 0.037, 0
    for lapis in range(4):
        for ix in (-1, 0, 1):
            for iy in (-2, -1, 0, 1, 2):
                if lapis == 3 and (abs(iy) > 1 or rng.random() < 0.35):
                    continue
                nomor += 1
                pos = (ix * jarak + rng.uniform(-0.001, 0.001),
                       iy * jarak + rng.uniform(-0.001, 0.001),
                       0.004 + s / 2 + lapis * 0.033)
                kotak(f"Es_Kristal_{nomor:02d}", (s, s, s), pos, 0.007,
                      M["es"], wadah, kol, rot_z=math.radians(rng.uniform(-9, 9)),
                      kasar=0.002, seg=8, seed=10 + nomor)
    return wadah


# ---------------------------------------------------------------------------
# ISI BOX: SENDOK ES (kanan, bersandar ke dinding)
# ---------------------------------------------------------------------------
def buat_sendok(root, M, kol):
    R, t = 0.038, 0.003           # radius dan tebal mangkuk
    Lm, Lg = 0.105, 0.105         # panjang mangkuk dan gagang
    n = 24
    sudut = [math.radians(-100 + 200 * i / n) for i in range(n + 1)]

    # Mangkuk: talang setengah lingkaran dengan mulut miring
    def irisan(f):
        ring = []
        for radius, urutan in ((R, sudut), (R - t, sudut[::-1])):
            for a in urutan:
                u0 = 0.030 * (1 - math.cos(a))
                u = u0 + (Lm - u0) * f
                ring.append(Vector((u, radius * math.sin(a), -radius * math.cos(a))))
        return ring

    v_mangkuk, f_mangkuk = loft([irisan(i / 8) for i in range(9)])

    # Dinding belakang mangkuk
    def setengah_cakram(u):
        return [Vector((u, R * math.sin(a), -R * math.cos(a))) for a in sudut]

    v_cakram, f_cakram = loft([setengah_cakram(Lm - 0.002), setengah_cakram(Lm + 0.005)])

    # Gagang dengan ujung membulat
    rings = []
    for u, r in ((Lm + 0.003, 0.010), (Lm + 0.020, 0.0095), (Lm + Lg - 0.030, 0.011),
                 (Lm + Lg - 0.012, 0.0135), (Lm + Lg - 0.003, 0.012), (Lm + Lg, 0.006)):
        rings.append([Vector((u, r * math.cos(2 * math.pi * k / 16),
                              -0.016 + r * math.sin(2 * math.pi * k / 16)))
                      for k in range(16)])
    v_gagang, f_gagang = loft(rings)

    # Miringkan, lalu geser berdasarkan batas mesh sebenarnya:
    # titik terendah di atas lantai, titik terkanan di depan dinding.
    miring = Matrix.Rotation(math.radians(-58), 3, 'Y')
    bagian = [[miring @ v for v in vs] for vs in (v_mangkuk, v_cakram, v_gagang)]
    semua = [v for vs in bagian for v in vs]
    geser = Vector((DALAM_X - CELAH / 2 - max(v.x for v in semua),
                    0.030,
                    LANTAI + CELAH / 2 - min(v.z for v in semua)))

    wadah = empty("Sendok_Grup", root, kol)
    for nama, vs, fs in zip(("Sendok_Mangkuk", "Sendok_Belakang", "Sendok_Gagang"),
                            bagian, (f_mangkuk, f_cakram, f_gagang)):
        buat_objek(nama, [v + geser for v in vs], fs, M["logam"], wadah, kol, 45.0)
    return wadah


# ---------------------------------------------------------------------------
# FUNGSI UTAMA
# ---------------------------------------------------------------------------
def hapus_lama():
    """Menghapus hasil run sebelumnya (hanya yang berawalan BES_)."""
    for data in (bpy.data.objects, bpy.data.meshes, bpy.data.materials,
                 bpy.data.lights, bpy.data.cameras, bpy.data.collections,
                 bpy.data.worlds):
        for item in list(data):
            if item.name.startswith(PREFIX):
                data.remove(item)


def buat_box_es(lokasi=(0.0, 0.0, 0.0), skala=1.0):
    """Membuat satu set box es. Mengembalikan objek root (Empty)."""
    kol = bpy.data.collections.new(PREFIX + "Set_Box_Es")
    bpy.context.scene.collection.children.link(kol)

    root = empty("Root", None, kol)
    root.empty_display_size = 0.45
    M = semua_material()

    buat_badan(root, M, kol)
    pivot = buat_tutup(root, M, kol)
    pasang_kontrol_tutup(root, pivot)
    buat_es_balok(root, M, kol)
    buat_kantong(root, M, kol)
    buat_sendok(root, M, kol)

    root.location = lokasi
    root.scale = (skala, skala, skala)
    root.update_tag()
    bpy.context.view_layer.update()
    return root


# ---------------------------------------------------------------------------
# STUDIO: latar, kamera, lighting 3 titik, pengaturan render
# ---------------------------------------------------------------------------
def arahkan(ob, target):
    ob.rotation_euler = (Vector(target) - ob.location).to_track_quat('-Z', 'Y').to_euler()


def siapkan_studio(root):
    scene = bpy.context.scene
    s = root.scale.x
    asal = root.location.copy()
    kol = bpy.data.collections.new(PREFIX + "Studio")
    scene.collection.children.link(kol)
    target = asal + Vector((0, 0.04, 0.33)) * s

    # Lantai polos sebagai penangkap bayangan
    mat = buat_material("Latar", (0.34, 0.26, 0.18), (0.40, 0.31, 0.22),
                        0.75, 0.9, 3, 0.1, ao_jarak=0.08)
    d = 8.0 * s
    lantai = buat_objek("Latar_Lantai",
                        [(-d, -d, 0), (d, -d, 0), (d, d, 0), (-d, d, 0)],
                        [(0, 1, 2, 3)], mat, None, kol)
    lantai.location = asal + Vector((0, 0, -0.0008 * s))

    dunia = bpy.data.worlds.new(PREFIX + "Dunia")
    if bpy.app.version < (5, 0, 0):
        dunia.use_nodes = True
    bg = next(n for n in dunia.node_tree.nodes if n.type == 'BACKGROUND')
    bg.inputs["Color"].default_value = (0.55, 0.65, 0.78, 1.0)
    bg.inputs["Strength"].default_value = 0.45
    scene.world = dunia

    def lampu(nama, jenis, posisi, energi, warna, ukuran):
        data = bpy.data.lights.new(PREFIX + nama, jenis)
        data.color = warna
        if jenis == 'SUN':
            data.energy = energi
            data.angle = math.radians(ukuran)   # kecil = bayangan tegas
        else:
            data.energy = energi * s * s
            data.size = ukuran * s
        ob = bpy.data.objects.new(PREFIX + nama, data)
        kol.objects.link(ob)
        ob.location = asal + Vector(posisi) * s
        arahkan(ob, target)
        return ob

    lampu("Key_Matahari", 'SUN', (-1.0, -0.8, 2.2), 2.3, (1.0, 0.93, 0.82), 1.5)
    lampu("Fill", 'AREA', (1.4, -0.8, 0.8), 7.0, (0.75, 0.85, 1.0), 1.0)
    lampu("Rim", 'AREA', (0.9, 1.1, 1.1), 14.0, (0.85, 0.93, 1.0), 0.5)

    cam_data = bpy.data.cameras.new(PREFIX + "Kamera")
    cam_data.lens = 52.0
    kamera = bpy.data.objects.new(PREFIX + "Kamera", cam_data)
    kol.objects.link(kamera)
    kamera.location = asal + Vector((0.34, -1.20, 2.05)) * s
    arahkan(kamera, target)
    scene.camera = kamera

    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 128
    scene.cycles.use_denoising = True
    scene.cycles.transparent_max_bounces = 24
    scene.cycles.transmission_bounces = 16
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1200
    scene.view_settings.view_transform = 'Standard'
    scene.view_settings.look = 'None'
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0


# ---------------------------------------------------------------------------
# CONTOH PEMAKAIAN
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    # Buang Cube/Light/Camera bawaan Blender agar tidak menimpa box
    for nama, tipe in (("Cube", 'MESH'), ("Light", 'LIGHT'), ("Camera", 'CAMERA')):
        ob = bpy.data.objects.get(nama)
        if ob and ob.type == tipe:
            bpy.data.objects.remove(ob, do_unlink=True)

    hapus_lama()
    box = buat_box_es(lokasi=(0.0, 0.0, 0.0), skala=1.0)
    siapkan_studio(box)

    # Tutup terbuka agar isi terlihat (ubah ke 0.0 untuk menutup)
    box["buka_tutup"] = 1.0
    # animasi_tutup(box, frame_awal=1, durasi=30)   # aktifkan bila perlu animasi
    box.update_tag()
    bpy.context.view_layer.update()
    print("Box es selesai dibuat:", box.name)
