"""Undistort phone frames to pinhole using the intrinsics from phone_calib.sh (OPENCV or SIMPLE_RADIAL; camera per video folder).
usage: phone_undistort.py PHONE_DIR CALIB_MODEL_TXT_DIR OUT_DIR   -> OUT_DIR/images/<folder>_<n>.jpg + phone_pinhole.json"""
import sys, os, glob, json
import numpy as np, cv2
P, M, OUT = sys.argv[1:4]
cams = {}
for l in open(f"{M}/cameras.txt"):
    if l.startswith("#") or not l.strip(): continue
    t = l.split(); cams[int(t[0])] = (t[1], int(t[2]), int(t[3]), list(map(float, t[4:])))
folder_cam = {}
lines = [l for l in open(f"{M}/images.txt") if not l.startswith("#")]
for l in lines[::2]:
    t = l.split()
    if len(t) >= 10: folder_cam.setdefault(t[9].split("/")[0], int(t[8]))
os.makedirs(f"{OUT}/images", exist_ok=True)
out = {}
for folder, cid in sorted(folder_cam.items()):
    model, W, H, p = cams[cid]
    if model == "OPENCV": K = np.array([[p[0], 0, p[2]], [0, p[1], p[3]], [0, 0, 1]]); D = np.array(p[4:8])
    elif model == "SIMPLE_RADIAL": K = np.array([[p[0], 0, p[1]], [0, p[0], p[2]], [0, 0, 1]]); D = np.array([p[3], 0, 0, 0])
    else: raise SystemExit(f"unsupported camera model {model}")
    newK, _ = cv2.getOptimalNewCameraMatrix(K, D, (W, H), 0.0, (W, H), centerPrincipalPoint=True)
    m1, m2 = cv2.initUndistortRectifyMap(K, D, None, newK, (W, H), cv2.CV_16SC2)
    fs = sorted(glob.glob(f"{P}/{folder}/*.jpg"))
    for f in fs:
        cv2.imwrite(f"{OUT}/images/{os.path.basename(f)}", cv2.remap(cv2.imread(f), m1, m2, cv2.INTER_LINEAR), [cv2.IMWRITE_JPEG_QUALITY, 95])
    out[folder] = {"w": W, "h": H, "fl_x": newK[0, 0], "fl_y": newK[1, 1], "cx": newK[0, 2], "cy": newK[1, 2],
                   "orig": {"model": model, "params": p}, "n": len(fs)}
    print(folder, len(fs), "frames;", model, [round(x, 4) for x in p], "-> fx %.1f, HFOV %.1f deg" % (newK[0, 0], 2 * np.degrees(np.arctan(W / 2 / newK[0, 0]))))
json.dump(out, open(f"{OUT}/phone_pinhole.json", "w"), indent=1)
