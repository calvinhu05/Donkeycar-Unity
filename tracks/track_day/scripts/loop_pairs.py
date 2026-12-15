"""Image-retrieval pairs for COLMAP matches_importer (replaces vocab_tree_matcher, whose writes kept failing with
'database disk image is malformed' on this setup). ResNet-50 GeM descriptors, cosine top-K.
usage: loop_pairs.py IMAGES_DIR OUT_PAIRS [--query PREFIX] [--k 15] [--min-gap 30]
  --query p : only images whose name starts with PREFIX are queries (matched against all images)
  --min-gap : skip same-sequence neighbours closer than this many frames (sequential matching covers them)"""
import argparse, os, re
import numpy as np, torch, torchvision, cv2
ap = argparse.ArgumentParser(); ap.add_argument("dir"); ap.add_argument("out")
ap.add_argument("--query", default=""); ap.add_argument("--k", type=int, default=15); ap.add_argument("--min-gap", type=int, default=30)
a = ap.parse_args()
names = sorted(f for f in os.listdir(a.dir) if f.endswith(".jpg"))
m = torchvision.models.resnet50(weights=torchvision.models.ResNet50_Weights.IMAGENET1K_V2)
body = torch.nn.Sequential(*list(m.children())[:-2]).cuda().eval().half()
mean = torch.tensor([0.485, 0.456, 0.406], device="cuda").view(1, 3, 1, 1); std = torch.tensor([0.229, 0.224, 0.225], device="cuda").view(1, 3, 1, 1)
feats = []
with torch.no_grad():
    for i in range(0, len(names), 32):
        b = [cv2.resize(cv2.imread(f"{a.dir}/{n}")[:, :, ::-1], (448, 280)) for n in names[i:i + 32]]
        x = (torch.from_numpy(np.stack(b)).cuda().permute(0, 3, 1, 2).float() / 255 - mean) / std
        f = body(x.half()).float().clamp(min=1e-6).pow(3).mean((2, 3)).pow(1 / 3)   # GeM p=3
        feats.append(torch.nn.functional.normalize(f, dim=1))
F = torch.cat(feats); S = (F @ F.T).cpu().numpy()
seq = [re.match(r"([a-z]+\d+)_", n).group(1) for n in names]
idx = [int(re.findall(r"(\d+)\.jpg$", n)[0]) for n in names]
pos = {}
for i, s in enumerate(seq): pos.setdefault(s, []).append(i)
rank = {i: k for s in pos for k, i in enumerate(pos[s])}      # position within its own sequence
pairs = set()
for i, n in enumerate(names):
    if a.query and not n.startswith(a.query): continue
    order = np.argsort(-S[i]); got = 0
    for j in order:
        if j == i: continue
        if seq[j] == seq[i] and abs(rank[j] - rank[i]) < a.min_gap: continue
        pairs.add(tuple(sorted((names[i], names[j])))); got += 1
        if got >= a.k: break
with open(a.out, "w") as f:
    for p in sorted(pairs): f.write(f"{p[0]} {p[1]}\n")
print(f"{len(names)} images, {len(pairs)} retrieval pairs -> {a.out}")
