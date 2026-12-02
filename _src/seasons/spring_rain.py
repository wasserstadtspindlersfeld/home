# Spring: a passing shower. Beads of rain on the glass of the photo, as two pictures that line up:
#   glass-map.webp  how far each drop bends the view through it (red: sideways, green: up and down,
#                   0.5 is straight through). An SVG filter (season-defs.html) moves the photo's
#                   pixels by it, so every drop shows its own small, upside-down picture of the scene.
#   glass.webp      what the drops add on top: the dark band round the edge where light leaves them
#                   sideways, a glint, a little light gathered low inside, and very fine droplets
#                   everywhere except in the tracks bigger drops have left running down.
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import *

OUT = sys.argv[1] + '/spring'
os.makedirs(OUT, exist_ok=True)


class Glass:
    """Beads of water on an upright pane, W x H px. Each pixel remembers the drop it belongs to:
    its radius, and where in the drop it lies (ox, oy from -1 to 1)."""

    def __init__(self, W, H, room=None):
        self.W, self.H = W, H
        self.y, self.x = np.mgrid[0:H, 0:W].astype(float)
        self.room = room
        self.height, self.size = np.zeros((H, W)), np.zeros((H, W))
        self.ox, self.oy, self.rho = np.zeros((H, W)), np.zeros((H, W)), np.full((H, W), 9.0)

    def drop(self, cx, cy, r, sag=0.0, up=None, neck=0.0):
        """A bead at (cx, cy) of radius r. sag makes it heavier below; up stretches its upper half
        and neck narrows it towards the top, for a drop hanging from an edge."""
        if self.room is not None and self.room[int(np.clip(cy, 0, self.H - 1)), int(np.clip(cx, 0, self.W - 1))] < r * 1.4: return
        pad = int(r * 1.6) + 3
        x0, x1 = int(max(0, cx - pad)), int(min(self.W, cx + pad))
        y0, y1 = int(max(0, cy - pad)), int(min(self.H, cy + pad))
        if x1 <= x0 or y1 <= y0: return
        yy, xx = self.y[y0:y1, x0:x1] - cy, self.x[y0:y1, x0:x1] - cx
        # heavier drops sag: below the middle they are a little wider and longer than above
        sy = np.where(yy > 0, 1 + sag, 1 - sag * 0.35 if up is None else up)
        wob = 1 + 0.045 * np.sin(np.arctan2(yy, xx) * 3 + cx) * min(1, r / 8)
        uy = yy / (r * wob * sy)
        ux = xx / (r * wob * (1 + sag * 0.2) * (1 - neck * np.clip(-uy, 0, 1) ** 1.5))
        rr = np.hypot(ux, uy)
        # a cap of a sphere: water meets glass at a fairly steep angle
        cap = np.sqrt(np.clip(1 - rr ** 2, 0, 1)) * r * 0.62
        s = (slice(y0, y1), slice(x0, x1))
        mine = (cap > self.height[s]) | ((rr < 1.08) & (rr < self.rho[s]) & (self.height[s] <= 0))
        self.height[s] = np.where(mine, np.maximum(cap, self.height[s]), self.height[s])
        for a, v in ((self.size, r), (self.ox, ux), (self.oy, uy), (self.rho, rr)):
            a[s] = np.where(mine, v, a[s])

    def bending(self, bend=3.4, most=2.6):
        """The shift (dx, dy) of the view through each pixel. Following the slope of the water
        turns the view over inside a bead, merged beads too; it grows with the drop, so a bead
        shows a patch of the scene two or three times as wide as itself."""
        h = ndi.gaussian_filter(self.height, 0.8)
        gy, gx = np.gradient(h)
        rs = ndi.grey_dilation(self.size, size=3)
        dx, dy = gx * rs * bend, gy * rs * bend
        lim = rs * most + 1e-6
        mag = np.hypot(dx, dy)
        k = np.where(mag > lim, lim / np.maximum(mag, 1e-6), 1.0)
        return dx * k, dy * k

    def shading(self, dark=(0.06, 0.08, 0.1), rim=0.5, glint=0.95, caustic=0.3, fill=0.0):
        """What a bead adds on top of what is seen through it, as straight-alpha RGBA. fill stands in
        for the bent view where there is none (a drop on its own, moving): darker above, lighter
        below, as the scene turned over would be."""
        rho, ox, oy, r = self.rho, self.ox, self.oy, np.maximum(self.size, 1)
        edge = np.clip(1 - rho, 0, 1)
        body = smoothstep(1.06, 0.94, rho)
        # the dark band: wider on small drops (they are nearly all edge), heavier at the top
        band = smoothstep(0.22 + 0.4 * np.clip(r / 14, 0, 1), 0.97, rho) * body
        band *= 0.78 + 0.32 * np.clip(-oy, 0, 1)
        # light gathered low inside, as a lens does
        cau = smoothstep(0.35, 0.75, rho) * smoothstep(1.0, 0.82, rho) * np.clip(oy, 0, 1) ** 1.6
        # the glint: a window of sky reflected, up and to the left
        gl = np.exp(-(((ox + 0.36) / 0.2) ** 2 + ((oy + 0.42) / 0.16) ** 2)) * body
        gl2 = np.exp(-(((ox - 0.3) / 0.16) ** 2 + ((oy - 0.55) / 0.1) ** 2)) * body * 0.35 * np.clip(r / 10 - 0.4, 0, 1)
        inner = body * (1 - band)
        white = np.clip(gl * glint + gl2 + cau * caustic + inner * fill * np.clip(oy + 0.2, 0, 1), 0, 1)
        black = np.clip(band * rim + inner * fill * 0.7 * np.clip(-oy + 0.1, 0, 1), 0, 1) * (1 - white)
        a = np.clip(white + black, 0, 1)
        col = (np.array(dark) * black[..., None] + np.array([1.0, 1.0, 0.985]) * white[..., None]) / np.maximum(a, 1e-6)[..., None]
        return np.dstack([col, a])


def save_map(path, dx, dy, scale, step=1):
    """The bending as a picture: 0.5 is no shift, 0 and 1 are half the filter's scale either way."""
    mp = np.dstack([np.clip(0.5 + dx / scale, 0, 1), np.clip(0.5 + dy / scale, 0, 1), np.full(dx.shape, 0.5)])[::step, ::step]
    Image.fromarray(np.clip(mp * 255 + 0.5, 0, 255).astype(np.uint8), 'RGB').save(path, 'WEBP', lossless=True, quality=100, method=6)
    print(path, os.path.getsize(path), 'bytes')


def pane(name, W, H, arch, seed, scale, grow=1.0):
    """The photo's glass at its shape (an arch on top, arch = its height as a share of the photo).
    grow makes the drops bigger and fewer, for a pane shown smaller."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[0:H, 0:W].astype(float)
    # drops keep off the very edge: they would bend in what is outside the photo
    top = arch * H * (1 - np.sqrt(np.clip(1 - ((x - W / 2) / (W / 2)) ** 2, 0, 1)))
    room = ndi.distance_transform_edt((y >= top + 6) & (x > 6) & (x < W - 6) & (y < H - 6))
    g = Glass(W, H, room)
    k = W * H / 1.6e6                                            # how many, for the size of the pane
    # tracks: where a big drop ran down it swept the fine droplets away and left a few behind
    tracks = np.zeros((H, W))
    for _ in range(int(8 * k + 0.5)):
        ty0 = int(rng.uniform(top.min() + 140, H * 0.5))
        ty1 = int(min(H - 30, ty0 + rng.uniform(200, 480)))
        xs = np.clip(rng.uniform(100, W - 100) + np.cumsum(rng.normal(0, 0.8, ty1 - ty0 + 1)), 20, W - 20)
        wd = rng.uniform(5, 8)
        for j, ty in enumerate(range(ty0, ty1)):
            if room[ty, int(xs[j])] > 10: tracks[ty, int(xs[j] - wd):int(xs[j] + wd)] = 1
        for ty in np.sort(rng.uniform(ty0, ty1, rng.integers(2, 6))):
            g.drop(xs[int(ty - ty0)] + rng.normal(0, 1.2), ty, rng.uniform(2.0, 4.0))
        g.drop(xs[-1], ty1 + 6, rng.uniform(11, 15), sag=0.28)       # the drop at the end of its run
    tracks = ndi.gaussian_filter(tracks, 2.5)
    # drops: a few large and heavy, more middling, many small
    for n, (lo, hi), sag in [(30, (13, 20), 0.24), (190, (6.5, 11), 0.1), (650, (3, 6), 0.02), (1100, (1.6, 2.8), 0)]:
        for _ in range(int(n * k / grow ** 2 + 0.5)):
            g.drop(rng.uniform(0, W), rng.uniform(0, H), rng.uniform(lo, hi) * grow, sag * rng.uniform(0.5, 1.2))
    # very fine droplets, not in the tracks: too small to bend much, but they catch the light
    fine = (rng.random((H, W)) < 0.0035) & (tracks < 0.2) & (room > 4)
    for cy, cx in zip(*np.nonzero(fine)):
        g.drop(cx, cy, rng.uniform(0.9, 1.5))
    dx, dy = g.bending()
    save_map(f'{OUT}/glass-map-{name}.webp', dx, dy, scale, step=2)
    # the glass between the drops is misted with water too fine to see one by one, except where a
    # drop has run down and wiped a clear track
    sh = g.shading(rim=0.36 if grow > 1 else 0.45)
    veil = 0.07 * (1 - np.clip(tracks * 1.4, 0, 1)) * smoothstep(2, 10, room)
    a = sh[..., 3] + veil * (1 - sh[..., 3])
    rgb = (sh[..., :3] * sh[..., 3:] + np.array([0.94, 0.96, 0.97]) * (veil * (1 - sh[..., 3]))[..., None]) / np.maximum(a, 1e-6)[..., None]
    save_rgba(f'{OUT}/glass-{name}.webp', np.dstack([rgb, a]), quality=60, alpha_quality=50)


def sprite(W, H, drops, **look):
    g = Glass(W, H)
    for d in drops: g.drop(*d)
    return g.shading(**look)


if __name__ == '__main__':
    # The filter's scale is 120 at these sizes (season-defs.html brings it to the photo's size).
    pane('wide', 1600, 1000, 0.26, 31, 120.0)    # from 720px: the photo at 16:10, about 800 x 500
    pane('tall', 1000, 800, 0.30, 32, 120.0, 1.35)  # phones: the photo at 5:4, shown smaller

    # a drop running down the glass, on its own: its view is stood in for by fill
    save_rgba(OUT + '/run.webp', sprite(28, 36, [(14, 17, 10.5, 0.42)], rim=0.62, fill=0.28, caustic=0.45), quality=90)
    # a drop hanging from an edge, before it lets go: drawn on a narrow neck
    g = Glass(28, 40)
    g.drop(14, 25, 9.5, 0.1, up=2.4, neck=0.72)
    save_rgba(OUT + '/drip.webp', g.shading(rim=0.6, fill=0.3, caustic=0.5), quality=90)
    # beads on a painted arch (the icons, the door-number plates): no view to bend, only the light
    rng = np.random.default_rng(33)
    g = Glass(120, 136)
    for _ in range(9): g.drop(rng.uniform(10, 110), rng.uniform(14, 126), rng.uniform(4.5, 8.5), 0.12)
    for _ in range(26): g.drop(rng.uniform(6, 114), rng.uniform(8, 130), rng.uniform(1.6, 3.2))
    save_rgba(OUT + '/beads.webp', g.shading(dark=(0.0, 0.0, 0.02), rim=0.32, glint=0.9, caustic=0.4), quality=90)

    # wet brick: the rain darkens the top of a wall in streaks where water runs down it, and the
    # joints, which drink it, most. One repeat is 8 bricks wide; it follows the brick pattern's grid.
    rng = np.random.default_rng(34)
    W, H = 768, 240                                  # 384 x 120 on the page
    y, x = np.mgrid[0:H, 0:W].astype(float)
    reach = 40 + 150 * noise1(W, 10, 3, rng) ** 1.6 + 50 * noise1(W, 48, 2, rng)
    streak = noise1(W, 90, 2, rng)[None, :] * 0.5 + 0.5
    wet = (1 - smoothstep(0.35, 1.0, y / reach[None, :])) * (0.55 + 0.45 * streak)
    wet *= 0.85 + 0.3 * (fbm(H, W, (6, 24), 3, rng) - 0.5)
    joint = ((y % 28) < 2.2) | ((((x + np.where((y // 28) % 2 == 1, 48, 0)) % 96) < 2.2))
    joint = ndi.gaussian_filter(joint.astype(float), 0.5, mode='wrap')
    a = np.clip(wet * (0.34 + 0.26 * joint), 0, 1)
    col = np.dstack([np.full((H, W), 0.16), np.full((H, W), 0.04), np.full((H, W), 0.02)])
    save_rgba(OUT + '/wet.webp', np.dstack([col, a]), quality=82)
