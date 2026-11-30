"""Transverse gear and rack profiles for the herringbone set (generator; fixed geometry in Fusion).
Pinion: tooth gap centred on +Y at angle 0 rotation. Rack A: pitch line y = +rp, teeth toward -Y,
tooth centres at x = k * pt. Units mm."""
import math

def params(mn=2.0, z=16, beta_deg=25.0, bl=0.15):
    b = math.radians(beta_deg)
    mt = mn / math.cos(b)
    at = math.atan(math.tan(math.radians(20)) / math.cos(b))
    rp = mt * z / 2
    return dict(mn=mn, z=z, b=b, mt=mt, at=at, rp=rp, rb=rp * math.cos(at), ra=rp + mn,
                rf=rp - 1.25 * mn, pt=math.pi * mt, bl=bl)

def inv(a):
    return math.tan(a) - a

def pinion_points(g, n_flank=8, n_tip=3, n_root=3):
    z, rp, rb, ra, rf, at = g["z"], g["rp"], g["rb"], g["ra"], g["rf"], g["at"]
    s = math.pi * g["mt"] / 2 - 2 * g["bl"]          # transverse tooth thickness at pitch, thinned for backlash
    psi = s / (2 * rp)
    def half(r):                                      # half angular thickness at radius r (r >= rb)
        return psi + inv(at) - inv(math.acos(min(1.0, rb / r)))
    r0 = max(rb, rf)
    rs = [r0 + (ra - r0) * (i / n_flank) ** 1.0 for i in range(n_flank + 1)]
    pts = []
    for k in range(z):
        c = math.pi / 2 + math.pi / z + 2 * math.pi * k / z  # tooth centre angle
        h0, ha = half(r0), half(ra)
        # root arc from previous gap centre to this tooth's root corner
        g_prev = c - math.pi / z
        for i in range(n_root):
            a = g_prev + (c - h0 - g_prev) * i / n_root
            pts.append((rf * math.cos(a), rf * math.sin(a)))
        if rb > rf:
            pts.append((rf * math.cos(c - h0), rf * math.sin(c - h0)))
        for r in rs:                                  # leading flank (lower angle side) up
            a = c - half(r); pts.append((r * math.cos(a), r * math.sin(a)))
        for i in range(1, n_tip):
            a = c - ha + 2 * ha * i / n_tip; pts.append((ra * math.cos(a), ra * math.sin(a)))
        for r in reversed(rs):                        # trailing flank down
            a = c + half(r); pts.append((r * math.cos(a), r * math.sin(a)))
        if rb > rf:
            pts.append((rf * math.cos(c + h0), rf * math.sin(c + h0)))
        for i in range(1, n_root):
            a = c + h0 + ((c + math.pi / z) - (c + h0)) * i / n_root
            pts.append((rf * math.cos(a), rf * math.sin(a)))
    # drop near-duplicates
    out = []
    for p in pts:
        if not out or math.dist(p, out[-1]) > 1e-4:
            out.append(p)
    if math.dist(out[0], out[-1]) < 1e-4:
        out.pop()
    return out

def rack_points(g, x0, x1, back):
    """Closed rack outline (rack A): teeth toward -Y, pitch line at y=rp. x0..x1 body extent."""
    rp, mn, pt, at = g["rp"], g["mn"], g["pt"], g["at"]
    ytip, yroot, yback = rp - mn, rp + 1.25 * mn, rp + 1.25 * mn + back
    ht = pt / 4 - mn * math.tan(at)                  # half width at tip
    hr = pt / 4 + 1.25 * mn * math.tan(at)            # half width at root
    pts = [(x0, yback)]
    k0 = math.ceil((x0 + hr) / pt); k1 = math.floor((x1 - hr) / pt)
    pts.append((x0, yroot))
    for k in range(k0, k1 + 1):
        xc = k * pt
        pts += [(xc - hr, yroot), (xc - ht, ytip), (xc + ht, ytip), (xc + hr, yroot)]
    pts += [(x1, yroot), (x1, yback)]
    out = []
    for p in pts:
        if not out or math.dist(p, out[-1]) > 1e-4:
            out.append(p)
    return out
