"""r7 checks: motion sweep and assembly-sequence (DFMA) probes. Read-only on the design."""
import math
import adsk.core, adsk.fusion
P3 = adsk.core.Point3D; V3 = adsk.core.Vector3D
def mm(v): return v * 0.1

def check(app):
    d = adsk.fusion.Design.cast(app.activeProduct); c = d.rootComponent
    tb = adsk.fusion.TemporaryBRepManager.get()
    B = {c.bRepBodies.item(i).name: c.bRepBodies.item(i) for i in range(c.bRepBodies.count)}
    out = []
    def tcopy(n): return tb.copy(B[n])
    def vol_int(a, b):
        try:
            x = tb.copy(a); tb.booleanOperation(x, b, adsk.fusion.BooleanTypes.IntersectionBooleanType)
            return x.volume * 1000
        except Exception:
            return 0.0
    def moved(n, dx=0, dy=0, dz=0, rot=0):
        b = tcopy(n); m = adsk.core.Matrix3D.create()
        if rot:
            m.setToRotation(rot, V3.create(0, 0, 1), P3.create(0, 0, 0))
            tb.transform(b, m); m = adsk.core.Matrix3D.create()
        m.translation = V3.create(mm(dx), mm(dy), mm(dz)); tb.transform(b, m); return b
    def cyl(x, y, z0, z1, dia, axis="Z"):
        if axis == "Z":
            return tb.createCylinderOrCone(P3.create(mm(x), mm(y), mm(z0)), mm(dia / 2), P3.create(mm(x), mm(y), mm(z1)), mm(dia / 2))
        if axis == "Y":   # x, z given; y0,y1 in z0,z1
            return tb.createCylinderOrCone(P3.create(mm(x), mm(z0), mm(y)), mm(dia / 2), P3.create(mm(x), mm(z1), mm(y)), mm(dia / 2))
    rp = 17.654
    static = ["Base plate", "Housing", "Adapter", "REF rail A", "REF rail B", "REF servo SM40BL", "REF FE-URT-1"]
    movA = ["Finger A", "Rack A", "REF carriage A", "Pad A"]
    movB = ["Finger B", "Rack B", "REF carriage B", "Pad B"]
    worst = []
    for dd in (-31.55, -20.0, -10.0, 0.0, 10.0, 20.0, 25.0):
        mA = [moved(n, dx=dd) for n in movA]; mB = [moved(n, dx=-dd) for n in movB]
        pin = moved("Pinion", rot=-dd / rp)
        hits = []
        for nm, b in list(zip(movA, mA)) + list(zip(movB, mB)):
            for s in static:
                if s.startswith("REF rail") and nm.startswith("REF carriage"):
                    continue
                v = vol_int(b, B[s])
                if v > 0.001: hits.append(f"{nm}x{s} {v:.3f}")
        for na, ba in zip(movA, mA):
            for nb, bb in zip(movB, mB):
                v = vol_int(ba, bb)
                if v > 0.001: hits.append(f"{na}x{nb} {v:.3f}")
        for nm, b in (("Rack A", mA[1]), ("Rack B", mB[1]), ("Finger A", mA[0]), ("Finger B", mB[0])):
            v = vol_int(pin, b)
            if v > 0.001: hits.append(f"Pinion x {nm} {v:.3f}")
        out.append(f"sweep d={dd:+.2f}: " + ("clear" if not hits else "; ".join(hits)))
        if hits: worst.append(dd)
    # finger-face gap at the two ends of travel (foam faces)
    out.append(f"jaw: foam face gap open = {2*(30+31.55-5):.2f} mm, closed = {2*(30-25-5):.2f} mm (derived)")
    # ---------- assembly-sequence probes ----------
    def probe(label, tool, against):
        hits = []
        for s in against:
            v = vol_int(tool, B[s])
            if v > 0.001: hits.append(f"{s} {v:.2f}")
        out.append(f"{'PASS' if not hits else 'FAIL'} {label}" + ("" if not hits else ": " + "; ".join(hits)))
    o6 = 20 / math.sqrt(2)
    for sx in (1, -1):
        for sy in (1, -1):
            probe(f"S1 M6 head+driver path ({sx*o6:.1f},{sy*o6:.1f}) Z 0..92, dia 11", cyl(sx*o6, sy*o6, 0, 91.9, 11.0), ["Adapter"])
    for (x, y) in [(-16.0, 28.0), (-16.0, -28.0), (36.0, 24.0), (36.0, -24.0)]:
        probe(f"S2 cap M4 head + key from above ({x},{y}) Z 62.1..98 (robot face), dia 8", cyl(x, y, 62.1, 98.0, 8.0), ["Adapter"])
        probe(f"S2 cap M4 shank below roof ({x},{y}) Z 41..48, dia 4.5, servo fitted", cyl(x, y, 41.0, 47.9, 4.5), ["REF servo SM40BL"])
    hit = []
    for dz in (-60, -45, -30, -15, -5, -1):
        v = vol_int(moved("REF servo SM40BL", dz=dz), B["Housing"])
        if v > 0.001: hit.append(f"dz {dz}: {v:.2f}")
    out.append(("PASS" if not hit else "FAIL") + " S3 servo inserted straight up from below into hung housing" + ("" if not hit else ": " + "; ".join(hit)))
    side = [(4.0, 23.0), (28.0, 23.0), (28.0, 35.0)]
    for (x, z) in side:
        for sy in (1, -1):
            y0 = sy * 18.55; y1 = sy * 80
            t = tb.createCylinderOrCone(P3.create(mm(x), mm(y0), mm(z)), mm(2.6), P3.create(mm(x), mm(y1), mm(z)), mm(2.6))
            probe(f"S3 servo screw M2.5 driver along Y{'+' if sy>0 else '-'} at X {x} Z {z}, dia 5.2", t, ["Housing"])
    for (x, y) in [(-27.0, 8.0), (-27.0, -8.0), (47.0, 12.0), (47.0, -12.0)]:
        probe(f"S4 foot M4 head+driver from below ({x},{y}) Z -100..3.4, dia 8", cyl(x, y, -100, 3.4, 8.0), ["Base plate"])
        hx = None
        for ang in (0.0, 60.0, 120.0):   # hex nut AF 7.0, corners along Y = intersection of three slabs
            a_ = math.radians(ang)
            sl = tb.createBox(adsk.core.OrientedBoundingBox3D.create(P3.create(mm(x), mm(y), mm(35.3)), V3.create(math.cos(a_), math.sin(a_), 0), V3.create(-math.sin(a_), math.cos(a_), 0), mm(7.0), mm(12.0), mm(39.4)))
            if hx is None: hx = sl
            else: tb.booleanOperation(hx, sl, adsk.fusion.BooleanTypes.IntersectionBooleanType)
        probe(f"S4 foot nut drop-in from above ({x},{y}) Z 15.6..55, hex nut AF 7.0", hx, ["Housing", "Adapter", "REF FE-URT-1"])
    for x in (-80, -40, 0, 40, 80):
        for sy in (1, -1):
            probe(f"S5 rail M3 driver from below ({x},{sy*42}) Z -100..-5.6, dia 6 (carriage moved aside)", cyl(x, sy*42, -100, -5.6, 6.0), ["Base plate"])
    o3 = 14.3 / (2 * math.sqrt(2))
    for sx in (1, -1):
        for sy in (1, -1):
            probe(f"S6 horn M3 head+driver from below ({sx*o3:.2f},{sy*o3:.2f}) Z -100..-9.6, dia 5.8", cyl(sx*o3, sy*o3, -100, -9.6, 5.8), ["Base plate", "Pinion"])
    probe("S6 horn adapter + pinion pass up through plate opening (dia 24 hub, Z -40..12)", cyl(0, 0, -40, 12, 24.0), ["Base plate"])
    cx = -43.0
    for ix in (1, -1):
        for iy in (1, -1):
            probe(f"S7 carriage M3 driver from below finger A ({cx+ix*5},{42+iy*7.5}) Z -100..-13.1, dia 6", cyl(cx+ix*5, 42+iy*7.5, -100, -13.1, 6.0), ["Finger A"])
    for bx in (-49.0, -37.0):
        probe(f"S8 rack M3 head+driver from below finger A ({bx},24.65) Z -100..-31.1, dia 6", cyl(bx, 24.65, -100, -31.1, 6.0), ["Finger A", "Base plate"])
    probe("S9 servo lead window +Y wall open over connector zone (probe X 0..20, Z 31..48 through wall)",
          tb.createBox(adsk.core.OrientedBoundingBox3D.create(P3.create(mm(10), mm(31), mm(39.5)), V3.create(1, 0, 0), V3.create(0, 1, 0), mm(18), mm(6), mm(15))), ["Housing"])
    for (x, y) in [(-16.0, 28.0), (-16.0, -28.0), (36.0, 24.0), (36.0, -24.0)]:   # roof nut slide-in along Y from the long wall
        y1 = 80.0 if y > 0 else -80.0
        t = tb.createBox(adsk.core.OrientedBoundingBox3D.create(P3.create(mm(x), mm((y + y1) / 2), mm(51.5)), V3.create(1, 0, 0), V3.create(0, 1, 0), mm(7.0), mm(abs(y1 - y)), mm(3.2)))
        probe(f"S11 roof M4 nut slide-in ({x},{y}) along Y, AF 7 x 3.2, board fitted", t, ["Housing", "REF FE-URT-1", "Adapter"])
    # ---------- polarisation: pattern rotated 180 deg about the housing centre (X 10) must not match ----------
    for nm, pts in (("cap screws", [(-16.0, 28.0), (-16.0, -28.0), (36.0, 24.0), (36.0, -24.0)]), ("foot screws", [(-27.0, 8.0), (-27.0, -8.0), (47.0, 12.0), (47.0, -12.0)])):
        rot = sorted((round(20.0 - x, 3), round(-y, 3)) for x, y in pts)
        mir = sorted((round(20.0 - x, 3), round(y, 3)) for x, y in pts)
        out.append(("PASS" if rot != sorted(pts) else "FAIL") + f" P1 {nm}: 180 deg rotated pattern does not match")
        out.append(f"P1 {nm}: mirror about X 10 matches: {mir == sorted(pts)} (mirror is not a physical assembly state)")
    # ---------- 0b checks ----------
    for dd, exp in ((-31.55, False), (-31.95, True)):
        v = vol_int(moved("REF carriage A", dx=dd), B["Base plate"])
        ok = (v > 0.001) == exp
        out.append(("PASS" if ok else "FAIL") + f" R1 carriage A at d={dd}: overlap with plate stop {v:.3f} mm3 (expected {'contact' if exp else 'clear'})")
    for tag, ry in (("A", 42.0), ("B", -42.0)):
        bad = []
        for x in (-90.0, 90.0):
            for y in (ry - 4.5, ry + 4.5):
                pc = B["Base plate"].pointContainment(P3.create(mm(x * 0.999), mm(y * 0.999), mm(0.3)))
                if pc != adsk.fusion.PointContainment.PointInsidePointContainment: bad.append(f"({x},{y})")
        out.append(("PASS" if not bad else "FAIL") + f" R2 rail {tag} corners over plate material" + ("" if not bad else ": " + " ".join(bad)))
    for n in ["Base plate", "Housing", "Adapter", "Pinion", "Horn adapter", "Rack A", "Finger A", "Pad A"]:
        small = sorted(f.area * 100 for f in B[n].faces if f.area * 100 < 2.0)
        out.append(f"F1 {n}: faces {B[n].faces.count}, under 2 mm2: {len(small)}" + ("" if not small else " " + ", ".join(f"{a:.2f}" for a in small[:12])))
    out.append(f"F2 load path minimum: fuse neck Ø13 = {math.pi * 6.5 ** 2:.1f} mm2 (deliberate fuse)")
    return "\n".join(out)
