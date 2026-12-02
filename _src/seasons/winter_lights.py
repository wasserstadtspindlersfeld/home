# Fairy lights for the Christmas weeks: a thin copper wire hanging in shallow swags, with tiny warm
# LEDs along it. Light is easy to believe in where a drawn bulb is not, so each LED is just a hot
# core and the glow it throws, and the wire casts a faint shadow on the wall behind it.
#   lights.webp  the wire, its shadow and every LED, glowing steadily
#   glow.webp    extra glow on about a third of them; the page fades it in and out, slowly
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import *
from PIL import ImageDraw

OUT = sys.argv[1] + '/winter'
rng = np.random.default_rng(7)
W, H, SS = 480, 76, 4                     # one repeat: 240 x 38 on the page, drawn at twice that
SAG, TOP, SPAN = 30, 8, 160               # three swags per repeat

def wire_y(x):
    t = (x % SPAN) / SPAN
    return TOP + SAG * 4 * t * (1 - t) + 2.5 * np.sin(x / W * 2 * np.pi)

# the wire, drawn large and brought down for a clean edge
big = Image.new('L', (W * SS, H * SS), 0)
d = ImageDraw.Draw(big)
xs = np.arange(-4, W + 5, 0.5)
d.line([(x * SS, wire_y(x) * SS) for x in xs], fill=255, width=int(1.6 * SS))
wire = np.asarray(big.resize((W, H), Image.LANCZOS), float) / 255
shadow = ndi.gaussian_filter(np.roll(wire, (5, 1), axis=(0, 1)), 2.2, mode='wrap') * 0.22

# the LEDs: about every 18 px on the page, a little uneven, sitting on the wire
leds = []
x = 6.0
while x < W - 4:
    leds.append((x, wire_y(x) + 1.2))
    x += rng.uniform(32, 40)
y, xg = np.mgrid[0:H, 0:W].astype(float)

def glow_of(points, core, halo):
    acc = np.zeros((H, W))
    for (px, py), k in points:
        for ox in (-W, 0, W):                                    # repeats seamlessly
            r2 = (xg - px - ox) ** 2 + (y - py) ** 2
            acc += k * (core * np.exp(-r2 / (2 * 1.1 ** 2)) + halo * (0.55 * np.exp(-r2 / (2 * 4.5 ** 2)) + 0.25 * np.exp(-r2 / (2 * 13 ** 2))))
    return acc

steady = glow_of([(p, rng.uniform(0.75, 1.0)) for p in leds], 1.0, 0.55)
extra = glow_of([(p, 1.0) for p in leds if rng.random() < 0.36], 0.35, 0.9)

warm = np.array([1.0, 0.74, 0.40])        # 2700 K, as a candle-coloured LED is
hot = np.array([1.0, 0.97, 0.88])

def light(acc):
    """Light as colour and coverage: hot white at the core, warm amber where it spreads."""
    a = np.clip(acc, 0, 1)
    whiten = smoothstep(0.55, 1.4, acc)[..., None]
    return warm * (1 - whiten) + hot * whiten, a

col, a = light(steady)
copper = np.array([0.30, 0.20, 0.13])
wa = np.clip(wire * 0.9, 0, 1)
base_a = wa + shadow * (1 - wa)
base = (copper * wa[..., None] + np.array([0.12, 0.05, 0.03]) * (shadow * (1 - wa))[..., None]) / np.maximum(base_a, 1e-6)[..., None]
out_a = a + base_a * (1 - a)
out = (col * a[..., None] + base * (base_a * (1 - a))[..., None]) / np.maximum(out_a, 1e-6)[..., None]
save_rgba(OUT + '/lights.webp', np.dstack([out, out_a]), quality=90)
col, a = light(extra)
save_rgba(OUT + '/glow.webp', np.dstack([col, a]), quality=88)
