"""Процедурная модель часов. Радиус корпуса = 1. Ось Z смотрит из циферблата, +Y = 12 часов, +X = 3 часа.
build_watch(hi=True) возвращает корневой empty; подвижные части: HandH, HandM, HandS, Tourbillon, Balance, Rotor."""
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix
TAU = math.tau
HERE = os.path.dirname(os.path.abspath(__file__)); TEX = os.path.join(HERE, '..', 'assets', 'tex')
FONT = '/usr/share/fonts/opentype/inter/InterDisplay-Medium.otf'
M = {}

# ---------- материалы ----------
def _mat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree.nodes, m.node_tree.links, m.node_tree.nodes['Principled BSDF']

def metal(name, col, rough, aniso=0.0, brushed=None, micro=True):
    m, n, l, p = _mat(name)
    p.inputs['Base Color'].default_value = (*col, 1); p.inputs['Metallic'].default_value = 1
    p.inputs['Roughness'].default_value = rough
    if not PROC: return m
    p.inputs['Anisotropic'].default_value = aniso
    tc = n.new('ShaderNodeTexCoord')
    if brushed:
        t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 1; t.inputs['Detail'].default_value = 3
        if brushed == 'radial':   # лучевая шлифовка: шум вытянут вдоль радиуса
            sx = n.new('ShaderNodeSeparateXYZ'); at = n.new('ShaderNodeMath'); at.operation = 'ARCTAN2'; mu = n.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = 170
            cb = n.new('ShaderNodeCombineXYZ'); l.new(tc.outputs['Object'], sx.inputs[0]); l.new(sx.outputs[1], at.inputs[0]); l.new(sx.outputs[0], at.inputs[1]); l.new(at.outputs[0], mu.inputs[0]); l.new(mu.outputs[0], cb.inputs[0])
            z3 = n.new('ShaderNodeMath'); z3.operation = 'MULTIPLY'; z3.inputs[1].default_value = 6; l.new(sx.outputs[2], z3.inputs[0]); l.new(z3.outputs[0], cb.inputs[1]); l.new(cb.outputs[0], t.inputs['Vector'])
        else:
            mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = brushed
            l.new(tc.outputs['Object'], mp.inputs[0]); l.new(mp.outputs[0], t.inputs['Vector'])
        b = n.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .10; b.inputs['Distance'].default_value = .004
        l.new(t.outputs[0], b.inputs['Height']); l.new(b.outputs[0], p.inputs['Normal'])
        r = n.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value = rough*.75; r.inputs['To Max'].default_value = rough*1.3
        l.new(t.outputs[0], r.inputs[0]); l.new(r.outputs[0], p.inputs['Roughness'])
    elif micro:   # едва заметные разводы на полировке
        t = n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value = 7; t.inputs['Detail'].default_value = 6
        l.new(tc.outputs['Object'], t.inputs['Vector'])
        r = n.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = .35; r.inputs['From Max'].default_value = .7
        r.inputs['To Min'].default_value = rough*.7; r.inputs['To Max'].default_value = rough*1.5
        l.new(t.outputs[0], r.inputs[0]); l.new(r.outputs[0], p.inputs['Roughness'])
    return m

def materials(dial='burgundy', case='gold'):
    global M
    GOLD = {'gold': (.88, .62, .37), 'steel': (.62, .63, .65), 'black': (.035, .035, .038)}[case]
    ACC = (.88, .62, .37) if case != 'steel' else (.72, .73, .75)
    M = {}
    M['pol'] = metal('CasePolished', GOLD, .07 if case != 'black' else .16)
    M['bru'] = metal('CaseBrushed', GOLD, .27, .6, (3, 160, 160))
    M['bruR'] = metal('CaseBrushedRadial', GOLD, .25, .5, 'radial')
    M['gold'] = metal('AccentGold', ACC, .09)
    M['goldS'] = metal('AccentGoldSatin', ACC, .28)
    M['steel'] = metal('MovementRhodium', (.60, .61, .63), .20)
    M['dark'] = metal('MovementBlack', (.045, .045, .05), .30)
    M['blue'] = metal('BluedSteel', (.03, .07, .32), .16)
    m, n, l, p = _mat('Ruby'); p.inputs['Base Color'].default_value = (.62, .01, .07, 1); p.inputs['Roughness'].default_value = .04
    p.inputs['Coat Weight'].default_value = 1; M['ruby'] = m
    # циферблат
    m, n, l, p = _mat('Dial')
    im = n.new('ShaderNodeTexImage'); im.image = bpy.data.images.load(os.path.join(TEX, f'dial_{dial}.png'), check_existing=True)
    nm = n.new('ShaderNodeTexImage'); nm.image = bpy.data.images.load(os.path.join(TEX, 'dial_normal.png'), check_existing=True); nm.image.colorspace_settings.name = 'Non-Color'
    nn = n.new('ShaderNodeNormalMap'); nn.inputs['Strength'].default_value = 1.0
    l.new(im.outputs[0], p.inputs['Base Color']); l.new(nm.outputs[0], nn.inputs['Color']); l.new(nn.outputs[0], p.inputs['Normal'])
    p.inputs['Metallic'].default_value = .82 if dial != 'ivory' else .15; p.inputs['Roughness'].default_value = .27
    p.inputs['Coat Weight'].default_value = .35; p.inputs['Coat Roughness'].default_value = .22; M['dial'] = m
    # Женевские полосы
    m, n, l, p = _mat('GenevaStripes'); p.inputs['Metallic'].default_value = 1; p.inputs['Base Color'].default_value = (.60, .60, .61, 1); p.inputs['Roughness'].default_value = .24
    if PROC:
        tc = n.new('ShaderNodeTexCoord'); w = n.new('ShaderNodeTexWave'); w.wave_profile = 'SAW'; w.inputs['Scale'].default_value = 2.6; w.inputs['Distortion'].default_value = 0
        mp = n.new('ShaderNodeMapping'); mp.inputs['Rotation'].default_value = (0, 0, .6)
        l.new(tc.outputs['Object'], mp.inputs[0]); l.new(mp.outputs[0], w.inputs['Vector'])
        b = n.new('ShaderNodeBump'); b.inputs['Strength'].default_value = .5; b.inputs['Distance'].default_value = .012
        l.new(w.outputs[0], b.inputs['Height']); l.new(b.outputs[0], p.inputs['Normal'])
    M['geneva'] = m
    # сапфир с просветлением: прозрачность + слабый зеркальный отклик
    m, n, l, p = _mat('Sapphire')
    if PROC:
        n.remove(p); tr = n.new('ShaderNodeBsdfTransparent'); gl = n.new('ShaderNodeBsdfGlossy'); gl.inputs['Roughness'].default_value = 0
        gl.inputs['Color'].default_value = (.82, .90, 1, 1); fr = n.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value = 1.45
        mx = n.new('ShaderNodeMixShader'); mu = n.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = .11; l.new(fr.outputs[0], mu.inputs[0]); l.new(mu.outputs[0], mx.inputs[0]); l.new(tr.outputs[0], mx.inputs[1]); l.new(gl.outputs[0], mx.inputs[2])
        l.new(mx.outputs[0], n['Material Output'].inputs['Surface'])
    else:
        p.inputs['Base Color'].default_value = (1, 1, 1, 1); p.inputs['Alpha'].default_value = .08; p.inputs['Roughness'].default_value = 0.02
        m.surface_render_method = 'BLENDED'
    M['glass'] = m
    # бриллиант с дисперсией
    m, n, l, p = _mat('Diamond')
    if PROC:
        n.remove(p); a = None
        for col, ior in (((1, .08, .08, 1), 2.407), ((.08, 1, .08, 1), 2.426), ((.08, .08, 1, 1), 2.451)):
            g = n.new('ShaderNodeBsdfGlass'); g.inputs['Color'].default_value = tuple(min(1, c*1.0) for c in col); g.inputs['IOR'].default_value = ior; g.inputs['Roughness'].default_value = 0
            if a is None: a = g
            else:
                s = n.new('ShaderNodeAddShader'); l.new(a.outputs[0], s.inputs[0]); l.new(g.outputs[0], s.inputs[1]); a = s
        l.new(a.outputs[0], n['Material Output'].inputs['Surface'])
    else:
        p.inputs['Base Color'].default_value = (.95, .97, 1, 1); p.inputs['Roughness'].default_value = 0; p.inputs['Metallic'].default_value = .85
    M['dia'] = m

# ---------- геометрия ----------
PROC = True; HI = True; ROOT = None; COLL = None

def link(name, me, mat, parent=None, smooth=35, loc=(0, 0, 0), rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, me); COLL.objects.link(o)
    if mat: me.materials.clear(); me.materials.append(M[mat])
    o.parent = parent or ROOT; o.location = loc; o.rotation_euler = rot
    if smooth is not None:
        for p in me.polygons: p.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(smooth))
    return o

def fillet(pts, rad, n=3, closed=True):
    out = []; N = len(pts)
    for i, p in enumerate(pts):
        a, b = Vector(pts[i-1]), Vector(pts[(i+1) % N]); p = Vector(p)
        da, db = (a-p), (b-p); r = min(rad, da.length*.45, db.length*.45)
        if r < 1e-5: out.append(tuple(p)); continue
        s, e = p+da.normalized()*r, p+db.normalized()*r
        for k in range(n+1):
            t = k/n; out.append(tuple((1-t)**2*s+2*t*(1-t)*p+t*t*e))
    return out

def lathe(name, prof, mat, seg=None, rad=.008, knurl=None, **kw):
    seg = seg or (256 if HI else 96); pr = fillet(prof, rad, 3 if HI else 1); n = len(pr)
    bm = bmesh.new(); rings = []
    for i in range(seg):
        a = TAU*i/seg; f = 1
        ring = []
        for r, z in pr:
            rr = r
            if knurl and r > knurl[0]: rr = r - knurl[1]*(.5-.5*math.cos(a*knurl[2]))
            ring.append(bm.verts.new((rr*math.cos(a), rr*math.sin(a), z)))
        rings.append(ring)
    for i in range(seg):
        A, B = rings[i], rings[(i+1) % seg]
        for j in range(n):
            k = (j+1) % n
            if pr[j][0] < 1e-6 and pr[k][0] < 1e-6: continue
            try: bm.faces.new((A[j], B[j], B[k], A[k]))
            except ValueError: pass
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return link(name, me, mat, **kw)

def prism(name, poly, z0, z1, mat, bevel=.01, axis='z', seg=None, **kw):
    """Выдавленный многоугольник с фаской."""
    bm = bmesh.new(); vs = [bm.verts.new((x, y, z0)) for x, y in poly]; f = bm.faces.new(vs)
    r = bmesh.ops.extrude_face_region(bm, geom=[f]); bmesh.ops.translate(bm, verts=[v for v in r['geom'] if isinstance(v, bmesh.types.BMVert)], vec=(0, 0, z1-z0))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bevel, segments=(seg or (3 if HI else 1)), affect='EDGES', profile=.6, clamp_overlap=True)
    if axis == 'x': bmesh.ops.transform(bm, verts=bm.verts, matrix=Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1))))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return link(name, me, mat, **kw)

def circ(r, n=None, c=(0, 0), a0=0): n = n or (96 if HI else 40); return [(c[0]+r*math.cos(a0+TAU*i/n), c[1]+r*math.sin(a0+TAU*i/n)) for i in range(n)]
def arc(r, a0, a1, n=None): n = n or (48 if HI else 18); return [(r*math.cos(a0+(a1-a0)*i/n), r*math.sin(a0+(a1-a0)*i/n)) for i in range(n+1)]
def sector(r0, r1, a0, a1): return arc(r1, a0, a1)+arc(r0, a1, a0)

def plate(name, loops, th, mat, bevel=.004, uv=None, **kw):
    """Пластина с отверстиями через 2D-кривую: первый контур внешний, остальные вырезы."""
    c = bpy.data.curves.new(name, 'CURVE'); c.dimensions = '2D'; c.fill_mode = 'BOTH'; c.extrude = max(th/2-bevel, 1e-4); c.bevel_depth = bevel; c.bevel_resolution = 2 if HI else 0; c.offset = -bevel
    for lp in loops:
        s = c.splines.new('POLY'); s.points.add(len(lp)-1); s.use_cyclic_u = True
        for q, (x, y) in zip(s.points, lp): q.co = (x, y, 0, 1)
    t = bpy.data.objects.new('t', c); COLL.objects.link(t); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(t.evaluated_get(dg))
    bpy.data.objects.remove(t); me.name = name
    if uv:
        L = me.uv_layers.new(name='UVMap') if not me.uv_layers else me.uv_layers[0]
        for lo in me.loops: v = me.vertices[lo.vertex_index].co; L.data[lo.index].uv = (v.x/uv*.5+.5, v.y/uv*.5+.5)
    return link(name, me, mat, **kw)

def gear(name, r, teeth, th, mat, spokes=5, hub=.22, rim=.80, **kw):
    pts = []; d = r*TAU/teeth*.55
    for i in range(teeth):
        a = TAU*i/teeth; w = TAU/teeth
        for f, q in ((-.25, r-d), (-.13, r), (.13, r), (.25, r-d)): pts.append((q*math.cos(a+f*w), q*math.sin(a+f*w)))
    holes = []
    if spokes:
        g = .10
        for i in range(spokes):
            a0 = TAU*i/spokes+g; a1 = TAU*(i+1)/spokes-g; g2 = g*rim/hub*.55
            holes.append(arc(r*rim*.96, a0, a1, 14)+arc(r*hub*1.25, a1-g2+g, a0+g2-g, 6))
    return plate(name, [pts]+holes, th, mat, bevel=min(.003, th*.2), **kw)

def text(name, s, size, mat, depth=.004, parent=None, loc=(0, 0, 0), rot=(0, 0, 0), space=1.0, ring=None):
    """Рельефная надпись; ring=(радиус, центр_угла, направление) кладёт буквы по окружности."""
    f = bpy.data.fonts.load(FONT, check_existing=True); objs = []
    def one(ch, L, R):
        c = bpy.data.curves.new(name, 'FONT'); c.body = ch; c.font = f; c.size = size; c.extrude = depth; c.bevel_depth = depth*.3 if HI else 0; c.bevel_resolution = 1; c.align_x = 'CENTER'; c.align_y = 'CENTER'; c.space_character = space; c.resolution_u = 4 if HI else 2
        t = bpy.data.objects.new('t', c); COLL.objects.link(t); me = bpy.data.meshes.new_from_object(t.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(t)
        return link(name, me, mat, parent=parent, loc=L, rot=R, smooth=30)
    if not ring: return one(s, loc, rot)
    R, ac, sg = ring; step = size*.78*space/R; a = ac+sg*step*(len(s)-1)/2
    for ch in s:
        if ch != ' ': objs.append(one(ch, (R*math.cos(a)+loc[0], R*math.sin(a)+loc[1], loc[2]), (0, 0, a-sg*0+(-math.pi/2 if sg > 0 else math.pi/2))))
        a -= sg*step
    return objs

def screw(loc, r, mat='steel', parent=None, up=1):
    lathe('Screw', [(0, 0), (r, 0), (r, r*.5), (r*.85, r*.62), (0, r*.62)], mat, seg=28, rad=r*.05, parent=parent, loc=loc, rot=(0 if up > 0 else math.pi, 0, 0))
    a = random.uniform(0, 3.1); prism('ScrewSlot', [(-r*.9, -r*.1), (r*.9, -r*.1), (r*.9, r*.1), (-r*.9, r*.1)], 0, r*.03, 'dark', bevel=0, parent=parent, loc=(loc[0], loc[1], loc[2]+up*r*.625), rot=(0 if up > 0 else math.pi, 0, a))

def jewel(loc, r, parent=None, up=1):
    R = (0 if up > 0 else math.pi, 0, 0)
    lathe('JewelSetting', [(r*.95, 0), (r*1.45, 0), (r*1.45, r*.45), (r*1.1, r*.45)], 'gold', seg=40, rad=r*.08, parent=parent, loc=loc, rot=R)
    lathe('Jewel', [(r*.22, 0), (r, 0), (r, r*.35), (r*.45, r*.28), (r*.22, r*.12)], 'ruby', seg=40, rad=r*.05, parent=parent, loc=loc, rot=R)

_dia = {}
def diamond(loc, r, parent=None, rot=0):
    if 'me' not in _dia or _dia['me'].users == 0:
        P = [(0, 0, -.43)]
        for n, R, z, o in ((8, .54, .165, 0), (8, .79, .095, .5), (16, 1, .015, .25), (16, 1, -.015, .25), (8, .62, -.175, .5)):
            for i in range(n): a = TAU*(i+o)/n; P.append((R*math.cos(a), R*math.sin(a), z))
        bm = bmesh.new(); [bm.verts.new(p) for p in P]; bmesh.ops.convex_hull(bm, input=bm.verts); bmesh.ops.dissolve_limit(bm, angle_limit=.02, verts=bm.verts, edges=bm.edges)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('Brilliant'); bm.to_mesh(me); bm.free(); me.materials.append(M['dia']); _dia['me'] = me
    o = bpy.data.objects.new('Diamond', _dia['me']); COLL.objects.link(o); o.parent = parent or ROOT; o.location = loc; o.scale = (r, r, r); o.rotation_euler = (0, 0, rot)
    return o

def empty(name, loc=(0, 0, 0), parent=None):
    e = bpy.data.objects.new(name, None); COLL.objects.link(e); e.parent = parent or ROOT; e.location = loc; e.empty_display_size = .1; return e

def hand(name, L, tail, w, z, parent):
    """Дофин: две грани с центральным ребром."""
    pts = [(0, L), (w, L*.16), (0, -tail), (-w, L*.16)]; h = .016
    bm = bmesh.new(); t = [bm.verts.new((x, y, 0)) for x, y in pts]; b = [bm.verts.new((x, y, -.008)) for x, y in pts]; c0 = bm.verts.new((0, L*.985, h*.3)); c1 = bm.verts.new((0, L*.16, h)); c2 = bm.verts.new((0, -tail*.96, h*.4))
    for f in ((t[0], c0, c1, t[1]), (t[1], c1, c2, t[2]), (t[0], t[3], c1, c0), (t[3], t[2], c2, c1)): bm.faces.new(f)
    bm.faces.new(b)
    for i in range(4): bm.faces.new((t[i], t[(i+1) % 4], b[(i+1) % 4], b[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return link(name, me, 'gold', parent=parent, loc=(0, 0, z), smooth=None)

def emblem(parent, loc, s, mat='gold', rot=(0, 0, 0), depth=.012):
    """Эмблема: гранёный ледяной кристалл из шести ромбов."""
    e = empty('Emblem', loc, parent); e.rotation_euler = rot
    for i in range(6):
        a = TAU*i/6; L = s if i % 3 == 0 else s*.74
        bm = bmesh.new(); p = [bm.verts.new(q) for q in ((0, s*.10, 0), (s*.15, L*.50, 0), (0, L, 0), (-s*.15, L*.50, 0))]; c = bm.verts.new((0, L*.50, depth))
        for k in range(4): bm.faces.new((p[k], p[(k+1) % 4], c))
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('EmblemFacet'); bm.to_mesh(me); bm.free()
        link('EmblemFacet', me, mat, parent=e, rot=(0, 0, a), smooth=None)
    return e

# ---------- сборка ----------
CZ, CB = -1.42, 1.32
def loop_path(n=2.6, a=1.80, b=CB, cz=CZ, res=4000):
    P = []
    for i in range(res):
        t = TAU*i/res; c, s = math.cos(t), math.sin(t)
        P.append(Vector((0, a*math.copysign(abs(c)**(2/n), c), cz+b*math.copysign(abs(s)**(2/n), s))))
    return P

def bracelet():
    P = loop_path(); N = len(P)
    # участок от ушек на 6 часов вниз и вокруг до ушек на 12 часов
    ys = 1.165
    i0 = min(range(N), key=lambda i: abs(P[i].y+ys)+(0 if P[i].z > -1 else 9)); i1 = min(range(N), key=lambda i: abs(P[i].y-ys)+(0 if P[i].z > -1 else 9))
    seq = [P[i % N] for i in range(i0, (i1 if i1 > i0 else i1+N)+1)]
    S = [0]
    for q, w in zip(seq, seq[1:]): S.append(S[-1]+(w-q).length)
    tot = S[-1]; cnt = 49; pitch = tot/cnt
    def at(s):
        import bisect
        k = min(max(bisect.bisect_left(S, s), 1), len(S)-1); f = (s-S[k-1])/max(S[k]-S[k-1], 1e-9); return seq[k-1].lerp(seq[k], f)
    cache = {}
    def lk(w, L, th, mat, bev):
        key = (round(w, 3), round(L, 3), mat, th)
        if key not in cache:
            o = prism('Link_'+mat, [(-w/2, -L/2), (w/2, -L/2), (w/2, L/2), (-w/2, L/2)], -th/2, th/2, mat, bevel=bev, seg=3 if HI else 1); cache[key] = o.data; bpy.data.objects.remove(o)
        return cache[key]
    for i in range(cnt):
        s = (i+.5)*pitch; p = at(s); d = (at(min(s+.02, tot))-at(max(s-.02, 0))).normalized(); out = d.cross(Vector((1, 0, 0)))
        if out.dot(p-Vector((0, 0, CZ))) < 0: out = -out
        x = out.cross(d) if False else d.cross(out); R = Matrix((x, d, out)).transposed().to_euler()
        m = abs(i-(cnt-1)/2)/((cnt-1)/2); W = .74+.28*m**.8
        clasp = abs(i-(cnt-1)/2) < 4.5
        if clasp: continue
        cw = W*.30; sw = (W-cw)/2-.012; L = pitch*.955
        for ox, w, mat, th, off in ((0, cw, 'pol', .125, 0), (-(cw/2+.012+sw/2), sw, 'bru', .115, 0), ((cw/2+.012+sw/2), sw, 'bru', .115, 0)):
            me = lk(w, L*(1 if ox else .97), th, mat, .012 if ox else .024); o = bpy.data.objects.new('Link', me); COLL.objects.link(o); o.parent = ROOT
            o.location = p+x*ox; o.rotation_euler = R
        # штифты между звеньями
        o = bpy.data.objects.new('Pin', lk(W*.9, .03, .05, 'dark', .004)); COLL.objects.link(o); o.parent = ROOT; o.location = at(max(0, s-pitch/2)); o.rotation_euler = R
    # складная застёжка
    c = (cnt-1)/2; a, b = (c-4)*pitch, (c+5)*pitch; k = 24 if HI else 10; W = .80
    bm = bmesh.new(); rows = []
    for i in range(k+1):
        s = a+(b-a)*i/k; p = at(s); d = (at(s+.02)-at(s-.02)).normalized(); out = d.cross(Vector((1, 0, 0)))
        if out.dot(p-Vector((0, 0, CZ))) < 0: out = -out
        rows.append([bm.verts.new(p+Vector((sx*W/2, 0, 0))+out*o) for sx, o in ((-1, -.05), (-1, .085), (1, .085), (1, -.05))])
    for A, B in zip(rows, rows[1:]):
        for j in range(4): bm.faces.new((A[j], A[(j+1) % 4], B[(j+1) % 4], B[j]))
    bm.faces.new(rows[0]); bm.faces.new(rows[-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    sharp = [e for e in bm.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .6]; bmesh.ops.bevel(bm, geom=sharp, offset=.014, segments=3 if HI else 1, affect='EDGES', profile=.6)
    me = bpy.data.meshes.new('Clasp'); bm.to_mesh(me); bm.free(); link('Clasp', me, 'bru')
    emblem(ROOT, (0, 0, CZ-CB-.088), .13, 'pol', rot=(math.pi, 0, 0))

def movement_back():
    """Калибр со стороны задней крышки (смотрит в -Z)."""
    z = -.315; mv = empty('MovementBack')
    plate('MainPlate', [circ(.79)], .03, 'dark', loc=(0, 0, z+.06), parent=mv)
    wheels = [(-.32, .30, .27, 72, 'gold'), (.12, .47, .20, 60, 'steel'), (.40, .18, .22, 64, 'gold'), (-.05, .02, .24, 80, 'gold'), (-.46, -.12, .17, 48, 'steel'), (.36, -.30, .16, 44, 'steel'), (-.20, -.42, .21, 64, 'gold')]
    for i, (x, y, r, t, m) in enumerate(wheels): gear('BackWheel', r, t, .022, m, spokes=5, parent=mv, loc=(x, y, z+.028-.004*(i % 3)))
    # мосты с женевскими полосами
    def blob(cx, cy, pts): return [(cx+x, cy+y) for x, y in pts]
    b1 = sector(.30, .76, 1.75, 3.35); b2 = sector(.34, .76, .25, 1.55); b3 = sector(.40, .76, 3.6, 4.55)
    plate('Bridge', [b1, circ(.085, 40, (-.32, .30))], .035, 'geneva', bevel=.008, parent=mv, loc=(0, 0, z-.006))
    plate('Bridge', [b2, circ(.07, 40, (.12, .47)), circ(.07, 40, (.44, .26))], .035, 'geneva', bevel=.008, parent=mv, loc=(0, 0, z-.006))
    plate('Bridge', [b3, circ(.06, 40, (-.20, -.52))], .035, 'geneva', bevel=.008, parent=mv, loc=(0, 0, z-.006))
    for x, y in ((-.32, .30), (.12, .47), (.44, .26), (-.20, -.52), (-.46, -.12), (.36, -.30)): jewel((x, y, z-.004), .034, mv, -1)
    for a, r in ((1.9, .68), (3.2, .68), (.38, .68), (1.42, .68), (3.75, .68), (4.4, .68), (2.55, .69)): screw((r*math.cos(a), r*math.sin(a), z-.020), .030, 'blue', mv, -1)
    # баланс
    bw = empty('BalanceBack', (.30, -.36, z-.018), mv); gear('BalanceRimB', .20, 90, .02, 'gold', spokes=3, hub=.12, rim=.88, parent=bw)
    for i in range(8): a = TAU*i/8; lathe('BScrew', [(0, 0), (.012, 0), (.012, .018), (0, .018)], 'gold', seg=14, rad=.002, parent=bw, loc=(.182*math.cos(a), .182*math.sin(a), -.026))
    plate('Cock', [[(x*math.cos(-.9)-y*math.sin(-.9), x*math.sin(-.9)+y*math.cos(-.9)) for x, y in ((-.05, -.045), (.30, -.10), (.42, -.10), (.42, .10), (.30, .10), (-.05, .045), (-.07, 0))]], .022, 'geneva', bevel=.006, parent=mv, loc=(.30, -.36, z-.048))
    jewel((.30, -.36, z-.058), .030, mv, -1); screw((.30+.35*math.cos(-.9), -.36+.35*math.sin(-.9), z-.058), .028, 'blue', mv, -1)
    # ротор автоподзавода
    ro = empty('Rotor', (0, 0, z-.075), mv)
    wins = [sector(.22, .55, 3.42+.02+i*.70, 3.42+.58+i*.70) for i in range(4)]
    plate('RotorBody', [sector(.001, .74, math.pi+.05, TAU-.05)[:-1]]+wins, .022, 'gold', bevel=.005, parent=ro)
    plate('RotorWeight', [sector(.60, .75, math.pi+.05, TAU-.05)], .040, 'goldS', bevel=.007, parent=ro, loc=(0, 0, -.012))
    lathe('RotorHub', [(0, 0), (.13, 0), (.13, .02), (.10, .036), (.05, .036), (.05, .028), (0, .028)], 'gold', rad=.004, parent=ro, rot=(math.pi, 0, 0)); emblem(ro, (0, 0, -.030), .045, 'steel', rot=(math.pi, 0, 0), depth=.006)
    text('RotorText', 'BEYOND LIMITS', .055, 'dark', .0015, parent=ro, loc=(0, 0, -.0335), ring=None, rot=(math.pi, 0, 0)) if False else None
    for ob in text('RotorText', 'PRECISION BEYOND LIMITS', .046, 'dark', .0014, parent=ro, loc=(0, 0, -.0335), ring=(.675, 1.5*math.pi, -1), space=1.25): ob.rotation_euler = (math.pi, 0, ob.rotation_euler[2])

def tourbillon(cx, cy):
    z = -.10; t = empty('TourbillonBase', (cx, cy, 0))
    plate('TbFloor', [circ(.275)], .012, 'geneva', parent=t, loc=(0, 0, -.235))
    gear('TbFixed', .235, 96, .014, 'gold', spokes=6, hub=.3, rim=.86, parent=t, loc=(0, 0, -.205))
    gear('TbThird', .12, 40, .014, 'steel', spokes=5, parent=t, loc=(.17, .10, -.185)); gear('TbFourth', .10, 36, .014, 'gold', spokes=5, parent=t, loc=(-.16, .13, -.185))
    c = empty('Tourbillon', (0, 0, -.115), t)
    b = empty('Balance', (0, 0, -.018), c); gear('BalanceRim', .178, 1, .001, 'gold', spokes=0, parent=b, loc=(0, 0, 9)) if False else None
    plate('BalanceRim', [circ(.180), circ(.158)], .022, 'gold', bevel=.003, parent=b)
    for i in range(3): a = TAU*i/3; prism('BalanceArm', [(0, -.007), (.162, -.007), (.162, .007), (0, .007)], -.006, .006, 'gold', bevel=.002, parent=b, rot=(0, 0, a))
    for i in range(12):
        a = TAU*(i+.5)/12; lathe('BalanceScrew', [(0, 0), (.0095, 0), (.0095, .014), (0, .014)], 'gold', seg=16, rad=.0015, parent=b, loc=(.180*math.cos(a), .180*math.sin(a), 0), rot=(0, math.pi/2, a))
    cu = bpy.data.curves.new('Hairspring', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .0016; cu.bevel_resolution = 1; sp = cu.splines.new('POLY'); n = 500 if HI else 160; sp.points.add(n-1)
    for i, q in enumerate(sp.points): a = i/n*TAU*7; r = .022+.080*i/n; q.co = (r*math.cos(a), r*math.sin(a), 0, 1)
    ho = bpy.data.objects.new('hs', cu); COLL.objects.link(ho); me = bpy.data.meshes.new_from_object(ho.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(ho); link('Hairspring', me, 'blue', parent=b, loc=(0, 0, .016))
    gear('Escape', .062, 20, .010, 'steel', spokes=4, parent=c, loc=(.105, -.085, -.045)); jewel((.105, -.085, -.036), .014, c)
    # каретка
    arms = []
    for k in range(3):
        a = TAU*k/3+.52
        for f, r in ((-.115, .226), (.115, .226), (.16, .06), (TAU/3-.16, .06)): arms.append((r*math.cos(a+f), r*math.sin(a+f)))
    plate('CageTop', [arms], .014, 'steel', bevel=.004, parent=c, loc=(0, 0, .036))
    plate('CageRing', [circ(.240), circ(.216)], .016, 'steel', bevel=.004, parent=c, loc=(0, 0, .030))
    plate('CageBottom', [circ(.240), circ(.212)], .012, 'steel', bevel=.003, parent=c, loc=(0, 0, -.062))
    for k in range(3):
        a = TAU*k/3+.52; p = (.226*math.cos(a), .226*math.sin(a)); lathe('Pillar', [(0, -.06), (.011, -.06), (.011, .03), (0, .03)], 'steel', seg=16, rad=.001, parent=c, loc=(*p, 0)); screw((*p, .037), .015, 'blue', c)
    jewel((0, 0, .041), .026, c); emblem(c, (0, 0, .0), .001, 'gold') if False else None
    lathe('TbRim', [(.268, -.06), (.300, -.06), (.300, .012), (.286, .024), (.268, .012)], 'gold', rad=.003, parent=t, loc=(0, 0, -.045))

def build_watch(hi=True, proc=True, dial='burgundy', case='gold', time=(10, 8, 36), name='WATCH', strap=True):
    global HI, PROC, ROOT, COLL
    HI, PROC = hi, proc; random.seed(7); _dia.clear()
    COLL = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(COLL)
    ROOT = bpy.data.objects.new(name, None); COLL.objects.link(ROOT); materials(dial, case)
    # корпус
    lathe('CaseMid', [(.86, -.33), (.955, -.33), (.985, -.29), (.985, -.05), (.955, -.02), (.86, -.02)], 'bruR', rad=.012, knurl=None)
    lathe('CoinEdge', [(.95, -.215), (1.002, -.215), (1.002, -.125), (.95, -.125)], 'pol', seg=1440 if hi else 180, rad=.004, knurl=(.99, .011, 180) if hi else None)
    lathe('BezelOuter', [(.845, -.03), (1.0, -.03), (1.0, .005), (.955, .068), (.93, .072), (.845, .02)], 'pol', rad=.012)
    lathe('BezelTop', [(.875, .03), (.935, .068), (.930, .0785), (.880, .086), (.872, .078)], 'bruR', rad=.003)
    lathe('BezelInner', [(.835, .0), (.878, .0), (.878, .085), (.868, .090), (.842, .060)], 'pol', rad=.004)
    # ушки
    pf = [(.62, .000), (.84, .010), (1.00, -.038), (1.13, -.135), (1.215, -.262), (1.222, -.345), (1.165, -.375), (1.02, -.340), (.70, -.325)]
    for sx in (-1, 1):
        for sy in (-1, 1):
            poly = [(sy*y, z) for y, z in pf]; x0 = sx*.525; w = .155
            prism('Lug', poly, x0 if sx > 0 else x0-w, (x0+w) if sx > 0 else x0, 'pol', bevel=.022, axis='x')
            q = [(sy*y, z) for y, z in ((.88, -.035), (1.00, -.072), (1.115, -.160), (1.188, -.272), (1.192, -.335), (1.03, -.312), (.90, -.29))]
            prism('LugSide', q, (x0+w-.004) if sx > 0 else (x0-w-.004), (x0+w+.004) if sx > 0 else (x0-w+.004), 'bru', bevel=.002, axis='x')
    # концевые звенья между ушками
    for sy in (-1, 1):
        ep = [(sy*y, z) for y, z in ((.86, -.045), (1.00, -.082), (1.10, -.150), (1.150, -.225), (1.150, -.345), (.94, -.325), (.86, -.30))]
        prism('EndLinkC', ep, -.155, .155, 'pol', bevel=.016, axis='x')
        for sx in (-1, 1): prism('EndLinkS', ep, min(sx*.165, sx*.515), max(sx*.165, sx*.515), 'bru', bevel=.010, axis='x')
    # заводная головка
    cr = empty('Crown', (.985, 0, -.17)); cr.rotation_euler = (0, math.pi/2, 0)
    lathe('CrownStem', [(0, -.02), (.075, -.02), (.075, .05), (0, .05)], 'pol', parent=cr)
    lathe('CrownBody', [(0, .035), (.118, .035), (.130, .050), (.130, .165), (.112, .188), (.085, .196), (0, .196)], 'pol', seg=720 if hi else 96, rad=.006, knurl=(.124, .010, 40), parent=cr); emblem(cr, (0, 0, .196), .068, 'gold', rot=(0, 0, math.pi/2), depth=.008)
    # сапфир
    lathe('Crystal', [(0, .108), (.30, .106), (.60, .099), (.80, .089), (.846, .080), (.846, .055), (.80, .060), (.60, .070), (.30, .077), (0, .079)], 'glass', rad=.002)
    # рехаут и циферблат
    lathe('Rehaut', [(.800, -.045), (.870, -.045), (.870, .058), (.846, .058)], 'goldS', rad=.002)
    for i in range(60):
        a = TAU*i/60; prism('RehautTick', [(-.004, -.012), (.004, -.012), (.004, .012), (-.004, .012)] if i % 5 else [(-.008, -.016), (.008, -.016), (.008, .016), (-.008, .016)], 0, .003, 'dark', bevel=0, loc=(.826*math.cos(a), .826*math.sin(a), .010), rot=(math.radians(66), 0, a+math.pi/2)) if False else None
    TC = (0, -.415); plate('Dial', [circ(.815, 192), circ(.288, 96, TC)], .016, 'dial', bevel=.002, uv=.875, loc=(0, 0, -.053))
    lathe('ChapterStep', [(.672, -.05), (.688, -.05), (.688, -.040), (.680, -.037), (.672, -.040)], 'gold', rad=.002) if False else None
    tourbillon(*TC)
    # метки: золотой гранёный батон + бриллиант
    zt = -.045
    for h in range(12):
        a = math.pi/2-TAU*h/12; ca, sa = math.cos(a), math.sin(a)
        if h != 6:
            for off in ((-.030, .030) if h == 0 else (0,)):
                r0, r1, w = .455 if h else .50, .655, .017; bm = bmesh.new()
                B = [bm.verts.new((x, y, 0)) for x, y in ((r0, -w), (r1, -w*1.25), (r1, w*1.25), (r0, w))]; T = [bm.verts.new((x, y, .024)) for x, y in ((r0+.012, 0), (r1-.012, 0))]
                for f in ((B[0], B[1], T[1], T[0]), (B[2], B[3], T[0], T[1]), (B[1], B[2], T[1]), (B[3], B[0], T[0])): bm.faces.new(f)
                bmesh.ops.recalc_face_normals(bm, faces=bm.faces); me = bpy.data.meshes.new('Index'); bm.to_mesh(me); bm.free(); link('Index', me, 'gold', loc=(-sa*off, ca*off, zt), rot=(0, 0, a), smooth=None)
        rd = .031; R = .716; lathe('DiamondSeat', [(rd*.80, 0), (rd*1.22, 0), (rd*1.22, .018), (rd*1.04, .023), (rd*.86, .008)], 'gold', seg=48, rad=.001, loc=(R*ca, R*sa, zt)); diamond((R*ca, R*sa, zt+.0215), rd, rot=a)
        for k in range(4): b = a+TAU*(k+.5)/4; lathe('Prong', [(0, 0), (.0042, 0), (.0042, .028), (0, .030)], 'gold', seg=10, rad=.001, loc=(R*ca+rd*1.0*math.cos(b), R*sa+rd*1.0*math.sin(b), zt))
    emblem(ROOT, (0, .405, zt), .062)
    # стрелки
    H, Mi, Se = time
    for n, L, tail, w, z, ang in (('HandH', .43, .085, .040, .002, (H % 12+Mi/60)/12), ('HandM', .690, .10, .032, .022, (Mi+Se/60)/60)):
        e = empty(n); e.rotation_euler = (0, 0, -TAU*ang); hand(n+'Mesh', L, tail, w, z, e)
    e = empty('HandS'); e.rotation_euler = (0, 0, -TAU*Se/60)
    prism('HandSMesh', [(-.0045, -.18), (.0045, -.18), (.0022, .745), (-.0022, .745)], .042, .048, 'gold', bevel=.001, parent=e); plate('HandSTail', [circ(.030, 40, (0, -.20)), circ(.018, 32, (0, -.20))], .008, 'gold', bevel=.002, parent=e, loc=(0, 0, .045))
    lathe('HandCap', [(0, -.03), (.040, -.03), (.040, .044), (.030, .056), (0, .058)], 'gold', seg=64, rad=.004)
    # задняя крышка
    lathe('BackRing', [(.745, -.375), (.80, -.395), (.915, -.375), (.935, -.33), (.745, -.33)], 'bruR', rad=.006)
    lathe('BackGlass', [(0, -.392), (.75, -.385), (.75, -.372), (0, -.378)], 'glass', rad=.001)
    for ob in text('BackText', 'SAPPHIRE CRYSTAL', .060, 'dark', .0025, loc=(0, 0, -.3895), ring=(.855, math.pi/2, -1), space=1.35)+text('BackText', 'AUTOMATIC TOURBILLON', .060, 'dark', .0025, loc=(0, 0, -.3895), ring=(.855, 1.5*math.pi, -1), space=1.35): ob.rotation_euler = (math.pi, 0, ob.rotation_euler[2])
    for i in range(8): a = TAU*(i+.5)/8; screw((.775*math.cos(a), .775*math.sin(a), -.381), .021, 'pol', None, -1)
    movement_back()
    if strap: bracelet()
    return ROOT
