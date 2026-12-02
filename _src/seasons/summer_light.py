# Summer: light. Two pictures that repeat seamlessly in both directions, both worked out the way the
# light itself makes them rather than drawn:
#   water.webp   sunlight thrown up off the Spree onto a wall: the surface of the river is a field
#                of small waves, every ray of sun is bent by the slope where it lands, and where
#                many end up together the light gathers into the bright, wandering net of caustics.
#   leaves.webp  the shade of a tree's leaves overhead. Each gap between leaves works like a pinhole
#                camera, so the flecks of sun are small round pictures of the sun's disc (a little
#                long, as the sun is high and the surface upright) rather than the shapes of the gaps.
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import *

OUT = sys.argv[1] + '/summer'
os.makedirs(OUT, exist_ok=True)


def caustics(N, rng, depth=34.0, rays=4):
    """The light under (or thrown off) a rippled surface, N x N, repeating."""
    # the waves: a choppy surface that repeats over the tile
    h = (fbm(N, N, (5, 5), 4, rng) - 0.5) * 3.2
    h *= N / 90
    gy, gx = np.gradient(ndi.gaussian_filter(h, 1.5, mode='wrap'))
    # every ray lands where the slope sends it; count them
    acc = np.zeros((N, N))
    for oy in range(rays):
        for ox in range(rays):
            py = (np.arange(N)[:, None] + (oy + 0.5) / rays) + gy * depth
            px = (np.arange(N)[None, :] + (ox + 0.5) / rays) + gx * depth
            np.add.at(acc, ((py.astype(int)) % N, (px.astype(int)) % N), 1.0)
    acc = ndi.gaussian_filter(acc / rays ** 2, 1.3, mode='wrap')
    return acc


def dapple(N, rng, leaves=5500, sun=(8.5, 12.5)):
    """Sun through leaves on an upright surface, N x N, repeating: 1 is full sun, 0 full shade."""
    P = 16                                       # a leaf's reach, for drawing it in a small window
    y, x = np.mgrid[-P:P + 1, -P:P + 1].astype(float)
    canopy = np.zeros((N + 2 * P, N + 2 * P))
    # leaves are small ovals at every angle; where clumps thin out, sun gets through
    density = fbm(N, N, (4, 4), 3, rng)
    for _ in range(leaves):
        cx, cy = rng.uniform(0, N, 2)
        if rng.random() > 0.45 + 0.9 * density[int(cy), int(cx)]: continue
        a, b, t = rng.uniform(7, 15), rng.uniform(3.5, 7), rng.uniform(0, np.pi)
        fx, fy = cx - int(cx), cy - int(cy)
        u, v = (x - fx) * np.cos(t) + (y - fy) * np.sin(t), -(x - fx) * np.sin(t) + (y - fy) * np.cos(t)
        win = canopy[int(cy):int(cy) + 2 * P + 1, int(cx):int(cx) + 2 * P + 1]
        np.maximum(win, ((u / a) ** 2 + (v / b) ** 2 < 1).astype(float), out=win)
    # fold the margins back over, so the tile repeats
    canopy[P:2 * P, :] = np.maximum(canopy[P:2 * P, :], canopy[N + P:, :])
    canopy[N:N + P, :] = np.maximum(canopy[N:N + P, :], canopy[:P, :])
    canopy[:, P:2 * P] = np.maximum(canopy[:, P:2 * P], canopy[:, N + P:])
    canopy[:, N:N + P] = np.maximum(canopy[:, N:N + P], canopy[:, :P])
    gaps = 1 - canopy[P:N + P, P:N + P]
    # each gap throws a picture of the sun: the gaps, spread by the sun's disc
    ry, rx = sun[1], sun[0]
    ky, kx = np.mgrid[-N // 2:N // 2, -N // 2:N // 2]
    disc = ((kx / rx) ** 2 + (ky / ry) ** 2 <= 1).astype(float)
    disc = ndi.gaussian_filter(disc, 1.2)
    disc /= disc.sum()
    light = np.real(np.fft.ifft2(np.fft.fft2(gaps) * np.fft.fft2(np.fft.ifftshift(disc))))
    return np.clip(light / max(np.percentile(light, 99.7), 1e-6), 0, 1)


if __name__ == '__main__':
    rng = np.random.default_rng(41)
    N = 512                                       # shown at 256 x 256 (water stretched wider)
    c = caustics(N, rng)
    c = np.clip((c - 0.55) / 1.6, 0, 1) ** 1.25   # the net of light, not the even glow under it
    c = ndi.gaussian_filter(c, 1.6, mode='wrap')  # thrown some way, it arrives a little soft
    warm = np.array([1.0, 0.93, 0.78])
    save_rgba(OUT + '/water.webp', np.dstack([np.broadcast_to(warm, (N, N, 3)), c]), quality=80, alpha_quality=70)

    d = dapple(N, rng)
    # the edge of the tree: part of every tile stands in open sun
    edge = smoothstep(0.42, 0.62, fbm(N, N, (2, 2), 2, rng))
    shade = (1 - smoothstep(0.08, 0.75, d)) * (1 - edge)
    green = np.array([0.10, 0.13, 0.07])          # shade under leaves is a little green
    save_rgba(OUT + '/leaves.webp', np.dstack([np.broadcast_to(green, (N, N, 3)), shade]), quality=80, alpha_quality=70)
