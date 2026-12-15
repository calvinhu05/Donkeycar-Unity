"""Pick the sharpest frame in each WIN-frame window of phone videos.
usage: phone_frames.py OUT_DIR WIN prefix=video.mov [prefix=video.mov ...]"""
import sys, os, cv2
out, win = sys.argv[1], int(sys.argv[2]); os.makedirs(out, exist_ok=True)
for arg in sys.argv[3:]:
    pre, path = arg.split("=", 1)
    cap = cv2.VideoCapture(path); best, i, n = None, 0, 0
    while True:
        ok, im = cap.read()
        if not ok: break
        g = cv2.cvtColor(cv2.resize(im, None, fx=0.5, fy=0.5), cv2.COLOR_BGR2GRAY)
        s = cv2.Laplacian(g, cv2.CV_64F).var()
        if best is None or s > best[0]: best = (s, i, im)
        i += 1
        if i % win == 0:
            cv2.imwrite(f"{out}/{pre}_{best[1]:05d}.jpg", best[2], [cv2.IMWRITE_JPEG_QUALITY, 95]); n += 1; best = None
    print(pre, i, "frames ->", n)
