"""Refine the phone->world sim3 with ICP of phone sparse points onto car sparse points (both in sparse_pc.ply after
merge_phone_sim3.py: first N_car rows are car points). Applies the correction to the phone frames in transforms.json.
usage: icp_phone.py TRACK_DIR N_CAR_POINTS"""
import json, sys, os
import numpy as np
from scipy.spatial import cKDTree
T, ncar = sys.argv[1], int(sys.argv[2])
L = open(f"{T}/sparse_pc.ply").read().split("\n"); h = L.index("end_header")
A = np.array([list(map(float, l.split()[:3])) for l in L[h + 1:] if l.strip()])
car, ph = A[:ncar], A[ncar:]
tree = cKDTree(car)
def umeyama(X, Y):
    mx, my = X.mean(0), Y.mean(0); Xc, Yc = X - mx, Y - my
    U, S, Vt = np.linalg.svd(Yc.T @ Xc / len(X)); D = np.eye(3); D[2, 2] = np.sign(np.linalg.det(U @ Vt))
    R = U @ D @ Vt; s = np.trace(np.diag(S) @ D) / Xc.var(0).sum(); return s, R, my - s * R @ mx
Stot = np.eye(4); P = ph.copy()
for it, rad in enumerate([0.30, 0.20, 0.12, 0.08, 0.06, 0.05, 0.05, 0.05]):
    d, j = tree.query(P, distance_upper_bound=rad); ok = np.isfinite(d)
    s, R, t = umeyama(P[ok], car[j[ok]])
    P = (s * (R @ P.T)).T + t
    St = np.eye(4); St[:3, :3] = s * R; St[:3, 3] = t; Stot = St @ Stot
    print(f"it {it}: {ok.sum()} pairs within {rad*100:.0f} cm, median dist {np.median(d[ok])*100:.2f} cm -> step scale {s:.4f}, shift {np.linalg.norm(t)*100:.1f} cm")
d0, _ = tree.query(ph, distance_upper_bound=0.1); d1, _ = tree.query(P, distance_upper_bound=0.1)
f0, f1 = np.isfinite(d0), np.isfinite(d1)
print(f"phone points within 10 cm of a car point: {f0.mean()*100:.1f}% (median {np.median(d0[f0])*100:.2f} cm) -> {f1.mean()*100:.1f}% (median {np.median(d1[f1])*100:.2f} cm)")
sc = np.cbrt(np.linalg.det(Stot[:3, :3])); print(f"total correction: scale {sc:.4f}, translation {np.linalg.norm(Stot[:3,3])*100:.1f} cm")
if not (f1.mean() >= f0.mean() and 0.97 < sc < 1.03): sys.exit("ICP did not improve; not applied")
tj = json.load(open(f"{T}/transforms.json")); GL = np.diag([1, -1, -1, 1])
for f in tj["frames"]:
    if os.path.basename(f["file_path"])[0] != "p": continue
    m = Stot @ (np.array(f["transform_matrix"]) @ GL); m[:3, :3] /= sc; f["transform_matrix"] = (m @ GL).tolist()
json.dump(tj, open(f"{T}/transforms.json", "w"), indent=1)
L = L[:h + 1] + [l for l in L[h + 1:h + 1 + ncar]] + [f"{p[0]:.5f} {p[1]:.5f} {p[2]:.5f} " + " ".join(l.split()[3:]) for p, l in zip(P, [l for l in L[h + 1:] if l.strip()][ncar:])]
open(f"{T}/sparse_pc.ply", "w").write("\n".join(L) + "\n"); print("applied to phone frames + phone points")
