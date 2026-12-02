# Autumn: a low sun. Three pictures:
#   branches.webp      the shadow a tree's branches throw across a wall when the sun is low: a limb
#                      comes in from the side and splits into twigs with a few last leaves on them,
#                      stretched long and slanting by the low light. Even the thick wood has a soft
#                      edge (the sun is a disc, not a point), and the fine twigs further off are
#                      softer still.
#   branches-far.webp  a second tree further from the wall: its shadow is fainter and much softer.
#                      It sways on its own behind the first, which gives the shade its depth.
#   mist.webp          morning mist over the river, a band of it that repeats sideways.
# Shadows and mist have no surface of their own to look at, so they can be rendered convincingly
# where a leaf, drawn as an object, could not.
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from render import *
from PIL import ImageDraw

OUT = sys.argv[1] + '/autumn'
os.makedirs(OUT, exist_ok=True)

# ---- the branches' shadow, drawn large and brought down, at the size it is shown (it is soft).
# The page lays it so that the limb comes in from beyond the right edge of a wall and only its
# twigs reach across; the place where the limb enters is what it swings from in the wind.
W, H, SS = 1100, 760, 3

def tree(seed, limbs, wood_blur, twig_blur, strength):
    """The shadow of one tree: limbs as (x, y, angle, length, width, depth), how soft the shadow of
    the thick wood and of the twigs is (px), and how dark it is at most."""
    rnd = random.Random(seed)
    wood = Image.new('L', (W * SS, H * SS), 0)    # thick wood
    twig = Image.new('L', (W * SS, H * SS), 0)    # twigs and the last leaves
    dw, dt = ImageDraw.Draw(wood), ImageDraw.Draw(twig)

    def limb(x, y, ang, length, width, depth):
        pts, n = [(x, y)], max(4, int(length / 14))
        for _ in range(n):
            ang += rnd.gauss(0, 0.09)
            x += math.cos(ang) * length / n; y += math.sin(ang) * length / n
            pts.append((x, y))
        d = dw if width > 3.5 else dt
        for (x0, y0), (x1, y1), k in zip(pts, pts[1:], range(n)):
            w = width * (1 - 0.35 * k / n)
            d.line([(x0 * SS, y0 * SS), (x1 * SS, y1 * SS)], fill=255, width=max(1, int(w * SS)))
            d.ellipse([(x1 - w / 2) * SS, (y1 - w / 2) * SS, (x1 + w / 2) * SS, (y1 + w / 2) * SS], fill=255)
        if depth == 0 or width < 1.1:
            # a few last leaves hang on at the ends
            for _ in range(1 if rnd.random() < 0.35 else 0):
                lx, ly = x + rnd.gauss(0, 6), y + rnd.gauss(4, 5)
                a, b, t = rnd.uniform(5, 9), rnd.uniform(3, 5), rnd.uniform(0, math.pi)
                poly = [(lx + a * math.cos(s) * math.cos(t) - b * math.sin(s) * math.sin(t), ly + a * math.cos(s) * math.sin(t) + b * math.sin(s) * math.cos(t)) for s in np.linspace(0, 2 * math.pi, 14)]
                dt.polygon([(px * SS, py * SS) for px, py in poly], fill=255)
            return
        for k in range(rnd.randint(2, 3)):
            t = rnd.uniform(0.35, 1.0)
            bx, by = pts[int(t * n)]
            limb(bx, by, ang + rnd.choice((-1, 1)) * rnd.uniform(0.3, 0.75), length * rnd.uniform(0.5, 0.72), width * rnd.uniform(0.55, 0.7), depth - 1)
        limb(x, y, ang + rnd.gauss(0, 0.15), length * 0.6, width * 0.66, depth - 1)

    for l in limbs:
        limb(*l)

    def soft(im, r):
        a = np.asarray(im.resize((W, H), Image.LANCZOS), float) / 255
        return ndi.gaussian_filter(a, r)
    # light passes round the thin twigs, so their shadow is paler as well as softer
    shadow = np.clip(np.maximum(soft(wood, wood_blur), soft(twig, twig_blur) * 0.8), 0, 1) * strength
    # the low sun lays it down long and slanting
    im = Image.fromarray((shadow * 255).astype(np.uint8))
    im = im.transform((W, H), Image.AFFINE, (0.82, 0.36, 0, 0, 1.0, 0), resample=Image.BICUBIC)
    shadow = np.asarray(im, float) / 255
    # it fades out before the picture ends, where the tree's shadow is lost in the shade of others
    yy, xx = np.mgrid[0:H, 0:W]
    return shadow * smoothstep(0, 220, xx) * smoothstep(H, H - 200, yy)

col = np.dstack([np.full((H, W), 0.22), np.full((H, W), 0.12), np.full((H, W), 0.07)])   # warm, as shade in low sun is
near = tree(52, [(W + 40, 70, math.pi * 0.93, 520, 22, 6),        # from the right, reaching left and a little down
                 (W + 30, 330, math.pi * 1.04, 380, 12, 5)], 2.8, 4.6, 1.0)
# the shade is all soft gradients, which band if its alpha is squeezed: keep that exact
save_rgba(OUT + '/branches.webp', np.dstack([col, near]), quality=80, alpha_quality=100)
far = tree(61, [(W + 60, 120, math.pi * 0.96, 600, 18, 6),
                (W + 40, 450, math.pi * 1.06, 440, 11, 5)], 7.5, 9.0, 0.7)
# so soft that half the size holds all there is in it
save_rgba(OUT + '/branches-far.webp', ndi.zoom(np.dstack([col, far]), (0.5, 0.5, 1), order=1), quality=78, alpha_quality=100)

# ---- mist: soft banks of it, long and low, repeating sideways
rng = np.random.default_rng(53)
W, H = 1200, 300
m = fbm(H, W, (3, 9), 5, rng, pers=0.55)
m = smoothstep(0.38, 0.78, m) * (0.55 + 0.45 * fbm(H, W, (2, 5), 2, rng))
y = np.linspace(0, 1, H)[:, None]
m *= smoothstep(0.0, 0.35, y) * smoothstep(1.0, 0.6, y)          # a band, thinning at its edges
save_rgba(OUT + '/mist.webp', np.dstack([np.full((H, W), 0.97), np.full((H, W), 0.95), np.full((H, W), 0.92), m]), quality=78, alpha_quality=70)
