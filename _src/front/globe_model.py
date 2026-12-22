# The building in the snow globe as a light 3D model that the browser draws live, with its light worked out here ahead of time.
#   python globe_model.py shape <folder>                        (the shape, half a minute)
#   python globe_model.py bake <day|night> <folder> <threads>   (its light; both can run side by side)
#   python globe_model.py pack <folder> <assets/img/globe>      (writes model.bin, light-day.bin and light-night.bin)
# The shape is the one of globe.py, with fewer triangles in the small things and more in walls and ground, where light and shade fall.
# Every corner of the model gets the light that reaches it from the sky, the windows, the lamps and the snow around it.
# The sun itself is not in it: _src/site/globe.js lets it shine, so the shadows wander when the globe is turned.
import sys, os, math, struct
import numpy as np
STEPS, FLOOR = 11, 8  # light is kept as a power of two: from 2**-8 to 2**3, in 255 steps
SPAN = 2.8            # the model reaches from -2.8 to 2.8 across and from -0.6 to 5 up
def shape(out):
    import globe; from globe import bpy, C, Vector, reset, scene; from mathutils.bvhtree import BVHTree
    solid = []; plain = globe.box
    def box(size, loc, m, *a, **k): o = plain(size, loc, m, 0); solid.append(o); return o
    globe.box = box; reset(); scene(False); C.view_layer.update()
    sheets = {id(o) for o in solid}; ground = max((o for o in C.scene.objects if o.type == 'MESH'), key=lambda o: (o.dimensions.x > 5, len(o.data.vertices)))
    P, T, M, K = [], [], [], []  # corners, triangles, their material, how sharp an edge has to be to stay an edge
    mats = {}; dg = C.evaluated_depsgraph_get(); parts = [o for o in C.scene.objects if o.type in ('MESH', 'CURVE')]
    walls = np.array([[f(c) for f in (lambda c: c[0], lambda c: c[1])] for o in solid for c in (o.matrix_world @ Vector(b) for b in o.bound_box)]).reshape(-1, 8, 2)
    lo, hi = walls.min(1), walls.max(1)
    def near(x, y): dx = np.maximum(np.maximum(lo[:, 0]-x, x-hi[:, 0]), 0); dy = np.maximum(np.maximum(lo[:, 1]-y, y-hi[:, 1]), 0); return float(np.hypot(dx, dy).min())
    def split(pts, tris, limit):  # halve every edge that is longer than allowed where it lies
        pts = [tuple(p) for p in pts]; mid = {}; todo = list(tris); done = []
        while todo:
            t = todo.pop(); best = None
            for k in range(3):
                a, b = t[k], t[(k+1) % 3]; e = (min(a, b), max(a, b)); d = math.dist(pts[a], pts[b])
                if (best is None or d > best[0]) and d > limit([(x+y)/2 for x, y in zip(pts[a], pts[b])]): best = (d, k, e)
            if best is None: done.append(t); continue
            _, k, e = best
            if e not in mid: mid[e] = len(pts); pts.append(tuple((x+y)/2 for x, y in zip(pts[e[0]], pts[e[1]])))
            a, b, c = t[k], t[(k+1) % 3], t[(k+2) % 3]; todo += [(a, mid[e], c), (mid[e], b, c)]
        return pts, done
    fewer = []  # small things need fewer triangles
    for o in parts:
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); W = o.matrix_world.copy(); size = max((W @ Vector(b) - W @ Vector(o.bound_box[0])).length for b in o.bound_box); n = sum(len(f.vertices)-2 for f in me.polygons); want = 30+900*size*size
        q = bpy.data.objects.new('q', me); fewer.append((o, q, W))
        if o.type == 'CURVE' and n == 204: d = q.modifiers.new('d', 'DECIMATE'); d.decimate_type = 'DISSOLVE'; d.angle_limit = .1  # the straight strips of light on the roofs
        elif not (id(o) in sheets or o is ground or n < 50 or size > 2 or want >= n): d = q.modifiers.new('d', 'DECIMATE'); d.ratio = want/n; d.use_collapse_triangulate = True
    layer = bpy.data.scenes.new('fewer'); [layer.collection.objects.link(q) for _, q, _ in fewer]; view = layer.view_layers[0]; view.update(); dg = view.depsgraph
    for o, q, W in fewer:
        me = bpy.data.meshes.new_from_object(q.evaluated_get(dg)); me.calc_loop_triangles(); m = o.data.materials[0]
        pts = [W @ v.co for v in me.vertices]; tris = [tuple(t.vertices) for t in me.loop_triangles]; flip = W.determinant() < 0
        if id(o) in sheets: pts, tris = split(pts, tris, lambda c, far=.1 if m.name in ('0', '1') else .2: far)
        if o is ground: pts, tris = split(pts, tris, lambda c: .07 if (d := near(c[0], c[1])) < .08 else .15 if d < .4 else .35)
        base = len(P); P += [tuple(p) for p in pts]; mats.setdefault(m.name, len(mats))
        T += [(a+base, b+base, c+base)[::-1 if flip else 1] for a, b, c in tris]; M += [mats[m.name]]*len(tris); K += [(2 if id(o) in sheets else 180 if o is ground else 70)]*len(tris)
    P, T, M, K = np.array(P, float), np.array(T, int), np.array(M), np.array(K)
    # what lies inside the house or under the snow is never seen: out with it
    tree = lambda which: (lambda q: BVHTree.FromPolygons([tuple(v) for v in P[q].reshape(-1, 3)], [(3*i, 3*i+1, 3*i+2) for i in range(len(q))]))(T[which])
    F = np.cross(P[T[:, 1]]-P[T[:, 0]], P[T[:, 2]]-P[T[:, 0]]); area = np.linalg.norm(F, axis=1); keep = area > 1e-10; T, M, K, F, area = T[keep], M[keep], K[keep], F[keep], area[keep]; F /= area[:, None]
    house = BVHTree.FromPolygons(*boxes(solid, Vector)); snowtop = tree(np.array([k == 180 for k in K]))
    def hidden(p, n):
        d = Vector(n)+Vector((.0131, .0177, .0091)); d.normalize(); h = house.ray_cast(Vector(p)+Vector(n)*.0015, d)
        if h[0] is not None and h[1].dot(d) > 0: return True
        h = snowtop.ray_cast(Vector(p)+Vector((0, 0, .001)), Vector((0, 0, 1))); return h[0] is not None and h[1].z > 0 and h[3] < .2
    mid = P[T].mean(1); out_ = np.array([hidden(mid[i], F[i]) and all(hidden(P[v]*.9+mid[i]*.1, F[i]) for v in T[i]) for i in range(len(T))]); T, M, K, F, area = T[~out_], M[~out_], K[~out_], F[~out_], area[~out_]
    # corners: one for every place, direction and material
    key = np.round(P*20000).astype(int); _, same = np.unique(key, axis=0, return_inverse=True); same = same.reshape(-1); at = same[T].reshape(-1); face = np.repeat(np.arange(len(T)), 3)
    order = np.argsort(at, kind='stable'); start = np.searchsorted(at[order], at, 'left'); many = np.searchsorted(at[order], at, 'right')-start
    left = np.repeat(np.arange(len(at)), many); off = np.arange(len(left))-np.repeat(np.cumsum(many)-many, many); right = face[order[np.repeat(start, many)+off]]; mine = face[left]
    ok = (M[mine] == M[right]) & ((F[mine]*F[right]).sum(1) >= np.cos(np.radians(K[mine]))-1e-9); N = np.zeros((len(at), 3)); np.add.at(N, left[ok], F[right[ok]]*area[right[ok], None]); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-12)[:, None]
    _, one, I = np.unique(np.column_stack([at, M[face], np.round(N*30).astype(int)]), axis=0, return_index=True, return_inverse=True); I = I.reshape(-1, 3); V, G = P[T.reshape(-1)[one]], M[face[one]]; N = N[one]
    blind = np.array([hidden(V[i], N[i]) for i in range(len(V))]); print(len(I), 'triangles', len(V), 'corners', len(mats), 'materials', int(blind.sum()), 'blind')
    os.makedirs(out, exist_ok=True); np.savez(f'{out}/shape.npz', P=P, T=T, M=M, V=V, N=N, G=G, I=I, blind=blind)
def bake(mode, out, threads):
    import globe; from globe import bpy, C, reset, lamp, world, scene; from mathutils import Euler
    night = mode == 'night'; reset(); scene(night); d = np.load(f'{out}/shape.npz'); P, T, M, V, N, I, blind = (d[k] for k in ('P', 'T', 'M', 'V', 'N', 'I', 'blind'))
    mats = {}; [mats.setdefault(o.data.materials[0].name, len(mats)) for o in C.scene.objects if o.type in ('MESH', 'CURVE')]
    # the light: tiny white squares, one just above every corner, that nothing else can see
    names = sorted(mats, key=mats.get); material = [bpy.data.materials[n] for n in names]; colour, glow = [], []
    for m in material:
        b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED').inputs; c = b['Base Color'].default_value[:3]; e = b['Emission Strength'].default_value; colour.append(c); glow.append([x*e for x in b['Emission Color'].default_value[:3]])
    for o in list(C.scene.objects): bpy.data.objects.remove(o)
    me = bpy.data.meshes.new('all'); me.from_pydata(P.tolist(), [], T.tolist()); [me.materials.append(m) for m in material]; me.polygons.foreach_set('material_index', M.astype(np.int32)); C.scene.collection.objects.link(bpy.data.objects.new('all', me))
    a = np.cross(N, np.where(np.abs(N[:, 2:]) < .9, [[0, 0, 1.]], [[1., 0, 0]])); a /= np.linalg.norm(a, axis=1)[:, None]; b = np.cross(N, a); r = .004; Q = V+N*np.where(d['G'] < 2, .014, .004)[:, None]  # the brick walls (the first two materials) are measured just in front of their windows, or every window would leave a bright spot
    pts = np.stack([Q+a*r, Q+(-.5*a+.866*b)*r, Q+(-.5*a-.866*b)*r], 1).reshape(-1, 3); pm = bpy.data.meshes.new('probes'); pm.from_pydata(pts.tolist(), [], np.arange(len(pts)).reshape(-1, 3).tolist())
    w = bpy.data.materials.new('white'); w.use_nodes = True; t = w.node_tree; t.nodes.clear(); d = t.nodes.new('ShaderNodeBsdfDiffuse'); d.inputs[0].default_value = (1, 1, 1, 1); o_ = t.nodes.new('ShaderNodeOutputMaterial'); t.links.new(d.outputs[0], o_.inputs[0]); pm.materials.append(w)
    layer = pm.color_attributes.new('light', 'FLOAT_COLOR', 'POINT'); pm.color_attributes.active_color = layer; probe = bpy.data.objects.new('probes', pm); C.scene.collection.objects.link(probe)
    probe.visible_diffuse = probe.visible_glossy = probe.visible_shadow = probe.visible_transmission = probe.visible_volume_scatter = False
    s = C.scene; s.render.engine = 'CYCLES'; s.cycles.max_bounces = 7; s.cycles.sample_clamp_indirect = 6; s.cycles.use_adaptive_sampling = False; s.render.threads_mode = 'FIXED'; s.render.threads = threads; s.render.bake.target = 'VERTEX_COLORS'; s.render.bake.margin = 0
    bpy.ops.object.select_all(action='DESELECT'); probe.select_set(True); C.view_layer.objects.active = probe
    def measure(kind, passes, samples):
        s.cycles.samples = samples; bpy.ops.object.bake(type=kind, pass_filter=passes); x = np.empty(len(pts)*4, np.float32); pm.color_attributes['light'].data.foreach_get('color', x); return x.reshape(-1, 3, 4)[..., :3].mean(1)
    world('#2b4279' if night else '#e3ecf9', .62 if night else .9)
    light = measure('COMBINED', {'DIRECT', 'INDIRECT', 'DIFFUSE', 'GLOSSY', 'TRANSMISSION', 'EMIT'}, 48 if night else 32); print(mode, 'sky and lamps', light.mean(0), flush=True)
    world('#000000', 0)
    for m in material: next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED').inputs['Emission Strength'].default_value = 0
    sun = lamp('SUN', (0, 0, 9), 1.2 if night else 3, '#a9c2ff' if night else '#fff0db', .2 if night else .1); base = globe.sun_way(night)
    for k in range(4):  # what the sunlight gives after its first bounce, the same from every side
        q = base.copy(); q.rotate(Euler((0, 0, k*math.pi/2))); sun.rotation_euler = q; light += measure('DIFFUSE', {'INDIRECT'}, 8)/4
    blind = blind | (light.max(1) < 1e-4); val = light.copy(); known = ~blind; e = np.concatenate([I[:, [0, 1]], I[:, [1, 2]], I[:, [2, 0]]]); e = np.concatenate([e, e[:, ::-1]])
    for _ in range(12):  # corners that sit inside something take the light of their neighbours
        if known.all(): break
        use = known[e[:, 1]] & ~known[e[:, 0]]; s_, c_ = np.zeros_like(val), np.zeros(len(val)); np.add.at(s_, e[use, 0], val[e[use, 1]]); np.add.at(c_, e[use, 0], 1); got = c_ > 0; val[got] = s_[got]/c_[got, None]; known |= got
    print(mode, 'blind', int(blind.sum()), 'left', int((~known).sum()), 'light', np.percentile(val, (0, 1, 50, 99, 100)).round(3), flush=True)
    np.savez(f'{out}/{mode}.npz', light=val, colour=np.array(colour), glow=np.array(glow))
def boxes(solid, Vector):
    pts, faces = [], []
    for o in solid:
        n = len(pts); pts += [o.matrix_world @ v.co for v in o.data.vertices]; faces += [tuple(i+n for i in f.vertices) for f in o.data.polygons]
    return pts, faces
def pack(src, dst):
    s, d, n = (np.load(f'{src}/{k}.npz') for k in ('shape', 'day', 'night')); I = s['I']; order = np.full(len(s['V']), -1); k = 0  # corners in the order they are used
    for v in I.reshape(-1):
        if order[v] < 0: order[v] = k; k += 1
    used = order >= 0; back = np.empty(k, int); back[order[used]] = np.nonzero(used)[0]; I = order[I].reshape(-1); V, N, G = s['V'][back], s['N'][back], s['G'][back]
    step = lambda a, bits: np.diff(a.astype(np.int64), prepend=0) & ((1 << bits)-1); planes = lambda a, m: b''.join(((a >> (8*i)) & 255).astype(np.uint8).tobytes() for i in range(m))
    q = np.round((V+[SPAN, SPAN, .6])/(2*SPAN)*65535).clip(0, 65535).astype(int); s = N/np.abs(N).sum(1)[:, None]; low = s[:, 2] < 0; xy = s[:, :2].copy(); xy[low] = (1-np.abs(s[low][:, [1, 0]]))*np.where(s[low][:, :2] >= 0, 1, -1); oct_ = np.round(xy*127).astype(int) & 255
    hi = np.maximum.accumulate(np.concatenate([[-1], I]))[:-1]+1
    body = struct.pack('<4I', len(V), len(I), len(d['colour']), 0)+np.concatenate([d['colour'], d['glow'], n['glow']], 1).astype('<f4').tobytes()
    body += b''.join(planes(step(q[:, c], 16), 2) for c in range(3))+b''.join(planes(step(oct_[:, c], 8), 1) for c in range(2))+G.astype(np.uint8).tobytes()+planes(hi-I, 3); open(f'{dst}/model.bin', 'wb').write(body)
    import gzip; print('model', len(V), len(I)//3, len(body), len(gzip.compress(body, 6)))
    for mode, f in (('day', d), ('night', n)):
        b = np.round((np.log2(np.maximum(f['light'][back], 1e-6))+FLOOR)/STEPS*255).clip(0, 255).astype(int); b = np.stack([b[:, 1], b[:, 0]-b[:, 1], b[:, 2]-b[:, 1]], 1); body = b''.join(planes(step(b[:, c], 8), 1) for c in range(3)); open(f'{dst}/light-{mode}.bin', 'wb').write(body); print(mode, len(body), len(gzip.compress(body, 6)))
if __name__ == '__main__':
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    {'shape': lambda: shape(sys.argv[2]), 'bake': lambda: bake(sys.argv[2], sys.argv[3], int(sys.argv[4])), 'pack': lambda: pack(sys.argv[2], sys.argv[3])}[sys.argv[1]]()
