"""IRB 1300 rack-and-pinion gripper r7 = r6 + DFMA polarisation (cap and foot screw patterns not 180 deg symmetric); r6 (r5 + rail stops, functional rail/carriage stand-ins, housing plinth, flush cap, 45 deg fuse adapter; 2026-11-30). build(app) -> (message, report).
Bodies in the root component, named. Gear/rack outlines are generator geometry with fixed points.
Sizes in sketches are dimensioned; positions are numeric dimensions from the layout (r1 limitation)."""
import math
import adsk.core, adsk.fusion
import gr_gear

VI = adsk.core.ValueInput
P3 = adsk.core.Point3D
OC = adsk.core.ObjectCollection
FO = adsk.fusion.FeatureOperations
H = adsk.fusion.DimensionOrientations.HorizontalDimensionOrientation
V = adsk.fusion.DimensionOrientations.VerticalDimensionOrientation
FAIL, REP = [], []

def mm(v):
    return v * 0.1

def E(v):
    return v if isinstance(v, str) else f"{v:.4f} mm"

def step(label, fn):
    try:
        return fn()
    except Exception as e:
        FAIL.append(f"{label}: {str(e).splitlines()[0] if str(e) else type(e).__name__}")
        return None

class Sk:
    def __init__(self, comp, plane, name):
        self.sk = comp.sketches.add(plane); self.sk.name = name
        self.sk.isComputeDeferred = True
        self.xs, self.ys = [], []
        t = self.sk.transform
        o, xa, ya, za = t.getAsCoordinateSystem()
        self.n = (za.x, za.y, za.z)

    def uv(self, X, Y, Z):
        p = self.sk.modelToSketchSpace(P3.create(mm(X), mm(Y), mm(Z)))
        return p.x * 10, p.y * 10

    def place(self, sp, u, v):
        o = self.sk.originPoint; gc = self.sk.geometricConstraints; dims = self.sk.sketchDimensions
        for coord, lst, same, orient in ((u, self.xs, gc.addVerticalPoints, H), (v, self.ys, gc.addHorizontalPoints, V)):
            if abs(coord) < 1e-6:
                same(o, sp)
                continue
            m = next((p for c, p in lst if abs(c - coord) < 1e-6), None)
            if m is not None:
                same(m, sp)
            else:
                tp = P3.create(mm(u * 0.5 + 3), mm(v * 0.5 + 3), 0)
                d = dims.addDistanceDimension(o, sp, orient, tp)
                d.parameter.expression = f"{abs(coord):.4f} mm"
                lst.append((coord, sp))

    def rect_uv(self, u0, v0, u1, v1):
        ls = self.sk.sketchCurves.sketchLines.addTwoPointRectangle(P3.create(mm(u0), mm(v0), 0), P3.create(mm(u1), mm(v1), 0))
        gc = self.sk.geometricConstraints
        for i in range(ls.count):
            ln = ls.item(i)
            if ln.geometricConstraints.count == 0:
                a, b = ln.startSketchPoint.geometry, ln.endSketchPoint.geometry
                if abs(a.y - b.y) < 1e-9:
                    gc.addHorizontal(ln)
                else:
                    gc.addVertical(ln)
        pts = []
        for i in range(ls.count):
            for sp in (ls.item(i).startSketchPoint, ls.item(i).endSketchPoint):
                if all(sp != q for q in pts):
                    pts.append(sp)
        def find(u, v):
            return min(pts, key=lambda q: (q.geometry.x * 10 - u) ** 2 + (q.geometry.y * 10 - v) ** 2)
        self.place(find(u0, v0), u0, v0)
        self.place(find(u1, v1), u1, v1)

    def rect(self, X0, X1, A0, A1, plane="XY", c=0.0):
        """plane XY: (X,Y) at Z=c; XZ: (X,Z) at Y=c; YZ: (Y,Z) at X=c."""
        if plane == "XY":
            a, b = self.uv(X0, A0, c), self.uv(X1, A1, c)
        elif plane == "XZ":
            a, b = self.uv(X0, c, A0), self.uv(X1, c, A1)
        else:
            a, b = self.uv(c, X0, A0), self.uv(c, X1, A1)
        self.rect_uv(a[0], a[1], b[0], b[1])

    def circle(self, X, Y, Z, d):
        u, v = self.uv(X, Y, Z)
        dv = d if not isinstance(d, str) else None
        r = mm(dv if dv is not None else 5.0) / 2
        c = self.sk.sketchCurves.sketchCircles.addByCenterRadius(P3.create(mm(u), mm(v), 0), r)
        self.place(c.centerSketchPoint, u, v)
        dd = self.sk.sketchDimensions.addDiameterDimension(c, P3.create(mm(u + 4), mm(v + 4), 0))
        dd.parameter.expression = E(d)
        return c

    def poly_fixed(self, pts3):
        lines = self.sk.sketchCurves.sketchLines
        uv = [self.uv(*p) for p in pts3]
        first = prev = None
        for i, (u, v) in enumerate(uv):
            nu, nv = uv[(i + 1) % len(uv)]
            if prev is None:
                ln = lines.addByTwoPoints(P3.create(mm(u), mm(v), 0), P3.create(mm(nu), mm(nv), 0)); first = ln
            elif i == len(uv) - 1:
                ln = lines.addByTwoPoints(prev.endSketchPoint, first.startSketchPoint)
            else:
                ln = lines.addByTwoPoints(prev.endSketchPoint, P3.create(mm(nu), mm(nv), 0))
            prev = ln
        for i in range(self.sk.sketchPoints.count):
            p = self.sk.sketchPoints.item(i)
            if p != self.sk.originPoint and not p.isFixed:
                p.isFixed = True

    def done(self):
        self.sk.isComputeDeferred = False
        return [self.sk.profiles.item(i) for i in range(self.sk.profiles.count)]

def ext(comp, sk, profs, axis, lo, hi, op, name=None, part=None):
    """Extrude so the result spans world [lo, hi] along axis ('X','Y','Z'); sketch normal must be +-axis."""
    k = {"X": 0, "Y": 1, "Z": 2}[axis]
    sgn = 1 if sk.n[k] > 0 else -1
    coll = OC.create()
    for p in profs:
        coll.add(p)
    inp = comp.features.extrudeFeatures.createInput(coll, op)
    start = lo if sgn > 0 else -lo
    dist = (hi - lo) * sgn
    inp.startExtent = adsk.fusion.OffsetStartDefinition.create(VI.createByString(E(start)))
    de = adsk.fusion.DistanceExtentDefinition.create(VI.createByString(E(abs(dist))))
    inp.setOneSideExtent(de, adsk.fusion.ExtentDirections.PositiveExtentDirection if dist > 0 else adsk.fusion.ExtentDirections.NegativeExtentDirection)
    if part:
        inp.participantBodies = part
    f = comp.features.extrudeFeatures.add(inp)
    if name and f.bodies.count:
        for i in range(f.bodies.count):
            f.bodies.item(i).name = name if i == 0 else f"{name} {i + 1}"
    return f

def body(comp, name):
    return comp.bRepBodies.itemByName(name)

def join(comp, target, tools, name):
    tc = OC.create()
    for t in tools:
        tc.add(t)
    ci = comp.features.combineFeatures.createInput(target, tc)
    ci.operation = FO.JoinFeatureOperation
    comp.features.combineFeatures.add(ci)
    target.name = name
    return target

def box(comp, name, x0, x1, y0, y1, z0, z1, op=FO.NewBodyFeatureOperation, part=None):
    s = Sk(comp, comp.xYConstructionPlane, f"{name} sk")
    s.rect(x0, x1, y0, y1, "XY", 0)
    pr = s.done()
    f = ext(comp, s, pr, "Z", z0, z1, op, name if op == FO.NewBodyFeatureOperation else None, part)
    return f.bodies.item(0) if (f and f.bodies.count and op == FO.NewBodyFeatureOperation) else f

def holes_z(comp, name, pts, d, z0, z1, part):
    s = Sk(comp, comp.xYConstructionPlane, f"{name} sk")
    for (x, y) in pts:
        s.circle(x, y, 0, d)
    pr = s.done()
    return ext(comp, s, pr, "Z", z0, z1, FO.CutFeatureOperation, None, part)

def chamfer_vertical(comp, b, xy, dist_expr):
    edges = OC.create()
    for i in range(b.edges.count):
        e = b.edges.item(i)
        g = e.geometry
        if not isinstance(g, adsk.core.Line3D):
            continue
        s, t = g.startPoint, g.endPoint
        if abs(s.x - t.x) > 1e-6 or abs(s.y - t.y) > 1e-6:
            continue
        for (x, y) in xy:
            if abs(s.x * 10 - x) < 1e-3 and abs(s.y * 10 - y) < 1e-3:
                edges.add(e)
    if edges.count == 0:
        raise Exception("no edges for chamfer on " + b.name)
    ci = comp.features.chamferFeatures.createInput2()
    ci.chamferEdgeSets.addEqualDistanceChamferEdgeSet(edges, VI.createByString(dist_expr), True)
    comp.features.chamferFeatures.add(ci)
    return edges.count

def offset_plane(comp, z, name):
    pi = comp.constructionPlanes.createInput()
    pi.setByOffset(comp.xYConstructionPlane, VI.createByString(E(z)))
    p = comp.constructionPlanes.add(pi); p.name = name
    return p

def path_line(comp, p0, p1, name):
    sk = comp.sketches.add(comp.xZConstructionPlane); sk.name = name
    a = sk.modelToSketchSpace(P3.create(*[mm(v) for v in p0])); b = sk.modelToSketchSpace(P3.create(*[mm(v) for v in p1]))
    ln = sk.sketchCurves.sketchLines.addByTwoPoints(a, b)
    ln.startSketchPoint.isFixed = True; ln.endSketchPoint.isFixed = True
    return ln

def sweep(comp, prof, line, twist, parallel, name):
    path = comp.features.createPath(line, False)
    inp = comp.features.sweepFeatures.createInput(prof, path, FO.NewBodyFeatureOperation)
    if parallel:
        inp.orientation = adsk.fusion.SweepOrientationTypes.ParallelOrientationType
    else:
        inp.orientation = adsk.fusion.SweepOrientationTypes.PerpendicularOrientationType
        inp.twistAngle = VI.createByString(f"{twist:.6f} deg")
    f = comp.features.sweepFeatures.add(inp)
    b = f.bodies.item(0); b.name = name
    return b

def mirror_join(comp, b, plane, name):
    oc = OC.create(); oc.add(b)
    mf = comp.features.mirrorFeatures.add(comp.features.mirrorFeatures.createInput(oc, plane))
    return join(comp, b, [mf.bodies.item(0)], name)

def copy_rot180(comp, b, name):
    cf = comp.features.copyPasteBodies.add(b)
    nb = cf.bodies.item(0)
    oc = OC.create(); oc.add(nb)
    mi = comp.features.moveFeatures.createInput2(oc)
    mi.defineAsRotate(comp.zConstructionAxis, VI.createByString("180 deg"))
    comp.features.moveFeatures.add(mi)
    nb.name = name
    return nb


# ---------------- layout values (r4_layout_v1 / gr4_model) ----------------
L = dict(plate_L=190.0, plate_W=104.0, plate_T=12.0, rail_y=42.0, rail_L=180.0, rail_W=9.0, rail_H=5.5,
         rail_E=10.0, rail_P=20.0, carr_L=30.9, carr_W=20.0, carr_H=10.0, carr_P1=10.0, carr_P2=15.0,
         face=14.0, gear_top=-3.0, srv_L=46.5, srv_W=28.5, srv_H=34.0, srv_ax=11.25, horn_T=4.5,
         hx0=-21.0, hx1=41.0, hy=33.0, h_wall=4.0, h_top=56.0, roof_T=8.0, leg_X=26.0,
         cross_T=12.0, gap_far=2.0, finger_L=60.0, rack_back=8.0, rack_ext=90.0, jx0=-30.0, pad_T=5.0,
         wall_y0=28.45, wall_y1=31.25, wall_z0=-9.5,
         fin_root_hw=20.0, fin_tip_hw=10.0, fin_root_t=26.0, fin_tip_t=8.0)
PARAMS = [
    ("gr_hub_D", "24 mm", "mm", "Pinion hub OD"), ("gr_hub_bore", "28 mm", "mm", "FIT plate opening for hub"),
    ("gr_bore_D", "7 mm", "mm", "Pinion centre bore"),
    ("gr_horn_D", "18.7 mm", "mm", "Horn OD (measured, colleague calipers 2026-11-25)"),
    ("gr_horn_fit", "0.4 mm", "mm", "FIT horn recess"), ("gr_horn_BCD", "14.3 mm", "mm", "Horn BCD (EST from photo)"),
    ("gr_ring_D", "8.4 mm", "mm", "Horn centre ring pocket (ring 8 measured)"), ("gr_ring_depth", "2 mm", "mm", "Ring pocket depth (ASSUMED)"),
    ("gr_key", "12 mm", "mm", "Pinion to horn adapter square key"), ("gr_key_fit", "0.2 mm", "mm", "FIT key socket"),
    ("gr_m25", "2.7 mm", "mm", "FIT M2.5 clearance"),
    ("gr_m3", "3.4 mm", "mm", "FIT M3 clearance"), ("gr_m3_cb", "6 mm", "mm", "M3 head counterbore / access"),
    ("gr_m3_nut", "5.8 mm", "mm", "FIT M3 nut slot width (AF 5.5)"), ("gr_m3_nut_h", "2.6 mm", "mm", "FIT M3 nut slot height (m 2.4)"),
    ("gr_m4", "4.5 mm", "mm", "FIT M4 clearance"), ("gr_m4_nut", "7.2 mm", "mm", "FIT M4 nut square pocket (AF 7)"),
    ("gr_tool_PCD", "40 mm", "mm", "IRB 1300 tool flange PCD, 4 x M6 (KNOW: check plate fits 2026-11-27)"),
    ("gr_m6", "6.4 mm", "mm", "FIT M6 clearance"), ("gr_m6_cs", "12 mm", "mm", "M6 countersink top / driver access"),
    ("gr_cs_clamp", "6 mm", "mm", "Countersink top below robot face (M6 x 12 CSK)"),
    ("gr_ch_plate", "8 mm", "mm", "Plate corner chamfer"), ("gr_ch_house", "4.5 mm", "mm", "Housing and cap corner chamfer (cap screw heads clear it)"),
    ("gr_hex_r", "8.2 mm", "mm", "Plate hex window corner radius"),
    ("gr_ch_big", "3 mm", "mm", "Outer edge chamfer (styling)"),
]

def hexpts(cx, cz, r, rot, plane):
    out = []
    for k in range(6):
        a = rot + k * math.pi / 3
        u, v = cx + r * math.cos(a), cz + r * math.sin(a)
        out.append((u, v, 0) if plane == "XY" else (u, 0, v))
    return out

def face_loop_edges(b, face_pred, outer=True):
    out = OC.create()
    for f in b.faces:
        if not face_pred(f):
            continue
        for lp in f.loops:
            if lp.isOuter == outer:
                for e in lp.edges:
                    out.add(e)
    return out

def chamfer_set(comp, edges, dist):
    if edges.count == 0:
        raise Exception("no edges")
    ci = comp.features.chamferFeatures.createInput2()
    ci.chamferEdgeSets.addEqualDistanceChamferEdgeSet(edges, VI.createByString(dist), True)
    return comp.features.chamferFeatures.add(ci)

def planar_at(axis, val, tol=1e-3, nsign=None):
    k = {"X": 0, "Y": 1, "Z": 2}[axis]
    def p(f):
        g = f.geometry
        if not isinstance(g, adsk.core.Plane):
            return False
        n = g.normal.asArray()
        if abs(abs(n[k]) - 1) > 1e-6:
            return False
        bb = f.boundingBox
        return abs(bb.minPoint.asArray()[k] * 10 - val) < tol and abs(bb.maxPoint.asArray()[k] * 10 - val) < tol
    return p

def _hex_edges(b, ztop):
    out = OC.create()
    for f in b.faces:
        if planar_at("Z", ztop)(f):
            for lp in f.loops:
                if not lp.isOuter and lp.edges.count == 6:
                    for e in lp.edges:
                        out.add(e)
    return out

def build(app):
    FAIL.clear(); REP.clear()
    design = adsk.fusion.Design.cast(app.activeProduct)
    design.designType = adsk.fusion.DesignTypes.ParametricDesignType
    comp = design.rootComponent
    for n, e, u, c in PARAMS:
        if design.userParameters.itemByName(n) is None:
            design.userParameters.add(n, VI.createByString(e), u, c)
    g = gr_gear.params(2.0, 16, 25.0, 0.15)
    rp, mn = g["rp"], g["mn"]
    gt = L["gear_top"]; gb = gt - L["face"]; half = L["face"] / 2
    pT = L["plate_T"]; hw = L["h_wall"]
    hx0, hx1, hy = L["hx0"], L["hx1"], L["hy"]
    roof0 = L["h_top"] - L["roof_T"]
    sx0, sx1 = -L["srv_ax"], L["srv_L"] - L["srv_ax"]; scx = (sx0 + sx1) / 2
    srv_top = pT + L["srv_H"]
    horn_z = pT - L["horn_T"]
    rack_root, rack_backy = rp + 1.25 * mn, rp + 1.25 * mn + L["rack_back"]
    jx = L["jx0"]
    cross_top = gb - L["gap_far"]; cross_bot = cross_top - L["cross_T"]; tip = cross_bot - L["finger_L"]
    REP.append(f"rp {rp:.4f} gear Z {gb}..{gt} cross {cross_bot}..{cross_top} tip {tip}")
    pw = L["plate_W"] / 2; pl = L["plate_L"] / 2
    foot_pts = [(-27.0, 8.0), (-27.0, -8.0), (47.0, 12.0), (47.0, -12.0)]   # r7: trapezoid, housing fits the plate one way only
    roof_pts = [(-16.0, 28.0), (-16.0, -28.0), (36.0, 24.0), (36.0, -24.0)]   # r7: trapezoid, cap fits the housing one way only   # cap screws from above, outside the flange disc

    # ---------------- base plate (prints top face down) ----------------
    plate = step("plate", lambda: box(comp, "Base plate", -pl, pl, -pw, pw, 0, pT))
    if plate:
        walls = []
        for sy in (1, -1):
            y0, y1 = (L["wall_y0"], L["wall_y1"]) if sy > 0 else (-L["wall_y1"], -L["wall_y0"])
            w = step(f"splay wall {sy}", lambda y0=y0, y1=y1, sy=sy: box(comp, f"Splay wall {sy:+d}", -93, 93, y0, y1, L["wall_z0"], 0.0))
            if w:
                walls.append(w)
            ry0, ry1 = (L["wall_y0"], 45.0) if sy > 0 else (-45.0, -L["wall_y0"])
            for ex0, ex1 in ((-93.0, -90.3), (90.3, 93.0)):   # rail end stops: wall returns round each rail end
                r_ = step(f"rail stop {sy} {ex0}", lambda ex0=ex0, ex1=ex1, ry0=ry0, ry1=ry1, sy=sy: box(comp, f"Rail stop {sy:+d}", ex0, ex1, ry0, ry1, L["wall_z0"], 0.0))
                if r_:
                    walls.append(r_)
        if walls:
            step("wall join", lambda: join(comp, plate, walls, "Base plate"))
        s = Sk(comp, comp.xYConstructionPlane, "Plate hub opening sk"); s.circle(0, 0, 0, "gr_hub_bore")
        step("plate hub opening", lambda: ext(comp, s, s.done(), "Z", -1, pT + 1, FO.CutFeatureOperation, None, [plate]))
        rail_x = [-L["rail_L"] / 2 + L["rail_E"] + k * L["rail_P"] for k in range(0, 9, 2)]
        rail_pts = [(x, sy * L["rail_y"]) for sy in (1, -1) for x in rail_x]
        step("rail screw holes", lambda: holes_z(comp, "Plate rail screw holes", rail_pts, "gr_m3", -1, 5.0, [plate]))
        for i, (x, y) in enumerate(rail_pts):
            y0, y1 = (y - 2.9, pw + 1) if y > 0 else (-pw - 1, y + 2.9)
            step(f"rail nut slot {i}", lambda x=x, y0=y0, y1=y1, i=i: box(comp, f"Plate rail nut slot {i}", x - 2.9, x + 2.9, y0, y1, 1.2, 3.8, FO.CutFeatureOperation, [plate]))
        step("plate foot holes", lambda: holes_z(comp, "Plate foot holes", foot_pts, "gr_m4", -1, pT + 1, [plate]))
        step("plate foot head cb", lambda: holes_z(comp, "Plate foot head cb", foot_pts, "8.5 mm", -1, 3.5, [plate]))   # M4 head from below
        def hexes():
            s = Sk(comp, comp.xYConstructionPlane, "Plate hex windows sk")
            for sx in (1, -1):
                for sy in (1, 0, -1):
                    s.poly_fixed(hexpts(sx * 70.0, sy * 18.6, 8.2, 0.0, "XY"))
            pr = s.done()
            inner = [p for p in pr if p.areaProperties().area < 3.0]
            return ext(comp, s, inner, "Z", -1, pT + 1, FO.CutFeatureOperation, None, [plate])
        step("plate hex windows", hexes)
        step("plate chamfer", lambda: chamfer_vertical(comp, plate, [(sx * pl, sy * pw) for sx in (1, -1) for sy in (1, -1)], "gr_ch_plate"))
        step("plate top edge chamfer", lambda: chamfer_set(comp, face_loop_edges(plate, planar_at("Z", pT)), "gr_ch_big"))
        step("plate hex chamfer", lambda: chamfer_set(comp, OC.create() if False else _hex_edges(plate, pT), "1.2 mm"))
        def wall_root():
            ed = OC.create()
            for e in plate.edges:
                g = e.geometry
                if isinstance(g, adsk.core.Line3D):
                    a, b2 = g.startPoint, g.endPoint
                    if abs(a.z) < 1e-6 and abs(b2.z) < 1e-6 and abs(a.y - b2.y) < 1e-7 and abs(abs(a.y * 10) - L["wall_y0"]) < 1e-3:
                        ed.add(e)
            return chamfer_set(comp, ed, "1.4 mm")
        step("splay wall root chamfer", wall_root)

    # ---------------- housing (servo box) ----------------
    hous = step("housing box", lambda: box(comp, "Housing", hx0, hx1, -hy, hy, pT, L["h_top"]))
    if hous:
        step("cavity", lambda: box(comp, "Housing cavity", hx0 + hw, hx1 - hw, -hy + hw, hy - hw, pT - 1, roof0, FO.CutFeatureOperation, [hous]))
        step("housing chamfer", lambda: chamfer_vertical(comp, hous, [(x, sy * hy) for x in (hx0, hx1) for sy in (1, -1)], "gr_ch_house"))
        feet = []
        pw_ = 16.0; py_ = hy - 4.5   # plinth: 45 deg, 16 out from each end wall, Y inside the 4.5 corner chamfers
        for sgn, xe in ((-1, hx0), (1, hx1)):
            def mk(sgn=sgn, xe=xe):
                s = Sk(comp, comp.xZConstructionPlane, f"Plinth {sgn:+d} sk")
                s.poly_fixed([(xe - sgn * 0.5, 0, pT), (xe + sgn * pw_, 0, pT), (xe - sgn * 0.5, 0, pT + pw_ + 0.5)])
                return ext(comp, s, s.done(), "Y", -py_, py_, FO.NewBodyFeatureOperation, "Housing plinth").bodies.item(0)
            f = step(f"plinth {sgn}", mk)
            if f:
                feet.append(f)
        # servo webs, both sides, inside the cavity
        side = [(scx - 8, pT + 11), (scx + 16, pT + 11), (scx + 16, pT + 23)]
        webs = []
        for sy in (1, -1):
            y0 = sy * (L["srv_W"] / 2 + 0.2); y1 = sy * (L["srv_W"] / 2 + 0.2 + 4)
            w = step(f"web {sy}", lambda y0=y0, y1=y1, sy=sy: box(comp, f"Web {sy:+d}", hx0 + hw - 0.5, hx1 - hw + 0.5, min(y0, y1), max(y0, y1), pT + 4, roof0 + 0.5))
            if w:
                webs.append(w)
        if feet or webs:
            step("housing join", lambda: join(comp, hous, feet + webs, "Housing"))
        step("foot holes", lambda: holes_z(comp, "Housing foot holes", foot_pts, "gr_m4", pT - 1, pT + 9, [hous]))
        def nut_hex():   # M4 hex pockets, 7.2 across flats, corners along Y, open up through the 45 deg slope
            s = Sk(comp, comp.xYConstructionPlane, "Foot nut hex sk")
            for (fx, fy) in foot_pts:
                s.poly_fixed(hexpts(fx, fy, 7.2 / math.sqrt(3), math.pi / 2, "XY"))
            pr = [p for p in s.done() if p.areaProperties().area > 0.3]
            return ext(comp, s, pr, "Z", pT + 3.5, pT + 16.0, FO.CutFeatureOperation, None, [hous])
        step("foot nut hex pockets", nut_hex)
        for sy in (1, -1):
            s = Sk(comp, comp.xZConstructionPlane, f"Wall access {sy:+d} sk")
            for (x, z) in side:
                s.circle(x, 0, z, 6.0)
            pr = s.done()
            lo, hi = (hy - hw - 0.5, hy + 0.5) if sy > 0 else (-hy - 0.5, -hy + hw + 0.5)
            step(f"wall access {sy}", lambda s=s, pr=pr, lo=lo, hi=hi: ext(comp, s, pr, "Y", lo, hi, FO.CutFeatureOperation, None, [hous]))
        s = Sk(comp, comp.xZConstructionPlane, "Web screw holes sk")
        for (x, z) in side:
            s.circle(x, 0, z, "gr_m25")
        pr = s.done()
        step("web screw holes", lambda: ext(comp, s, pr, "Y", -(L["srv_W"] / 2 + 5), L["srv_W"] / 2 + 5, FO.CutFeatureOperation, None, [hous]))
        # servo lead windows: webs and walls, both sides, over the connector zone (X -6..22, Z 29..roof)
        s = Sk(comp, comp.xZConstructionPlane, "Lead window sk"); s.rect(-6.0, 22.0, 29.0, roof0, "XZ", 0)
        pr = s.done(); step("lead windows", lambda: ext(comp, s, pr, "Y", -hy - 1, hy + 1, FO.CutFeatureOperation, None, [hous]))
        # FE-URT-1 locating pocket, +Y outer face, 1 mm deep
        s = Sk(comp, comp.xZConstructionPlane, "Board pocket sk"); s.rect(-18.0, 40.0, pT + 0.5, pT + 37.5, "XZ", 0)   # r7: pocket top 49.5 holds the board below the roof nut slots
        pr = s.done(); step("board pocket", lambda: ext(comp, s, pr, "Y", hy - 1.0, hy + 1.0, FO.CutFeatureOperation, None, [hous]))
        step("roof holes", lambda: holes_z(comp, "Roof adapter holes", roof_pts, "gr_m4", roof0 - 1, L["h_top"] + 1, [hous]))
        for i, (rx, ry) in enumerate(roof_pts):   # M4 nut slots slid in from the Y walls, nut clamps the roof top skin
            y0_, y1_ = (ry - 3.6, hy + 1) if ry > 0 else (-hy - 1, ry + 3.6)
            step(f"roof nut slot {i}", lambda a=(rx - 3.6, rx + 3.6, y0_, y1_), i=i: box(comp, f"Roof M4 nut slot {i}", a[0], a[1], a[2], a[3], roof0 + 1.8, roof0 + 5.2, FO.CutFeatureOperation, [hous]))   # r7: Z 49.8..53.2, 0.3 above the board pocket

    # ---------------- adapter (revolve of fixed profile, M6 IRB 1300 face) ----------------
    z0 = L["h_top"]; face_z = z0 + 42   # r6: 45 deg flanks both sides of the Ø13 fuse neck
    prof_rz = [(0, z0 + 5.9), (13, z0 + 5.9), (6.5, z0 + 12.4), (6.5, z0 + 13.4), (27, z0 + 33.9), (27, face_z - 2), (25, face_z), (0, face_z)]
    def make_adapter():
        s = Sk(comp, comp.xZConstructionPlane, "Adapter profile sk")
        s.poly_fixed([(r, 0, z) for r, z in prof_rz])
        pr = s.done()
        ax = None
        for i in range(s.sk.sketchCurves.sketchLines.count):
            ln = s.sk.sketchCurves.sketchLines.item(i)
            a, b = ln.startSketchPoint.worldGeometry, ln.endSketchPoint.worldGeometry
            if abs(a.x) < 1e-7 and abs(b.x) < 1e-7:
                ax = ln
        prof = max(pr, key=lambda p: p.areaProperties().area)
        ri = comp.features.revolveFeatures.createInput(prof, ax, FO.NewBodyFeatureOperation)
        ri.setAngleExtent(False, VI.createByString("360 deg"))
        b = comp.features.revolveFeatures.add(ri).bodies.item(0); b.name = "Adapter"
        return b
    adapter = step("adapter", make_adapter)
    def make_cap():
        cap = box(comp, "Adapter cap", hx0, hx1, -hy, hy, z0, z0 + 6)
        chamfer_vertical(comp, cap, [(x, sy * hy) for x in (hx0, hx1) for sy in (1, -1)], "gr_ch_house")
        join(comp, adapter, [cap], "Adapter")
        chamfer_set(comp, face_loop_edges(adapter, planar_at("Z", z0 + 6)), "1.5 mm")   # 3 mm broke into the cap screw holes
    if adapter:
        step("adapter cap", make_cap)
        step("adapter M4 holes", lambda: holes_z(comp, "Adapter M4 holes", roof_pts, "gr_m4", z0 - 1, z0 + 7, [adapter]))
        seat = face_z - 6.0
        o6 = 20.0 / math.sqrt(2)
        m6 = [(sx * o6, sy * o6) for sx in (1, -1) for sy in (1, -1)]
        step("M6 holes", lambda: holes_z(comp, "Adapter M6 holes", m6, "gr_m6", seat, face_z + 1, [adapter]))
        step("M6 access", lambda: holes_z(comp, "Adapter M6 access", m6, "gr_m6_cs", z0 - 1, seat, [adapter]))
        def csk():
            edges = OC.create()
            for e in adapter.edges:
                gm = e.geometry
                if isinstance(gm, adsk.core.Circle3D) and abs(gm.radius - 0.32) < 1e-4 and abs(gm.center.z * 10 - seat) < 1e-3:
                    edges.add(e)
            if edges.count != 4:
                raise Exception(f"countersink edges {edges.count}")
            ci = comp.features.chamferFeatures.createInput2()
            ci.chamferEdgeSets.addEqualDistanceChamferEdgeSet(edges, VI.createByString("(gr_m6_cs - gr_m6) / 2 - 0.02 mm"), False)
            comp.features.chamferFeatures.add(ci)
        step("M6 countersink", csk)

    # ---------------- pinion + horn adapter (split at Z 3.5, square key) ----------------
    pl_gb = offset_plane(comp, gb, "Gear bottom")
    mid = offset_plane(comp, gb + half, "Gear midplane")
    tw = math.degrees(half * math.tan(g["b"]) / rp)
    zs = 3.5; hub_top = horn_z + 2.0
    def make_pinion():
        s = Sk(comp, pl_gb, "Pinion outline")
        s.poly_fixed([(x, y, gb) for x, y in gr_gear.pinion_points(g)])
        pr = s.done()
        ln = path_line(comp, (0, 0, gb), (0, 0, gb + half), "Pinion path")
        b = sweep(comp, pr[0], ln, tw, False, "Pinion")
        return mirror_join(comp, b, mid, "Pinion")
    pin = step("pinion gear", make_pinion)
    hb = [(sx * 14.3 / (2 * math.sqrt(2)), sy * 14.3 / (2 * math.sqrt(2))) for sx in (1, -1) for sy in (1, -1)]
    if pin:
        s = Sk(comp, comp.xYConstructionPlane, "Hub sk"); s.circle(0, 0, 0, "gr_hub_D")
        pr = s.done(); step("hub", lambda: ext(comp, s, pr, "Z", gt, zs, FO.JoinFeatureOperation, None, [pin]))
        k = 6.0
        step("key", lambda: box(comp, "Pinion key", -k, k, -k, k, zs - 0.01, zs + 2.0, FO.JoinFeatureOperation, [pin]))
        step("pinion bore", lambda: holes_z(comp, "Pinion bore", [(0, 0)], "gr_bore_D", gb - 1, zs + 3, [pin]))
        step("pinion horn holes", lambda: holes_z(comp, "Pinion horn holes", hb, "gr_m3", gb - 1, zs + 3, [pin]))
        step("pinion horn cb", lambda: holes_z(comp, "Pinion horn cb", hb, "gr_m3_cb", gb - 1, gb + 7.5, [pin]))
    def make_hadapt():
        s = Sk(comp, comp.xYConstructionPlane, "Horn adapter sk"); s.circle(0, 0, 0, "gr_hub_D")
        pr = s.done()
        b = ext(comp, s, pr, "Z", zs, hub_top, FO.NewBodyFeatureOperation, "Horn adapter").bodies.item(0)
        box(comp, "Horn adapter key socket", -6.1, 6.1, -6.1, 6.1, zs - 0.1, zs + 2.1, FO.CutFeatureOperation, [b])
        s2 = Sk(comp, comp.xYConstructionPlane, "Horn recess sk"); s2.circle(0, 0, 0, "gr_horn_D + gr_horn_fit")
        ext(comp, s2, s2.done(), "Z", horn_z, hub_top + 1, FO.CutFeatureOperation, None, [b])
        s3 = Sk(comp, comp.xYConstructionPlane, "Ring pocket sk"); s3.circle(0, 0, 0, "gr_ring_D")
        ext(comp, s3, s3.done(), "Z", horn_z - 2.0, horn_z + 0.1, FO.CutFeatureOperation, None, [b])
        holes_z(comp, "Horn adapter holes", hb, "gr_m3", zs - 1, hub_top + 1, [b])
        return b
    step("horn adapter", make_hadapt)

    # ---------------- rack A ----------------
    xo = jx - L["leg_X"]
    def make_rack():
        s = Sk(comp, pl_gb, "Rack A outline")
        s.poly_fixed([(x, y, gb) for x, y in gr_gear.rack_points(g, xo, jx + L["rack_ext"], L["rack_back"])])
        pr = s.done()
        ys = rack_root + 4
        ln = path_line(comp, (0, ys, gb), (-half * math.tan(g["b"]), ys, gb + half), "Rack A path")
        b = sweep(comp, pr[0], ln, 0, True, "Rack A")
        return mirror_join(comp, b, mid, "Rack A")
    rackA = step("rack A", make_rack)
    ybolt = rack_root + 4.5   # keeps 1.6 mm between the nut slot and the tooth root
    bolts = [(xo + 7, ybolt), (xo + 19, ybolt)]
    if rackA:
        step("rack screw holes", lambda: holes_z(comp, "Rack A screw holes", bolts, "gr_m3", gb - 1, gt + 1, [rackA]))
        for i, (bx, by) in enumerate(bolts):
            step(f"rack nut slot {i}", lambda bx=bx, by=by, i=i: box(comp, f"Rack A nut slot {i}", bx - 2.9, bx + 2.9, by - 2.9, rack_backy + 1, -14.6, -12.0, FO.CutFeatureOperation, [rackA]))

    # ---------------- finger A (carrier + wedge blade, TPU pad pocket) ----------------
    yleg0 = rack_backy + 1.5; yleg1 = L["rail_y"] + L["carr_W"] / 2
    car = step("leg", lambda: box(comp, "Finger A", xo, jx, yleg0, yleg1, cross_bot, -L["carr_H"]))
    r_hw, t_hw = L["fin_root_hw"], L["fin_tip_hw"]
    if car:
        parts = []
        for nm, args in (("cross", (xo, jx, -23, yleg1, cross_bot, cross_top)), ("seat", (xo, jx, 21.0, yleg0, cross_top, gb))):
            b = step(nm, lambda a=args, n=nm: box(comp, f"FA {n}", *a))
            if b:
                parts.append(b)
        def make_blade():
            s = Sk(comp, comp.xZConstructionPlane, "Finger A profile sk")
            s.poly_fixed([(jx, 0, cross_bot), (xo, 0, cross_bot), (jx - L["fin_tip_t"], 0, tip), (jx, 0, tip)])
            pr = s.done()
            fb = ext(comp, s, pr, "Y", -r_hw, r_hw, FO.NewBodyFeatureOperation, "FA finger").bodies.item(0)
            s2 = Sk(comp, comp.yZConstructionPlane, "Finger A taper sk")
            te = t_hw - (r_hw - t_hw) / L["finger_L"]
            for sy in (1, -1):
                s2.poly_fixed([(0, sy * r_hw, cross_bot), (0, sy * (r_hw + 2), cross_bot), (0, sy * (r_hw + 2), tip - 1), (0, sy * te, tip - 1)])
            ext(comp, s2, s2.done(), "X", xo - 1, jx + 1, FO.CutFeatureOperation, None, [fb])
            # big chamfers on the outer (slanted) face and the tip, before windows and pocket
            def outer_face(f):
                g = f.geometry
                if not isinstance(g, adsk.core.Plane):
                    return False
                n = g.normal
                return n.x < -0.5 and abs(n.y) < 0.2 and f.boundingBox.maxPoint.z * 10 < cross_bot + 0.01
            ed = OC.create()
            for e in face_loop_edges(fb, outer_face):
                a_, b_ = e.startVertex.geometry, e.endVertex.geometry
                if abs(a_.z * 10 - cross_bot) < 1e-3 and abs(b_.z * 10 - cross_bot) < 1e-3:
                    continue
                ed.add(e)
            chamfer_set(comp, ed, "gr_ch_big")
            return fb
        fb = step("blade", make_blade)
        if fb:
            parts.append(fb)
        if parts:
            step("carrier join", lambda: join(comp, car, parts, "Finger A"))
        def fhex():
            s = Sk(comp, comp.xZConstructionPlane, "Finger A hex sk")
            for zc, r in ((-46.0, 6.5), (-62.0, 4.0)):
                wt = L["fin_root_t"] + (L["fin_tip_t"] - L["fin_root_t"]) * (cross_bot - zc) / L["finger_L"]
                s.poly_fixed(hexpts(jx - 3.0 - (wt - 3.0) / 2, zc, r, 0.0, "XZ"))
            pr = s.done()
            return ext(comp, s, pr, "Y", -21, 21, FO.CutFeatureOperation, None, [car])
        step("finger hex windows", fhex)
        # TPU pad pocket on the grip face: 3 mm deep, tapered like the blade, inset 2.5 mm, open at the tip
        pz0, pz1 = tip - 1.0, cross_bot - 6.0
        def pad_outline(depth_x0, depth_x1, inset, z0, z1, name, op, part):
            s = Sk(comp, comp.yZConstructionPlane, name + " sk")
            def hw(z):
                return t_hw + (r_hw - t_hw) * (z - tip) / L["finger_L"] - inset
            s.poly_fixed([(0, -hw(z0), z0), (0, hw(z0), z0), (0, hw(z1), z1), (0, -hw(z1), z1)])
            return ext(comp, s, s.done(), "X", depth_x0, depth_x1, op, name if op == FO.NewBodyFeatureOperation else None, part)
        step("pad pocket", lambda: pad_outline(jx - 3.0, jx + 0.5, 2.5, pz0, pz1, "FA pad pocket", FO.CutFeatureOperation, [car]))
        def make_pad():
            f = pad_outline(jx - 3.0, jx + L.get("pad_T", 5.0), 2.5, tip, pz1, "Pad A", FO.NewBodyFeatureOperation, None)
            pad = f.bodies.item(0)
            lip = pad_outline(jx - L["fin_tip_t"] + 1.0, jx + L.get("pad_T", 5.0), 2.5, tip - 3.0, tip, "Pad A lip", FO.NewBodyFeatureOperation, None).bodies.item(0)
            join(comp, pad, [lip], "Pad A")
            return pad
        step("pad", make_pad)
        cx = jx - L["leg_X"] / 2
        cpts = [(cx + ix * L["carr_P1"] / 2, L["rail_y"] + iy * L["carr_P2"] / 2) for ix in (1, -1) for iy in (1, -1)]
        step("carriage holes", lambda: holes_z(comp, "FA carriage holes", cpts, "gr_m3", cross_bot - 1, -L["carr_H"] + 1, [car]))
        step("carriage cb", lambda: holes_z(comp, "FA carriage cb", cpts, "gr_m3_cb", cross_bot - 1, -L["carr_H"] - 3, [car]))
        for i, (bx, by) in enumerate(bolts):
            step(f"slot {i}", lambda bx=bx, by=by, i=i: box(comp, f"FA slot {i}", bx - 1.7, bx + 1.7, by - 2.7, by + 2.7, cross_bot - 1, gb + 0.5, FO.CutFeatureOperation, [car]))
        def carrier_ch():
            ed = OC.create()
            for e in face_loop_edges(car, planar_at("Z", cross_bot)):
                g = e.geometry
                if not isinstance(g, adsk.core.Line3D):
                    continue
                a_, b_ = g.startPoint, g.endPoint
                on = lambda p: abs(p.x * 10 - xo) < 1e-3 or abs(p.y * 10 + 23) < 1e-3 or abs(p.y * 10 - yleg1) < 1e-3
                if on(a_) and on(b_) and (abs(a_.x - b_.x) < 1e-7 or abs(a_.y - b_.y) < 1e-7):
                    ed.add(e)
            return chamfer_set(comp, ed, "2 mm")
        step("carrier chamfers", carrier_ch)

    # ---------------- B side: identical parts rotated 180 deg ----------------
    if rackA:
        step("rack B", lambda: copy_rot180(comp, rackA, "Rack B"))
    if car:
        step("finger B", lambda: copy_rot180(comp, car, "Finger B"))
    if body(comp, "Pad A"):
        step("pad B", lambda: copy_rot180(comp, body(comp, "Pad A"), "Pad B"))

    # ---------------- reference (bought) bodies ----------------
    for sy, tag in ((1, "A"), (-1, "B")):
        ry = sy * L["rail_y"]
        rb = step(f"rail {tag}", lambda ry=ry, tag=tag: box(comp, f"REF rail {tag}", -L["rail_L"] / 2, L["rail_L"] / 2, ry - L["rail_W"] / 2, ry + L["rail_W"] / 2, -L["rail_H"], 0))
        if rb:   # holes every rail_P from rail_E (E EST), Ø6 x 3.5 counterbore from the free face (CPC L010998), ball grooves stylised
            hp = [(-L["rail_L"] / 2 + L["rail_E"] + k * L["rail_P"], ry) for k in range(9)]
            step(f"rail cb {tag}", lambda hp=hp, rb=rb, tag=tag: holes_z(comp, f"REF rail {tag} cb", hp, "6 mm", -L["rail_H"] - 1, -L["rail_H"] + 3.5, [rb]))
            step(f"rail hole {tag}", lambda hp=hp, rb=rb, tag=tag: holes_z(comp, f"REF rail {tag} hole", hp, "3.5 mm", -L["rail_H"] - 1, 1, [rb]))
            for gs in (1, -1):
                yg = ry + gs * L["rail_W"] / 2
                step(f"rail groove {tag}{gs}", lambda yg=yg, gs=gs, rb=rb: box(comp, "REF rail groove", -L["rail_L"] / 2 - 1, L["rail_L"] / 2 + 1, min(yg, yg - gs * 0.6), max(yg, yg - gs * 0.6), -3.6, -2.4, FO.CutFeatureOperation, [rb]))
        cxx = sy * (jx - L["leg_X"] / 2)
        cb = step(f"carriage {tag}", lambda cxx=cxx, ry=ry, tag=tag: box(comp, f"REF carriage {tag}", cxx - L["carr_L"] / 2, cxx + L["carr_L"] / 2, ry - L["carr_W"] / 2, ry + L["carr_W"] / 2, -L["carr_H"], -1.6))
        if cb:
            step(f"carriage channel {tag}", lambda cxx=cxx, ry=ry, cb=cb: box(comp, f"REF channel {tag}", cxx - 20, cxx + 20, ry - L["rail_W"] / 2 - 0.5, ry + L["rail_W"] / 2 + 0.5, -L["rail_H"] - 0.5, -1.0, FO.CutFeatureOperation, [cb]))
            cp = [(cxx + ix * L["carr_P1"] / 2, ry + iy * L["carr_P2"] / 2) for ix in (1, -1) for iy in (1, -1)]
            step(f"carriage M3 {tag}", lambda cp=cp, cb=cb, tag=tag: holes_z(comp, f"REF carriage {tag} M3", cp, "2.5 mm", -L["carr_H"] - 1, -L["carr_H"] + 3.0, [cb]))
            for se in (1, -1):   # end seal lines, stylised: 0.4 groove 1.5 in from each end, bottom and both sides
                xs = cxx + se * (L["carr_L"] / 2 - 1.5)
                step(f"seal line {tag}{se} b", lambda xs=xs, ry=ry, cb=cb: box(comp, "REF seal line", xs - 0.2, xs + 0.2, ry - L["carr_W"] / 2 - 1, ry + L["carr_W"] / 2 + 1, -L["carr_H"] - 1, -L["carr_H"] + 0.4, FO.CutFeatureOperation, [cb]))
                for ys in (1, -1):
                    yo = ry + ys * L["carr_W"] / 2
                    step(f"seal line {tag}{se}{ys}", lambda xs=xs, yo=yo, ys=ys, cb=cb: box(comp, "REF seal line", xs - 0.2, xs + 0.2, (yo - 0.4) if ys > 0 else (yo - 1.0), (yo + 1.0) if ys > 0 else (yo + 0.4), -L["carr_H"] - 1, -1.0, FO.CutFeatureOperation, [cb]))
    step("servo", lambda: box(comp, "REF servo SM40BL", sx0, sx1, -L["srv_W"] / 2, L["srv_W"] / 2, pT, srv_top))
    s = Sk(comp, comp.xYConstructionPlane, "REF horn sk"); s.circle(0, 0, 0, "gr_horn_D")
    pr = s.done(); step("horn", lambda: ext(comp, s, pr, "Z", horn_z, pT, FO.NewBodyFeatureOperation, "REF horn"))
    step("board", lambda: box(comp, "REF FE-URT-1", -17.0, 38.8, hy - 1.0, hy - 1.0 + 11.5, pT + 0.6, pT + 37.2))   # r7: board against the pocket top (worst case)

    # ---------------- colours by function ----------------
    def colours():
        lib = app.materialLibraries.itemByName("Fusion Appearance Library")
        base = None
        for i in range(lib.appearances.count):
            a = lib.appearances.item(i)
            if "plastic" in a.name.lower() and "glossy" not in a.name.lower():
                base = a; break
        groups = {"GR body": ((180, 210, 40), ["Base plate", "Housing"]),
                  "GR fingers": ((40, 40, 44), ["Finger A", "Finger B"]),
                  "GR drive": ((225, 225, 225), ["Pinion", "Horn adapter", "Rack A", "Rack B"]),
                  "GR pads": ((235, 120, 30), ["Pad A", "Pad B"]),
                  "GR adapter": ((200, 40, 40), ["Adapter"]),
                  "GR reference": ((150, 150, 160), [n for n in [comp.bRepBodies.item(i).name for i in range(comp.bRepBodies.count)] if n.startswith("REF")])}
        for gname, (rgb, names) in groups.items():
            ap = design.appearances.itemByName(gname) or design.appearances.addByCopy(base, gname)
            for pi in range(ap.appearanceProperties.count):
                p = ap.appearanceProperties.item(pi)
                if isinstance(p, adsk.core.ColorProperty) and p.name.lower().startswith("color"):
                    p.value = adsk.core.Color.create(rgb[0], rgb[1], rgb[2], 255)
            for n in names:
                bb = comp.bRepBodies.itemByName(n)
                if bb:
                    bb.appearance = ap
    step("colours", colours)

    # ---------------- report ----------------
    nfc = 0
    for i in range(comp.sketches.count):
        sk = comp.sketches.item(i)
        if not sk.isFullyConstrained:
            nfc += 1
            REP.append(f"NOT fully constrained: {sk.name}")
    REP.append(f"sketches {comp.sketches.count}, not fully constrained {nfc}")
    for i in range(comp.bRepBodies.count):
        b = comp.bRepBodies.item(i)
        bb = b.boundingBox
        REP.append(f"body {b.name}: vol {b.volume * 1000:.1f} mm3 lumps {b.lumps.count} "
                   f"bbox X[{bb.minPoint.x*10:.2f},{bb.maxPoint.x*10:.2f}] Y[{bb.minPoint.y*10:.2f},{bb.maxPoint.y*10:.2f}] Z[{bb.minPoint.z*10:.2f},{bb.maxPoint.z*10:.2f}]")
    REP.append("FAILURES: " + ("; ".join(FAIL) if FAIL else "none"))
    return "\n".join(REP), REP
