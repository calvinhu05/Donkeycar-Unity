import csv, sys, os
base = os.path.expanduser("~/robocar/mycar_prow/splat_runs")
WIN = 6
for run in ["run_20261213_095234", "run_20261213_100231"]:
    rows = list(csv.DictReader(open(f"{base}/{run}/frames.csv")))
    for i in range(0, len(rows), WIN):
        w = [r for r in rows[i:i+WIN] if r["has_depth"] == "True"]
        if not w: continue
        b = max(w, key=lambda r: float(r["sharpness"]))
        n = int(b["frame"])
        print(f"{run}/images/frame_{n:05d}.jpg"); print(f"{run}/depth/frame_{n:05d}.png")
    print(f"{run}/calibration.json"); print(f"{run}/frames.csv")
