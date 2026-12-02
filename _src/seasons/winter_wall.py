# The snow that lies on the door finder's brick wall in winter. The wall itself is the site's own
# brick pattern (48 x 14 px bricks, every second course shifted by half a brick); brick_wall() is
# only used here for that grid, so the snow sits exactly in the pattern's joints.
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import *

OUT = sys.argv[1]
rng = np.random.default_rng(7)
rgb, P = brick_wall(rng)

# Winter: snow resting in the bed joints (on the top edge of each brick, where a wall catches it)
# and a dusting blown onto the faces, thicker toward the top of each brick.
W, H, bh, joint, d, v = P['W'], P['H'], P['bh'], P['joint'], P['d'], P['v']

def noise_rows(P, rng):
    # snow settles in stretches, a different stretch in every course
    out = np.zeros((P['H'], P['W']))
    for r in range(P['H'] // P['bh'] + 1):
        line = smoothstep(0.42, 0.6, noise1(P['W'], 7, 2, rng))
        rows = (np.floor((np.arange(P['H']) + P['bh'] / 2) / P['bh']).astype(int) % (P['H'] // P['bh'])) == (r % (P['H'] // P['bh']))
        out[rows] = line
    return out

rng = np.random.default_rng(21)
heap = fbm(H, W, (4, 6), 3, rng)                         # where it has piled up more
ragged = fbm(H, W, (40, 60), 2, rng)
# distance above the top edge of the brick below (the bottom of each bed joint)
above = (bh - joint / 2) - v                            # 0 at the brick's top edge, growing upward
above = np.where(above < -joint, above + bh, above)
run = noise_rows(P, rng)
thick = np.clip((heap - 0.5) * 30, 0, 9) * (0.4 + 1.1 * ragged) * run
mask = smoothstep(0, 1.2, thick - above) * smoothstep(-1.6, -0.2, above)
mask *= smoothstep(0.5, 0.56, heap)
drift = snow(mask, rng, radius=3.2, lump_px=0.6, shadow=(1, 2, 1.6, 0.34), sparkle=0.004)
# the dusting: fine speckle on the brick faces
dust_n = ndi.gaussian_filter(rng.random((H, W)), 0.55, mode='wrap')
dust_n = (dust_n - dust_n.mean()) / dust_n.std()
upper = 1 - smoothstep(2, bh * 0.75, np.where(d > 0, (v - joint / 2), 0))    # more toward the top of a brick
patch = smoothstep(0.38, 0.72, fbm(H, W, (5, 7), 3, rng))
dust_a = np.clip((dust_n - 0.55) * 0.6, 0, 1) * (0.2 + 0.8 * upper) * (0.15 + 0.85 * patch) * P['face']
frost_a = smoothstep(0.5, 0.85, fbm(H, W, (6, 9), 4, rng)) * 0.2 * (0.35 + 0.65 * upper) * P['face']       # a faint rime in places
a2 = np.clip(dust_a * 0.85 + frost_a, 0, 1)
white = np.array([0.95, 0.97, 1.0])
out_a = drift[..., 3] + a2 * (1 - drift[..., 3])
out_rgb = (drift[..., :3] * drift[..., 3:4] + white * (a2 * (1 - drift[..., 3]))[..., None]) / np.maximum(out_a, 1e-6)[..., None]
save_rgba(OUT + '/winter/brick-snow.webp', np.dstack([out_rgb, out_a]), quality=86)
