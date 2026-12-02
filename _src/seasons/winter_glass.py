# Frost flowers (Eisblumen) on the glass of the photo, growing in from its edges, and icicles.
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import *
from PIL import ImageDraw
import random

OUT = sys.argv[1] + '/winter'
W, H, SS = 1280, 800, 2                                  # the arch at 16:10; drawn at double size, then halved
rnd = random.Random(12)
rng = np.random.default_rng(12)

# the arch: an ellipse on top (50% x 26%), rounded corners below
y, x = np.mgrid[0:H, 0:W].astype(float)
rx, ry, rb = W / 2, 0.26 * H, 46.0
top = ry * (1 - np.sqrt(np.clip(1 - ((x - W / 2) / rx) ** 2, 0, 1)))
inside = (y >= top) & (y <= H - 1)
for cx in (rb, W - rb):
    corner = (np.abs(x - cx) <= rb) & (y > H - rb) & (((x < rb) if cx == rb else (x > W - rb)))
    inside &= ~(corner & (np.hypot(x - cx, y - (H - rb)) > rb))
d = ndi.distance_transform_edt(inside)
gy, gx = np.gradient(ndi.gaussian_filter(d, 6))

canvas = Image.new('L', (W * SS, H * SS), 0)
draw = ImageDraw.Draw(canvas)

def fern(px, py, ang, length, width, bright, depth):
    n = max(5, int(length / 7))
    bend = rnd.uniform(-0.02, 0.02)
    pts = [(px * SS, py * SS)]
    step = length / n
    for i in range(1, n + 1):
        ang += bend + rnd.gauss(0, 0.035)
        px += math.cos(ang) * step; py += math.sin(ang) * step
        pts.append((px * SS, py * SS))
        if depth > 0 and i >= 1:
            t = i / n
            side = 1 if i % 2 else -1
            fern(px, py, ang + side * rnd.uniform(0.82, 1.12), length * (0.46 * (1 - t) ** 0.8 + 0.05) * rnd.uniform(0.7, 1.15), width * 0.72, bright * 0.86, depth - 1)
    draw.line(pts, fill=int(255 * bright), width=max(1, round(width * SS)))

# where frost starts: all round the edge, most along the bottom and the lower corners
edge = np.argwhere(inside & (d < 2.5))
weights = np.array([0.35 + 1.9 * (py / H) ** 2 for py, px in edge]); weights /= weights.sum()
for k in rng.choice(len(edge), size=250, p=weights):
    py, px = edge[k]
    inward = math.atan2(gy[py, px], gx[py, px])
    big = rnd.random() < 0.3
    length = (rnd.uniform(110, 230) if big else rnd.uniform(34, 110)) * (0.6 + 0.7 * py / H)
    fern(float(px), float(py), inward + rnd.uniform(-0.75, 0.75), length, 1.15 if big else 0.9, rnd.uniform(0.7, 1.0), 3 if big else 2)

lines = np.asarray(canvas.resize((W, H), Image.LANCZOS), float) / 255
lines = ndi.gaussian_filter(lines, 0.45)
glow = ndi.gaussian_filter(lines, 4.5)
near = smoothstep(190, 0, d)
haze = smoothstep(120, 0, d) ** 1.6 * (0.3 + 0.7 * fbm(H, W, (5, 8), 3, rng)) * 0.5
rime = (rng.random((H, W)) < 0.05 * near ** 2) * rng.uniform(0.3, 0.9, (H, W))
rime = ndi.gaussian_filter(rime, 0.6)
a = np.clip(lines * 0.92 + glow * 0.5 + haze + rime * 0.8, 0, 0.94) * inside
col = np.dstack([np.full((H, W), 0.93), np.full((H, W), 0.97), np.ones((H, W))])
col = np.clip(col * (0.9 + 0.1 * np.clip(lines * 2, 0, 1))[..., None], 0, 1)
save_rgba(OUT + '/frost.webp', np.dstack([col, a]), quality=78)

# icicles: a strip that repeats sideways; ice is clear, with a bright streak and darker edges
W, H = 720, 150
rng = np.random.default_rng(4)
rgb = np.zeros((H, W, 3)); alpha = np.zeros((H, W))
yy, xx = np.mgrid[0:H, 0:W].astype(float)
cx = 14.0
while cx < W - 14:
    b0, L = rng.uniform(5, 11), rng.uniform(34, 132)
    if rng.random() < 0.25: L *= 0.45
    wob = 1 + 0.07 * np.sin(yy * rng.uniform(0.12, 0.22) + rng.uniform(0, 6))
    half = b0 * np.clip(1 - (yy / L) ** 0.85, 0, 1) * wob
    lean = (yy / L) * rng.uniform(-2.5, 2.5)
    rel = (xx - cx - lean) / np.maximum(half, 1e-3)
    m = smoothstep(1.0, 0.78, np.abs(rel)) * (yy < L) * (half > 0.35)
    body = 0.80 - 0.20 * rel ** 2 + 0.34 * np.exp(-((rel + 0.38) / 0.2) ** 2) + 0.10 * np.exp(-((rel - 0.55) / 0.15) ** 2)
    c = np.dstack([body * 0.92, body * 0.975, np.clip(body * 1.04, 0, 1)])
    op = (0.5 + 0.34 * np.abs(rel) ** 1.5 + 0.3 * np.exp(-((rel + 0.38) / 0.2) ** 2)) * (0.95 - 0.3 * (yy / L))
    keep = m > alpha
    rgb = np.where(keep[..., None], c, rgb); alpha = np.where(keep, m * np.clip(op, 0, 1), alpha)
    cx += rng.uniform(15, 52)
band = smoothstep(7, 0, yy) * 0.9                         # the ice they hang from
rgb = np.where((band > alpha)[..., None], np.array([0.93, 0.97, 1.0]), rgb); alpha = np.maximum(alpha, band)
save_rgba(OUT + '/icicles.webp', np.dstack([np.clip(rgb, 0, 1), alpha]), quality=84)
