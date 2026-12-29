#!/usr/bin/env python3
"""Animasi Kota Hantu Episode 4 'Kereta Terakhir Jam 12' (29 Des 2026).
Basis adegan/kamera still ronde 2 (26 adegan, stasiun+kereta+kondektur
Claude terpaten, sepur 1435 pas roda, kondektur alpha 0,30). Engine
animasi di bawah file: 24fps, hard cut, kamera sorot benda disebut
narator, lampu berkedip horor, pohon angin sepoi, genangan beriak,
kabut volumetrik (env KABUT>0, untuk GitHub), kereta bergerak roda
berputar jarak/radius, dialog mulut bergerak narasi mulut tutup,
gerak cekatan pose-to-pose kontinu. Mode: -- contoh|full [a b]|qa <dtk..>|audit
Env: FRAMES_OUT RES_X RES_Y SAMPLES THREADS KABUT TIMELINE_JSON."""
import math, os, sys, random, json
import bpy
from mathutils import Vector
# ===== TABEL DURASI FINAL timeline VO (ubah di sini / timeline.json) =====
FPS = 24
TOTAL_DETIK = 146.25         # audio_final: baris s01-s25 + ekor jam 3,6 dtk
# batas adegan = jendela baris timeline persis (detik global):
# 1-3 s01 narator, 4 mesin sfx, 5-6 s02/s03, 7-8 s04/s05,
# 9-10 s06 kereta datang, 11 pintu, 12 s07, 13 s08/s09, 14 s10,
# 15 s11, 16 s12, 17 s13/s14 flashback, 18-19 s15, 20 s16,
# 21 s17, 22 s18/s19 pelubang, 23 s20/s21, 24 s22, 25 s23/s24,
# 26 s25 + ekor jam 142,65-146,25
BATAS = [0,7.60,9.80,12.07,13.22,17.20,22.76,29.50,34.46,42.50,
         46.35,47.60,52.85,59.63,62.67,65.41,72.07,81.39,88.50,
         93.46,99.35,105.52,113.90,119.71,123.94,130.22,146.25]
DURASI = [BATAS[i+1]-BATAS[i] for i in range(26)]
# jendela dialog mulut bergerak (adegan, siapa, mulai, akhir detik global);
# di luar jendela ini mulut tutup (narasi/pengumuman/anak di luar layar)
DIALOG = [
 (5,"bima",13.22,18.64),(6,"bima",13.22,18.64),(6,"darto",19.04,22.76),
 (8,"bima",32.95,34.46),(12,"kondektur",47.60,52.45),
 (13,"darto",52.85,54.58),(13,"kondektur",54.98,59.63),
 (14,"bima",60.33,62.27),(16,"darto",65.41,71.67),
 (17,"bima",72.07,73.12),(20,"darto",93.46,98.95),
 (22,"bima",105.92,109.10),(22,"kondektur",109.65,113.50),
 (24,"bima",119.71,122.49),(25,"bima",127.40,129.37)]
BASE = os.path.dirname(os.path.abspath(__file__))
_kandidat = [os.environ.get("TIMELINE_JSON", ""),
             os.path.join(BASE, "timeline.json"),
             os.path.join(BASE, "..", "timeline.json")]
for _cand in _kandidat:
    if _cand and os.path.isfile(_cand):
        _tl = json.load(open(_cand))
        if _tl.get("durasi") and len(_tl["durasi"]) == 26:
            DURASI = [float(x) for x in _tl["durasi"]]
            if _tl.get("dialog"):
                DIALOG = [(int(a), b, float(c), float(d))
                          for a, b, c, d in _tl["dialog"]]
            print("TIMELINE", _cand, DURASI, flush=True)
        break
MULAI = [sum(DURASI[:i]) for i in range(26)]
TOTAL_FRAME = int(round(sum(DURASI) * FPS))
for p in (BASE, os.path.join(BASE, ".."), os.path.join(BASE, "..", ".."), os.path.join(BASE, "..", "kota-hantu-ep3"),
          os.path.expanduser("~/workspace/desa-tetap"),
          os.path.expanduser("~/workspace/audit-anti-tembus")):
    sys.path.insert(0, os.path.abspath(p))
import gaya_asalmula as G
OUT = os.environ.get("OUTDIR", os.path.join(BASE, "stills"))
os.makedirs(OUT, exist_ok=True)
scene = bpy.context.scene
scene.render.engine = os.environ.get('ENGINE','CYCLES')
if scene.render.engine=='BLENDER_WORKBENCH':
    scene.display.shading.light='STUDIO'; scene.display.shading.color_type='MATERIAL'
    scene.display.shading.show_cavity=True; scene.display.shading.cavity_type='BOTH'
    scene.display.shading.show_shadows=True
if scene.render.engine=='BLENDER_EEVEE':
    scene.eevee.taa_render_samples=16
scene.cycles.samples = int(os.environ.get("SAMPLES", "16"))
scene.cycles.use_adaptive_sampling = True
scene.cycles.adaptive_threshold = 0.10
scene.cycles.use_light_tree = False
scene.cycles.max_bounces = 3
scene.cycles.transparent_max_bounces = 12
scene.cycles.use_denoising = True
scene.render.resolution_percentage = int(os.environ.get('RESPCT','100'))
scene.render.resolution_x = 720; scene.render.resolution_y = 1280
scene.view_settings.view_transform = 'Standard'  # checklist paten
scene.sequence_editor_clear()
scene.render.use_compositing=False; scene.render.use_sequencer=False
scene.cycles.use_denoising=False
scene.use_nodes=False
random.seed(48)
AKTOR = {"AM_darto", "AM_anak_bima"}
lindung = set()
for o in bpy.data.objects:
    if o.parent is None and o.name in AKTOR:
        lindung.add(o.name); lindung.update(c.name for c in o.children_recursive)
for o in bpy.data.objects:
    if o.name not in lindung: o.hide_render = True
darto = bpy.data.objects["AM_darto"]; bima = bpy.data.objects["AM_anak_bima"]
for o in (darto, bima):
    for x in [o] + list(o.children_recursive):
        if not x.name.startswith("wajah_"): x.hide_render = False

import stasiun_claude as STN
print('TAHAP stasiun',flush=True); STN.buat_stasiun_kota()
for _o in bpy.data.objects:
    if _o.name.startswith('STN_rel_'):
        _o.location.y += 0.184 if _o.name.endswith('_2') else -0.184
print('SEPUR rel digeser keluar 184mm -> 1435 pas roda kereta',flush=True)
import kereta_claude as KRT
print('TAHAP kereta',flush=True); kereta = KRT.buat_kereta(); print('TAHAP kereta ok',flush=True); krt_root = kereta["root"]
# jalur 1 y=-4,6 kepala rel z=0,40; gerbong terakhir di tengah peron
def taruh_kereta(x=14.0, tampil=True, pintu=0.0, lampu=True):
    for o in bpy.data.objects:
        if o.name.startswith("KRT_"): o.hide_render = not tampil
    krt_root.location = (x if tampil else 300.0, -4.6, 0.40); krt_root.rotation_euler = (0,0,0)
    KRT.buka_pintu_gerbong(pintu, sisi='Ki')  # sisi peron +Y
    KRT.nyalakan_lampu(malam=lampu)

# kondektur Claude terpaten (957 baris, GHOST_ALPHA 0,30)
import kondektur_claude as KND
if bpy.context.window: bpy.context.window.scene = scene
kond = KND.ROOT; kond.name = "AM_kondektur"
for _o in list(KND.KOL.objects):
    if _o.parent is None and _o != kond:
        bpy.data.objects.remove(_o, do_unlink=True)
for _o in [kond] + list(kond.children_recursive):
    if _o.name not in scene.collection.objects:
        try: scene.collection.objects.link(_o)
        except Exception: pass
for _o in [kond] + list(kond.children_recursive):
    if _o.type == 'MESH': _o.visible_shadow = False
KND.set_ghost_alpha(0.30)
# emisi kepala hantu diturunkan agar wajah+transparansi alpha 0,30
# terbaca (bentuk/material Claude tidak diubah, hanya kuat emisi)
for _nm, _kuat in (("Kepala", 0.30), ("Putih", 0.35), ("Kulit", 0.05)):
    _m = KND.MATERIAL.get(_nm)
    if _m:
        _m.node_tree.nodes["KND_BSDF"].inputs[
            "Emission Strength"].default_value = _kuat
for _m in KND.MATERIAL.values(): _m.surface_render_method='DITHERED'
scene.cycles.transparent_max_bounces=4; KND.SCENE.cycles.transparent_max_bounces=4
kond.scale = (0.68, 0.68, 0.68)  # tinggi ~1,78 m sejajar Darto
kond.rotation_mode = 'XYZ'  # ROOT Claude quaternion: rotation_euler
# taruh() terabaikan -> kondektur selalu menghadap -Y (punggung ronde2)
print('TAHAP kond Claude ok',flush=True)
def tampil_kond(on):
    if not on: kond.location=(300,0,0)
    for x in [kond] + list(kond.children_recursive):
        x.hide_render = not on
tampil_kond(False)

# dunia malam + bulan (Directional Shadow checklist)
w = scene.world; w.use_nodes = True
w.node_tree.nodes.clear()
tc = w.node_tree.nodes.new('ShaderNodeTexCoord')
sep = w.node_tree.nodes.new('ShaderNodeSeparateXYZ')
ramp = w.node_tree.nodes.new('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].position = 0.42
ramp.color_ramp.elements[0].color = (0.05,0.07,0.14,1)
ramp.color_ramp.elements[1].position = 0.72
ramp.color_ramp.elements[1].color = (0.008,0.018,0.07,1)
vol = w.node_tree.nodes.new('ShaderNodeVolumeScatter')
vol.inputs['Color'].default_value=(0.45,0.58,0.80,1); vol.inputs['Density'].default_value=float(os.environ.get('KABUT','0'))
bg = w.node_tree.nodes.new('ShaderNodeBackground'); bg.inputs[1].default_value = 1.35
out = w.node_tree.nodes.new('ShaderNodeOutputWorld')
KABUT_NODE = vol
for a,b in ((tc.outputs["Normal"],sep.inputs[0]),(sep.outputs["Z"],ramp.inputs[0]),
            (ramp.outputs[0],bg.inputs[0]),(bg.outputs[0],out.inputs[0])):
    w.node_tree.links.new(a,b)
if float(os.environ.get('KABUT','0'))>0:
    w.node_tree.links.new(vol.outputs[0],out.inputs[1])
ld = bpy.data.lights.new("KH_bulan",'SUN'); ld.energy=0.95
ld.color=(0.5,0.65,1.0); ld.angle=0.4
bulan = bpy.data.objects.new("KH_bulan",ld)
bulan.rotation_euler = Vector((0.5,-0.4,-0.75)).normalized().to_track_quat("-Z","Y").to_euler()
scene.collection.objects.link(bulan)
def cahaya(nama, loc, energi, warna=(1.0,0.72,0.42)):
    d = bpy.data.lights.new(nama,'POINT'); d.energy=energi; d.color=warna
    d.shadow_soft_size=0.35
    o = bpy.data.objects.new(nama,d); o.location=loc
    scene.collection.objects.link(o); return o
isi = cahaya("KH_isi",(0,-6,4),30,(0.55,0.68,1.0))
def emisi(nama, warna, kuat):
    m = G.mat(nama, warna, 0.5)
    bs=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]
    bs.inputs["Emission Color"].default_value=(*warna,1)
    bs.inputs["Emission Strength"].default_value=kuat
    return m
def tembus(nama, warna, alpha, ek=0.0):
    m=G.mat(nama,warna,0.6)
    bs=[n for n in m.node_tree.nodes if n.type=='BSDF_PRINCIPLED'][0]
    bs.inputs["Alpha"].default_value=alpha
    if ek:
        bs.inputs["Emission Color"].default_value=(*warna,1)
        bs.inputs["Emission Strength"].default_value=ek
    m.surface_render_method='DITHERED'; return m
M={"kertas":G.mat("KH4_kertas",(0.86,0.80,0.64),0.9),
 "tinta":G.mat("KH4_tinta",(0.10,0.09,0.10),0.9),
 "merah_teks":emisi("KH4_merah_teks",(0.85,0.10,0.08),0.35),
 "kayu":G.mat_noise("KH4_kayu",(0.42,0.30,0.18),(0.28,0.19,0.11),3),
 "besi":G.mat("KH4_besi",(0.22,0.23,0.25),0.55),
 "kulit_tas":G.mat_noise("KH4_tas",(0.38,0.24,0.13),(0.24,0.15,0.08),4),
 "kabut":tembus("KH4_kabut",(0.62,0.72,0.88),0.05,0.08),
 "air":tembus("KH4_genangan",(0.20,0.38,0.55),0.55,0.25),
 "riak":tembus("KH4_riak_mat",(0.75,0.85,0.95),0.35,0.30),
 "daun":G.mat_noise("KH4_daun",(0.10,0.30,0.14),(0.05,0.18,0.08),3),
 "batang":G.mat_noise("KH4_batang",(0.30,0.20,0.12),(0.18,0.12,0.07),4),
 "putih":G.mat("KH4_putih",(0.90,0.88,0.82),0.8),
 "kuning":emisi("KH4_kuning",(1.0,0.80,0.20),0.6),
 "berkas":tembus("KH4_berkas",(1.0,0.82,0.45),0.10,0.35),
 "merah":G.mat("KH4_merah",(0.62,0.12,0.10),0.7),
 "lampu":emisi("KH4_lampu",(1.0,0.80,0.45),6.0)}
grup={}
def grup_baru(nama):
    r=G.empty("KH4_"+nama,None,(0,0,0)); grup[nama]=r; return r
def tampil_grup(aktif):
    for nama,r in grup.items():
        for x in [r]+list(r.children_recursive):
            x.hide_render = nama not in aktif
def box(parent,loc,scale,mat,rot=(0,0,0)):
    return G.box("KH4_b",parent,loc,tuple(v*2 for v in scale),mat,rot)
def cyl(parent,loc,r,d,mat,rot=(0,0,0),scale=(1,1,1)):
    return G.cyl("KH4_c",parent,loc,r,d,mat,rot,scale)
def sph(parent,loc,scale,mat):
    return G.sphere("KH4_s",parent,loc,scale,mat,20)
def teks(parent,isi_teks,loc,ukuran,mat,rot=(math.radians(90),0,0),extrude=0.008):
    cu=bpy.data.curves.new("KH4_teks",'FONT'); cu.body=isi_teks
    cu.size=ukuran; cu.align_x='CENTER'; cu.align_y='CENTER'; cu.extrude=extrude
    o=bpy.data.objects.new("KH4_teks",cu); o.location=loc; o.rotation_euler=rot
    scene.collection.objects.link(o)
    if mat: cu.materials.append(mat)
    if parent: o.parent=parent
    return o
PH=0.50
def taruh(root,x,y,deg,z=PH+0.040):
    if root.name=='AM_kondektur': z-=0.021
    root.location=(x,y,z); root.rotation_euler=(0,0,math.radians(deg))
def tampil_karakter(d=True,b=True):
    for root,on in ((darto,d),(bima,b)):
        for x in [root]+list(root.children_recursive):
            if not x.name.startswith("wajah_"): x.hide_render=not on
cam=bpy.data.objects.new("KH4_Kamera",bpy.data.cameras.new("KH4_Kamera"))
scene.collection.objects.link(cam); scene.camera=cam
def bidik(pos,target,lens=30,energi=35):
    cam.location=pos; cam.data.lens=lens
    cam.rotation_euler=(Vector(target)-Vector(pos)).to_track_quat("-Z","Y").to_euler()
    isi.location=((pos[0]+target[0])/2,(pos[1]+target[1])/2,max(pos[2],target[2])+1.6)
    isi.data.energy=energi
def arah(deg):
    a=math.radians(deg); return Vector((math.sin(a),-math.cos(a),0))
def tangan(root,sisi="kanan"):
    bpy.context.view_layer.update(); d=G._parts(root); siku=d["siku_"+sisi]
    for c in siku.children:
        if c.name.startswith("tangan"): return c.matrix_world.translation.copy()
    return siku.matrix_world.translation.copy()
def toleh(root,deg):
    G._parts(root)["kepala"].rotation_euler=(0,0,math.radians(deg))
def pose_pegang(root,expr="kaget"):
    G.gerak_diam_hidup(root,0.4,expr=expr); d=G._parts(root)
    d["lengan_kanan"].rotation_euler=(math.radians(-68),math.radians(-8),math.radians(-6))
    d["siku_kanan"].rotation_euler=(math.radians(-22),0,0)
def pose_dua(root,expr="kaget"):
    G.gerak_diam_hidup(root,0.4,expr=expr); d=G._parts(root)
    d["lengan_kanan"].rotation_euler=(math.radians(-62),math.radians(-20),math.radians(-8))
    d["lengan_kiri"].rotation_euler=(math.radians(-62),math.radians(20),math.radians(8))
    for k in ("siku_kanan","siku_kiri"):
        d[k].rotation_euler=(math.radians(-28),0,0)
def senter(r,root,deg):
    f=arah(deg); hp=tangan(root)
    g=G.empty("KH4_senter",r,tuple(hp+f*0.05)); g.rotation_euler=(0,0,math.radians(deg))
    cyl(g,(0,0.02,0),0.058,0.30,M["merah"],rot=(math.radians(90),0,0)).name="KH4_senter_badan"
    cyl(g,(0,-0.19,0),0.088,0.10,M["besi"],rot=(math.radians(90),0,0))
    sph(g,(0,-0.25,0),(0.072,0.028,0.072),M["lampu"])
    bk=G.cone("KH4_berkas",g,(0,-1.05,-0.10),0.05,0.42,1.6,M["berkas"],rot=(math.radians(96),0,0))
    bk.visible_shadow=False
    c=cahaya("KH4_senter_c",tuple(hp+f*0.7),80); c.parent=r
def papan_tiket(r,loc,deg,skala=1.0,baris=("48 PENUMPANG","JAM 12.00"),ukuran=0.085):
    g=G.empty("KH4_tiket",r,loc); g.rotation_euler=(0,0,math.radians(deg))
    g.scale=(skala,skala,skala)
    box(g,(0,0,0),(0.34,0.015,0.22),M["kertas"]).name="KH4_tiket_kertas"
    teks(g,baris[0],(0,-0.03,0.09),ukuran,M["tinta"],extrude=0.002)
    teks(g,baris[1],(0,-0.03,-0.09),ukuran,M["merah_teks"],extrude=0.002)
    return g
def pegang_tiket(r,root,deg,skala=1.0,baris=("48 PENUMPANG","JAM 12.00"),ukuran=0.085):
    pose_dua(root); hk,hl=tangan(root),tangan(root,"kiri")
    t=(hk+hl)/2+arah(deg)*0.45; t.z=max(hk.z,hl.z)-0.12
    return papan_tiket(r,tuple(t),deg,skala,baris,ukuran)
def manifest48(r,loc,deg,skala=1.0,reveal=False):
    g=G.empty("KH4_manifest",r,loc); g.rotation_euler=(0,0,math.radians(deg))
    g.scale=(skala,skala,skala)
    box(g,(0,0,0),(0.40,0.02,0.46),M["kayu"]).name="KH4_manifest_papan"
    box(g,(0,-0.022,0),(0.36,0.008,0.42),M["kertas"])
    if reveal:
        teks(g,"47 PENUMPANG\nDIEVAKUASI", (0,-0.04,0.22),0.085,M["tinta"],extrude=0.002)
        teks(g,"SATU PETUGAS\nTERTINGGAL",(0,-0.04,-0.08),0.085,M["merah_teks"],extrude=0.002)
        teks(g,"30 TAHUN",(0,-0.04,-0.32),0.09,M["merah_teks"],extrude=0.002)
        return g
    teks(g,"MANIFEST 48",(0,-0.04,0.36),0.09,M["tinta"],extrude=0.002)
    for i,no in enumerate((44,45,46,47)):
        z=0.20-i*0.11
        teks(g,"%d. PENUMPANG"%no,(0,-0.04,z),0.075,M["tinta"],extrude=0.002)
        box(g,(0,-0.045,z),(0.28,0.006,0.011),M["merah"],rot=(0,math.radians(5),0))
    teks(g,"48. BIMA",(0,-0.04,-0.30),0.10,M["merah_teks"],extrude=0.002)
    return g
def pegang_manifest(r,root,deg,skala=1.0,reveal=False):
    pose_dua(root); hk,hl=tangan(root),tangan(root,"kiri")
    t=(hk+hl)/2+arah(deg)*0.48; t.z=max(hk.z,hl.z)-0.30
    return manifest48(r,tuple(t),deg,skala,reveal)
def kabut(r,n=8,xr=(-14,14),yr=(-9,-3)):
    return  # kabut volumetrik di animasi; bola transparan membunuh Cycles lokal
    for _ in range(n):
        o=sph(r,(random.uniform(*xr),random.uniform(*yr),random.uniform(0.5,1.6)),
              (random.uniform(1.6,3.0),random.uniform(0.9,1.6),0.28),M["kabut"])
        o.visible_shadow=False
def pohon(r,x,y,skala=1.0):
    g=G.empty("KH4_pohon",r,(x,y,0)); g.scale=(skala,)*3
    cyl(g,(0,0,1.4),0.14,2.8,M["batang"])
    for dx,dy,dz,s in ((0,0,3.4,1.25),(-0.8,0.2,2.9,0.9),(0.8,-0.1,3.0,0.95)):
        sph(g,(dx,dy,dz),(s,s*0.85,s*0.8),M["daun"])
    return g
def genangan(r,x,y):
    o=cyl(r,(x,y,PH+0.006),0.55,0.012,M["air"],scale=(1.5,0.8,1))
    o.visible_shadow=False
    for rr in (0.18,0.32,0.46):  # riak beriak membesar di animasi
        ring=cyl(r,(x,y,PH+0.014),rr,0.006,M["riak"],scale=(1.5,0.8,1))
        ring.name="KH4_riak"; ring.visible_shadow=False
def lampu_jalan(r,nyala=3):
    for i,lx in enumerate((-13,-9.5,-6)):
        cyl(r,(lx,-10.5,2.1),0.07,4.2,M["besi"])  # tepi jalan, bukan rel
        sph(r,(lx,-10.5,4.3),(0.2,0.2,0.15),M["lampu"] if i<nyala else M["besi"]).name="KH4_bola_lampu_jalan_%d"%i
        if i<nyala:
            c=cahaya("KH4_lj%d"%i,(lx,-10.5,4.0),60); c.parent=r
def tas_tua(r,loc,deg=0,buka=False):
    g=G.empty("KH4_tas",r,loc); g.rotation_euler=(0,0,math.radians(deg))
    box(g,(0,0,0.20),(0.34,0.17,0.20),M["kulit_tas"]).name="KH4_tas_badan"
    box(g,(0,0,0.42),(0.35,0.18,0.035),M["kulit_tas"],
        rot=(math.radians(-55),0,0) if buka else (0,0,0))
    cyl(g,(0,0,0.50),0.035,0.34,M["besi"],rot=(0,math.radians(90),0))
    box(g,(0,-0.175,0.22),(0.10,0.012,0.07),M["besi"])
    return g
def foto(r,loc,deg,skala=1.0):
    g=G.empty("KH4_foto",r,loc); g.rotation_euler=(0,0,math.radians(deg))
    g.scale=(skala,)*3
    box(g,(0,0,0),(0.26,0.012,0.32),M["kertas"]).name="KH4_foto_kertas"
    sph(g,(-0.10,-0.03,0.10),(0.075,0.02,0.085),M["putih"])   # Darto muda
    box(g,(-0.10,-0.03,-0.10),(0.09,0.02,0.12),M["besi"])
    sph(g,(0.11,-0.03,0.02),(0.06,0.02,0.07),M["putih"])      # anak
    box(g,(0.11,-0.03,-0.14),(0.07,0.02,0.09),M["merah"])
    box(g,(0.11,-0.045,0.02),(0.09,0.008,0.016),M["merah"],rot=(0,math.radians(35),0))
    box(g,(0.11,-0.045,0.02),(0.09,0.008,0.016),M["merah"],rot=(0,math.radians(-35),0))
    teks(g,"1996",(0,-0.04,-0.27),0.055,M["tinta"],extrude=0.002)
    return g
PILIH=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
MODE_ANIM = bool(PILIH) and PILIH[0] in ("contoh","full","qa","audit")
AUDIT=bool(os.environ.get("AUDIT")) and not MODE_ANIM
def render2(nama,karakter):
    if MODE_ANIM: return
    print("SIAP",nama,flush=True)
    if AUDIT and (not PILIH or nama[5:7] in PILIH):
        import audit_kota_hantu_ep4 as AKH
        AKH.audit_shot_kh(karakter,kamera=cam,label=nama)
    if os.environ.get("NORENDER"): return
    if PILIH and nama[5:7] not in PILIH: return
    if os.environ.get('SMALL'):
        scene.render.resolution_percentage=int(os.environ.get('RESPCT','25')); scene.cycles.samples=int(os.environ.get('SAMPLES','2')); scene.cycles.use_denoising=os.environ.get('DENOISE','0')=='1'
    bpy.context.view_layer.update()
    scene.render.filepath=os.path.join(OUT,nama)
    bpy.ops.render.render(write_still=True); print("STILL",nama,flush=True)
D,B,K="AM_darto","AM_anak_bima","AM_kondektur"
def reset(kereta_tampil=False,pintu=0.0,kond_on=False):
    tampil_karakter(); tampil_kond(kond_on)
    taruh_kereta(tampil=kereta_tampil,pintu=pintu)
    STN.nyalakan_lampu(malam=True); STN.kedip_lampu(7)


# ===== RONDE 2: 26 adegan pendek, framing bervariasi (pengguna: banyak adegan+framing) =====
def jam1159():
    o=bpy.data.objects.get("STN_jarum_menit")
    if o: o.rotation_euler=(0,math.radians(6),0)
jam1159()
# 01 wide stasiun EPISODE 4
r=grup_baru("s01"); lampu_jalan(r,3); pohon(r,-9,1.5,1.1); pohon(r,10,2,1.0); genangan(r,-2.2,-1.8)
box(r,(0.95,-2.32,3.88),(1.85,0.05,0.42),M["besi"]).name="KH4_episode4_papan"
ep4_teks=teks(r,"EPISODE 4",(0.95,-2.42,3.88),0.66,M["kuning"],extrude=0.03)
ep4_teks.name="KH4_episode4"
tampil_grup({"s01"}); reset()
taruh(darto,-1.8,-1.2,20); G.gerak_menunjuk(darto,0.3,expr="kaget"); toleh(darto,-15)
taruh(bima,-0.5,-1.9,10); G.gerak_diam_hidup(bima,0.4,expr="kaget"); toleh(bima,10)
bidik((-4.6,-10.5,2.8),(-0.3,-0.4,1.6),lens=27,energi=42); render2("shot-01.png",[D,B])
# 02 close-up jam 11.59 + papan STASIUN
tampil_grup(set()); reset(); tampil_karakter(False,False)
bidik((0.9,-1.6,3.3),(0,2.9,3.35),lens=42,energi=30); render2("shot-02.png",[])
# 03 lampu jalan menyala berurutan (low angle)
r=grup_baru("s03"); lampu_jalan(r,3); pohon(r,-11,0,1.2)
tampil_grup({"s03"}); reset()
taruh(darto,-6.8,-9.9,35,z=0.02); G.gerak_menunjuk(darto,0.3,expr="kaget"); toleh(darto,-20)
taruh(bima,-4.9,-10.3,25,z=0.02); G.gerak_diam_hidup(bima,0.4,expr="kaget")
bidik((-10.5,-14.8,1.7),(-6.2,-9.4,2.0),lens=27,energi=42); render2("shot-03.png",[D,B])
# 04 mesin tiket extreme close-up
r=grup_baru("s04")
box(r,(-3.9,2.55,PH+0.75),(0.42,0.28,0.75),M["besi"]).name="KH4_mesin_tiket"
box(r,(-3.9,2.25,PH+1.25),(0.30,0.03,0.16),M["kuning"])
teks(r,"TIKET",(-3.9,2.20,PH+1.25),0.13,M["tinta"],extrude=0.002)
tampil_grup({"s04"}); reset(); tampil_karakter(False,False)
bidik((-3.2,0.6,1.9),(-3.9,2.4,1.45),lens=40,energi=35); render2("shot-04.png",[])
# 05 tiket keluar close-up + tangan Bima menunjuk
tiket_keluar=papan_tiket(r,(-3.9,2.14,PH+0.85),0,skala=1.0)
tampil_grup({"s04"}); reset()
taruh(bima,-2.9,1.3,-40); G.gerak_menunjuk(bima,0.3,expr="kaget"); toleh(bima,35)
taruh(darto,-1.8,0.9,50); G.gerak_diam_hidup(darto,0.4,expr="kaget"); toleh(darto,-30)
bidik((-5.8,-3.8,2.2),(-2.7,1.6,1.35),lens=28,energi=45); render2("shot-05.png",[D,B])
# 06 wajah Bima/Darto 3/4 dialog
tampil_grup({"s04"}); reset()
taruh(bima,-2.6,0.6,-30); G.gerak_bicara(bima,0.4,amp=0.6); toleh(bima,20)
taruh(darto,-1.3,0.2,35); G.gerak_diam_hidup(darto,0.4,expr="kaget"); toleh(darto,-15)
bidik((-3.8,-4.6,2.1),(-1.9,0.5,1.45),lens=30,energi=45); render2("shot-06.png",[D,B])
# 07 peron POV papan KERETA 12.00
r=grup_baru("s07")
box(r,(3.6,2.7,PH+1.9),(0.75,0.05,0.30),M["besi"])
teks(r,"KERETA 12.00",(3.6,2.62,PH+1.9),0.17,M["kuning"],extrude=0.002)
tampil_grup({"s07"}); reset()
taruh(darto,1.8,-1.2,115); pose_pegang(darto); senter(r,darto,115); toleh(darto,-35)
taruh(bima,2.8,-1.9,95); G.gerak_diam_hidup(bima,0.4,expr="kaget"); toleh(bima,20)
bidik((-0.6,-6.8,2.5),(3.4,0.4,1.6),lens=27,energi=42); render2("shot-07.png",[D,B])
# 08 bayangan orang hilang di peron
sph(r,(5.8,-0.6,PH+0.02),(0.35,0.95,0.02),M["tinta"]).name="KH4_bayangan"
sph(r,(7.0,-0.4,PH+0.02),(0.32,0.85,0.02),M["tinta"]).name="KH4_bayangan"
tampil_grup({"s07"}); reset()
taruh(darto,3.4,-1.4,105); G.gerak_menunjuk(darto,0.3,expr="kaget"); toleh(darto,-30)
taruh(bima,4.4,-2.0,90); G.gerak_diam_hidup(bima,0.4,expr="kaget")
bidik((1.2,-7.2,2.7),(5.2,-0.6,1.2),lens=27,energi=42); render2("shot-08.png",[D,B])
# 09 kereta datang dari jauh berkabut
r=grup_baru("s09"); pohon(r,11,1,1.0); pohon(r,-13.8,1.8,1.1); genangan(r,-4.5,-2.2)
tampil_grup({"s09"}); reset(kereta_tampil=True)
taruh(darto,-11.0,-1.2,-55); G.gerak_menunjuk(darto,0.3,expr="kaget"); toleh(darto,20)
taruh(bima,-9.9,-1.9,-40); G.gerak_diam_hidup(bima,0.4,expr="kaget")
bidik((-17.5,-10.5,3.4),(-8.6,-3.0,1.5),lens=25,energi=42); render2("shot-09.png",[D,B])
# 10 lampu depan kereta + roda di kepala rel close-up rendah
tampil_grup({"s09"}); reset(kereta_tampil=True); tampil_karakter(False,False)
bidik((-9.0,-8.6,1.1),(6.0,-4.6,1.2),lens=30,energi=38); render2("shot-10.png",[])
# 11 pintu gerbong terbuka
tampil_grup({"s09"}); reset(kereta_tampil=True,pintu=1.0)
taruh(darto,-3.4,-1.7,-70); pose_pegang(darto); senter(r,darto,-70); toleh(darto,-20)
taruh(bima,-2.3,-1.1,-80); G.gerak_diam_hidup(bima,0.4,expr="kaget")
bidik((-9.8,-6.4,3.0),(-2.2,-2.4,1.45),lens=26,energi=45); render2("shot-11.png",[D,B])
# 12 kondektur medium close-up di pintu
r=grup_baru("s12")
tampil_grup({"s12"}); reset(kereta_tampil=True,pintu=1.0,kond_on=True)
taruh(kond,-1.2,-2.45,-118); KND.pose_berdiri(bake=False); KND.bicara(0.8)
tampil_karakter(False,False)
bidik((-4.6,-0.9,2.3),(-1.2,-2.45,1.55),lens=36,energi=45); render2("shot-12.png",[K])
# 13 dialog Darto-Bima-kondektur berhadapan
tampil_grup({"s12"}); reset(kereta_tampil=True,pintu=1.0,kond_on=True)
taruh(kond,-0.6,-2.5,-112); KND.pose_berdiri(bake=False); KND.bicara(0.5)
taruh(darto,-2.8,-1.1,-65); G.gerak_bicara(darto,0.4,amp=0.6); toleh(darto,-20)
taruh(bima,-1.7,-0.5,-85); G.gerak_diam_hidup(bima,0.4,expr="kaget")
bidik((-8.8,-2.0,2.6),(-1.6,-2.0,1.45),lens=26,energi=45); render2("shot-13.png",[D,B,K])
# 14 manifest halaman dipegang Bima
r=grup_baru("s14")
tampil_grup({"s14"}); reset(kereta_tampil=True,pintu=1.0,kond_on=True)
taruh(kond,1.4,-2.4,-108); KND.pose_menunjuk(bake=False); KND.bicara(0.0)
taruh(bima,-0.8,-1.0,-80); pegang_manifest(r,bima,-80,skala=1.05)
taruh(darto,0.6,-0.4,-55); G.gerak_diam_hidup(darto,0.4,expr="kaget"); toleh(darto,25)
bidik((-5.6,0.2,2.4),(-0.1,-1.3,1.35),lens=29,energi=45); render2("shot-14.png",[D,B,K])
# 15 nama Bima extreme close-up manifest
r2=grup_baru("s15"); manifest15=manifest48(r2,(-0.8,-1.55,1.15),-80,skala=1.5)
tampil_grup({"s15"}); reset(kereta_tampil=True); tampil_karakter(False,False)
bidik((-3.1,-0.2,1.7),(-0.8,-1.55,1.15),lens=38,energi=42); render2("shot-15.png",[])
# 16 tulisan reveal manifest dipegang Darto
r=grup_baru("s16")
tampil_grup({"s16"}); reset(kereta_tampil=True)
taruh(darto,0.8,-0.9,-75); pegang_manifest(r,darto,-75,skala=1.1,reveal=True)
taruh(bima,2.0,-1.5,-60); G.gerak_diam_hidup(bima,0.4,expr="kaget"); toleh(bima,20)
bidik((-3.6,-0.1,2.4),(1.2,-1.1,1.35),lens=29,energi=45); render2("shot-16.png",[D,B])
# 17 flashback evakuasi siluet warga naik kereta
r=grup_baru("s17")
for x,y in ((4.2,0.3),(5.3,-0.5),(6.4,0.2),(7.5,-0.6),(8.6,0.1)):
    sph(r,(x,y,PH+0.80),(0.28,0.20,0.80),M["tinta"]).name="KH4_siluet"
    sph(r,(x,y,PH+1.85),(0.32,0.32,0.34),M["tinta"]).name="KH4_siluet"
tampil_grup({"s17"}); reset(kereta_tampil=True,pintu=1.0)
taruh(darto,1.6,-1.6,-70); G.gerak_menunjuk(darto,0.3,expr="kaget"); toleh(darto,-25)
taruh(bima,2.6,-2.1,-60); G.gerak_diam_hidup(bima,0.4,expr="kaget")
bidik((-5.5,-2.6,2.8),(5.2,-0.9,1.4),lens=26,energi=42); render2("shot-17.png",[D,B])
# 18 kursi belakang gerbong sosok kondektur duduk membelakangi
r=grup_baru("s18")
box(r,(-1.2,-3.55,1.35),(0.55,0.10,0.55),M["besi"])
sosok_kursi=G.empty("KH4_sosok_kursi",r,(-1.2,-3.38,0.95))
sph(sosok_kursi,(0,0,0.45),(0.30,0.22,0.48),tembus("KH4_sosok_mat",(0.62,0.72,0.88),0.30,0.25))
sph(sosok_kursi,(0,0,1.12),(0.34,0.34,0.36),M["kabut"])
tampil_grup({"s18"}); reset(kereta_tampil=True,pintu=1.0,kond_on=True)
taruh(kond,-1.1,-2.55,-100); KND.pose_menunjuk(bake=False); KND.bicara(0.0)
taruh(darto,-3.8,-1.0,-70); G.gerak_diam_hidup(darto,0.4,expr="kaget"); toleh(darto,-15)
taruh(bima,-2.8,-0.4,-85); G.gerak_diam_hidup(bima,0.4,expr="kaget")
bidik((-9.2,-0.6,1.65),(-2.4,-2.3,1.55),lens=26,energi=45); render2("shot-18.png",[D,B,K])
# 19 kondektur menunjuk kursi belakang
tampil_grup({"s18"}); reset(kereta_tampil=True,pintu=1.0,kond_on=True)
taruh(kond,-0.9,-2.45,-104); KND.pose_menunjuk(bake=False); KND.bicara(0.4)
taruh(darto,-4.0,-1.0,-70); G.gerak_diam_hidup(darto,0.4,expr="kaget")
taruh(bima,-3.0,-0.4,-85); G.gerak_diam_hidup(bima,0.4,expr="kaget")
bidik((-9.4,-0.6,1.65),(-2.4,-2.3,1.55),lens=26,energi=45); render2("shot-19.png",[D,B,K])
# 20 lampu stasiun+kota menyala wide jam 12
r=grup_baru("s20"); lampu_jalan(r,3); pohon(r,10,2,1.0)
o=bpy.data.objects.get("STN_jarum_menit")
if o: o.rotation_euler=(0,0,0)
tampil_grup({"s20"}); reset(kereta_tampil=True,pintu=1.0)
taruh(darto,-2.2,-1.2,-30); G.gerak_menunjuk(darto,0.3,expr="kaget"); toleh(darto,15)
taruh(bima,-1.1,-1.8,-20); G.gerak_diam_hidup(bima,0.4,expr="kaget")
bidik((-12.5,-4.0,3.4),(-0.8,-1.4,1.8),lens=26,energi=45); render2("shot-20.png",[D,B])
# 21 pantulan kaca loket tanpa Darto
r=grup_baru("s21")
box(r,(-3.9,2.92,PH+1.55),(0.62,0.03,0.52),M["kuning"])
tampil_grup({"s21"}); reset(kereta_tampil=True)
taruh(darto,-3.9,1.55,175); G.gerak_diam_hidup(darto,0.4,expr="kaget"); toleh(darto,45)
taruh(bima,-2.6,1.2,140); G.gerak_menunjuk(bima,0.3,expr="kaget"); toleh(bima,-25)
bidik((-7.2,0.2,2.4),(-3.3,1.9,1.55),lens=29,energi=45); render2("shot-21.png",[D,B])
# 22 pelubang tiket close-up aksi
r=grup_baru("s22")
tampil_grup({"s22"}); reset(kereta_tampil=True,pintu=1.0,kond_on=True)
taruh(kond,0.2,-2.35,-104); KND.pose_lubangi_tiket(1.0,bake=False); KND.bicara(0.0)
hk=Vector((0.2,-2.35,1.55))+arah(-80)*0.35
cyl(r,tuple(hk+arah(-80)*0.20),0.05,0.32,M["besi"],rot=(math.radians(90),0,math.radians(-80))).name="KH4_pelubang"
taruh(bima,-1.4,-1.0,-85); pegang_tiket(r,bima,-85,skala=0.92,baris=("PENUMPANG KE-48","BIMA"),ukuran=0.060)
taruh(darto,1.2,-0.6,-60); G.gerak_diam_hidup(darto,0.4,expr="kaget"); toleh(darto,25)
bidik((-5.2,0.3,2.3),(-0.4,-1.5,1.35),lens=30,energi=45); render2("shot-22.png",[D,B,K])
# 23 tiket Bima extreme close-up
r2=grup_baru("s23"); tiket23=papan_tiket(r2,(-0.8,-1.5,1.2),-80,skala=1.35,baris=("PENUMPANG KE-48","BIMA"),ukuran=0.066)
tampil_grup({"s23"}); reset(kereta_tampil=True); tampil_karakter(False,False)
bidik((-3.4,0.1,1.75),(-0.8,-1.5,1.2),lens=36,energi=42); render2("shot-23.png",[])
# 24 tas tua di kursi kosong gerbong
r=grup_baru("s24"); tas24=tas_tua(r,(-1.55,-2.52,0.52),deg=15)
manifest24=manifest48(r,(-0.65,-2.66,0.98),-102,skala=0.82)
box(r,(-0.2,-3.6,1.30),(0.55,0.10,0.55),M["besi"])
tampil_grup({"s24"}); reset(kereta_tampil=True,pintu=1.0)
taruh(darto,-3.0,-1.2,-75); pose_pegang(darto); senter(r,darto,-75); toleh(darto,-20)
taruh(bima,-1.3,-0.6,-85); G.gerak_diam_hidup(bima,0.4,expr="kaget")
bidik((-9.0,-0.4,2.6),(-1.2,-2.4,1.45),lens=24,energi=45); render2("shot-24.png",[D,B])
# 25 foto anak close-up di tangan Darto
r=grup_baru("s25"); tas25=tas_tua(r,(0.4,-1.3,PH),deg=-10,buka=True)
tampil_grup({"s25"}); reset(kereta_tampil=True,pintu=1.0)
taruh(darto,-1.0,-0.8,-80); pose_dua(darto)
hk,hl=tangan(darto),tangan(darto,"kiri"); t=(hk+hl)/2+arah(-80)*0.50
t.z=max(hk.z,hl.z)-0.05; foto25=foto(r,tuple(t),-80,skala=1.35)
taruh(bima,0.7,-0.4,-50); G.gerak_diam_hidup(bima,0.4,expr="kaget"); toleh(bima,25)
bidik((-4.8,0.3,2.3),(-0.2,-1.0,1.35),lens=30,energi=45); render2("shot-25.png",[D,B])
# 26 jam kembali 11.59 BERSAMBUNG wide penutup
jam1159()
r=grup_baru("s26"); lampu_jalan(r,2)
bersambung_teks=teks(r,"BERSAMBUNG\nEPISODE 5",(2.8,-2.2,3.3),0.44,M["kuning"],extrude=0.02)
bersambung_teks.name="KH4_bersambung"
tampil_grup({"s26"}); reset(kereta_tampil=True,pintu=1.0)
taruh(darto,-1.6,-1.4,-40); G.gerak_diam_hidup(darto,0.4,expr="kaget"); toleh(darto,20)
taruh(bima,-0.5,-2.0,-30); G.gerak_diam_hidup(bima,0.4,expr="kaget")
bidik((-11.0,-8.0,3.2),(-0.2,-1.4,1.9),lens=26,energi=42); render2("shot-26.png",[D,B])
print("SELESAI_SET_EP4",flush=True)

# ================= ENGINE ANIMASI EP4: 26 adegan, 24fps =================
# Hard cut antar adegan; dalam adegan gerak cekatan pose-to-pose
# kontinu (fase gerak = u + offset tetap, posisi root bergerak halus,
# tidak ada karakter muncul/hilang/membesar tiba-tiba: yang tampil
# per adegan sama seperti still ronde 2). Dialog mulut bergerak
# (amp_dialog), narasi mulut tutup. Lampu peron kedip horor Claude
# (STN.kedip_lampu), lampu jalan berurutan, pohon angin sepoi,
# genangan beriak membesar, kabut volumetrik env KABUT (GitHub),
# kereta datang roda berputar jarak/radius (KRT.gerakkan, sepur
# 1435 pas tapak roda), pintu geser membuka, kondektur alpha 0,30
# pose Claude berdiri/menunjuk/lubangi/bicara (bake=False).
import time as _time
scene.render.fps = FPS
scene.render.resolution_x = int(os.environ.get("RES_X", "720"))
scene.render.resolution_y = int(os.environ.get("RES_Y", "1280"))
scene.render.resolution_percentage = 100
scene.cycles.samples = int(os.environ.get("SAMPLES", "8"))
scene.cycles.use_denoising = os.environ.get("DENOISE", "1") == "1"
scene.cycles.transparent_max_bounces = 12
if os.environ.get("THREADS"):
    scene.render.threads_mode = 'FIXED'
    scene.render.threads = int(os.environ["THREADS"])
G.pastikan_lipsync(darto); G.pastikan_lipsync(bima)
KND.set_ghost_alpha(0.30)

GRUP_SHOT = {1:"s01",2:None,3:"s03",4:"s04",5:"s04",6:"s04",7:"s07",
             8:"s07",9:"s09",10:"s09",11:"s09",12:"s12",13:"s12",
             14:"s14",15:"s15",16:"s16",17:"s17",18:"s18",19:"s18",
             20:"s20",21:"s21",22:"s22",23:"s23",24:"s24",25:"s25",
             26:"s26"}
KARAKTER_SHOT = {1:[D,B],2:[],3:[D,B],4:[],5:[D,B],6:[D,B],7:[D,B],
                 8:[D,B],9:[D,B],10:[],11:[D,B],12:[K],13:[D,B,K],
                 14:[D,B,K],15:[],16:[D,B],17:[D,B],18:[D,B,K],
                 19:[D,B,K],20:[D,B],21:[D,B],22:[D,B,K],23:[],
                 24:[D,B],25:[D,B],26:[D,B]}
# kamera still ronde 2 (shot 11/23 diperbaiki): pos, target, lens, energi
KAMERA = {
 1:((-4.6,-10.5,2.8),(-0.3,-0.4,1.6),27,42),
 2:((0.9,-1.6,3.3),(0,2.9,3.35),42,30),
 3:((-10.5,-14.8,1.7),(-6.2,-9.4,2.0),27,42),
 4:((-3.2,0.6,1.9),(-3.9,2.4,1.45),40,35),
 5:((-5.8,-3.8,2.2),(-2.7,1.6,1.35),28,45),
 6:((-3.8,-4.6,2.1),(-1.9,0.5,1.45),30,45),
 7:((-0.6,-6.8,2.5),(3.4,0.4,1.6),27,42),
 8:((1.2,-7.2,2.7),(5.2,-0.6,1.2),27,42),
 9:((-16.5,-0.3,3.3),(-6.5,-3.4,1.4),25,42),
 10:((-9.0,-8.6,1.1),(6.0,-4.6,1.2),30,38),
 11:((-8.6,-2.0,2.7),(-2.4,-2.4,1.4),26,45),
 12:((-5.6,-0.2,2.45),(-1.2,-2.45,1.6),32,30),
 13:((-8.8,-2.35,2.6),(-1.0,-2.0,1.45),26,40),
 14:((-5.6,0.2,2.4),(-0.1,-1.3,1.35),29,45),
 15:((-3.1,-0.2,1.7),(-0.8,-1.55,1.15),38,42),
 16:((-3.6,-0.1,2.4),(1.2,-1.1,1.35),29,45),
 17:((-5.5,-2.6,2.8),(5.2,-0.9,1.4),26,42),
 18:((-9.2,-0.6,1.65),(-2.4,-2.3,1.55),26,45),
 19:((-9.4,-0.6,1.65),(-2.4,-2.3,1.55),26,45),
 20:((-12.5,-4.0,3.4),(-0.8,-1.4,1.8),26,45),
 21:((-7.2,0.2,2.4),(-3.3,1.9,1.55),29,45),
 22:((-5.2,0.3,2.3),(-0.15,-1.5,1.35),30,45),
 23:((-3.4,0.1,1.75),(-0.8,-1.5,1.2),36,42),
 24:((-9.4,-2.5,2.7),(-1.1,-2.8,1.2),25,45),
 25:((-4.8,0.3,2.3),(-0.2,-1.0,1.35),30,45),
 26:((-11.5,-6.0,3.2),(-0.2,-1.4,1.9),26,42)}

def _halus(x):
    x = max(0.0, min(1.0, x)); return x*x*x*(x*(x*6-15)+10)
def _lerp(a, b, k):
    if isinstance(a, (tuple, list)):
        return tuple(x+(y-x)*k for x, y in zip(a, b))
    return a+(b-a)*k
def _acak(seed, seg):
    v = math.sin(seed*127.1+seg*311.7)*43758.5453
    return v-math.floor(v)
def kedip(seed, t, parah):
    """Kedip horor tidak beraturan (engine Ep1-Ep3)."""
    if parah <= 0.01: return 1.0
    seg = int(t*14+seed*0.37)
    r = _acak(seed, seg); r2 = _acak(seed+500, seg)
    if _acak(seed+900, int(t*2.2+seed*0.11)) < 0.07*parah:
        return 0.05+0.15*r2
    if r < 0.17*parah: return 0.03+0.22*r2
    if r < 0.43*parah: return 0.32+0.45*r2
    return 0.86+0.14*math.sin(t*23+seed*1.7)
def bicara_aktif(shot, siapa, t):
    return any(a == shot and b == siapa and c <= t <= d
               for a, b, c, d in DIALOG)
def amp_dialog(t):
    if t <= 0: return 0.0
    gerbang = 0.0 if (t*0.9) % 1.0 > 0.82 else 1.0
    return gerbang*max(0.0, 0.55+0.45*math.sin(t*2*math.pi*3.1)
                       * math.sin(t*2*math.pi*0.83+1.0))

# ---------- registri prop bergerak ----------
def _anak_grup(nama):
    return list(grup[nama].children_recursive) if nama in grup else []
def _cari(nama_grup, awalan):
    return [o for o in _anak_grup(nama_grup) if o.name.startswith(awalan)]
SENTER = {}; SENTER_C = {}; MANIFEST = {}; TIKET_PEGANG = {}
POHON = {}; RIAK = {}; BOLA_JALAN = {}; CAHAYA_JALAN = {}
for _gn in set(v for v in GRUP_SHOT.values() if v):
    for _o in _anak_grup(_gn):
        if _o.name.startswith("KH4_senter") and _o.type == 'EMPTY':
            SENTER[_gn] = _o
        if _o.type == 'LIGHT' and _o.name.startswith("KH4_senter_c"):
            SENTER_C[_gn] = _o
        if _o.name.startswith("KH4_manifest") and _o.parent is grup[_gn]:
            MANIFEST.setdefault(_gn, []).append(_o)
        if _o.name.startswith("KH4_tiket") and _o.parent is grup[_gn]:
            TIKET_PEGANG[_gn] = _o
        if _o.name.startswith("KH4_pohon") and _o.parent is grup[_gn]:
            POHON.setdefault(_gn, []).append(_o)
        if _o.name.startswith("KH4_riak"):
            RIAK.setdefault(_gn, []).append((_o, tuple(_o.scale)))
        if _o.name.startswith("KH4_bola_lampu_jalan"):
            _m = _o.data.materials[0].copy(); _o.data.materials[0] = _m
            _bs = [n for n in _m.node_tree.nodes
                   if n.type == 'BSDF_PRINCIPLED'][0]
            BOLA_JALAN.setdefault(_gn, []).append((_o.location.x, _bs))
        if _o.type == 'LIGHT' and _o.name.startswith("KH4_lj"):
            CAHAYA_JALAN.setdefault(_gn, {})[_o.location.x] = _o
for _gn in BOLA_JALAN: BOLA_JALAN[_gn].sort()
BAYANGAN = _cari("s07", "KH4_bayangan")
BAYANGAN_SKALA = [tuple(o.scale) for o in BAYANGAN]
SILUET = _cari("s17", "KH4_siluet")
SILUET_POS = [tuple(o.location) for o in SILUET]
PELUBANG = (_cari("s22", "KH4_pelubang") or [None])[0]
PELUBANG_POS = tuple(PELUBANG.location) if PELUBANG else (0, 0, 0)
FOTO25 = foto25; TAS24 = tas24; TAS25 = tas25
TIKET_KELUAR = tiket_keluar; MANIFEST15 = manifest15
MANIFEST24 = manifest24; TIKET23 = tiket23
SOSOK_KURSI = sosok_kursi
EP4_TEKS = ep4_teks; BERSAMBUNG = bersambung_teks
for _gn in list(SENTER):
    for _o in SENTER[_gn].children_recursive:
        if _o.name.startswith("KH4_berkas") and _o.data.materials:
            _m = _o.data.materials[0].copy(); _o.data.materials[0] = _m
            _bs = [n for n in _m.node_tree.nodes
                   if n.type == 'BSDF_PRINCIPLED'][0]
            _bs.inputs["Alpha"].default_value = 0.05
            _bs.inputs["Emission Strength"].default_value = 0.14
EP4_PAPAN = bpy.data.objects.get("KH4_episode4_papan")
JARUM_MENIT = bpy.data.objects.get("STN_jarum_menit")
JARUM_JAM = bpy.data.objects.get("STN_jarum_jam")
KABUT_DASAR = float(os.environ.get("KABUT", "0"))

_grup_aktif = [None]
def aktifkan(shot):
    gn = GRUP_SHOT[shot]
    if _grup_aktif[0] != gn:
        tampil_grup({gn} if gn else set())
        for nama, r in grup.items():
            r.location = (0, 0, 0) if nama == gn else (0, 0, -60)
        _grup_aktif[0] = gn
    return gn

def lengan_dua(root):
    d = G._parts(root)
    d["lengan_kanan"].rotation_euler = (math.radians(-62),
                                        math.radians(-20), math.radians(-8))
    d["lengan_kiri"].rotation_euler = (math.radians(-62),
                                       math.radians(20), math.radians(8))
    for k in ("siku_kanan", "siku_kiri"):
        d[k].rotation_euler = (math.radians(-28), 0, 0)
def lengan_senter(root):
    d = G._parts(root)
    d["lengan_kanan"].rotation_euler = (math.radians(-68),
                                        math.radians(-8), math.radians(-6))
    d["siku_kanan"].rotation_euler = (math.radians(-22), 0, 0)
def prop_dua_tangan(obj, root, deg, jarak, dz):
    hk, hl = tangan(root), tangan(root, "kiri")
    t = (hk+hl)/2 + arah(deg)*jarak
    t.z = max(hk.z, hl.z) + dz
    obj.location = tuple(t)
    obj.rotation_euler = (0, 0, math.radians(deg))
def senter_ikut(gn, deg, t, parah=0.3):
    if gn not in SENTER: return
    hp = tangan(darto); f = arah(deg)
    SENTER[gn].location = tuple(hp + f*0.05)
    SENTER[gn].rotation_euler = (0, 0, math.radians(deg))
    c = SENTER_C.get(gn)
    if c:
        c.location = tuple(hp + f*0.7)
        c.data.energy = 80*kedip(9, t, parah)
def tampil_senter(gn, on):
    if gn in SENTER:
        for x in [SENTER[gn]] + list(SENTER[gn].children_recursive):
            x.hide_render = not on
    if gn in SENTER_C:
        SENTER_C[gn].data.energy = 80 if on else 0

def alam(gn, t, u):
    """Elemen hidup: pohon angin sepoi + genangan beriak."""
    for i, p in enumerate(POHON.get(gn, [])):
        p.rotation_euler = (0.013*math.sin(t*0.9+i*1.7), 0,
                            0.011*math.sin(t*0.7+i*2.3))
    for i, (o, skala0) in enumerate(RIAK.get(gn, [])):
        f = (u*0.45 + i*0.33) % 1.0
        s = 0.55 + 0.85*f
        o.scale = (skala0[0]*s, skala0[1]*s, skala0[2])
def lampu_jalan_anim(gn, t, mode, u=0.0):
    """mode: kedip | berurutan | terang | padam_satu"""
    for i, (lx, bs) in enumerate(BOLA_JALAN.get(gn, [])):
        if mode == "berurutan":
            f = _halus((u-0.3-i*0.9)/0.4)*kedip(60+i, t, 0.35)
        elif mode == "terang":
            f = 1.5*kedip(60+i, t, 0.15)
        elif mode == "padam_satu" and i == 2:
            f = 0.04*kedip(62, t, 0.6)
        else:
            f = kedip(60+i, t, 0.4)
        bs.inputs["Emission Strength"].default_value = 6.0*f
        c = CAHAYA_JALAN.get(gn, {}).get(lx)
        if c: c.data.energy = 60*f
def kereta_anim(shot, u, t):
    """Kereta: datang shot 9-10 (roda jarak/radius), berhenti +
    pintu membuka shot 11, diam di peron sesudahnya."""
    tampil = shot >= 9
    for o in bpy.data.objects:
        if o.name.startswith("KRT_"): o.hide_render = not tampil
    if not tampil:
        krt_root.location = (300.0, -4.6, 0.40); return
    krt_root.location = (14.0, -4.6, 0.40); krt_root.rotation_euler = (0, 0, 0)
    dur = DURASI[shot-1]
    if shot in (9, 10, 11):  # datang melambat kontinu, berhenti 47,60
        _p = max(0.0, min(1.0, (t-34.46)/(47.60-34.46)))
        jarak = -52.0*(1-_p)**1.6
        pintu = _halus((u-dur*0.25)/(dur*0.6)) if shot == 11 else 0.0
    else:
        jarak, pintu = 0.0, 1.0
    KRT.gerakkan(jarak)                    # roda rot.y = jarak/jari
    KRT.buka_pintu_gerbong(pintu, sisi='Ki')
    KRT.nyalakan_lampu(malam=True)
    for nama, kuat, parah in (("KRT_LensaUtama", 25.0, 0.30),
                              ("KRT_JendelaGerbong", 2.2, 0.35),
                              ("KRT_LampuEkor", 4.0, 0.40)):
        m = bpy.data.materials.get(nama)
        if m:
            m.node_tree.nodes["Principled BSDF"].inputs[
                "Emission Strength"].default_value = kuat*kedip(41, t, parah)
def jam_anim(shot, u):
    if JARUM_MENIT is None: return
    if shot == 2:
        deg = _lerp(6.0, 1.5, _halus(u/DURASI[1]))
    elif shot < 20:
        deg = 6.0
    elif shot < 26:
        deg = 0.0
    else:  # jam kembali 11.59
        deg = 6.0*_halus((MULAI[25]+u-142.65)/0.35)
    JARUM_MENIT.rotation_euler = (0, math.radians(deg), 0)
    if JARUM_JAM:
        JARUM_JAM.rotation_euler = (0, math.radians(deg/12.0), 0)
def kond_taruh(x, y, deg, u, pose, bicara_amp=0.0, tekan=1.0):
    """Kondektur hantu: pose Claude + goyang halus, alpha 0,30."""
    goyang = 2.2*math.sin(u*0.8)
    taruh(kond, x, y, deg+goyang)
    kond.location.z += 0.012*math.sin(u*1.6)   # melayang halus hantu
    if pose == "menunjuk": KND.pose_menunjuk(bake=False)
    elif pose == "lubangi": KND.pose_lubangi_tiket(tekan, bake=False)
    elif pose == "melangkah": KND.pose_melangkah(fase=u*3.4, bake=False)
    else: KND.pose_berdiri(bake=False)
    KND.bicara(bicara_amp)

def pose_shot(shot, u):
    dur = DURASI[shot-1]; p = u/dur; t = MULAI[shot-1]+u
    gn = aktifkan(shot)
    kereta_anim(shot, u, t); jam_anim(shot, u)
    STN.nyalakan_lampu(malam=True)
    STN.kedip_lampu(int(t*FPS))            # lampu peron kedip horor
    if shot == 20:                          # jam 12: stasiun+kota menyala
        for i in range(1, 5):
            STN._atur_lampu(i, 1.7*kedip(30+i, t, 0.15))
    if shot == 26:
        STN._atur_lampu(2, 0.05*kedip(32, t, 0.7))
    if gn: alam(gn, t, u)
    if KABUT_DASAR > 0:
        KABUT_NODE.inputs['Density'].default_value = \
            KABUT_DASAR*(0.85+0.30*math.sin(t*0.35))
    amp_d = amp_b = amp_k = 0.0
    for _a, _b, _c, _d in DIALOG:
        if _a == shot and _c <= t <= _d:
            if _b == "darto": amp_d = amp_dialog(t-_c)
            elif _b == "bima": amp_b = amp_dialog(t-_c)
            elif _b == "kondektur": amp_k = amp_dialog(t-_c)
    kond_on = shot in (12, 13, 14, 18, 19, 22)
    tampil_kond(kond_on)
    if not kond_on: KND.bicara(0.0)
    _tampil = shot not in (2, 4, 10, 12, 15, 23)
    tampil_karakter(_tampil, _tampil)
    if not _tampil:
        darto.location = (300, 300, 0); bima.location = (320, 300, 0)
    if gn in SENTER:
        tampil_senter(gn, shot in (7, 11, 24))

    if shot == 1:      # wide stasiun, EPISODE 4 besar 0-3 dtk
        lampu_jalan_anim(gn, t, "kedip", u)
        tampil_ep = u <= 3.0
        EP4_TEKS.hide_render = not tampil_ep
        if EP4_PAPAN: EP4_PAPAN.hide_render = not tampil_ep
        s = 0.6+0.4*_halus(u/0.45)
        EP4_TEKS.scale = (s, s, s)
        taruh(darto, -1.8, -1.2, 20)
        G.gerak_menunjuk(darto, u+0.3, expr="kaget"); toleh(darto, -15)
        taruh(bima, -0.5, -1.9, 10)
        G.gerak_diam_hidup(bima, u+0.4, expr="kaget"); toleh(bima, 10)
    elif shot == 2:    # close-up jam 11.59 mendekati 12
        pass
    elif shot == 3:    # lampu jalan menyala berurutan, jalan mendekat
        lampu_jalan_anim(gn, t, "berurutan", u)
        maju = 0.85*_halus(u/(dur*0.8))
        _z3 = 0.024 if u < dur*0.8 else 0.02
        taruh(darto, -7.1+0.82*maju, -9.75-0.18*maju, 55, z=_z3)
        if u < dur*0.8:
            G.gerak_jalan(darto, u*1.4+0.38, langkah_per_detik=1.0,
                          expr="kaget")
        else:
            G.gerak_menunjuk(darto, u+0.3, expr="kaget")
        toleh(darto, -20)
        taruh(bima, -5.75+0.82*maju, -10.15-0.18*maju, 45,
              z=0.013 if u < dur*0.8 else 0.02)
        if u < dur*0.8:
            G.gerak_jalan(bima, u*1.4+0.42, langkah_per_detik=1.0,
                          expr="kaget")
        else:
            G.gerak_diam_hidup(bima, u+0.4, expr="kaget")
    elif shot == 4:    # mesin tiket extreme close-up, tiket belum keluar
        for x in [TIKET_KELUAR]+list(TIKET_KELUAR.children_recursive):
            x.hide_render = True
    elif shot == 5:    # tiket keluar sendiri dari mesin
        for x in [TIKET_KELUAR]+list(TIKET_KELUAR.children_recursive):
            x.hide_render = False
        keluar = _halus((u-0.35)/(dur*0.45))
        TIKET_KELUAR.location = (-3.9, _lerp(2.34, 2.12, keluar),
                                 PH+_lerp(0.98, 0.82, keluar))
        TIKET_KELUAR.rotation_euler = (math.radians(-9*keluar), 0, 0)
        taruh(bima, -2.9, 1.3, -40)
        if bicara_aktif(shot, "bima", t):
            G.gerak_bicara(bima, u, semangat=0.7, amp=amp_b)
        else:
            G.gerak_menunjuk(bima, u+0.3, expr="kaget")
        toleh(bima, 35)
        taruh(darto, -1.8, 0.9, 50)
        G.gerak_diam_hidup(darto, u+0.4, expr="kaget"); toleh(darto, -30)
    elif shot == 6:    # dialog Bima lalu Darto, berhadapan
        for x in [TIKET_KELUAR]+list(TIKET_KELUAR.children_recursive):
            x.hide_render = False
        taruh(bima, -2.6, 0.6, -30)
        if bicara_aktif(shot, "bima", t):
            G.gerak_bicara(bima, u, semangat=0.7, amp=amp_b)
        else:
            G.gerak_diam_hidup(bima, u+0.4, expr="kaget")
        toleh(bima, 20)
        taruh(darto, -1.3, 0.2, 35)
        if bicara_aktif(shot, "darto", t):
            G.gerak_bicara(darto, u, semangat=0.65, amp=amp_d)
        else:
            G.gerak_diam_hidup(darto, u+0.4, expr="kaget")
        toleh(darto, -15)
    elif shot == 7:    # peron, papan KERETA 12.00, senter menyorot
        for o in BAYANGAN: o.hide_render = True
        taruh(darto, 1.8, -1.2, 115)
        G.gerak_diam_hidup(darto, u+0.4, expr="kaget")
        lengan_senter(darto); toleh(darto, -35); senter_ikut(gn, 115, t)
        taruh(bima, 2.8, -1.9, 95)
        G.gerak_menunjuk(bima, u+0.3, expr="kaget"); toleh(bima, 20)
    elif shot == 8:    # bayangan orang hilang dari peron
        hilang = _halus((u-dur*0.35)/(dur*0.5))
        for o, skala0 in zip(BAYANGAN, BAYANGAN_SKALA):
            o.hide_render = False
            s = max(0.02, 1.0-hilang)
            o.scale = (skala0[0]*s, skala0[1]*(0.4+0.6*s), skala0[2])
        taruh(darto, 3.4, -1.4, 105)
        G.gerak_menunjuk(darto, u+0.3, expr="kaget"); toleh(darto, -30)
        taruh(bima, 4.4, -2.0, 90)
        if bicara_aktif(shot, "bima", t):
            G.gerak_bicara(bima, u, semangat=0.65, amp=amp_b)
        elif t > 34.0: G.gerak_kaget(bima, t-34.0)
        else: G.gerak_diam_hidup(bima, u+0.4, expr="kaget")
    elif shot == 9:    # kereta datang berkabut dari jauh
        taruh(darto, -11.0, -1.2, -55)
        G.gerak_menunjuk(darto, u+0.3, expr="kaget"); toleh(darto, 20)
        taruh(bima, -9.9, -1.9, -40)
        G.gerak_diam_hidup(bima, u+0.4, expr="kaget")
    elif shot == 10:   # lampu depan + roda di kepala rel 1435
        pass
    elif shot == 11:   # pintu gerbong membuka, karakter di frame
        taruh(darto, -3.0, -1.45, -70)
        G.gerak_diam_hidup(darto, u+0.4, expr="kaget")
        lengan_senter(darto); toleh(darto, -20); senter_ikut(gn, -70, t)
        taruh(bima, -1.9, -0.95, -80)
        if u > dur*0.45: G.gerak_kaget(bima, u-dur*0.45)
        else: G.gerak_diam_hidup(bima, u+0.4, expr="kaget")
    elif shot == 12:   # kondektur 3/4 dialog s07 di pintu
        kond_taruh(-1.2, -2.45, -118, u, "berdiri", amp_k)
    elif shot == 13:   # dialog s08 Darto lalu s09 kondektur
        kond_taruh(-0.6, -2.5, -112, u, "berdiri", amp_k)
        taruh(darto, -2.8, -1.1, -65)
        if bicara_aktif(shot, "darto", t):
            G.gerak_bicara(darto, u, semangat=0.65, amp=amp_d)
        else: G.gerak_diam_hidup(darto, u+0.4, expr="kaget")
        toleh(darto, -20)
        taruh(bima, -2.15, -0.15, -85)
        G.gerak_diam_hidup(bima, u+0.4, expr="kaget")
    elif shot == 14:   # manifest Bima dialog s10, kondektur menunjuk
        kond_taruh(1.4, -2.4, -108, u, "menunjuk", amp_k)
        taruh(bima, -0.8, -1.0, -80)
        if bicara_aktif(shot, "bima", t):
            G.gerak_bicara(bima, u, semangat=0.65, amp=amp_b)
        else:
            G.gerak_diam_hidup(bima, u+0.4, expr="kaget")
        lengan_dua(bima)
        if MANIFEST.get(gn):
            prop_dua_tangan(MANIFEST[gn][0], bima, -80, 0.48, -0.30)
        taruh(darto, 0.6, -0.4, -55)
        G.gerak_diam_hidup(darto, u+0.4, expr="kaget"); toleh(darto, 25)
    elif shot == 15:   # nama Bima extreme close-up manifest
        MANIFEST15.rotation_euler = (0, 0, math.radians(
            -80+2.0*math.sin(u*0.9)))
    elif shot == 16:   # tulisan reveal manifest dipegang Darto
        taruh(darto, 0.8, -0.9, -75)
        if bicara_aktif(shot, "darto", t):
            G.gerak_bicara(darto, u, semangat=0.65, amp=amp_d)
        else:
            G.gerak_diam_hidup(darto, u+0.4, expr="kaget")
        lengan_dua(darto)
        if MANIFEST.get(gn):
            prop_dua_tangan(MANIFEST[gn][0], darto, -75, 0.48, -0.30)
        taruh(bima, 2.0, -1.5, -60)
        G.gerak_menunjuk(bima, u+0.3, expr="kaget"); toleh(bima, 20)
    elif shot == 17:   # flashback evakuasi: siluet naik kereta
        maju = 1.1*_halus(u/(dur*0.85))
        for o, pos0 in zip(SILUET, SILUET_POS):
            o.location = (pos0[0]+maju, pos0[1]-0.25*_halus(p),
                          pos0[2]+0.03*math.sin(u*3.4+pos0[0]))
        taruh(darto, 1.6, -1.6, -70)
        G.gerak_menunjuk(darto, u+0.3, expr="kaget"); toleh(darto, -25)
        taruh(bima, 2.6, -2.1, -60)
        if bicara_aktif(shot, "bima", t):
            G.gerak_bicara(bima, u, semangat=0.65, amp=amp_b)
        else:
            G.gerak_diam_hidup(bima, u+0.4, expr="kaget")
    elif shot == 18:   # kursi belakang: sosok kondektur duduk
        napas = 1.0+0.03*math.sin(u*2.2)
        SOSOK_KURSI.scale = (napas, napas, 1.0)
        kond_taruh(-1.1, -2.55, -100, u, "menunjuk", 0.0)
        taruh(darto, -3.55, -1.0, -70)
        G.gerak_diam_hidup(darto, u+0.4, expr="kaget"); toleh(darto, -15)
        taruh(bima, -2.25, -0.4, -85)
        G.gerak_diam_hidup(bima, u+0.4, expr="kaget")
    elif shot == 19:   # kondektur menunjuk kursi, narasi s15
        kond_taruh(-0.9, -2.45, -104, u, "menunjuk", amp_k)
        taruh(darto, -4.0, -1.0, -70)
        G.gerak_diam_hidup(darto, u+0.4, expr="kaget")
        taruh(bima, -2.7, -0.4, -85)
        if u > dur*0.6: G.gerak_kaget(bima, u-dur*0.6)
        else: G.gerak_diam_hidup(bima, u+0.4, expr="kaget")
    elif shot == 20:   # lampu stasiun+kota menyala, jam 12
        lampu_jalan_anim(gn, t, "terang", u)
        taruh(darto, -2.2, -1.2, -30)
        if bicara_aktif(shot, "darto", t):
            G.gerak_bicara(darto, u, semangat=0.65, amp=amp_d)
        else:
            G.gerak_menunjuk(darto, u+0.3, expr="kaget")
        toleh(darto, 15)
        taruh(bima, -1.1, -1.8, -20)
        G.gerak_diam_hidup(bima, u+0.4, expr="kaget")
    elif shot == 21:   # pantulan kaca loket: Darto tidak ada
        maju = 0.55*_halus(u/(dur*0.7))
        taruh(darto, -3.9, 1.55+0.45*maju, 175,
              z=PH+0.033 if u < dur*0.7 else PH+0.04)
        if u < dur*0.7:
            G.gerak_jalan(darto, u*1.3+0.38, langkah_per_detik=1.0,
                          expr="kaget")
        else:
            G.gerak_diam_hidup(darto, u+0.4, expr="kaget")
        toleh(darto, 45)
        taruh(bima, -2.9, 1.2, 140)
        G.gerak_menunjuk(bima, u+0.3, expr="kaget"); toleh(bima, -25)
    elif shot == 22:   # pelubang tiket close-up aksi + dialog singkat
        tekan = _halus(0.5-0.5*math.cos(u*2*math.pi/1.5))
        kond_taruh(0.2, -2.35, -104, u, "lubangi", amp_k, tekan=tekan)
        if PELUBANG:
            f = arah(-80)
            PELUBANG.location = tuple(Vector(PELUBANG_POS)
                                      + f*(0.10*tekan)
                                      + Vector((0, 0, -0.03*tekan)))
        taruh(bima, -1.4, -1.0, -85)
        if bicara_aktif(shot, "bima", t):
            G.gerak_bicara(bima, u, semangat=0.65, amp=amp_b)
        else:
            G.gerak_diam_hidup(bima, u+0.4, expr="kaget")
        lengan_dua(bima)
        if TIKET_PEGANG.get(gn):
            prop_dua_tangan(TIKET_PEGANG[gn], bima, -85, 0.45, -0.12)
        taruh(darto, 1.2, -0.6, -60)
        G.gerak_diam_hidup(darto, u+0.4, expr="kaget"); toleh(darto, 25)
    elif shot == 23:   # tiket Bima extreme close-up, teks utuh
        TIKET23.rotation_euler = (0, 0, math.radians(
            -80+2.0*math.sin(u*0.9)))
    elif shot == 24:   # tas tua bergerak di kursi + manifest ke kamera
        geser = 0.05*math.sin(u*1.9)
        TAS24.location = (-1.55+geser, -2.52, 0.52+0.012*math.sin(u*3.1))
        TAS24.rotation_euler = (0, 0, math.radians(15+4*math.sin(u*1.9)))
        MANIFEST24.rotation_euler = (0, 0, math.radians(
            -102+1.5*math.sin(u*0.8)))
        taruh(darto, -3.4, -1.6, -75)
        G.gerak_diam_hidup(darto, u+0.4, expr="kaget")
        lengan_senter(darto); toleh(darto, -20); senter_ikut(gn, -75, t)
        taruh(bima, -2.2, -1.05, -85)
        if bicara_aktif(shot, "bima", t):
            G.gerak_bicara(bima, u, semangat=0.65, amp=amp_b)
        else:
            G.gerak_menunjuk(bima, u+0.3, expr="kaget")
    elif shot == 25:   # foto anak di tangan Darto, suara anak
        tutup_tas = list(TAS25.children)[1] if len(
            list(TAS25.children)) > 1 else None
        if tutup_tas:
            tutup_tas.rotation_euler = (math.radians(
                -55-22*_halus(u/(dur*0.4))), 0, 0)
        taruh(darto, -1.0, -0.8, -80)
        G.gerak_diam_hidup(darto, u+0.4, expr="kaget"); lengan_dua(darto)
        prop_dua_tangan(FOTO25, darto, -80, 0.50, -0.05)
        taruh(bima, 0.7, -0.4, -50)
        if bicara_aktif(shot, "bima", t):   # s24 sesudah suara anak s23
            G.gerak_bicara(bima, u, semangat=0.65, amp=amp_b)
        elif t > 126.6: G.gerak_kaget(bima, t-126.6)
        else: G.gerak_diam_hidup(bima, u+0.4, expr="kaget")
        toleh(bima, 25)
    elif shot == 26:   # jam kembali 11.59, BERSAMBUNG EPISODE 5
        lampu_jalan_anim(gn, t, "padam_satu", u)
        s = 0.5+0.5*_halus((u-12.55)/0.5)
        BERSAMBUNG.scale = (s, s, s)
        BERSAMBUNG.hide_render = u < 12.5
        taruh(darto, -1.6, -1.4, -40)
        G.gerak_diam_hidup(darto, u+0.4, expr="kaget"); toleh(darto, 20)
        taruh(bima, -0.25, -1.75, -30)
        G.gerak_diam_hidup(bima, u+0.4, expr="kaget")
    G.set_lipsync(darto, amp_d)
    G.set_lipsync(bima, amp_b)
    pos, target, lens, energi = KAMERA[shot]
    dorong = 0.05*_halus(p)                  # push-in halus, lalu tahan
    pos2 = _lerp(pos, target, dorong)
    pos2 = (pos2[0]+0.015*math.sin(t*1.3), pos2[1],
            pos2[2]+0.012*math.sin(t*1.7+1.0))
    bidik(pos2, target, lens=lens, energi=energi)
    isi.data.energy = energi*kedip(5, t, 0.18)
    bpy.context.view_layer.update()

def render_frame(shot, u, path):
    pose_shot(shot, u)
    scene.render.filepath = path
    t0 = _time.time()
    bpy.ops.render.render(write_still=True)
    return _time.time()-t0
def shot_pada(t):
    for i in range(26):
        if t < MULAI[i]+DURASI[i]: return i+1
    return 26

def main_animasi():
    argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    mode = argv[0] if argv else "contoh"
    out = os.environ.get("FRAMES_OUT", os.path.join(BASE, "frames-ep4"))
    os.makedirs(out, exist_ok=True)
    print("MODE", mode, "RES", scene.render.resolution_x,
          scene.render.resolution_y, "SAMPLES", scene.cycles.samples,
          "KABUT", KABUT_DASAR, "DURASI",
          [round(x, 3) for x in DURASI], "TOTAL_FRAME", TOTAL_FRAME,
          "OUT", out, flush=True)
    if mode == "contoh":
        # 4 adegan kunci: kereta datang, kondektur dialog,
        # pelubang tiket, tas/foto
        cd = float(os.environ.get("CONTOH_DUR", "1.5"))
        segmen = [(9, 0.0, cd), (12, 0.0, cd), (22, 0.0, cd),
                  (25, 0.0, cd)]
        n = 0
        for shot, u0, dur in segmen:
            for i in range(int(dur*FPS)):
                path = os.path.join(out, "frame_%04d.png" % n)
                if os.path.isfile(path) and os.path.getsize(path) > 0:
                    print("LEWATI frame", n, "shot", shot, flush=True)
                else:
                    dt = render_frame(shot, u0+i/FPS, path)
                    print("FRAME", n, "shot", shot, "%.2fs" % dt,
                          flush=True)
                n += 1
        print("CONTOH_SELESAI", n, "frame", flush=True)
    elif mode == "full":
        awal = int(argv[1]) if len(argv) > 1 else 0
        akhir = int(argv[2]) if len(argv) > 2 else TOTAL_FRAME
        awal = max(0, awal); akhir = min(TOTAL_FRAME, akhir)
        n = 0; total_waktu = 0.0
        for f in range(awal, akhir):
            t = f/FPS; shot = shot_pada(t)
            path = os.path.join(out, "frame_%04d.png" % f)
            if os.path.isfile(path) and os.path.getsize(path) > 0:
                print("LEWATI frame", f, "shot", shot, flush=True)
                continue
            dt = render_frame(shot, t-MULAI[shot-1], path)
            total_waktu += dt; n += 1
            print("FRAME", f, "shot", shot, "%.2fs" % dt,
                  "rata2 %.2fs" % (total_waktu/n), flush=True)
        print("FULL_SELESAI", awal, akhir, flush=True)
    elif mode == "qa":
        for i, ts in enumerate(argv[1:]):
            t = float(ts); shot = shot_pada(t)
            dt = render_frame(shot, t-MULAI[shot-1],
                              os.path.join(out, "qa_%02d_t%.2f.png"
                                           % (i, t)))
            print("QA", t, "shot", shot, "%.2fs" % dt, flush=True)
        print("QA_SELESAI", flush=True)
    elif mode == "audit":
        # gerbang anti-tembus: 26 adegan x 3 fraksi, temuan harus 0
        for cand in (BASE, os.path.join(BASE, "..")):
            if cand not in sys.path: sys.path.insert(0, cand)
        import audit_kota_hantu_ep4 as AKH
        total_temuan = 0
        _shots = [int(x) for x in os.environ.get(
            "AUDIT_SHOTS", "").split(",") if x] or list(range(1, 27))
        for shot in _shots:
            for fraksi in (0.2, 0.55, 0.85):
                pose_shot(shot, DURASI[shot-1]*fraksi)
                temuan = AKH.audit_shot_kh(
                    KARAKTER_SHOT[shot], kamera=cam,
                    label="ep4-shot-%02d-f%.2f" % (shot, fraksi))
                total_temuan += len(temuan)
                for who, msg in temuan:
                    print("TEMUAN", shot, fraksi, who, msg, flush=True)
        print("AUDIT_GERBANG_TOTAL", total_temuan, flush=True)

if MODE_ANIM:
    main_animasi()
