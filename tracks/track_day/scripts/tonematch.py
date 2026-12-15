"""Tone-match phone frames to the car's OAK frames: one per-channel gain LUT (floor medians), fit on the lower image half
(floor) of a sample of each, applied to whole phone images in place.
usage: tonematch.py CAR_GLOB PHONE_DIR"""
import sys, glob, os
import numpy as np, cv2
car_glob, P = sys.argv[1:3]
def hist(fs):
    h = np.zeros((3, 256))
    for f in fs:
        im = cv2.imread(f); lo = im[im.shape[0] // 2:]
        for c in range(3): h[c] += np.bincount(lo[..., c].ravel(), minlength=256)
    return np.cumsum(h, 1) / h.sum(1, keepdims=True)
cf = sorted(glob.glob(car_glob)); pf = sorted(glob.glob(f"{P}/*.jpg"))
C, Q = hist(cf[::max(1, len(cf) // 150)]), hist([f.replace("/images/", "/images_untoned/") for f in pf[::max(1, len(pf) // 150)]])
# per-channel gain (median to median). CDF matching crushed the shadows (64 -> 11) and a free linear fit
# stretched the phone's low-contrast floor even more (64 -> 0), so only the gain is matched.
lut = []
for c in range(3):
    g = np.interp(0.5, C[c], np.arange(256)) / np.interp(0.5, Q[c], np.arange(256))
    lut.append(g * np.arange(256))
lut = np.stack(lut).clip(0, 255).astype(np.uint8)
np.save(f"{P}/../tonematch_lut.npy", lut)
for f in pf:
    im = cv2.imread(f.replace("/images/", "/images_untoned/"))
    cv2.imwrite(f, np.stack([lut[c][im[..., c]] for c in range(3)], -1), [cv2.IMWRITE_JPEG_QUALITY, 95])
print("tone-matched", len(pf), "phone frames; LUT at 64/128/192 (B,G,R):", lut[:, [64, 128, 192]].T.tolist())
