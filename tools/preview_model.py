"""Quick software preview of the generated OBJ + texture (painter's algorithm, flat sampled colour)."""
import math
import sys
from PIL import Image, ImageDraw

obj_path, png_path, out_path = sys.argv[1], sys.argv[2], sys.argv[3]
mode = sys.argv[4] if len(sys.argv) > 4 else "side"

V, VT, F = [], [], []
for line in open(obj_path, encoding="utf-8"):
    p = line.split()
    if not p:
        continue
    if p[0] == "v":
        V.append(tuple(map(float, p[1:4])))
    elif p[0] == "vt":
        VT.append(tuple(map(float, p[1:3])))
    elif p[0] == "f":
        F.append([tuple(int(x) for x in c.split("/")) for c in p[1:]])

tex = Image.open(png_path).convert("RGB")
TW, TH = tex.size

S = 2.2
W, H = 900, 420
img = Image.new("RGB", (W, H), (18, 20, 26))
d = ImageDraw.Draw(img)


def proj(p):
    x, y, z = p
    if mode == "side":      # looking from +Z: x right, y up
        u, v, depth = x, y, z
    elif mode == "top":     # looking from +Y: x right, z up
        u, v, depth = x, z, y
    else:                   # perspective-ish 3/4 view
        a = math.radians(35)
        u = x * math.cos(a) - z * math.sin(a)
        depth = x * math.sin(a) + z * math.cos(a)
        v = y
    return (W / 2 + (u + 120) * S, H / 2 - v * S, depth)


tris = []
for f in F:
    pts = [proj(V[c[0] - 1]) for c in f]
    depth = sum(p[2] for p in pts) / len(pts)
    uvs = [VT[c[1] - 1] for c in f]
    cu = sum(u for u, v in uvs) / len(uvs)
    cv = sum(v for u, v in uvs) / len(uvs)
    px = min(TW - 1, max(0, int(cu * TW)))
    py = min(TH - 1, max(0, int((1 - cv) * TH)))
    col = tex.getpixel((px, py))
    tris.append((depth, pts, col))

tris.sort(key=lambda t: t[0])
for depth, pts, col in tris:
    d.polygon([(p[0], p[1]) for p in pts], fill=col)
img.save(out_path)
print("saved", out_path, "tris", len(tris))
