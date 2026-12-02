# Winter's snow, rendered: the strip that lies along a ledge (with its two ends), the bank on
# top of the footer wall, and the caps that sit on arches.
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import *

OUT = sys.argv[1] + '/winter'

def edge_mask(y, top, bot, rag, rag_px=3.0):
    s = np.minimum(y - top[None, :], bot[None, :] - y) + (rag - 0.5) * rag_px
    return smoothstep(-0.7, 0.7, s)

def crumbs(mask, rng, xs, bot, n, spread=(3, 16), size=(1.2, 3.4)):
    H, W = mask.shape
    yy, xx = np.mgrid[0:H, 0:W]
    for _ in range(n):
        cx = rng.uniform(xs[0], xs[1]); r = rng.uniform(*size)
        cy = bot[int(cx) % W] + rng.uniform(*spread)
        mask = np.maximum(mask, smoothstep(r + 0.7, r - 0.7, np.hypot(xx - cx, yy - cy)))
    return mask

# 1. the ledge strip: [left end 200][repeating middle 800][right end 200], ledge line at Y0
CAP, MID, H, Y0 = 200, 800, 200, 96
W = CAP * 2 + MID
rng = np.random.default_rng(3)
per = lambda a: a[(np.arange(W) - CAP) % MID]           # the middle repeats; the ends continue it
top_h = per(30 + 30 * noise1(MID, 5, 2, rng) + 9 * noise1(MID, 22, 2, rng))
sag = np.zeros(MID)
for c, wd, amp in [(110, 46, 30), (330, 30, 22), (520, 60, 34), (700, 34, 18)]:
    dx = (np.arange(MID) - c + MID / 2) % MID - MID / 2
    sag += amp * np.exp(-(dx / wd) ** 2)
bot_h = per(13 + 20 * noise1(MID, 9, 2, rng) ** 1.4 + sag)
x = np.arange(W)
taper = smoothstep(12, 150, x) * smoothstep(12, 150, W - 1 - x)
y = np.mgrid[0:H, 0:W][0].astype(float)
rag = fbm(H, MID, (16, 60), 2, rng)[:, (np.arange(W) - CAP) % MID]
top, bot = Y0 - top_h * taper ** 0.55, Y0 + bot_h * taper ** 0.9
mask = edge_mask(y, top, bot, rag) * (taper > 0.02)
mask = crumbs(mask, rng, (60, W - 60), bot, 14, size=(1.0, 2.6))
lumps = fbm(H, MID, (4, 16), 3, rng)[:, (np.arange(W) - CAP) % MID] - 0.5
save_rgba(OUT + '/snow-ledge.webp', snow(mask, rng, lumps=lumps, radius=27, lump_px=6, shadow=(3, 10, 7.0, 0.30)))

# 2. the bank on the footer wall: repeats sideways, soft mounds above the wall, sagging over it
W, H, Y0 = 1400, 170, 96
rng = np.random.default_rng(11)
top_h = 36 + 34 * noise1(W, 5, 2, rng) + 10 * noise1(W, 20, 2, rng)
sag = np.zeros(W)
for c, wd, amp in [(160, 50, 28), (470, 70, 36), (760, 36, 20), (1010, 56, 30), (1260, 40, 24)]:
    dx = (np.arange(W) - c + W / 2) % W - W / 2
    sag += amp * np.exp(-(dx / wd) ** 2)
bot_h = 12 + 20 * noise1(W, 12, 2, rng) ** 1.4 + sag
y = np.mgrid[0:H, 0:W][0].astype(float)
mask = edge_mask(y, Y0 - top_h, Y0 + bot_h, fbm(H, W, (14, 100), 2, rng))
mask = crumbs(mask, rng, (0, W), Y0 + bot_h, 16, size=(1.0, 2.6))
save_rgba(OUT + '/snow-bank.webp', snow(mask, rng, lumps=fbm(H, W, (4, 26), 3, rng) - 0.5, radius=30, lump_px=7, wrap_x=True, shadow=(3, 10, 7.0, 0.30)))

# 3. caps for arches: the snow is deepest on the crown and thins out where the arch gets steep
def arch_cap(name, W, rise, T0, B0, smax, seed, radius, lump):
    rng = np.random.default_rng(seed)
    M = int(T0 * 1.45 + 10)
    xr = (np.arange(W) + 0.5 - W / 2) / (W / 2)
    root = np.sqrt(np.clip(1 - xr ** 2, 1e-6, 1))
    ya = M + rise * (1 - root)
    slope = np.abs(rise * xr / ((W / 2) * root))
    w = np.clip(1 - (slope / smax) ** 1.6, 0, 1)
    Hc = int(M + rise * (1 - math.sqrt(1 - min(0.999, (smax * (W / 2) / math.hypot(rise, smax * W / 2)) ** 2))) + B0 * 2.2 + 16)
    n1, n2 = noise1(W, max(3, W // 110), 2, rng), noise1(W, max(4, W // 60), 2, rng)
    top, bot = ya - T0 * (0.7 + 0.6 * n1) * w ** 0.85, ya + B0 * (0.35 + 1.5 * n2 ** 1.3) * w ** 1.3
    y = np.mgrid[0:Hc, 0:W][0].astype(float)
    mask = edge_mask(y, top, bot, fbm(Hc, W, (max(2, Hc // 12), max(4, W // 12)), 2, rng), rag_px=radius * 0.12) * (w > 0.02)
    xs = np.nonzero(w > 0.15)[0]
    mask = crumbs(mask, rng, (xs[0], xs[-1]), bot, max(3, W // 90), spread=(radius * 0.12, radius * 0.6), size=(radius * 0.05, radius * 0.13))
    sh = (max(1, int(radius * 0.1)), max(2, int(radius * 0.36)), radius * 0.26, 0.30)
    save_rgba(OUT + f'/{name}.webp', snow(mask, rng, radius=radius, lump_px=lump, shadow=sh))
    print(f'   {name}: aspect {W} / {Hc}, lift {100 * M / Hc:.2f}% of its height')

arch_cap('snow-arch-wide', 1800, 292, 62, 34, 0.5, 5, 30, 7)     # the photo from 720px: 16:10, top radius 26%
arch_cap('snow-arch-tall', 1200, 288, 46, 26, 0.6, 6, 24, 6)     # the photo on phones: 5:4, top radius 30%
arch_cap('snow-cap-1', 220, 110, 30, 15, 1.05, 7, 13, 2.6)       # small half-round windows
arch_cap('snow-cap-2', 220, 110, 26, 18, 0.95, 8, 12, 2.4)

# 4. the same for narrow ledges (the header bar, the street sign, the tiles), where snow lies as
#    one smooth low mound: long gentle swells, hardly any overhang. Ledge line at Y0.
CAP, MID, H, Y0 = 200, 800, 200, 118
W = CAP * 2 + MID
rng = np.random.default_rng(14)
per = lambda a: a[(np.arange(W) - CAP) % MID]
top_h = per(44 + 26 * noise1(MID, 3, 2, rng) + 5 * noise1(MID, 11, 2, rng))
bot_h = per(9 + 14 * noise1(MID, 4, 2, rng) ** 1.5)
x = np.arange(W)
taper = smoothstep(10, 170, x) * smoothstep(10, 170, W - 1 - x)
y = np.mgrid[0:H, 0:W][0].astype(float)
rag = fbm(H, MID, (10, 40), 2, rng)[:, (np.arange(W) - CAP) % MID]
top, bot = Y0 - top_h * taper ** 0.5, Y0 + bot_h * taper ** 0.8
mask = edge_mask(y, top, bot, rag, rag_px=2.2) * (taper > 0.02)
lumps = fbm(H, MID, (3, 9), 3, rng)[:, (np.arange(W) - CAP) % MID] - 0.5
save_rgba(OUT + '/snow-rail.webp', snow(mask, rng, lumps=lumps, radius=34, lump_px=5, shadow=(2, 9, 7.0, 0.26)))
