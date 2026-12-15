"""Keep every 2nd car frame + all phone frames in transforms.json (full set saved as transforms_full.json).
4,122 full-res frames OOM'd ns-train in WSL (15 GB, uint8 cache ~12.4 GB); 2,398 fits like dataset1's 2,529.
usage: subset_for_training.py TRACK_DIR"""
import json, sys, os, shutil
T = sys.argv[1]
if not os.path.exists(f"{T}/transforms_full.json"): shutil.copy(f"{T}/transforms.json", f"{T}/transforms_full.json")
d = json.load(open(f"{T}/transforms_full.json"))
car = sorted([f for f in d["frames"] if os.path.basename(f["file_path"])[0] == "r"], key=lambda f: f["file_path"])
ph = [f for f in d["frames"] if os.path.basename(f["file_path"])[0] == "p"]
d["frames"] = car[::2] + ph
json.dump(d, open(f"{T}/transforms.json", "w"), indent=1)
print(f"training frames: {len(car[::2])} car + {len(ph)} phone = {len(d['frames'])}")
