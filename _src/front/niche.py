# The large window of the house front, two tiles wide: the snow globe stands in it (the globe itself is laid over the picture by the page).
# And one tile of bare wall, for the strip of bricks around the door search.
#   python niche.py <low,tall,bare> <day|night> <px per tile> <samples> <threads> [plain]   ->   out/niche-<shape>-[plain-]<light>.png, out/wall-<light>.png
import windows; from windows import *
# rows of bricks, height of the sill, height of the straight part, plate (middle, height, width): for two and for four or six windows side by side
SHAPES = {'low': (46, 1.14, 1.55, (.5, .7, 2.9)), 'tall': (60, 2.1, 1.9, (.98, .95, 3.3))}
def look(): d = 9.0; w = windows; cam = camera((0, -d, w.TH/2), (0, 0, w.TH/2), 50); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.lens = cam.data.sensor_width*(d-.05)/w.TW
def curtain(side, z0, z1, col):  # drawn to the side and tied
    m = mat(col, .85, bump=.15, sheen=.4); bm = bmesh.new(); rows = []; n, k = 60, 44
    for j in range(k+1):
        u = j/k; z = z1+(z0-z1)*u; tie = math.exp(-((u-.62)/.17)**2); wide = (.86-.30*u)*(1-.42*tie)+.12*max(0, u-.7); edge = 2.03
        rows.append([bm.verts.new((side*(edge-wide*i/n), .42+.055*math.sin(i/n*math.pi*9+.6*u)*(1-.45*tie), z)) for i in range(n+1)])
    for a, b in zip(rows, rows[1:]):
        for i in range(n): bm.faces.new((a[i], a[i+1], b[i+1], b[i]))
    o = obj(bm, m, smooth=180); s = o.modifiers.new('s', 'SOLIDIFY'); s.thickness = .02
    z = z1+(z0-z1)*.62; tube([(side*2.0, .33, z+.05), (side*1.78, .28, z-.02), (side*1.56, .33, z+.03)], .028, mat('#c98f2e', .5, sheen=.3))
def scene(shape, night, plain):
    rows, sill, h0, (pz, ph, pw) = SHAPES[shape]; w = windows; w.TW, w.TH, w.W, w.R, w.SILL, w.H0 = 4.8, rows*BH, 3.96, 1.98, sill, h0; S = sill; top = S+h0+1.98
    wall(); z, back = room('#3c7d74', stripe='#37736b', depth=2.2, wain=None)
    # the table: seen a little from above, like the globe that stands on it
    T = box((4.6, 2.05, .08), (0, 1.17, S+.27), mat('#c08a50', .42, bump=.12, coat=.25), .01); T.rotation_euler = (.29, 0, 0)
    for k in range(5): e = box((4.6, .012, .004), (0, .4+k*.4, S+.314+(.4+k*.4-1.17)*.298), mat('#a87440', .6), 0); e.rotation_euler = (.29, 0, 0)
    curtain(-1, S-.05, top, '#ecd9b4'); curtain(1, S-.05, top, '#ecd9b4')
    # beside the globe: a cat asleep, a pot plant
    on = lambda x, y: (x, y, S+.33+(y-1.17)*.298)
    C_ = cat(on(1.5, .42), '#d98a3d', rot=-8, scale=1.12); plant(on(-1.55, .42), .36, '#c8643d', 1.9)
    # the globe is laid over the picture; here it only casts its shadow
    lathe([(1.3,0),(1.42,.12),(1.36,.5),(1.2,.7)], on(0, .95), mat('#5a3020', .5)).visible_camera = False
    arch_ring(1.99, 2.2, .0, .06, mat('#b9a998', .95))  # behind the standing bricks, so that no light comes through between them
    # outside: the sill, the plate, in winter the lights and the snow
    box((4.36, .34, .1), (0, -.1, S-.05), mat('#cfc6b8', .8, bump=.4), .015)
    if not plain:
        snow(4.4, .36, .085, (0, -.1, S-.008), seed=9, droop=.02)
        for k in range(55): a = math.pi*k/54; r = 1.98+.19; ball(.026, (-r*math.cos(a), -.13, S+h0+r*math.sin(a)+.004*math.sin(k*3)), mat('#ffcf7d', .4, emit=26 if night else 7), seg=12)
        tube([(-2.17*math.cos(math.pi*k/54), -.115, S+h0+2.17*math.sin(math.pi*k/54)) for k in range(55)], .006, mat('#24452f', .7))
    box((pw, .05, ph), (0, -.1, pz), mat('#fbf6ea', .3, coat=.6), .03, 4); [cyl(.022, .02, (sx*(pw/2-.08), -.125, pz+sz*(ph/2-.08)), mat('#b9b2a4', .3, metal=1), rot=(math.pi/2,0,0), seg=14) for sx in (-1,1) for sz in (-1,1)]
    if not plain: snow(pw, .13, .065, (0, -.1, pz+ph/2-.005), seed=14)
    e = 175 if night else 95; lamp('AREA', (0, .85, top+.06), e, '#ffc488', 2.2); lamp('AREA', (0, .3, S+h0+.9), 60 if night else 40, '#ffd9ae', 2, rot=(-.9,0,0)); [lamp('AREA', (x, .32, S+.75), 9, '#ffcf98', .7, rot=(-1.0, -x*.45, 0)) for x in (-1.75, 1.75)]
    if night: lamp('AREA', (0, -.75, S-.08), 22, '#ffd9a0', 2.6, rot=(-.55,0,0), sizey=.1); world('#2f4a80', .8); lamp('SUN', (0,0,9), .9, '#9fbcff', .15, rot=(.75,-.45,0))
    else: world('#dfe9f7', .95); lamp('SUN', (0,0,9), 2.3, '#fff0db', .09, rot=(.72,-.62,0))
    look()
def bare(night):  # rows 0 to 9 of the wall without a window
    w = windows; w.inside = lambda x, z, m=0: False; w.H0 = -.4; w.SILL = 60; wall()
    if night: world('#2f4a80', .8); lamp('SUN', (0,0,9), .9, '#9fbcff', .15, rot=(.75,-.45,0))
    else: world('#dfe9f7', .95); lamp('SUN', (0,0,9), 2.3, '#fff0db', .09, rot=(.72,-.62,0))
    look()
names, night, px, spp, thr = sys.argv[1].split(','), sys.argv[2] == 'night', *map(int, sys.argv[3:6]); plain = len(sys.argv) > 6; light = 'night' if night else 'day'
for n in names:
    reset()
    if n == 'bare': bare(night); render(f'out/wall-{light}.png', px, round(px*3.3/2.4), spp, exposure=.3 if night else 0, threads=thr)
    else: scene(n, night, plain); render(f'out/niche-{n}-{"plain-" if plain else ""}{light}.png', px*2, round(px*SHAPES[n][0]*BH/2.4), spp, exposure=.3 if night else 0, threads=thr)
