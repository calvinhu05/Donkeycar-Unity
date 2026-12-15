"""Put every frame of the phone-only model into the car world frame with a sim3 fitted on the phone frames that also
registered into the car+phone model (their world poses are in TRACK_DIR/transforms_car50phone.json).
Writes TRACK_DIR/transforms.json (car frames + all phone frames, per-frame intrinsics) and appends phone points to sparse_pc.ply.
usage: merge_phone_sim3.py TRACK_DIR PHONE_MODEL_DIR"""
import json, sys, os
import numpy as np
from nerfstudio.data.utils.colmap_parsing_utils import read_images_binary, read_points3D_binary, qvec2rotmat
T, M = sys.argv[1:3]
ref = json.load(open(f"{T}/transforms_car50phone.json")); ph = json.load(open(f"{T}/phone_pinhole.json"))
GL = np.diag([1, -1, -1, 1])
world = {os.path.basename(f["file_path"]): np.array(f["transform_matrix"]) @ GL for f in ref["frames"]}  # OpenCV c2w
imgs = read_images_binary(f"{M}/images.bin")
pc2w = {}
for im in imgs.values():
    R = qvec2rotmat(im.qvec); m = np.eye(4); m[:3, :3] = R.T; m[:3, 3] = -R.T @ im.tvec; pc2w[im.name] = m
common = sorted(set(pc2w) & set(world))
def umeyama(X, Y):
    mx, my = X.mean(0), Y.mean(0); Xc, Yc = X - mx, Y - my
    U, S, Vt = np.linalg.svd(Yc.T @ Xc / len(X)); D = np.eye(3); D[2, 2] = np.sign(np.linalg.det(U @ Vt))
    R = U @ D @ Vt; s = np.trace(np.diag(S) @ D) / Xc.var(0).sum(); return s, R, my - s * R @ mx
X = np.array([pc2w[n][:3, 3] for n in common]); Y = np.array([world[n][:3, 3] for n in common])
keep = np.ones(len(common), bool)
for it in range(3):
    s, R, t = umeyama(X[keep], Y[keep]); r = np.linalg.norm((s * (R @ X.T)).T + t - Y, axis=1)
    keep = r < max(0.05, 3 * np.median(r))
ang = [np.degrees(np.arccos(np.clip((np.trace(world[n][:3, :3].T @ R @ pc2w[n][:3, :3]) - 1) / 2, -1, 1))) for n in common]
print(f"phone model: {len(pc2w)} frames; common with car model: {len(common)}, inliers {keep.sum()}; scale {s:.4f}; "
      f"center residual median {np.median(r[keep])*100:.1f} cm, max {r[keep].max()*100:.1f} cm; rotation residual median {np.median(ang):.2f} deg")
if keep.sum() < 8 or np.median(r[keep]) > 0.10: sys.exit("sim3 fit too weak; not writing")
S = np.eye(4); S[:3, :3] = s * R; S[:3, 3] = t
frames = [f for f in ref["frames"] if not os.path.basename(f["file_path"])[:2] in ph]
for n in sorted(pc2w):
    m = S @ pc2w[n]; m[:3, :3] /= s; c = ph[n[:2]]
    frames.append({"file_path": f"images/{n}", "mask_path": f"masks/{os.path.splitext(n)[0]}.png", "w": c["w"], "h": c["h"],
                   "fl_x": c["fl_x"], "fl_y": c["fl_y"], "cx": c["cx"], "cy": c["cy"], "transform_matrix": (m @ GL).tolist()})
out = dict(ref); out["frames"] = frames
json.dump(out, open(f"{T}/transforms.json", "w"), indent=1)
pts = read_points3D_binary(f"{M}/points3D.bin")
P = np.array([p.xyz for p in pts.values() if p.error < 2.0]); C = np.array([p.rgb for p in pts.values() if p.error < 2.0])
Pw = (s * (R @ P.T)).T + t
lines = open(f"{T}/sparse_pc.ply").read().split("\n"); n0 = int([l for l in lines if l.startswith("element vertex")][0].split()[-1])
hdr_end = lines.index("end_header"); body = [l for l in lines[hdr_end + 1:] if l.strip()]
body += [f"{p[0]:.5f} {p[1]:.5f} {p[2]:.5f} {c[0]} {c[1]} {c[2]}" for p, c in zip(Pw, C)]
lines[[i for i, l in enumerate(lines) if l.startswith("element vertex")][0]] = f"element vertex {len(body)}"
open(f"{T}/sparse_pc.ply", "w").write("\n".join(lines[:hdr_end + 1] + body) + "\n")
zs = [f["transform_matrix"][2][3] for f in frames if os.path.basename(f["file_path"])[:2] in ph]
print(f"transforms.json: {len(frames)} frames ({len(zs)} phone, median phone height {np.median(zs):.2f} m); sparse_pc.ply {n0} + {len(Pw)} phone points")
