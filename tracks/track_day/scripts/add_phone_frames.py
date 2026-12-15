"""Write transforms.json for the car+phone model in the car-only world frame (world_frame.json: scale s, transform A).
Per-frame intrinsics (car pinhole / phone pinhole). Unregistered frames are dropped.
usage: add_phone_frames.py TRACK_DIR EXT_MODEL_DIR"""
import json, sys, os
import numpy as np
from nerfstudio.data.utils.colmap_parsing_utils import read_images_binary, read_points3D_binary, qvec2rotmat
T, M = sys.argv[1:3]
wf = json.load(open(f"{T}/world_frame.json")); s = wf["scale_m_per_colmap_unit"]; A = np.array(wf["colmap_to_world_after_scale"])
car = json.load(open(f"{T}/pinhole.json")); ph = json.load(open(f"{T}/phone_pinhole.json"))
imgs, pts = read_images_binary(f"{M}/images.bin"), read_points3D_binary(f"{M}/points3D.bin")
frames, n_ph = [], 0
for im in sorted(imgs.values(), key=lambda i: i.name):
    R, t = qvec2rotmat(im.qvec), im.tvec
    m = np.eye(4); m[:3, :3] = R.T; m[:3, 3] = -R.T @ t * s
    m = A @ m @ np.diag([1, -1, -1, 1])
    k = im.name[:2]; c = ph[k] if k in ph else car
    n_ph += k in ph
    frames.append({"file_path": f"images/{im.name}", "mask_path": f"masks/{os.path.splitext(im.name)[0]}.png",
                   "w": c["w"], "h": c["h"], "fl_x": c["fl_x"], "fl_y": c["fl_y"], "cx": c["cx"], "cy": c["cy"],
                   "transform_matrix": m.tolist()})
X = np.array([p.xyz for p in pts.values()]) * s
Xw = (A[:3, :3] @ X.T).T + A[:3, 3]
rgb = np.array([p.rgb for p in pts.values()]); keep = np.array([p.error for p in pts.values()]) < 2.0
with open(f"{T}/sparse_pc.ply", "w") as f:
    f.write(f"ply\nformat ascii 1.0\nelement vertex {keep.sum()}\nproperty float x\nproperty float y\nproperty float z\n"
            "property uchar red\nproperty uchar green\nproperty uchar blue\nend_header\n")
    for p, c in zip(Xw[keep], rgb[keep]): f.write(f"{p[0]:.5f} {p[1]:.5f} {p[2]:.5f} {c[0]} {c[1]} {c[2]}\n")
json.dump({"camera_model": "PINHOLE", "ply_file_path": "sparse_pc.ply", "frames": frames}, open(f"{T}/transforms.json", "w"), indent=1)
zs = [f["transform_matrix"][2][3] for f in frames if f["file_path"][7:9] in ph]
print(f"transforms.json: {len(frames)} frames ({n_ph} phone, phone camera height {np.median(zs):.2f} m median), {keep.sum()} points")
