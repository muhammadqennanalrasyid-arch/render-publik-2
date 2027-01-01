# Render sub-rentang frame Diorama Desa Sei Rotan v3 dari blend staging.
# Jalankan (workflow memanggil ini berkala, restart Blender tiap 46 frame):
#   blender -b diorama-sei-rotan-v3/diorama_v3.blend \
#     --python diorama-sei-rotan-v3/render_chunk.py -- AWAL AKHIR FOLDER_OUT
# AWAL/AKHIR inklusif, 1..1380 (46 dtk x 30 fps). Keluaran PNG
# frame_0001.png dst di FOLDER_OUT; encode mp4 segmen dilakukan workflow.
# Blend staging adalah salinan diorama_v3.blend dengan tekstur/HDR
# ter-pack (tanpa berkas eksternal, tanpa suara/teks/kredensial).
import bpy
import os
import sys
import time

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if len(argv) != 3:
    raise SystemExit("pakai: -- AWAL AKHIR FOLDER_OUT")
awal, akhir, out = int(argv[0]), int(argv[1]), argv[2]
if not (1 <= awal <= akhir <= 1380):
    raise SystemExit(f"rentang tidak sah: {awal}-{akhir} (harus di dalam 1-1380)")
os.makedirs(out, exist_ok=True)

scene = bpy.context.scene
# Kunci setelan paten blend v3 supaya runner tidak menyimpang dari still QA:
# 1080x1920, 30 fps, Cycles 6 sampel adaptif (ambang 0,05) + denoise, CPU.
scene.frame_start, scene.frame_end = awal, akhir
scene.render.fps = 30
scene.render.fps_base = 1.0
scene.render.resolution_x, scene.render.resolution_y = 1080, 1920
scene.render.resolution_percentage = 100
scene.render.engine = "CYCLES"
cy = scene.cycles
cy.samples = 6
cy.use_adaptive_sampling = True
cy.adaptive_threshold = 0.05
cy.adaptive_min_samples = 0
cy.use_denoising = True
cy.device = "CPU"
if hasattr(cy, "use_camera_cull"):
    cy.use_camera_cull = True        # sama dengan render_stills.py QA
    cy.camera_cull_margin = 0.3
scene.render.use_persistent_data = True  # BVH dipakai ulang antar-frame
scene.render.image_settings.file_format = "PNG"
scene.render.use_file_extension = True
scene.render.filepath = os.path.join(out, "frame_")
print(f"RENDER_CHUNK {awal}-{akhir} -> {out} "
      f"sampel={cy.samples} adaptif={cy.use_adaptive_sampling} "
      f"denoise={cy.use_denoising} "
      f"{scene.render.resolution_x}x{scene.render.resolution_y}@{scene.render.fps}fps",
      flush=True)
t0 = time.time()
bpy.ops.render.render(animation=True)
hilang = [f for f in range(awal, akhir + 1)
          if not os.path.isfile(os.path.join(out, f"frame_{f:04d}.png"))]
if hilang:
    raise SystemExit(f"frame hilang sesudah render: {hilang}")
print(f"RENDER_CHUNK_SELESAI {awal}-{akhir} "
      f"{akhir - awal + 1} frame {time.time() - t0:.1f} detik", flush=True)
