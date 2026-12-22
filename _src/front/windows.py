# The house front, one window per tile. All tiles share the same bricks at their edges, so they fit together in any grid.
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from toys import *
from mathutils import Euler, Quaternion
TW, TH, BW, BH = 2.4, 3.3, .3, .11  # tile, brick (rows: 30)
W, H0 = 1.52, 1.14; R = W/2; SILL = 1.02  # window: width, height of the straight part; radius of the arch; sill above the tile's bottom
def inside(x, z, m=0): return abs(x) < R+m and (SILL-m < z < SILL+H0 or (z >= SILL+H0 and x*x+(z-SILL-H0)**2 < (R+m)**2))
def mortar(m):  # the wall behind the bricks, with the opening left out
    n = 40; r = R+.09; arc = [(-r, SILL-.02)]+[(-r*math.cos(math.pi*k/n), SILL+H0+r*math.sin(math.pi*k/n)) for k in range(n+1)]+[(r, SILL-.02)]
    X, Z = TW*.7, TH*1.2; bm = bmesh.new(); V = lambda x, z: bm.verts.new((x, .03, z)); q = lambda *p: bm.faces.new([V(*c) for c in p])
    q((-X,-.6),(X,-.6),(X,SILL-.02),(-X,SILL-.02)); q((-X,SILL-.02),(-r,SILL-.02),(-r,SILL+H0),(-X,SILL+H0)); q((r,SILL-.02),(X,SILL-.02),(X,SILL+H0),(r,SILL+H0)); q((-X,SILL+H0),(-r,SILL+H0),(-r,Z),(-X,Z)); q((r,SILL+H0),(X,SILL+H0),(X,Z),(r,Z))
    for k in range(n): a, b = arc[k+1], arc[k+2]; q(a, b, (b[0], Z), (a[0], Z))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); obj(bm, m, smooth=None)
def wall():
    rnd = random.Random(4); rows = round(TH/BH); cols = round(TW/BW); reds = ['#a5472f','#b4523a','#984028','#bd6044','#8d3b27','#ad4d35']
    B = [mat(c, .82, bump=.5, bscale=30) for c in reds]; mortar(mat('#b9a998', .95, bump=.6, bscale=50))
    tone = {(r, c): (rnd.randrange(6), rnd.uniform(-.006, .006)) for r in range(30) for c in range(8)}  # the same pattern in every tile, also in the large one of niche.py
    parts = {i: bmesh.new() for i in range(6)}
    for r in range(-2, rows+2):
        for c in range(-2, cols+3):
            x = -TW/2+(c+(.5 if r%2 else 0))*BW; z = (r+.5)*BH; i, dy = tone[(r%30, c%8)]; lo, hi = x-BW/2+.008, x+BW/2-.008
            if any(inside(px, z, .13) for px in (lo, hi, x)):  # cut the brick at the arch
                if all(inside(px, z, .13) for px in (lo, hi)): continue
                n = 24; ok = [lo+(hi-lo)*k/n for k in range(n+1) if not inside(lo+(hi-lo)*k/n, z, .13)]
                if len(ok) < 5: continue
                lo, hi = min(ok), max(ok)
                if any(inside(lo+(hi-lo)*k/6, z, .13) for k in range(7)): continue
            bm = parts[i]; g = bmesh.ops.create_cube(bm, size=1)['verts']; bmesh.ops.scale(bm, vec=(hi-lo, .1, BH-.016), verts=g); bmesh.ops.translate(bm, vec=((lo+hi)/2, dy, z), verts=g)
            bmesh.ops.bevel(bm, geom=list({e for v in g for e in v.link_edges}), offset=.008, segments=2, affect='EDGES')
    for i, bm in parts.items(): obj(bm, B[i], (0,0,0))
    n = round(17*(R+.1)/.86)|1
    for k in range(n):  # the arch: standing bricks
        a = math.pi*(k+.5)/n; o = box((.205, .13, math.pi*(R+.1)/n-.014), (0,0,0), B[(k*5)%6], .01); o.location = ((R+.105)*math.cos(a), -.02, SILL+H0+(R+.105)*math.sin(a)); o.rotation_euler = (0, -a, 0)
    for s in (-1, 1):
        for k in range(round(H0/BH)): box((.12+.09*(k%2), .13, BH-.012), (s*(R+.06+.045*(k%2)), -.015, SILL+(k+.55)*H0/(round(H0/BH)+.2)), B[(k*3+s)%6], .01)
def arch_ring(r0, r1, y0, y1, m, h0=None, sill=None):  # window frame
    h0 = H0 if h0 is None else h0; sill = SILL if sill is None else sill
    pts = lambda r: [(-r, sill)]+[(r*-math.cos(math.pi*k/40), sill+h0+r*math.sin(math.pi*k/40)) for k in range(41)]+[(r, sill)]
    a, b = pts(r0), pts(r1); bm = bmesh.new(); V = [[bm.verts.new((x, y, z)) for x, z in p] for p, y in ((a, y0), (b, y0), (b, y1), (a, y1))]
    for q in range(4):
        for k in range(len(a)-1): bm.faces.new((V[q][k], V[q][k+1], V[(q+1)%4][k+1], V[(q+1)%4][k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); return obj(bm, m)
def room(paper, floor='#a8703f', depth=1.7, stripe=None, wain='#efe6d6'):
    w, z0, z1 = W+.5, SILL-.12, SILL+H0+R+.14; y0, y1 = .2, .2+depth; P = mat(paper, .9)
    box((w, .05, z1-z0), (0, y1, (z0+z1)/2), P, 0); [box((.05, depth, z1-z0), (s*w/2, (y0+y1)/2, (z0+z1)/2), P, 0) for s in (-1,1)]
    box((w, depth, .06), (0, (y0+y1)/2, z0), mat(floor, .55, bump=.2), 0); box((w, depth, .06), (0, (y0+y1)/2, z1), mat('#f3ece0', .9), 0)
    if stripe: [box((.05, .01, z1-z0), (-w/2+.1+k*.19, y1-.03, (z0+z1)/2), mat(stripe, .9), 0) for k in range(int(w/.19)+1)]
    if wain: box((w, .03, .42), (0, y1-.04, z0+.21), mat(wain, .6), .005); box((w, .06, .04), (0, y1-.05, z0+.43), mat(wain, .5), .01)
    arch_ring(R-.075, R+.02, .1, .17, mat('#f5efe2', .45, coat=.2)); arch_ring(R-.01, R+.14, .06, .3, mat('#e9dfce', .8))
    return z0+.03, y1
def outside(night, seed, plate=True, garland=True):
    box((W+.36, .34, .09), (0, -.1, SILL-.05), mat('#cfc6b8', .8, bump=.4), .015); snow(W+.4, .36, .085, (0, -.1, SILL-.012), seed=seed, droop=.02)
    if garland:
        for k in range(23):
            a = math.pi*k/22; r = R+.19; x, z = -r*math.cos(a), SILL+H0+r*math.sin(a); ball(.023, (x, -.13, z+.004*math.sin(k*3)), mat('#ffcf7d', .4, emit=26 if night else 7), seg=12)
        tube([(-(R+.19)*math.cos(math.pi*k/22), -.115, SILL+H0+(R+.19)*math.sin(math.pi*k/22)) for k in range(23)], .006, mat('#24452f', .7))
    if plate:
        box((2.0, .05, .6), (0, -.1, .44), mat('#fbf6ea', .3, coat=.6), .03, 4); snow(2.0, .13, .06, (0, -.1, .735), seed=seed+5)
        [cyl(.02, .02, (sx*.93, -.125, .44+sz*.23), mat('#b9b2a4', .3, metal=1), rot=(math.pi/2,0,0), seg=14) for sx in (-1,1) for sz in (-1,1)]
def light(night, warm=1):
    lamp('AREA', (0, .85, SILL+H0+R+.08), 44*warm if night else 26*warm, '#ffc488', .9); lamp('AREA', (0, .35, SILL+H0+.45), 7*warm, '#ffd9ae', .7, rot=(-.9,0,0))
    if night: lamp('AREA', (0, -.75, .98), 13, '#ffd9a0', 1.5, rot=(-.55,0,0), sizey=.1); world('#2f4a80', .8); lamp('SUN', (0,0,9), .9, '#9fbcff', .15, rot=(.75,-.45,0))
    else: world('#dfe9f7', .95); lamp('SUN', (0,0,9), 2.3, '#fff0db', .09, rot=(.72,-.62,0))
def table(z, y=.95, w=1.0, d=.5, h=.46, m='#c98d53'):
    box((w, d, .05), (0, y, z+h), mat(m, .45, bump=.1), .02); [box((.05,.05,h), (sx*(w/2-.07), y+sy*(d/2-.07), z+h/2), mat(m, .5), .01) for sx in (-1,1) for sy in (-1,1)]; return z+h+.025
def plant(loc, h=.4, pot='#c8643d', s=1, parent=None):
    g = group(loc, scale=s, parent=parent); lathe([(.07,0),(.09,.13),(.1,.135),(.1,.16),(.085,.16)], (0,0,0), mat(pot,.7), parent=g); random.seed(int(h*100))
    for k in range(13): a = k*2.4; r = .05+.012*k; tube([(0,0,.14),(r*.6*math.cos(a), r*.6*math.sin(a), .14+h*.6*(1-k*.03)),(r*1.3*math.cos(a), r*1.3*math.sin(a), .14+h*(1-k*.045))], .006, mat('#3f7a48',.6), parent=g); ball(.05, (r*1.4*math.cos(a), r*1.4*math.sin(a), .15+h*(1-k*.045)), mat(['#4d8f55','#3f7d49','#62a565'][k%3], .55), scale=(.8,.8,1.1), seg=14, parent=g)
def picture(loc, w, h, col, y): box((w, .03, h), (loc[0], y, loc[1]), mat('#7a4d2c', .5), .008); box((w-.07, .035, h-.07), (loc[0], y-.006, loc[1]), mat(col, .7), 0)
def pendant(x, y, z, col='#f3e3c1', on=True): cyl(.006, .5, (x,y,z), mat('#333333',.5)); lathe([(.17,0),(.15,.05),(.08,.13),(.03,.16)], (x,y,z-.12), mat(col,.5,coat=.3)); ball(.055, (x,y,z-.11), mat('#ffdf9e',.4,emit=22))
def cup(loc, col): lathe([(.035,0),(.05,.01),(.055,.08),(.048,.08),(.044,.02)], loc, mat(col,.35,coat=.4), seg=24); torus(.026, .008, (loc[0]+.066, loc[1], loc[2]+.045), mat(col,.35), rot=(math.pi/2,0,0))
def washer(loc, s=1, col='#fbfbf8', wash=('#C8463D','#4F82C0','#E2BE34')):
    g = group(loc, scale=s); box((.72,.6,.86), (0,0,.43), mat(col,.35,coat=.3), .04, 4, parent=g); box((.66,.02,.12), (0,-.302,.76), mat('#e4e8ea',.4), .01, parent=g); cyl(.045, .04, (.2,-.31,.76), mat('#c3cbd0',.3,metal=.6), parent=g, rot=(math.pi/2,0,0)); box((.17,.02,.05), (-.02,-.314,.76), mat('#6fd6a5',.4,emit=2.5), .005, parent=g); box((.16,.02,.08), (-.23,-.312,.76), mat('#f7f7f2',.4), .008, parent=g)
    drum = []
    torus(.235, .035, (0,-.31,.38), mat('#c9d1d6',.25,metal=.8), rot=(math.pi/2,0,0), parent=g); cyl(.22, .05, (0,-.27,.38), mat('#8fa6b3',.35), rot=(math.pi/2,0,0), parent=g)
    for k in range(9): a = k*.9; o = ball(.075, (.115*math.cos(a), -.33, .36+.1*math.sin(a)-.02), mat(wash[k%3], .85, bump=.6), scale=(1.1,.4,.8), parent=g, rot=(0,a,0), seg=18); drum.append(o)
    o = ball(.215, (0,-.315,.38), mat('#e9f6ff', .04, alpha=.16, coat=1), scale=(1,.35,1), parent=g); RIG[g.name] = {'drum': joint(g, (0,-.33,.34), drum)}; return g
def radiator(loc, w=.8, h=.5, col='#f7f4ee'): [box((.075,.1,h), (loc[0]-w/2+.05+k*.1, loc[1], loc[2]+h/2+.05), mat(col,.35,coat=.3), .03, 4) for k in range(round(w/.1))]; tube([(loc[0]-w/2,loc[1],loc[2]+.12),(loc[0]+w/2,loc[1],loc[2]+.12)], .02, mat(col,.35)); cyl(.035,.09,(loc[0]+w/2+.0,loc[1],loc[2]+h),mat('#ffffff',.3),rot=(0,math.pi/2,0)); box((.09*round(w/.1)+.1,.16,.025),(loc[0],loc[1],loc[2]+h+.065),mat('#e8dcc8',.5),.01)
# ---- movement: every scene is also a film of four seconds (films.py) that starts and ends with the still picture
DEG = math.radians
def go(t, a, b): x = min(1, max(0, (t-a)/(b-a))); return x*x*x*(x*(6*x-15)+10)  # 0 until a, 1 from b on, soft at both ends
def during(t, a, b, c, d): return go(t, a, b)*(1-go(t, c, d))
def shake(t, a, b, n): x = (t-a)/(b-a); return math.sin(math.pi*x)*math.sin(2*math.pi*n*x) if 0 < x < 1 else 0  # n times to and fro
def hops(t, a, d, n=1): x = (t-a)/d; return 4*(x%1)*(1-x%1) if 0 < x < n else 0
def pop(t, a, d=.55): x = (t-a)/d; return 0 if x <= 0 else 1-math.exp(-5.5*x)*math.cos(8.5*x)*(1-go(x, .8, 1.4)*0)  # springs open
def ring(t, a, d=.6): x = (t-a)/d; return 0 if x <= 0 or x > 1.6 else math.exp(-4*x)*math.sin(13*x)*min(1, x*8)*(1-go(x, 1, 1.6))  # a push that dies away
def mix(a, b, k): return tuple(x+(y-x)*k for x, y in zip(a, b))
def blink(t, *at): return max([0]+[during(t, b, b+.06, b+.08, b+.17) for b in at])
def turned(o, x=0, y=0, z=0): o.rotation_mode = 'QUATERNION'; o.rotation_quaternion = Euler((DEG(x), DEG(y), DEG(z))).to_quaternion()
def pose(g, look=(0,0,0), left=None, right=None, eyes=0, up=0, lean=(0,0), turn=0, squash=0):
    """look: (to the right, down, tilted); left, right: (lift, forward) like arms= in neighbour(); all in degrees, seen from the figure's rest"""
    r = RIG[g.name]; loc, rot, sc = r.setdefault('rest', (g.location.copy(), g.rotation_euler.copy(), g.scale.copy()))
    turned(r['head'], look[1], look[2], look[0]); g.location = loc+Vector((0,0,up)); g.rotation_euler = (rot.x+DEG(lean[1]), rot.y+DEG(lean[0]), rot.z+DEG(turn)); g.scale = (sc.x*(1+squash*.5), sc.y*(1+squash*.5), sc.z*(1-squash))
    for e in r['eyes']: e.scale = (1, 1, 1-.9*eyes)
    for (j, x, d), to in zip(r['arms'], (left, right)): j.rotation_quaternion = d.rotation_difference(reach(x, *to)) if to else (1,0,0,0)
def hand(g, side):  # where a hand is now
    C.view_layer.update(); j, x, d = RIG[g.name]['arms'][side]; return j.matrix_world @ (d*.29)
def glow(m, strength): next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED').inputs['Emission Strength'].default_value = strength
def bubble(loc, side, sign):  # a speech bubble; hidden until it is needed
    g = group(loc); W = mat('#fffaf0', .5, emit=.35); box((.34,.05,.27), (0,0,.2), W, .024, 5, parent=g); lathe([(.045,0),(.002,.12)], (side*.07,0,.075), W, parent=g, seg=20, rot=(math.pi,side*.35,0))
    if sign == '?': Q = mat('#2b5fa8', .5); tube([(-.05,-.035,.245),(-.03,-.035,.285),(.015,-.035,.295),(.05,-.035,.262),(.035,-.035,.225),(.004,-.035,.2),(0,-.035,.172)], .0135, Q, parent=g); ball(.017, (0,-.035,.128), Q, parent=g, seg=16)
    else:
        bm = bmesh.new(); n = 48; P = [(.0042*16*math.sin(a)**3, .0046*(13*math.cos(a)-5*math.cos(2*a)-2*math.cos(3*a)-math.cos(4*a))) for a in (2*math.pi*k/n for k in range(n))]
        a, b, c = ([bm.verts.new((x*f, y, z*f)) for x, z in P] for f, y in ((1,.012),(1,-.012),(.72,-.034))); bm.faces.new(a); bm.faces.new(c)
        for u, v in ((a,b),(b,c)): [bm.faces.new((u[k],u[(k+1)%n],v[(k+1)%n],v[k])) for k in range(n)]
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); obj(bm, mat('#d63c4a', .35, coat=.4), (0,-.03,.205), parent=g, smooth=50)
    g.scale = (1e-4,)*3; return g
# ---- the scenes: each gets the floor height and the back wall, and gives back what happens t seconds into its film
def s_broken(z, y):  # a caretaker on a ladder with a lamp that has gone out
    for s in (-1,1): tube([(.28+s*.15,.9,z),(.28+s*.11,1.05,z+1.0)], .022, mat('#d8a35a',.5))
    for k in range(4): box((.27-.02*k,.05,.03), (.28,.93+.036*k,z+.17+k*.21), mat('#d8a35a',.5), .008)
    A=neighbour((.28,.9,z+.62), .95, '#3f6ea5', 0, '#6b4a2f', beard='#8a5a34', arms=((20,20),(150,18)), hat=None, apron='#e2a83b'); G=mat('#ffdf9e',.35,emit=.02); L=joint(None,(.565,.78,z+1.86),[cyl(.006,.3,(.565,.78,z+1.56),mat('#333333',.5)),lathe([(.15,0),(.13,.05),(.05,.13)],(.565,.78,z+1.44),mat('#d9d2c2',.6)),ball(.05,(.565,.78,z+1.455),G)]); shine=lamp('POINT',(.55,.72,z+1.33),0,'#ffc27a',.09)
    B=neighbour((-.38,.62,z), .98, '#2E9A84', 4, '#1b1310', 'bun', arms=((150,10),(35,30)), rot=14); box((.4,.22,.2),(-.02,.42,z+.1),mat('#c0392b',.4,coat=.3),.02); torus(.07,.014,(-.02,.42,z+.23),mat('#333333',.4),rot=(math.pi/2,0,0)); tube([(.05,.36,z+.2),(.13,.33,z+.33)],.018,mat('#e2be34',.4)); tube([(-.12,.4,z+.2),(-.15,.36,z+.36)],.016,mat('#9aa3a8',.3,metal=1)); picture((-.55,z+1.25),.34,.28,'#8fb7a0',y-.05)
    def act(t):  # one more turn, and it shines! Both cheer. Then it goes out again.
        on=max(during(t,1.22,1.25,1.33,1.38)*.6, during(t,1.52,1.6,3.0,3.3)); glow(G,.02+on*26); shine.data.energy=on*16; w=shake(t,.1,1.5,4); up=during(t,.05,.35,1.55,1.8)+during(t,3.05,3.3,3.55,3.95); joy=during(t,1.6,2.0,2.7,3.15); turned(L,0,w*3+ring(t,1.5)*5,0)
        pose(A,(20*up-30*joy,-13*up+12*joy,6*joy*math.sin(t*9)),mix((20,20),(118,30),joy),(150+9*w-6*joy,18+14*w),blink(t,.7,2.5,3.5),up=.0,lean=(1.5*w+2*joy*math.sin(t*9),0))
        pose(B,(16*up+10*joy,-14*up-8*joy,-5*joy*math.sin(t*9)),mix((150,10),(165,6),joy*(.6+.4*math.sin(t*14))),mix((35,30),(152,12),joy),blink(t,.45,2.1,3.4),up=.075*hops(t,1.68,.36,3),squash=-.05*hops(t,1.68,.36,3))
        return on>.001
    return act
def s_bins(z, y):  # sorting the rubbish
    lids=[]
    for k,(c,l) in enumerate((('#3b4a9c','#2d3a80'),('#e2a41f','#c98f16'),('#7a5230','#643f22'))):
        x=-.44+k*.44; bin=lathe([(.13,0),(.15,.03),(.18,.4),(.185,.42),(.17,.42),(.165,.38),(.12,.04),(.01,.035)],(x,.5,z),mat(c,.45,coat=.2)); (k!=1) and lids.append((joint(None,(x,.68,z+.425),[lathe([(.19,0),(.195,.03),(.15,.075),(.02,.09)],(x,.5,z+.42),mat(l,.45,coat=.2))]),bin))
    for k in range(4): a=k*1.7; box((.1,.07,.1),(0+.07*math.cos(a),.5+.06*math.sin(a),z+.44+.03*k),mat(['#f3f0e6','#d94f43','#64a6d8','#f1d56b'][k],.5),.015,rot=(a,.4,a))
    A=neighbour((.27,.98,z), 1.12, '#2E9A84', 2, '#20150f', 'short', arms=((30,55),(148,25)), rot=-6); Y=mat('#f1cf3f',.5); peel=group(); [tube(p,r,Y,parent=peel) for p,r in (([(0,0,.05),(.02,-.03,-.05),(0,-.04,-.15)],.024),([(0,0,.05),(-.06,-.03,-.01),(-.10,-.02,-.10)],.017),([(0,0,.05),(.07,-.03,.0),(.11,-.02,-.08)],.017),([(0,0,.04),(0,.01,.085)],.012))]
    B=neighbour((-.3,.98,z), .8, '#E2BE34', 2, '#20150f', 'bob', arms=((25,60),(25,60)), rot=10); card=group((-.27,.70,z+.42)); box((.24,.03,.2),(0,0,0),mat('#c79a63',.8),.005,rot=(.2,0,.1),parent=card); plant((-.68,1.6,z+.44),.42); picture((.1,z+1.42),.42,.3,'#f0d9a0',y-.05)
    def act(t):  # the peel flies into the brown bin, the cardboard goes into the blue one; then both fetch something new
        back=during(t,.12,.42,.46,.66); throw=during(t,.46,.68,.95,1.35); low=during(t,1.75,2.2,2.75,3.3)
        arm=mix(mix(mix((148,25),(168,-35),back),(100,62),throw),(6,10),low); yes=during(t,1.1,1.35,1.6,1.9); lift=during(t,1.15,1.5,2.0,2.35); duck=during(t,2.45,2.75,2.95,3.2)
        pose(A,(10*during(t,.1,.4,1.1,1.4)-34*during(t,1.3,1.6,2.3,2.7),10*during(t,.3,.6,1.2,1.5)+8*during(t,1.3,1.6,2.3,2.7),4*yes),mix((30,55),(95,40),yes),arm,blink(t,1.32,2.6,3.6),up=.035*hops(t,1.22,.3),lean=(-3*back+4*throw,0))
        pose(B,(12*during(t,.35,.6,1.0,1.25)-16*lift,-8*during(t,.35,.6,1.0,1.25)+4*lift,0),*(mix((25,60),(58,98),lift),)*2,blink(t,.3,2.35,3.5),up=.05*hops(t,.98,.3)-.38*duck+.03*ring(t,3.15),turn=-14*lift)
        for (j,b),(o,c) in zip(lids,((1.3,2.12),(.32,1.12))): turned(j,-(108*during(t,o,o+.26,c,c+.2)+16*hops(t,c+.2,.16)*(t>c)))
        lids[1][1].scale=(1+.05*ring(t,1.12),)*2+(1-.07*ring(t,1.12),); lids[0][1].scale=(1+.04*ring(t,1.98),)*2+(1-.06*ring(t,1.98),)
        P0=Vector((0,0,.06)); at=hand(A,1)+Vector((0,-.02,.06)); f=(t-.62)/.5
        if f>0 and t<2.0:
            if 'from' not in peel: act(.619); return act(t)
            q=Vector(peel['from']); f=min(f,1); to=Vector((.44,.5,z+.12)); at=q.lerp(to,f)+Vector((0,0,.42*4*f*(1-f)*.75)); turned(peel,-200*f,0,140*f)
        else: turned(peel); peel['from']=at[:]
        peel.location=at; peel.scale=(1 if t<1.13 or t>2.35 else 1e-4,)*3
        u=go(t,1.25,1.7); d=go(t,1.75,1.98)**1.5; card.location=Vector((-.27,.70,z+.42)).lerp(Vector((-.44,.5,z+.70)),u)+Vector((0,0,-.52*d)); turned(card,-20*u,0,18*u)
        if t>2.1: card.location=(-.27,.70,z+.42-.5*duck*(t<3.4)+(.024*ring(t,3.15) if t>3.1 else 0)); turned(card); card.scale=(1 if t>2.8 else 1e-4,)*3
        else: card.scale=(1,)*3
    return act
def s_money(z, y):  # a radiator with a cat, a piggy bank
    radiator((-.32,1.52,z),.78,.52); K=cat((-.32,1.44,z+.59),'#55535a',rot=0,scale=1.05); t=table(z,.68,.95,.42,.42)
    P=mat('#f09aa8',.35,coat=.6); g=group((.0,.66,t),math.radians(-28),1.15); ball(.15,(0,0,.17),P,scale=(1.25,1,1),parent=g); cyl(.052,.05,(-.17,0,.18),P,rot=(0,-math.pi/2,0),parent=g); [cyl(.035,.07,(sx*.09,sy*.07,0),P,parent=g) for sx in(-1,1) for sy in(-1,1)]; [lathe([(.04,0),(.02,.04),(.002,.06)],(-.1,s*.07,.3),P,parent=g,seg=12) for s in(-1,1)]; [ball(.013,(-.155,s*.055,.215),mat('#2a1a18',.2),parent=g,seg=10) for s in(-1,1)]; [ball(.009,(-.222,s*.018,.18),mat('#b65b6b',.5),parent=g,seg=8) for s in(-1,1)]
    G=mat('#eeb82f',.32,metal=.45,coat=.5); pile=[cyl(.045,.014,(.32+.012*math.sin(k*2),.6,t+k*.015),G,.003) for k in range(6)]; [cyl(.045,.014,(.42,.68,t+k*.015),G,.003) for k in range(3)]
    def coin(at): e=group(at); cyl(.05,.014,(0,.007,0),G,.003,rot=(math.pi/2,0,0),parent=e); return e
    c0=coin((0,.655,t+.42)); c1=coin((0,.655,t+.42)); c1.scale=(1e-4,)*3; top=t; W=neighbour((.46,1.12,z), 1.13, '#8E4FA0', 3, '#e8e3da', 'bun', glasses=True, scarf='#E8892B', arms=((20,40),(20,45)), rot=-12); pendant(.1,1.0,z+1.72)
    def act(t):  # clink! The piggy bank is pleased, the cat has heard something, and the next coin comes from the pile
        f=min(1,max(0,(t-.3)/.26)); c0.location.z=top+.42-.30*f*f+.03*during(t,.1,.25,.26,.4)*(t<.3); c0.rotation_euler=(0,0,.3); c0.scale=(1 if t<.57 else 1e-4,)*3
        q=ring(t,.52); h=hops(t,.86,.32,3); g.location.z=top+.05*h; g.scale=(1.15*(1+.12*q),)*2+(1.15*(1-.17*q+.04*h),); g.rotation_euler=(0,DEG(5*shake(t,.82,1.9,2.5)),math.radians(-28))
        joy=during(t,.62,.85,1.4,1.65); clap=joy*math.sin((t-.6)*21); take=during(t,1.55,1.95,2.5,3.05); u=go(t,2.0,2.55)
        pose(W,(-24*during(t,.15,.45,1.5,1.8)-10*take+14*during(t,1.55,1.8,1.95,2.2),9*during(t,.15,.45,1.5,1.8)+5*take,5*shake(t,.6,1.6,2.5)),mix(mix((20,40),(-8+10*clap,62),joy),mix((-14,72),(-38,92),u),take),mix((20,45),(-8+10*clap,62),joy),blink(t,.56,2.2,3.4),up=.02*hops(t,.7,.3,2))
        j=RIG[K.name]; e=during(t,.6,.8,1.6,2.1); turned(j['head'],-13*e,0,-9*e); turned(j['tail'],0,9*shake(t,1.6,3.4,2),0)
        a=Vector(pile[5].location)+Vector((0,0,.007)); b=Vector((0,.655,top+.42)); c1.location=a.lerp(b,u)+Vector((0,-.05*4*u*(1-u),.34*math.sin(math.pi*u)*.55)); c1.rotation_euler=(DEG(-90*(1-go(u,0,.35))),0,.3+math.pi*2*u+.12*ring(t,2.5)); c1.scale=(1 if t>=2.0 else 1e-4,)*3
        if t>3.9: c1.location=b; c1.rotation_euler=(0,0,.3)
        pile[5].scale=(1 if t<2.0 else max(1e-4,pop(t,3.05)),)*3
    return act
def s_works(z, y):  # a washing machine and a small helper
    M=washer((.24,1.02,z),1.12); basket=joint(None,(.42,.98,z+.97),[box((.3,.24,.16),(.42,.98,z+1.05),mat('#d9b98a',.9,bump=.8),.04)]+[ball(.09,(.36+k*.09,.98,z+1.15),mat(c,.9,bump=.6),scale=(1,1,.6)) for k,c in enumerate(('#C8463D','#f6efe2','#4F82C0'))]); bottle=lathe([(.05,0),(.055,.02),(.055,.14),(.025,.17),(.025,.2)],(.02,.95,z+.97),mat('#4fa3c7',.35,coat=.3))
    B=neighbour((-.46,.62,z), .84, '#D2378F', 1, '#5a321d', 'bob', arms=((70,40),(35,40)), rot=38); picture((-.5,z+1.2),.3,.36,'#e6d3ee',y-.05); at=M.location.copy(); b0=bottle.location.copy(); k0=basket.location.copy()
    def act(t):  # round and round: the machine rattles, and a small head goes round with it
        x=min(1,max(0,(t-.1)/3.0)); turn=1080*(x-math.sin(2*math.pi*x)/2/math.pi); e=during(t,.5,1.0,2.0,2.7); r=math.sin(t*61); q=math.cos(t*53)
        turned(RIG[M.name]['drum'],0,turn); M.location=at+Vector((.0045*e*r,0,.003*e*abs(q))); M.rotation_euler=(0,DEG(.35*e*q),0); bottle.location=b0+Vector((.004*e*q,0,.016*e*abs(math.sin(t*19)))); bottle.rotation_euler=(0,DEG(3.5*e*math.sin(t*38)),0); basket.location=k0+Vector((.004*e*r,0,.006*e*abs(q)))
        a=DEG(turn); w=during(t,.3,.7,2.1,2.6); joy=during(t,2.5,2.9,3.25,3.75)
        pose(B,(9*w*math.sin(a),10*w*(1-math.cos(a))-6*w,7*w*math.sin(a)-6*joy),mix((70,40),(150,18),joy),mix((35,40),(150,18),joy),blink(t,.25,2.62,3.6),up=.07*hops(t,2.68,.33,2),lean=(3*w*math.sin(a),0))
    return act
def s_door(z, y):  # the post is looking for a door
    t=table(z,1.12,1.1,.5,.4); B=mat('#a9492f',.8,bump=.4); S=SNOW(); w=.11; L,D,Hh=.84,.4,.17  # the ring building as a small model on the table
    for (sx,sy,px,py) in ((L,w,0,D/2-w/2),(L,w,0,-D/2+w/2),(w,D,-L/2+w/2,0),(w,D,L/2-w/2,0),(w,.2,-.05,.08)): box((sx,sy,Hh),(px,1.12+py,t+Hh/2),B,.006); box((sx+.015,sy+.015,.035),(px,1.12+py,t+Hh+.012),S,.015)
    panes=[mat('#ffd98f',.5,emit=5+.001*k) for k in range(9)]; [box((.035,.01,.045),(-.36+k*.09,1.12-D/2-.003,t+.1),panes[k],0) for k in range(9)]; roof=t+Hh+.03
    pin=group((.36,.96,roof)); R_=mat('#d63c4a',.3,coat=.5); lathe([(.002,0),(.03,.055),(.062,.115),(.074,.15)],(0,0,0),R_,parent=pin,smooth=180); ball(.0755,(0,0,.163),R_,parent=pin); ball(.032,(0,-.056,.172),mat('#fffaf0',.4,emit=.4),parent=pin,seg=20); pin.scale=(1e-4,)*3
    tree((.18,1.12,t),.34,lights=True); A=neighbour((-.36,.55,z), 1.08, '#E2BE34', 0, '#7a4a25', 'short', hat='#26457D', arms=((25,55),(155,20)), rot=16); box((.3,.24,.22),(.16,.44,z+.11),mat('#c89a62',.85,bump=.3),.012); box((.05,.245,.225),(.16,.44,z+.111),mat('#e8d3a4',.6),.004); parcel=box((.2,.17,.15),(.18,.45,z+.295),mat('#d3a873',.85,bump=.3),.012); pendant(.35,1.1,z+1.72)
    def act(t):  # hello! Which door is it? The windows light up one after the other, then a pin lands on the right one
        for k,m in enumerate(panes): x=t-.35-k*.075; glow(m,5+.001*k+16*(during(x,0,.06,.1,.3)+(during(t,1.32,1.4,2.9,3.2) if k==8 else 0)))
        w=shake(t,.05,1.15,3); f=min(1,max(0,(t-1.0)/.3)); away=go(t,2.95,3.35); see=during(t,.95,1.2,2.9,3.35); joy=during(t,1.42,1.8,2.45,3.0)
        pin.location.z=roof+.75*(1-f*f)+.05*hops(t,1.3,.26)+.018*hops(t,1.56,.18)+.02*math.sin((t-1.9)*7)*during(t,1.8,2.0,2.6,2.9)+.8*away; pin.scale=(max(1e-4,go(t,.98,1.12)*(1-go(t,3.15,3.35))),)*2+(max(1e-4,go(t,.98,1.12)*(1-go(t,3.15,3.35))*(1-.16*ring(t,1.3))),); pin.rotation_euler=(0,0,DEG(200*away))
        pose(A,(34*see,2*see,6*shake(t,.1,1.1,1.5)+5*joy*math.sin(t*10)),mix((25,55),(140,20),joy*.9),mix(mix((155+20*w,20),(100,35),see*(1-joy)),(158,14),joy),blink(t,.2,1.28,2.7,3.6),up=.06*hops(t,1.5,.34,3),lean=(3*w,0))
        parcel.location.z=z+.295+.03*hops(t,1.33,.24)
        return False
    return act
def s_doctor(z, y):  # doctor, and a dog that is feeling better
    t=table(z,.92,.8,.46,.4,'#e9eef0'); F=mat('#8a5a34',.85,bump=.7,bscale=40); g=group((.16,.88,t),math.radians(-14),1.0); lathe([(.12,0),(.145,.05),(.13,.17),(.09,.28)],(0,0,0),F,parent=g,smooth=180); ball(.105,(0,-.03,.36),F,parent=g); ball(.055,(0,-.125,.335),mat('#f1e2cd',.85),scale=(1,1.1,.8),parent=g); ball(.021,(0,-.185,.352),mat('#1d1512',.25),parent=g,seg=14); [ball(.014,(s*.045,-.122,.39),mat('#1d1512',.2),parent=g,seg=12) for s in(-1,1)]; [ball(.05,(s*.1,-.02,.36),mat('#6b4226',.85),scale=(.5,.8,1.5),parent=g,rot=(0,s*-.35,0)) for s in(-1,1)]; torus(.092,.024,(0,-.005,.265),mat('#C8463D',.6),parent=g); FW=mat('#f1e2cd',.85); legs=[[tube([(x*.066,-.08,.17),(x*.075,-.14,.1),(x*.07,-.15,.03)],.034,F,parent=g),ball(.04,(x*.07,-.158,.028),FW,scale=(1,1.15,.7),parent=g,seg=20)] for x in(-1,1)]
    legs[0].append(cyl(.044,.055,(-.075,-.139,.068),mat('#fbfbfb',.8),parent=g,rot=(-.15,0,0))); paw=joint(g,(-.066,-.08,.17),legs[0]); tail=joint(g,(.1,.07,.05),[tube([(.1,.07,.05),(.2,.09,.09),(.235,.08,.19)],.026,F,parent=g)]); skull=joint(g,(0,-.02,.28),[o for o in g.children if o.type=='MESH' and o.location.z>.3]); tongue=ball(.022,(0,-.165,.3),mat('#e8707e',.5),scale=(.9,.5,1.3),parent=g,seg=14); tongue.parent=skull; tongue.matrix_parent_inverse=Matrix.Translation((0,.02,-.28))
    A=neighbour((-.42,.72,z), 1.12, '#fbfaf5', 4, '#1c1411', 'short', glasses=True, arms=((25,35),(62,30)), rot=16); steth=[tube([(-.52,.50,z+.68),(-.48,.46,z+.5),(-.4,.45,z+.5),(-.36,.49,z+.66)],.012,mat('#2d3a40',.4)), cyl(.03,.015,(-.44,.455,z+.44),mat('#aab4ba',.2,metal=1),rot=(math.pi/2,0,0))]; scope=joint(None,(-.42,.72,z),steth); box((.3,.03,.3),(.42,y-.05,z+1.25),mat('#fbfbf8',.5),.02); box((.19,.035,.06),(.42,y-.06,z+1.25),mat('#C8463D',.5),.006); box((.06,.035,.19),(.42,y-.06,z+1.25),mat('#C8463D',.5),.006); plant((.68,1.5,z+.44),.4); d0=g.location.copy()
    def act(t):  # how is the paw? High five!
        ask=during(t,.1,.45,.6,.85); five=during(t,.62,1.12,1.5,2.0); hit=ring(t,1.13); joy=during(t,1.25,1.5,2.7,3.3); up=.055*hops(t,1.62,.3,3)
        j=.018*hops(t,1.6,.3,2); pose(A,(18*during(t,.1,.45,2.7,3.3),8*ask+5*five-3*joy,8*ask+4*joy*math.sin(t*8)),mix((25,35),(75,40),joy),mix((62,30),(103+5*hit,24),five),blink(t,.35,1.7,3.3),up=j,lean=(5*five-1.5*hit,0)); scope.location=(-.42,.72,z+j); turned(scope,0,5*five-1.5*hit,0)
        paw.rotation_quaternion=Vector((0,-.45,-.9)).rotation_difference(Vector((-.93,-.34,.35+.12*hit))) if five>.999 else Quaternion().slerp(Vector((0,-.45,-.9)).rotation_difference(Vector((-.93,-.34,.35+.12*hit))),five)
        turned(tail,0,0,34*math.sin(t*19)*during(t,.55,.9,3.0,3.7)); turned(skull,-6*five-7*joy,-15*ask+9*joy*math.sin(t*8+1),-16*five); tongue.scale=(1,1,max(1e-3,joy)); g.location=d0+Vector((0,0,up)); g.scale=(1+.03*hops(t,1.62,.3,3)*0+.05*ring(t,2.52),)*2+(1-.08*ring(t,2.52),)
    act(0); return act
def s_smart(z, y):  # a little camera, a lamp that switches itself on
    box((1.3,.3,.05),(0,1.35,z+.62),mat('#c98d53',.45,bump=.1),.015); [box((.05,.26,.6),(s*.58,1.35,z+.3),mat('#c98d53',.5),.01) for s in(-1,1)]; g=group((-.12,1.28,z+.645),scale=1.3); cyl(.07,.02,(0,0,0),mat('#fbfbf8',.35),parent=g); cyl(.014,.07,(0,0,.015),mat('#fbfbf8',.35),parent=g); LED=mat('#58e08e',.4,emit=16); eye=joint(g,(0,0,.15),[ball(.085,(0,0,.15),mat('#fbfbf8',.3,coat=.5),parent=g),cyl(.052,.03,(0,-.06,.15),mat('#15191c',.1,coat=1),rot=(math.pi/2,0,0),parent=g),ball(.01,(.045,-.082,.19),LED,parent=g,seg=10)])
    lathe([(.09,0),(.06,.03),(.02,.06),(.02,.26)],(.36,1.33,z+.645),mat('#8E4FA0',.4,coat=.3)); SH=mat('#ffe2a8',.6,emit=3.2); lathe([(.17,0),(.11,.2)],(.36,1.33,z+.86),SH); shine=lamp('POINT',(.36,1.2,z+.9),0,'#ffcf8a',.1); [box((.05+.012*(k%2),.18,.26-.03*(k%3)),(-.55+k*.066,1.38,z+.775-.015*(k%3)),mat(c,.6),.006) for k,c in enumerate(('#C8463D','#E2BE34','#2E9A84','#4F82C0'))]
    A=neighbour((-.3,.6,z), .98, '#26457D', 5, '#2a1a12', 'short', arms=((14,62),(14,62)), rot=10); phone=box((.14,.02,.23),(-.255,.305,z+.45),mat('#15191c',.2,coat=.6),.015,rot=(-.5,0,.15)); K=cat((.38,.45,z),'#5d5a58',rot=-20,scale=1.25,sleep=False); k0=K.location.copy(); p0=phone.location.copy()
    def act(t):  # a tap: the lamp goes out, the cat jumps, the camera looks who it was. Another tap, and all is well
        off=during(t,.98,1.08,2.4,2.52); glow(SH,3.2*(1-off*.985)); tap=during(t,.62,.85,.95,1.15)+during(t,2.08,2.3,2.4,2.6); look=during(t,1.25,1.65,2.75,3.4); led=.5+.5*math.cos(t*2*math.pi); glow(LED,3+13*led); laugh=during(t,1.45,1.7,2.0,2.2)+during(t,2.65,2.85,3.2,3.5)
        turned(eye,8*look,0,-26*during(t,.1,.45,.95,1.25)+42*look)
        pose(A,(16*during(t,1.15,1.45,2.0,2.2)+14*during(t,2.5,2.75,3.3,3.7),12*during(t,.35,.6,.95,1.2)-4*laugh,5*laugh*math.sin(t*13)),(14,62),mix((14,62),(-16,78),tap),blink(t,.3,1.3,2.9),up=.012*laugh*abs(math.sin(t*13)))
        phone.location=p0+Vector((0,0,-.012*(tap>.9)*0))
        j=RIG[K.name]; s=during(t,1.04,1.14,1.35,1.8); h=hops(t,1.05,.36); see=during(t,1.1,1.25,2.6,3.1); K.location=k0+Vector((0,0,.11*h+.02*hops(t,2.52,.24))); K.scale=(1.25*(1-.05*h+.05*ring(t,1.41)),)*2+(1.25*(1+.09*h-.1*ring(t,1.41)),); turned(j['head'],-22*see,6*see,-6*during(t,.1,.45,.9,1.05)+14*see); turned(j['tail'],0,22*shake(t,.1,1.0,1)-26*s+14*shake(t,2.5,3.9,2),0)
        for e in j['eyes']: e.scale=(1+.45*see,)*2+((1+.45*see)*(1-.9*blink(t,.5,2.75,3.5)),)
        return off>.001
    return act
def s_ask(z, y):  # two neighbours over coffee and cake
    t=table(z,.86,.62,.46,.42); A=neighbour((-.5,.88,z), 1.1, '#4F82C0', 1, '#c9c2b6', 'short', beard='#ded8cc', arms=((55,45),(20,30)), rot=52); B=neighbour((.5,.88,z), 1.06, '#E8892B', 4, '#17100d', 'bun', arms=((20,40),(130,30)), rot=-46); cup((-.17,.74,t),'#C8463D'); cup((.12,.73,t),'#2E9A84'); cyl(.14,.012,(0,.92,t),mat('#fbf7ee',.3,coat=.4)); cyl(.1,.07,(0,.92,t+.012),mat('#8a5230',.7,bump=.5)); lathe([(.103,0),(.1,.02),(.05,.03)],(0,.92,t+.08),mat('#fbf3e4',.5)); [ball(.018,(.065*math.cos(a),.92+.065*math.sin(a),t+.115),mat('#c0252f',.3,coat=.6),seg=12) for a in (0,1.05,2.1,3.14,4.2,5.2)]; pendant(0,.95,z+1.72,'#C8463D'); picture((-.5,z+1.32),.3,.24,'#bcd6e6',y-.05); picture((.5,z+1.36),.26,.32,'#f0d9a0',y-.05); Q=bubble((-.36,.70,z+1.06),-1,'?'); H=bubble((.36,.70,z+1.06),1,'heart')
    def act(t):  # one asks, one knows
        a=during(t,.12,.4,1.5,1.8); b=during(t,1.75,2.0,3.1,3.5); talk=a*abs(math.sin(t*11)); say=b*abs(math.sin(t*10)); s=pop(t,.3)*(1-go(t,1.62,1.84)); r=pop(t,1.95)*(1-go(t,3.35,3.58))
        for o,k,ph in ((Q,s,0),(H,r,1)): o.scale=(max(1e-4,k),)*3; o.rotation_euler=(0,DEG(4*math.sin(t*5+ph)*min(1,k)),0)
        beat=1+.12*r*max(0,math.sin((t-2.0)*12)); H.scale=(max(1e-4,r*beat),)*3
        pose(A,(6*a-4*b,7*talk+5*b*abs(math.sin(t*9)),-7*a+3*b),mix((55,45),(118,48+16*math.sin(t*9)),a),mix((20,30),(48,62),a),blink(t,.25,1.9,3.2),lean=(2*a,0),up=.012*talk)
        pose(B,(-3*a,6*during(t,.7,.9,1.0,1.2)+6*say,8*a-6*b),mix((20,40),(70,55),b),mix((130,30),(152+17*math.sin((t-1.75)*11),16),b),blink(t,.9,2.4,3.7),up=.045*hops(t,1.85,.32,2)+.01*say)
    return act
SC = {'broken':(s_broken,'#eab0a2',None),'bins':(s_bins,'#f0cf62',None),'money':(s_money,'#f4b777',None),'works':(s_works,'#b583c4','#a873b9'),'door':(s_door,'#7ca6d8',None),'doctor':(s_doctor,'#63bba7',None),'smart':(s_smart,'#e67db5',None),'ask':(s_ask,'#9db9dc','#8dabd2')}
if __name__ == '__main__':
    names, night, px, spp, thr = sys.argv[1].split(','), sys.argv[2] == 'night', int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
    plain = len(sys.argv) > 6  # without snow and lights: what stands on the sill then comes from street.py
    if plain: snow = lambda *a, **k: None
    for n in names:
        reset(); f, paper, stripe = SC[n]; wall(); z, y = room(paper, stripe=stripe); f(z, y); outside(night, len(n)*3+ord(n[0]), garland=not plain); light(night)
        d = 9.0; cam = camera((0, -d, TH/2), (0, 0, TH/2), 50); cam.data.sensor_fit = 'HORIZONTAL'; cam.data.lens = cam.data.sensor_width*(d-.05)/TW
        render(f'out/win-{n}-{"plain-" if plain else ""}{"night" if night else "day"}.png', px, round(px*TH/TW), spp, exposure=.3 if night else 0, threads=thr)
