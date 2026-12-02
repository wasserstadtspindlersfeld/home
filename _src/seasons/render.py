# Helpers for rendering the seasons' pictures (assets/img/seasons): noise that repeats seamlessly,
# the grid of the site's brick pattern, and snow shaded as a lit surface. Everything is drawn at
# twice the size it is shown at. Needs Python with numpy, scipy and Pillow.
import sys, os, math
import numpy as np
from scipy import ndimage as ndi
from PIL import Image


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def tnoise(h, w, cy, cx, rng):
    """Smooth noise in about [0, 1] that repeats seamlessly in both directions."""
    g = rng.random((max(1, int(cy)), max(1, int(cx))))
    z = ndi.zoom(g, (h / g.shape[0], w / g.shape[1]), order=3, mode='grid-wrap', grid_mode=True)
    return z[:h, :w]


def fbm(h, w, cells, octaves, rng, pers=0.5):
    acc, amp, tot = np.zeros((h, w)), 1.0, 0.0
    cy, cx = cells
    for _ in range(octaves):
        acc += amp * tnoise(h, w, cy, cx, rng)
        tot += amp; amp *= pers; cy *= 2; cx *= 2
    return acc / tot


def noise1(w, cells, octaves, rng, pers=0.5):
    """1-D periodic noise in about [0, 1]."""
    acc, amp, tot, c = np.zeros(w), 1.0, 0.0, cells
    for _ in range(octaves):
        g = rng.random(max(2, int(c)))
        acc += amp * ndi.zoom(g, w / len(g), order=3, mode='grid-wrap', grid_mode=True)[:w]
        tot += amp; amp *= pers; c *= 2
    return acc / tot


def save_rgba(path, rgba, quality=88, alpha_quality=92):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    im = Image.fromarray(np.clip(rgba * 255 + 0.5, 0, 255).astype(np.uint8), 'RGBA' if rgba.shape[2] == 4 else 'RGB')
    im.save(path, 'WEBP', quality=quality, alpha_quality=alpha_quality, method=6)
    print(path, im.size, os.path.getsize(path), 'bytes')
    return im


# ---------------------------------------------------------------------------------------- brick
def brick_wall(rng, bw=96, bh=28, cols=8, rows=16, joint=3.4):
    """A brick wall as a detail map for hard-light blending: 0.5 leaves the colour underneath as it
    is, darker darkens, lighter lightens. Returns (rgb, parts) where parts holds what a season needs
    to lay something on the wall (how far each pixel is inside a brick, the course grid)."""
    W, H = bw * cols, bh * rows
    y, x = np.mgrid[0:H, 0:W].astype(float)
    xs = x + (fbm(H, W, (rows, cols * 2), 2, rng) - 0.5) * 2.6   # edges are never ruler-straight
    ys = y + (fbm(H, W, (rows * 2, cols), 2, rng) - 0.5) * 2.0
    row = np.floor(ys / bh).astype(int) % rows
    xo = (xs + np.where(row % 2 == 1, bw / 2, 0.0)) % W
    col = np.floor(xo / bw).astype(int) % cols
    u, v = xo % bw, ys % bh
    du, dv = np.minimum(u, bw - u) - joint / 2, np.minimum(v, bh - v) - joint / 2
    r = 2.4
    d = np.where((du < r) & (dv < r), r - np.hypot(np.maximum(r - du, 0), np.maximum(r - dv, 0)), np.minimum(du, dv))
    face = smoothstep(-0.7, 0.7, d)                      # 1 on a brick, 0 in a joint

    idx = row * cols + col
    tone = rng.normal(0, 0.055, rows * cols)
    burnt = rng.random(rows * cols) < 0.09               # the odd darker, harder-fired brick
    tone = np.where(burnt, tone - 0.16, tone)
    pale = rng.random(rows * cols) < 0.07
    tone = np.where(pale, tone + 0.09, tone)
    hue = rng.normal(0, 1, rows * cols)

    rough = (fbm(H, W, (rows * 5, cols * 14), 3, rng) - 0.5)
    fine = ndi.gaussian_filter(rng.normal(0, 1, (H, W)), 0.7, mode='wrap')
    pits = ndi.gaussian_filter((rng.random((H, W)) < 0.0011).astype(float), 0.9, mode='wrap') * 10
    height = face * (smoothstep(0, 3.4, d) * 1.15 + rough * 2.1 + fine * 0.34 - pits * 1.2) + (1 - face) * (-1.5 + fine * 0.35)
    height = ndi.gaussian_filter(height, 0.6, mode='wrap')
    gy, gx = np.gradient(np.pad(height, 1, mode='wrap'))
    gy, gx = gy[1:-1, 1:-1], gx[1:-1, 1:-1]
    L = np.array([-0.5, -0.72, 0.48]); L /= np.linalg.norm(L)
    nz = 1 / np.sqrt(gx * gx + gy * gy + 1)
    ndl = (-gx * L[0] - gy * L[1] + L[2]) * nz
    shade = 1 + 1.0 * (ndl - L[2])

    mottle = 1 + (fbm(H, W, (rows, cols * 2), 4, rng) - 0.5) * 0.24
    stain = 1 - smoothstep(0.62, 0.9, fbm(H, W, (3, 3), 3, rng)) * 0.12   # a few broad darker patches
    specks = 1 - (rng.random((H, W)) < 0.006) * 0.22 + (rng.random((H, W)) < 0.004) * 0.16
    albedo = (1 + tone[idx]) * mottle * stain * specks
    mortar = 0.6 + fine * 0.035 + (fbm(H, W, (rows * 3, cols * 6), 2, rng) - 0.5) * 0.12
    F = shade * (face * albedo + (1 - face) * mortar)
    tint = np.dstack([1 + hue[idx] * 0.02, 1 - hue[idx] * 0.008, 1 - hue[idx] * 0.03])
    rgb = np.clip(0.5 * F[..., None] * (face[..., None] * tint + (1 - face[..., None])), 0.03, 0.97)
    return rgb, dict(d=d, v=v, u=u, row=row, face=face, W=W, H=H, bw=bw, bh=bh, joint=joint)


# ----------------------------------------------------------------------------------------- snow
SNOW_RAMP = [  # how lit a spot is (0 underside in shade .. 1 facing the sky and the light) -> colour
    (0.00, (0.58, 0.64, 0.75)),
    (0.30, (0.76, 0.81, 0.89)),
    (0.55, (0.90, 0.93, 0.975)),
    (0.78, (0.975, 0.985, 1.0)),
    (1.00, (1.0, 1.0, 0.995)),
]


def ramp(v, stops=SNOW_RAMP):
    xs = [s[0] for s in stops]
    return np.dstack([np.interp(v, xs, [s[1][c] for s in stops]) for c in range(3)])


def snow(mask, rng, lumps=None, radius=22.0, lump_px=5.0, light=(-0.4, -0.78, 0.48), wrap_x=False,
         shadow=(2, 8, 6.0, 0.30), sparkle=0.0025):
    """Shades a silhouette (2-D array, 1 inside) as a mass of snow: rounded where it ends, softly
    lumpy, lit from the upper left with blue shade underneath, a fine grain and a few glints.
    shadow = (dx, dy, blur, strength) of the soft shadow it casts on what is behind it.
    Returns RGBA, straight alpha."""
    H, W = mask.shape
    bmode = ('nearest', 'wrap') if wrap_x else 'nearest'
    inside = mask > 0.5
    d = ndi.distance_transform_edt(np.pad(inside, ((0, 0), (W, W)), mode='wrap') if wrap_x else inside)
    if wrap_x: d = d[:, W:2 * W]
    t = np.clip(d / radius, 0, 1)
    h = radius * np.sqrt(np.clip(1 - (1 - t) ** 2, 0, 1))
    if lumps is None: lumps = fbm(H, W, (max(1, H // 40), max(1, W // 46)), 3, rng) - 0.5
    h = h + lumps * 2 * lump_px * smoothstep(0, radius * 0.7, d)
    h = ndi.gaussian_filter(h, 1.3, mode=bmode)
    gy, gx = np.gradient(h)
    nz = 1 / np.sqrt(gx * gx + gy * gy + 1)
    L = np.array(light, float); L /= np.linalg.norm(L)
    ndl = (-gx * L[0] - gy * L[1] + L[2]) * nz
    up = np.clip(0.5 + 0.5 * gy * nz, 0, 1)              # 1 where the surface faces the sky
    v = np.clip(0.62 * np.clip(ndl * 0.85 + 0.15, 0, 1) + 0.38 * up, 0, 1)
    v = v ** 0.85
    col = ramp(v)
    grain = ndi.gaussian_filter(rng.normal(0, 1, (H, W)), 0.6, mode=bmode)
    col *= (1 + grain * 0.022)[..., None]
    glint = (rng.random((H, W)) < sparkle) & (v > 0.5) & inside
    col = np.where(ndi.gaussian_filter(glint.astype(float), 0.55, mode=bmode)[..., None] > 0.06, 1.0, col)
    col = np.clip(col, 0, 1)
    a = np.clip(mask, 0, 1)
    dx, dy, blur, strength = shadow
    sh = ndi.gaussian_filter(np.roll(np.roll(a, dy, axis=0), dx, axis=1), blur, mode=bmode) * strength
    if dy > 0: sh[:dy] *= np.linspace(0, 1, dy)[:, None]   # nothing rolls in from the bottom edge
    sh_col = np.array([0.13, 0.10, 0.13])
    out_a = a + sh * (1 - a)
    rgb = (col * a[..., None] + sh_col * (sh * (1 - a))[..., None]) / np.maximum(out_a, 1e-6)[..., None]
    return np.dstack([rgb, out_a])
