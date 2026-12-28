#!/usr/bin/env python3
"""Builds assets/brand/3d/charly.glb: Charly as one rigged model with an animation for every pose.

    pip install numpy scipy scikit-image shapely mapbox_earcut svgpathtools
    python3 scripts/build-charly-3d.py [out.glb]

The face comes from public/brand/head.svg; every other shape is defined here. The same input gives the same
file, byte for byte. The look: flat paint, uneven brush lines, 12 held drawings a second; no lights, gradients
or shadows. Units: 1 is about half of Charly's height. Y is up, Charly faces +Z, and R is Charly's own right (-X)."""
import sys, re, json, struct
import numpy as np
from skimage.measure import marching_cubes
from scipy.spatial.transform import Rotation as Rot
from shapely.geometry import Polygon, box, MultiPolygon
from shapely.validation import make_valid
import mapbox_earcut as earcut
from svgpathtools import parse_path
from pathlib import Path
HOME = Path(__file__).resolve().parent.parent/'assets/brand/3d'
SVG, OUT = HOME.parent.parent.parent/'public/brand/head.svg', HOME/'charly.glb'
V = lambda *a: np.array(a, float)
HONEY, DARK, BLACK, CREAM, WHITE = '#FDB515', '#2A2627', '#050404', '#F9EBD7', '#FFFFFF'
LINE = .042                                   # outline thickness

def fold(f, v, n, d=.13): return np.clip(f(v+n*d)/d*1.15-.12, .22, 1.)[:, None]            # 1 on open surface, small inside a fold
def brush(v, n):                               # line weight of a loaded brush: heavier underneath, drifting along the stroke
    x, y, z = (v*[1, 1, 1]).T; w = np.sin(9.1*x+4.3*y+1.7)+np.sin(6.7*y-8.3*z+.4)+np.sin(7.9*z+5.1*x-2.2)+.6*np.sin(17*x-13*y+11*z)
    return LINE*np.clip(1+.11*w-.13*n[:, 1], .70, 1.34)[:, None]
# ---------- signed distance helpers ----------
def ell(p, c, r):
    q = (p-c)/r; k0 = np.linalg.norm(q, axis=-1); k1 = np.linalg.norm(q/r, axis=-1)
    return k0*(k0-1)/np.maximum(k1, 1e-9)
def cap(p, a, b, ra, rb):
    ab = b-a; t = np.clip(((p-a)@ab)/(ab@ab), 0, 1)
    return np.linalg.norm(p-a-t[..., None]*ab, axis=-1)-(ra+(rb-ra)*t)
def su(a, b, k):
    h = np.clip(.5+.5*(b-a)/k, 0, 1); return b*(1-h)+a*h-k*h*(1-h)
def tube(p, pts, rad, k=.02):
    d = None
    for i in range(len(pts)-1):
        e = cap(p, pts[i], pts[i+1], rad[i], rad[i+1]); d = e if d is None else su(d, e, k)
    return d
def grad(f, p, e=1e-3):
    g = np.stack([f(p+e*np.eye(3)[i])-f(p-e*np.eye(3)[i]) for i in range(3)], -1)
    return g/np.maximum(np.linalg.norm(g, axis=-1, keepdims=True), 1e-9)
def mesh(f, lo, hi, h):
    ax = [np.arange(l-2*h, u+3*h, h) for l, u in zip(lo, hi)]
    v, t, _, _ = marching_cubes(f(np.stack(np.meshgrid(*ax, indexing='ij'), -1)), 0)
    v = v*h+[a[0] for a in ax]
    for _ in range(2): n = grad(f, v); v = v-n*f(v)[:, None]*.9
    n = grad(f, v); c = np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]])
    if (c*n[t[:, 0]]).sum() < 0: t = t[:, ::-1]
    return v, n, t

# ---------- head ----------
def head(p):
    skull = ell(p, V(0, 1.55, -.02), V(.425, .40, .435))
    jowl = ell(p, V(0, 1.35, .05), V(.55, .27, .46))
    return su(skull, jowl, .10)
# ---------- body: surface of revolution with real stripe edges ----------
PROF = np.array([(.325, 0), (.33, .08), (.355, .19), (.41, .295), (.50, .375), (.62, .41), (.74, .395), (.86, .35),
                 (.97, .285), (1.06, .22), (1.13, .15), (1.16, 0)])
from scipy.interpolate import PchipInterpolator
_t = np.r_[0, np.cumsum(np.hypot(*np.diff(PROF, axis=0).T))]; _t /= _t[-1]
PY, PR = PchipInterpolator(_t, PROF[:, 0]), PchipInterpolator(_t, PROF[:, 1])
STRIPES = [.945, .775, .605]                  # edge heights at the sides; they dip at the front
def body():
    N = 72; th = np.linspace(0, 2*np.pi, N, endpoint=False); T = np.linspace(0, 1, 2001)
    ys, rs = PY(T), PR(T); cuts = []
    for e in STRIPES:
        cuts.append([T[np.argmin(abs(ys-(e-.20*(rs*np.cos(a)*.93)+0)))] for a in th])
    lev = [np.zeros(N)]+[np.array(c) for c in cuts[::-1]]+[np.ones(N)]
    dy, dr = np.gradient(ys, T), np.gradient(rs, T); out = []
    for i, (n, col) in enumerate(zip([18, 8, 8, 10], [HONEY, DARK, HONEY, DARK])):
        s = np.linspace(0, 1, n+1); s = s**1.0
        g = lev[i][None]*(1-s[:, None])+lev[i+1][None]*s[:, None]
        r, y = PR(g), PY(g); zs = .95
        v = np.stack([r*np.sin(th), y, r*np.cos(th)*zs], -1)
        a, b = np.interp(g, T, dy), -np.interp(g, T, dr)
        nn = np.stack([a*np.sin(th), b, a*np.cos(th)/zs], -1); nn /= np.linalg.norm(nn, axis=-1, keepdims=True)
        t = []
        for j in range(n):
            for k in range(N):
                q = [j*N+k, j*N+(k+1) % N, (j+1)*N+(k+1) % N, (j+1)*N+k]; t += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
        out.append((v.reshape(-1, 3), nn.reshape(-1, 3), np.array(t), col))
    return out

# ---------- flat shapes cut into a fine grid ----------
def grid_tri(poly, h):
    poly = make_valid(poly); x0, y0, x1, y1 = poly.bounds; vs, ts, idx = [], [], {}
    for i in range(int(np.floor(x0/h)), int(np.ceil(x1/h))):
        for j in range(int(np.floor(y0/h)), int(np.ceil(y1/h))):
            c = poly.intersection(box(i*h, j*h, (i+1)*h, (j+1)*h))
            for g in getattr(c, 'geoms', [c]):
                if g.geom_type != 'Polygon' or g.area < 1e-9: continue
                rings = [np.array(g.exterior.coords)[:-1]]+[np.array(r.coords)[:-1] for r in g.interiors]
                pts = np.vstack(rings); t = earcut.triangulate_float64(pts, np.cumsum([len(r) for r in rings])).reshape(-1, 3)
                m = []
                for p in pts:
                    k = (round(p[0], 6), round(p[1], 6))
                    if k not in idx: idx[k] = len(vs); vs.append(p)
                    m.append(idx[k])
                ts += [[m[a] for a in q] for q in t]
    v, t = np.array(vs), np.array(ts)
    p, q = v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]]; a = p[:, 0]*q[:, 1]-p[:, 1]*q[:, 0]; t[a < 0] = t[a < 0][:, ::-1]
    return v, t[abs(a) > 1e-12]
def zfront(x, y):
    lo, hi = np.zeros_like(x), np.ones_like(x)
    for _ in range(40):
        m = (lo+hi)/2; i = head(np.stack([x, y, m], -1)) < 0; lo = np.where(i, m, lo); hi = np.where(i, hi, m)
    return lo
# ---------- face, from the brand's own paths ----------
def face():
    src = open(SVG).read(); src = src[src.rindex('<g transform'):]      # the last group is the face, as trace-brand.py writes it
    P = []
    for m in re.finditer(r'<path d="([^"]+)"([^>]*)>', src):
        a = m[2]; path = parse_path(m[1]); pts = []
        for s in path: pts += [s.point(t) for t in np.linspace(0, 1, 2 if type(s).__name__ == 'Line' else 24, endpoint=False)]
        pts.append(path[-1].end); pts = [(p.real, p.imag) for p in pts]
        w = float(re.search(r'stroke-width="([^"]+)"', a)[1]) if 'stroke-width' in a else 0
        if 'fill="none"' in a:
            from shapely.geometry import LineString; g = LineString(pts).buffer(w/2, quad_segs=8)
        else:
            g = make_valid(Polygon(pts)).buffer(w/2, quad_segs=8)
        P.append((g, WHITE if '#FFFFFF' in a else BLACK))
    if len(P) != 11: sys.exit(f'{SVG}: the face has {len(P)} parts, and 11 are known here')
    # 0 browR 1 browL 2 whiteR 3 pupilR 4 lidR 5 whiteL 6 pupilL 7 lidL 8 nose 9 smile corner 10 mouth
    from shapely import affinity as A
    S = .0128
    def place(g, piv, to, sc=1., rot=5.):      # drawn in three-quarter view: undo tilt and foreshortening per feature
        g = A.translate(g, -piv[0], -piv[1]); g = A.rotate(g, rot, origin=(0, 0)); g = A.scale(g, S*sc, -S*sc, origin=(0, 0))
        return A.translate(g, *to)
    eR, eL = (82.8, 80), (109, 76)
    at = {0: (eR, (-.168, 1.56), 1), 1: (eL, (.168, 1.57), 1.14), 8: ((106.3, 87), (.03, 1.45), 1.1),
          9: ((92.7, 98), (.0, 1.305), .94), 10: ((92.7, 98), (.0, 1.305), .94)}
    for i in (2, 3, 4): at[i] = at[0]
    for i in (5, 6, 7): at[i] = at[1]
    res = []; layer = {2: 1, 5: 1, 3: 2, 6: 2, 4: 3, 7: 3}
    G = [place(g, at[i][0], at[i][1], at[i][2]) for i, (g, _) in enumerate(P)]
    ring = lambda d: Polygon([(p.real, p.imag) for q in parse_path(d) for p in (q.point(t) for t in np.linspace(0, 1, 24, endpoint=False))]).buffer(.8, quad_segs=6)   # open mouth and tongue, from wave.svg
    for d, col in (('M77.6 95.6C88 100 102 99.4 111.6 93.2C112.8 104.9 104 108 96.4 108C87.6 108 79.6 103.6 77.6 95.6Z', BLACK), ('M86 105.1Q91.4 104.0 96.4 104.3Q101.6 103.6 105.8 104.7Q102 107.2 96.4 107.2Q90 107.2 86 105.1Z', '#F0483E')):
        G.append(place(ring(d), (92.7, 98), (.0, 1.305), .94)); P.append((None, col))
    layer[11] = 2; layer[12] = 3; OPEN = G[11]
    def edge(g, x, low):                       # lower/upper boundary of a shape at x
        x0, _, x1, _ = g.bounds; o = []
        for q in np.clip(x, x0+1e-4, x1-1e-4):
            b = g.intersection(box(q-5e-5, -9, q+5e-5, 9)).bounds; o.append((b[1] if low else (b[1]+b[3])/2) if b else np.nan)
        return np.array(o)
    for i, (g, (_, col)) in enumerate(zip(G, P)):
        v, t = grid_tri(g, .02)
        def lift(x, y):
            p = np.stack([x, y, zfront(x, y)], -1); n = grad(head, p); return p+n*(.004+.0035*layer.get(i, 1)), n
        p, n = lift(v[:, 0], v[:, 1]); mo = np.zeros_like(p)
        if i in layer and i < 8:               # blink: everything folds onto a low arc
            w, l = (G[2], G[4]) if i < 5 else (G[5], G[7]); x = v[:, 0]
            x0, _, x1, _ = l.bounds; u = np.clip((x-x0)/(x1-x0), 0, 1); wb = w.bounds
            ends = l.bounds[1]+(l.bounds[3]-l.bounds[1])*(.25+.35*u)-.035; arc = ends-.052*(1-(2*u-1)**2)
            ty = arc+(v[:, 1]-edge(l, x, False))*(1.0 if i in (4, 7) else .03)
            mo = lift(x, ty)[0]-p; sm = ends+.030+.060*(1-(2*u-1)**2); hy = lift(x, sm+(v[:, 1]-edge(l, x, False))*(1.15 if i in (4, 7) else .03))[0]-p
        Z = np.zeros_like(p); M = [mo if i in (2, 3, 4) else Z, mo if i in (5, 6, 7) else Z]          # BlinkR, BlinkL
        up = lift(v[:, 0], v[:, 1]+.026)[0]-p; M += [up if i == 0 else Z, up if i == 1 else Z]          # BrowUpR, BrowUpL
        if i in (0, 1):                        # BrowFrown: down and together
            sg = 1 if i == 0 else -1; u = (v[:, 0]-g.centroid.x)*sg; M.append(lift(v[:, 0]+.012*sg, v[:, 1]-.022-.45*u)[0]-p)
        else: M.append(Z)
        if i in (9, 10): q = v[:, 0]/.2; M.append(lift(v[:, 0]*1.12, v[:, 1]+.030*q*q-.008)[0]-p)       # SmileWide
        else: M.append(Z)
        M.append(hy if i in layer and i < 8 else Z)                                                     # Happy: the upturned closed eyes
        if i == 10:                            # MouthOpen: the smile line retreats into the upper lip while the open mouth comes out of hiding
            x0, _, x1, _ = OPEN.bounds; x = np.clip(v[:, 0], x0+.012, x1-.012); hi = 2*edge(OPEN, x, False)-edge(OPEN, x, True); M.append(lift(x, hi-.006-.2*(edge(g, v[:, 0], False)-v[:, 1]))[0]-p)
        elif i > 10: sunk = p-n*.05; M.append(p-sunk); p = sunk
        else: M.append(Z)
        res.append((p, n, t, col, M))
    return res

# ---------- wing: an irregular hexagon, corners kept ----------
WING_O = V(0.022, .85, -.365)
def wing(s):
    hexa = Polygon([(.0, .19), (.0, -.18), (.45, -.45), (.93, -.28), (1.05, .11), (.54, .45)])
    hexa = hexa.buffer(-.10).buffer(.10, quad_segs=6)
    cup = lambda u, v: .05*np.sin(np.clip(u, 0, 1)*np.pi)-.06*v**2
    mid = hexa.buffer(-.034); L = mid.exterior.length; N = 110
    c = np.array([mid.exterior.interpolate(i*L/N).coords[0] for i in range(N)])
    d = np.roll(c, -1, 0)-np.roll(c, 1, 0); d /= np.linalg.norm(d, axis=1, keepdims=True); o = np.stack([d[:, 1], -d[:, 0]], -1)
    if ((c+o*.01-c.mean(0))*o).sum() < 0 or not Polygon(c+o*.02).area > Polygon(c).area: o = -o
    M = 10; vs, ns, ts = [], [], []
    for i in range(N):
        for k in range(M):
            a = 2*np.pi*k/M; rw = 1+.10*np.sin(i*.31+.8*s)+.07*np.sin(i*.73+2); q = c[i]+o[i]*.036*rw*np.cos(a)
            vs.append([q[0], q[1], .03*np.sin(a)+cup(*q)]); ns.append([o[i][0]*np.cos(a), o[i][1]*np.cos(a), 1.2*np.sin(a)])
            A, B, C, D = i*M+k, ((i+1) % N)*M+k, ((i+1) % N)*M+(k+1) % M, i*M+(k+1) % M; ts += [[A, B, C], [A, C, D]]
    rim = orient(np.array(vs), np.array(ns), np.array(ts))
    v, t = grid_tri(mid, .11); z = cup(v[:, 0], v[:, 1]); z0 = .012
    f = np.c_[v, z+z0]; b = np.c_[v, z-z0]; n = np.tile([0., 0, 1], (len(v), 1))
    pan = (np.vstack([f, b]), np.vstack([n, -n]), np.vstack([t, t[:, ::-1]+len(v)]))
    out = []
    R = Rot.from_euler('y', 24*s, degrees=True)
    for (v, n, t), col in ((rim, BLACK), (pan, CREAM)):
        m = np.array([s, 1, 1.]); v, n = v*m, n*m
        if s < 0: t = t[:, ::-1]
        out.append((R.apply(v)+WING_O*m, R.apply(n), t, col))
    return out
def orient(v, n, t):
    n = n/np.linalg.norm(n, axis=1, keepdims=True); c = np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]])
    f = (c*n[t[:, 0]]).sum(1) < 0; t = t.copy(); t[f] = t[f][:, ::-1]; return v, n, t

# ---------- antennae: his right one is long and folds in, the left one droops ----------
ANT = {'R': dict(stalk=[V(-.165, 1.74, -.13), V(-.30, 1.97, -.12), V(-.425, 2.17, -.06), V(-.40, 2.245, .0)], c=V(-.235, 2.335, .055), d=V(.84, .38, .36), r=V(.245, .092, .10)),
       'L': dict(stalk=[V(.115, 1.77, -.13), V(.18, 2.02, -.11), V(.29, 2.165, -.05), V(.39, 2.175, .02)], c=V(.50, 2.125, .07), d=V(.82, -.33, .44), r=V(.19, .088, .095))}
def split(v, n, t, g):                         # cut a mesh along g = 0 into two colours; both halves share the cut exactly
    v, n, g = [list(v), list(n), list(g)]; E = {}; A, B = [], []
    def cut(a, b):
        k = (min(a, b), max(a, b))
        if k not in E: u = g[a]/(g[a]-g[b]); E[k] = len(v); v.append(v[a]+(v[b]-v[a])*u); m = n[a]+(n[b]-n[a])*u; n.append(m/np.linalg.norm(m)); g.append(0.)
        return E[k]
    for a, b, c in t:
        q = [g[x] < 0 for x in (a, b, c)]; k = sum(q)
        if k in (0, 3): (A if k else B).append((a, b, c)); continue
        while q[0] == q[1] or q[0] == q[2]: a, b, c = b, c, a; q = q[1:]+q[:1]                 # a is alone on its side
        x, y = cut(a, b), cut(a, c); one, two = (A, B) if q[0] else (B, A); one.append((a, x, y)); two += [(x, b, c), (x, c, y)]
    return np.array(v), np.array(n), np.array(A), np.array(B)
def antenna(a):
    from scipy.interpolate import CubicSpline
    d = a['d']/np.linalg.norm(a['d']); y = V(0, 1, 0)-d*d[1]; y /= np.linalg.norm(y); B = np.stack([d, y, np.cross(d, y)], -1)
    tip = lambda p: ell((p-a['c'])@B, V(0, 0, 0), a['r']); us = np.linspace(0, 3, 28); q = CubicSpline([0, 1, 2, 3], np.array(a['stalk']))(us)
    f = lambda p: su(tube(p, q, np.linspace(.064, .050, 28), .02)+.004, tip(p), .035)
    P = np.array(a['stalk']); lo = np.minimum(P.min(0)-.09, a['c']-a['r'][0]-.02); hi = np.maximum(P.max(0)+.09, a['c']+a['r'][0]+.02)
    v, n, t = mesh(f, lo, hi, .021); v, n, A, B_ = split(v, n, t, np.maximum(-((v-a['c'])@d+.78*a['r'][0]), tip(v)-.05))
    e = np.linalg.norm(v[:, None]-q[None], axis=2); e = np.exp(-(e-e.min(1, keepdims=True))/.012); u = (e*us).sum(1)/e.sum(1)
    w1, w2 = ss(.7, 2.1, u), ss(1.9, 2.95, u); return v, n, A, B_, np.vstack([A, B_]), np.stack([1-w1, w1*(1-w2), w1*w2], 1), f
def seam(a):                                   # inked line where the antenna leaves the head
    p0, p1 = a['stalk'][0], a['stalk'][1]; u = unit(p1-p0); x = unit(np.cross(u, [0, 0, 1])); y = np.cross(u, x); o = []
    for k in np.arange(26)*2*np.pi/26:
        q = p0+(x*np.cos(k)+y*np.sin(k))*.058+u*np.linspace(-.05, .5, 400)[:, None]; i = np.nonzero(head(q) > 0)[0][0]; o.append(q[i])
    return ink(o, .016, True)

# ---------- limbs ----------
SH, EL, WR = .285, .595, .870                 # shoulder, elbow, wrist along x
AY = .965
# finger segments are longer than they are thick, so a fist can close without passing through itself
FR = .033
FING = [((.985, .067), (1.140, .114)), ((.995, .0), (1.160, .0)), ((.985, -.067), (1.140, -.114))]
TH = ((.905, .072), (.943, .214))
def arm(p):
    P = lambda q, z=0.: V(q[0], AY+q[1], z)
    d = tube(p, [V(.20, AY, 0), V(EL, AY, 0), V(WR, AY, 0)], [.066, .057, .052], .01)
    d = su(d, ell(p, V(.940, AY, 0), V(.098, .104, .050)), .03)
    f = np.minimum.reduce([cap(p, P(a), P(b), FR+.001, FR) for a, b in FING])
    return su(su(d, f, .014), cap(p, P(TH[0]), P(TH[1]), .037, .035), .018)
def ss(a, b, x): t = np.clip((x-a)/(b-a), 0, 1); return t*t*(3-2*t)
def arm_w(v):
    x, y = v[:, 0], v[:, 1]-AY; W = np.zeros((len(v), 11))
    e, w = ss(EL-.11, EL+.11, x), ss(WR-.05, WR+.03, x)
    segs = [TH]+FING; D = np.stack([np.linalg.norm(v[:, :2]-[a[0], AY+a[1]]-np.clip(((v[:, :2]-[a[0], AY+a[1]])@(np.subtract(b, a)))/(np.subtract(b, a)@np.subtract(b, a)), 0, 1)[:, None]*np.subtract(b, a), axis=1) for a, b in segs], 1)
    k = D.argmin(1); hand = np.zeros((len(v), 9)); hand[:, 0] = 1
    for i, (a, b) in enumerate(segs):
        d = np.subtract(b, a); L = np.hypot(*d); m = k == i; s = ((v[m][:, :2]-[a[0], AY+a[1]])@d)/L/L
        a1, a2 = ss(-.22, .28, s), ss(.32, .68, s)
        hand[m] = 0; hand[m, 0] = 1-a1; hand[m, 1+2*i] = a1*(1-a2); hand[m, 2+2*i] = a1*a2
    W[:, 0] = 1-e; W[:, 1] = e*(1-w); W[:, 2:] = hand*(e*w)[:, None]; return W/W.sum(1, keepdims=True)
HP, KN, AN = V(.135, .435, 0), V(.152, .285, .012), V(.168, .135, -.012)
def leg(p):
    d = tube(p, [HP, KN, AN, V(.172, .085, -.012)], [.074, .068, .062, .060], .01)
    return su(d, np.maximum(cap(p, V(.172, .076, -.02), V(.262, .080, .125), .070, .088), -p[..., 1]), .065)
def body_w(v):                                # hips, spine, chest, neck
    y = v[:, 1]; a, b, c = ss(.50, .70, y), ss(.70, .92, y), ss(1.02, 1.12, y)*.6
    return np.stack([1-a, a*(1-b), a*b*(1-c), a*b*c], 1)
def leg_w(v):
    y = v[:, 1]; k, a = 1-ss(KN[1]-.085, KN[1]+.085, y), 1-ss(AN[1]-.045, AN[1]+.085, y-.55*np.maximum(v[:, 2]-.045, 0))
    o = ss(-.02, .10, (v-[.222, 0, .068])@[.38, 0, .925])      # ball of the foot
    return np.stack([1-k, k*(1-a), k*a*(1-o), k*a*o], 1)
def mirror(m): v, n, t = m[:3]; f = np.array([-1, 1, 1]); return v*f, n*f, t[:, ::-1]

# ---------- skeleton (all joints axis-aligned at rest) ----------
TOE = V(.222, .055, .068)
J = [('Root', None, V(0, 0, 0)), ('Hips', 'Root', V(0, .50, 0)), ('Spine', 'Hips', V(0, .66, 0)), ('Chest', 'Spine', V(0, .84, 0)),
     ('Neck', 'Chest', V(0, 1.04, 0)), ('Head', 'Neck', V(0, 1.10, 0)), ('SocketHat', 'Head', V(0, 1.95, -.02)), ('SocketBack', 'Chest', V(0, .98, -.30)),
     ('WingR', 'Chest', WING_O*[-1, 1, 1]), ('WingL', 'Chest', WING_O)]
for s in 'RL':
    a = ANT[s]['stalk']; J += [('Antenna'+s, 'Head', a[0]), ('AntennaMid'+s, 'Antenna'+s, (a[1]+a[2])/2), ('AntennaTip'+s, 'AntennaMid'+s, a[3])]
for s, m in (('R', -1), ('L', 1)):
    q = lambda x, y, z=0.: V(m*x, AY+y, z)
    J += [('Clavicle'+s, 'Chest', q(.10, 0)), ('Arm'+s, 'Clavicle'+s, q(SH, 0)), ('Forearm'+s, 'Arm'+s, q(EL, 0)), ('Hand'+s, 'Forearm'+s, q(WR, 0)), ('SocketHand'+s, 'Hand'+s, q(.955, 0, .06))]
    for nm, (a, b) in zip(['Thumb', 'FingerA', 'FingerB', 'FingerC'], [TH]+FING):
        h = np.add(a, b)/2; J += [(nm+'1'+s, 'Hand'+s, q(*a)), (nm+'2'+s, nm+'1'+s, q(*h))]
    f = V(m, 1, 1); J += [('Leg'+s, 'Hips', HP*f), ('Shin'+s, 'Leg'+s, KN*f), ('Foot'+s, 'Shin'+s, AN*f), ('Toe'+s, 'Foot'+s, TOE*f)]
# how far each joint may bend away from rest, in degrees; written into the file as node extras
LIMIT = dict(Hips=30, Spine=20, Chest=20, Neck=25, Head=40, Wing=60, Antenna=30, AntennaMid=30, AntennaTip=35, Clavicle=20, Arm=120, Forearm=145, Hand=60,
             Thumb1=60, Thumb2=70, Finger1=90, Finger2=95, Leg=80, Shin=130, Foot=40, Toe=45)
def limit(n):
    b = n[:-1] if n[-1] in 'RL' else n; b = re.sub(r'Finger[ABC]', 'Finger', b); return LIMIT.get(b)
NAME = [j[0] for j in J]; POS = {j[0]: j[2] for j in J}; PAR = {j[0]: j[1] for j in J}

# ---------- poses ----------
I = Rot.identity(); eu = lambda x=0, y=0, z=0: Rot.from_euler('YXZ', [y, x, z], degrees=True)
def frame(xdir, zdir, m):                      # rotation taking the rest limb (m*x, palm +z) to the given directions
    x = np.array(xdir, float); x /= np.linalg.norm(x); z = np.array(zdir, float); z = z-x*(z@x); z /= np.linalg.norm(z)
    X = m*x; return Rot.from_matrix(np.stack([X, np.cross(z, X), z], -1))
def unit(v): v = np.array(v, float); return v/np.linalg.norm(v)
def align(a, b, k=1.):                         # shortest rotation from a to b, scaled by k
    a, b = unit(a), unit(b); c = np.cross(a, b); n = np.linalg.norm(c)
    return I if n < 1e-9 else Rot.from_rotvec(c/n*np.arctan2(n, a@b)*k)
def fingers(P, s, c, tc=None):                 # c = 0 open hand, 1 fist (or one value per finger): hinges only, nothing changes size
    m = 1 if s == 'L' else -1; f = V(m, 1, 1); cs = c if isinstance(c, tuple) else (c,)*3
    for n, (a, b), c in zip('ABC', FING, cs):
        sp = np.arctan2(b[1]-a[1], b[0]-a[0])*m
        P[f'Finger{n}1{s}'] = Rot.from_rotvec([0, -m*np.radians(6+72*c), 0])*Rot.from_rotvec([0, 0, -sp*c])
        P[f'Finger{n}2{s}'] = Rot.from_rotvec(np.array([-np.sin(sp), np.cos(sp), 0])*-m*np.radians(8+78*c))
    c = max(cs) if tc is None else tc; d = V(*np.subtract(TH[1], TH[0]), 0)*f; A = align(d, V(.12, .92, .36)*f, c); B = align(d, V(.90, .12, .42)*f, c)
    P['Thumb1'+s] = A; P['Thumb2'+s] = A.inv()*B
CUR = [None]; SWIVEL = {}
def room(p):                                   # clearance to torso and (upright) head for points in Chest space
    y = np.clip(p[:, 1], .33, 1.15); R = np.interp(y, PROF[:, 0], PROF[:, 1]); return np.minimum(np.hypot(p[:, 0], p[:, 2]/.95)-R, head(p-[0, -.01, 0]))
def swivel(s, S, u, a, h, w, T, m):            # once per clip and arm: turn the elbow to the roomiest natural angle near the requested one
    k = (CUR[0], s)
    if CUR[0] is None: return 0.
    if k not in SWIVEL:
        best = (9, 0.); q = np.linspace(.12, 1, 8)[:, None]
        for d in range(-90, 91, 6):
            E = S+u*a+Rot.from_rotvec(u*np.radians(d)).apply(w)*h; c = min((room(S+(E-S)*q)-.064).min(), (room(E+(T-E)*q)-.056).min())
            cost = 6*max(0, .055-c)+.0016*abs(d)+.25*max(0, E[1]-S[1]-.02)
            if cost < best[0]: best = (cost, np.radians(d))
        SWIVEL[k] = best[1]
    return SWIVEL[k]
def arm_pose(P, s, fdir, palm, curl, wrist=None, pole=None, upper=None, fore=None, thumb=None, shrug=0):
    """Chest space, mirrored for R. Either a wrist target with the way the elbow points, or both bone directions."""
    m = 1 if s == 'L' else -1; f = V(m, 1, 1); sh, fw = shrug if isinstance(shrug, tuple) else (shrug, 0); C = eu(z=m*sh, y=-m*fw); P['Clavicle'+s] = C; S = C.apply(POS['Arm'+s]-POS['Clavicle'+s])+POS['Clavicle'+s]; l1, l2 = EL-SH, WR-EL
    if wrist is not None:
        d = V(*wrist)*f-S; D = min(np.linalg.norm(d), (l1+l2)*.995); u = unit(d); a = (l1*l1-l2*l2+D*D)/(2*D); h = np.sqrt(max(l1*l1-a*a, 0))
        w = V(*pole)*f; w = unit(w-u*(w@u)); w = Rot.from_rotvec(u*swivel(s, S, u, a, h, w, S+u*D, m)).apply(w); E = S+u*a+w*h; T = S+u*D
    else: E = S+unit(V(*upper)*f)*l1; T = E+unit(V(*fore)*f)*l2
    x1, x2 = unit(E-S), unit(T-E); H = frame(V(*fdir)*f, V(*palm)*f, m)
    z2 = align(m*H.apply([1, 0, 0]), x2).apply(H.apply([0, 0, 1])); F = frame(x2, z2, m)          # forearm carries the hand's roll
    z1 = align(x2, x1).apply(z2); z0 = align(V(m, 0, 0), x1).apply([0, 0, 1]); U = frame(x1, unit(z1)*.35+unit(z0)*.65, m)   # upper arm takes a third
    P['Arm'+s] = C.inv()*U; P['Forearm'+s] = U.inv()*F; P['Hand'+s] = F.inv()*H; fingers(P, s, curl, thumb)
def plant(P, s, foot=(0, 0, 0), knee=(.35, 0, 1), toe=I):
    """Leg IK: keeps the foot where it stands while the body moves above it."""
    m = 1 if s == 'L' else -1; f = V(m, 1, 1); R = P.get('Hips', I); B = POS['Hips']+P.get('HipsT', 0)
    h = R.apply(HP*f-POS['Hips'])+B; a0 = AN*f+V(*foot)*f; l1, l2 = np.linalg.norm(KN-HP), np.linalg.norm(AN-KN)
    d = a0-h; D = min(np.linalg.norm(d), (l1+l2)*.9995); u = unit(d); a = (l1*l1-l2*l2+D*D)/(2*D); w = V(*knee)*f; w = unit(w-u*(w@u))
    k = h+u*a+w*np.sqrt(max(l1*l1-a*a, 0)); A = align((KN-HP)*f, k-h); S = align((AN-KN)*f, h+u*D-k)
    P['Leg'+s] = R.inv()*A; P['Shin'+s] = A.inv()*S; P['Foot'+s] = S.inv()*toe
# the fist rests one outline width off the hip, so the drawn line stays whole where they meet
HIP = dict(wrist=(.640, .715, .06), pole=(1, .35, -.55), fdir=(-.52, -.83, .16), palm=(-.45, .15, -.9), curl=1.)
def sn(t, k=1, ph=0): return np.sin(2*np.pi*(k*t+ph))
def blink(t, at, w=.045): return float(np.clip(1.5-abs(t-at)/w*1.5, 0, 1))
def antennae(P, t, k=1, a=1., back=0):         # base leads, tip follows a beat later
    for s, m in (('R', -1), ('L', 1)):
        o = .06*m; P['Antenna'+s] = eu(x=-back*.6+2.5*a*sn(t, k, o), z=1.5*a*sn(t, 2*k, o))
        P['AntennaMid'+s] = eu(x=-back*.7+2.5*a*sn(t, k, o-.08), z=2*a*sn(t, 2*k, o-.08)); P['AntennaTip'+s] = eu(x=-back*.5+3*a*sn(t, k, o-.16), z=2.5*a*sn(t, 2*k, o-.16))
def stand(P, t, sway=1.):                      # weight shifts over planted feet; the head stays level by countering the body
    P['HipsT'] = V(.016*sway*sn(t), -.012-.005*sway*sn(t, 2, .25), 0); P['Hips'] = eu(z=-2.2*sway*sn(t)); P['Spine'] = eu(x=.5*sn(t, 2), z=1.1*sway*sn(t, 1, -.02))
    P['Chest'] = eu(x=.8*sn(t, 2, -.03), z=1.1*sway*sn(t, 1, -.04)); P['Neck'] = eu(x=-.5*sn(t, 2, -.05), y=1.5*sn(t, 1, -.10)); P['Head'] = eu(x=-1-.8*sn(t, 2, -.07), z=1.2*sway*sn(t, 1, -.06), y=3*sn(t, 1, -.12))
    for s, m in (('R', -1), ('L', 1)): plant(P, s); P['Wing'+s] = eu(y=-m*(3+2*sn(t, 2, -.1)))
    antennae(P, t)
def idle(t):
    P = {}; stand(P, t)
    for s in 'RL': arm_pose(P, s, **HIP)
    P['blink'] = max(blink(t, .30), blink(t, .78)); return P
def wave(t):                                   # the forearm swings from the elbow, the hand trails it
    P = {}; stand(P, t, .6); arm_pose(P, 'R', **HIP); A = lambda d: (np.sin(np.radians(d)), np.cos(np.radians(d)), .12)
    w, lag = sn(t, 4), sn(t, 4, -.11); arm_pose(P, 'L', A(44+17*lag), (-.05, 0, 1), .0, upper=(.96, .02-.03*w, .20), fore=A(41+13*w), thumb=.35, shrug=7)
    P['Neck'] = eu(z=2); P['Head'] = eu(z=3.5-1.5*sn(t, 1), y=7, x=-2); P['blink'] = blink(t, .55); return P
def welcome(t):
    P = {}; stand(P, t); b = sn(t, 2)
    for s in 'RL':
        o = sn(t, 2, -.1); arm_pose(P, s, (1, .30+.10*o, .22), (.0, .30, 1), .05, upper=(1, -.22+.05*b, .30), fore=(1, .24+.09*b, .32), shrug=3+2*b)
    P['Head'] = eu(z=2.5*sn(t), x=-3); P['blink'] = blink(t, .4); return P
def flap(P, t, k, a=26, o=0, droop=0):         # fore-and-aft stroke; the blade twists as it reverses, as a bee's does
    for s, m in (('R', -1), ('L', 1)): P['Wing'+s] = eu(y=m*(o+a*sn(t, k)), x=7*sn(t, k, .25), z=-m*droop)
def hang(P, t, s, hip, knee, ankle, out, amp, k=1, ph=0):    # loose leg: each joint lags the one above
    m = 1 if s == 'L' else -1; o = ph*m
    P['Leg'+s] = eu(x=hip+amp*sn(t, k, o), z=m*out); P['Shin'+s] = eu(x=knee+amp*1.2*sn(t, k, o-.10)); P['Foot'+s] = eu(x=ankle+amp*.8*sn(t, k, o-.18)); P['Toe'+s] = eu(x=6+amp*.6*sn(t, k, o-.24))
def hover(t):
    P = {}; flap(P, t, 8, 24, 10); antennae(P, t, 1, 1.3, 3)
    P['Root'] = eu(z=2.5*sn(t), x=4); P['RootT'] = V(0, .28+.05*sn(t), 0); P['Spine'] = eu(x=1.2*sn(t, 1, -.1)); P['Chest'] = eu(x=1.2*sn(t, 1, -.14)); P['Head'] = eu(x=-4-1.2*sn(t, 1, -.1), z=-2.0*sn(t, 1, -.05), y=3*sn(t))
    for s in 'RL': hang(P, t, s, -6, 30, 14, 5, 4, 1, .08); arm_pose(P, s, **HIP)
    P['blink'] = blink(t, .6); return P
def fly(t):
    P = {}; flap(P, t, 8, 24, 18, 12); antennae(P, t, 2, 1.2, 9)
    P['Root'] = eu(x=48+2*sn(t), z=4*sn(t)); P['RootT'] = V(.03*sn(t), .55+.05*sn(t, 1, .25), -.62)
    P['Spine'] = eu(x=1.5*sn(t, 2)); P['Neck'] = eu(x=-8); P['Head'] = eu(x=-21+1.5*sn(t, 1, .3), z=-3*sn(t)); P['NeckT'] = V(0, .05, .08)   # neck cranes forward, clear of the wings
    arm_pose(P, 'L', (.80, 1, .18), (.1, -.25, 1), 1., upper=(.86, .52, .16), fore=(.76, .92, .16), shrug=8); arm_pose(P, 'R', **HIP)
    for s in 'RL': hang(P, t, s, 10, 14, 26, 4, 5, 2, .25)
    P['blink'] = blink(t, .5); return P
# ---------- props: each one hangs on its own bone and is scaled to zero unless its clip shows it ----------
from shapely.geometry import LineString, Point, MultiPolygon as MP
from shapely.geometry.polygon import orient as ccw
from shapely.ops import unary_union
from shapely import affinity as AF
GREY, STEEL, SLATE, PALE = '#A7A4AA', '#C9CEDD', '#8B8790', '#E0E7F6'
RED, ORANGE, AMBER, LIGHT, YELLOW = '#EA4535', '#FB7F12', '#F79400', '#FBC049', '#FFE27A'
VIOLET, LILAC, PLUM, NIGHT, SKY, GREEN, TAN = '#9A66D8', '#B492F2', '#6E4A8C', '#412758', '#A9CBF5', '#6DB313', '#C8AB82'
K = [1.]                                       # current prop size; outlines keep one weight whatever the size
def solid(f, lo, hi, col, h=.028, line=True): k = K[0]; v, n, t = mesh(lambda p: f(p/k)*k, V(*lo)*k, V(*hi)*k, h*k**.5); return [(v, n, t, col, False)]+([(v, n, t, BLACK, True)] if line else [])
def rbox(p, c, b, r=.02): q = abs(p-V(*c))-(V(*b)-r); return np.linalg.norm(np.maximum(q, 0), axis=-1)+np.minimum(q.max(-1), 0)-r
def cyl(p, a, b, r, e=.012):                   # rounded cylinder between two points
    a, b = V(*a), V(*b); L = np.linalg.norm(b-a); u = (b-a)/L; x = (p-(a+b)/2)@u; rad = np.linalg.norm(p-(a+b)/2-x[..., None]*u, axis=-1)
    d = np.stack([rad-(r-e), abs(x)-(L/2-e)], -1); return np.linalg.norm(np.maximum(d, 0), axis=-1)+np.minimum(d.max(-1), 0)-e
def ink(path, r=.013, closed=False):           # a drawn line in space
    p = np.array(path, float); q = np.roll(p, -1, 0)-np.roll(p, 1, 0) if closed else np.gradient(p, axis=0); q /= np.maximum(np.linalg.norm(q, axis=1, keepdims=True), 1e-9)
    up_ = np.where(abs(q[:, [2]]) > .9, [[1., 0, 0]], [[0., 0, 1]]); a = np.cross(q, up_); a /= np.linalg.norm(a, axis=1, keepdims=True); b = np.cross(q, a); M = 6; N = len(p)
    w = r*(1+.28*np.sin(np.arange(N)*.55+p[:, 0]*9)+(0 if closed else -.30*abs(np.linspace(-1, 1, N))**5)); th = np.arange(M)*2*np.pi/M
    n = (a[:, None]*np.cos(th)[None, :, None]+b[:, None]*np.sin(th)[None, :, None]).reshape(-1, 3); v = np.repeat(p, M, 0)+n*np.repeat(w, M)[:, None]; t = []
    for i in range(N if closed else N-1):
        for k in range(M): A, B, C_, D = i*M+k, ((i+1) % N)*M+k, ((i+1) % N)*M+(k+1) % M, i*M+(k+1) % M; t += [[A, C_, B], [A, D, C_]]
    t = np.array(t); f = np.cross(v[t[:, 1]]-v[t[:, 0]], v[t[:, 2]]-v[t[:, 0]]); t = t if (f*n[t[:, 0]]).sum() > 0 else t[:, ::-1]; return [(v, n, t, BLACK, False)]
def weld(v, n):                                # one shared normal per corner, so an outline never splits open
    _, i = np.unique(np.round(v, 5), axis=0, return_inverse=True); i = i.ravel(); m = np.zeros((i.max()+1, 3)); np.add.at(m, i, n); return (m/np.maximum(np.linalg.norm(m, axis=1, keepdims=True), 1e-9))[i]
def ring(c, r, axis='y', n=30, w=.012, scale=None):                # an inked circle around a round part
    a = np.arange(n)*2*np.pi/n; k = K[0]; e = {'y': (np.cos(a), 0*a, np.sin(a)), 'z': (np.cos(a), np.sin(a), 0*a), 'x': (0*a, np.cos(a), np.sin(a))}[axis] if isinstance(axis, str) else None
    if e is None: u = unit(axis); p = unit(np.cross(u, [0, 1, 0])); q = np.cross(u, p); pts = np.cos(a)[:, None]*p+np.sin(a)[:, None]*q
    else: pts = np.stack(e, -1)
    return ink((V(*c)+pts*r)*k, w, True)
def seg(a, b, n=9): return np.linspace(a, b, n)
def onto(f, xy, z=1., k=None):                 # lay a flat path on the front of a shape
    k = k or K[0]; p = np.c_[np.array(xy, float), np.full(len(xy), z)]
    for _ in range(200): p[:, 2] -= np.clip(f(p), 0, .05)*.7
    return p*k
def slab(poly, z0, z1, col, line=True, h=.09, bend=None):          # a flat shape with thickness and a drawn edge
    def ex(poly, z0, z1, flip):
        v, t = grid_tri(poly, h); k = len(v); vs = [np.c_[v, np.full(k, z1)], np.c_[v, np.full(k, z0)]]; ns = [np.tile([0., 0, 1], (k, 1)), np.tile([0., 0, -1], (k, 1))]; ts = [t, t[:, ::-1]+k]; k *= 2
        for g_ in getattr(poly, 'geoms', [poly]):
            g_ = ccw(g_)
            for r in [g_.exterior]+list(g_.interiors):
                c = np.array(r.segmentize(h).coords); a, b = c[:-1], c[1:]; d = b-a; n = np.stack([d[:, 1], -d[:, 0], 0*d[:, 0]], -1)/np.maximum(np.hypot(*d.T), 1e-9)[:, None]; m = len(a)
                vs.append(np.vstack([np.c_[a, np.full(m, z0)], np.c_[b, np.full(m, z0)], np.c_[b, np.full(m, z1)], np.c_[a, np.full(m, z1)]])); ns.append(np.tile(n, (4, 1)))
                i = np.arange(m)+k; ts += [np.stack([i, i+m, i+2*m], -1), np.stack([i, i+2*m, i+3*m], -1)]; k += 4*m
        v, n, t = np.vstack(vs), np.vstack(ns), np.vstack(ts)
        if bend: v = v.copy(); v[:, 2] += bend(v[:, 0], v[:, 1])
        return v, n, (t[:, ::-1] if flip else t)
    k = K[0]; poly = AF.scale(poly, k, k, origin=(0, 0)); z0, z1 = z0*k, z1*k; b0 = bend; bend = (lambda x, y: b0(x/k, y/k)*k) if b0 else None
    out = [(*ex(poly, z0, z1, False), col, False)]
    if line and z1-z0 > .034 and not bend:
        for g_ in getattr(poly, 'geoms', [poly]):
            for rg in [g_.exterior]+list(g_.interiors):
                m = max(int(rg.length/.03), 8); c = np.array([rg.interpolate(i*rg.length/m).coords[0] for i in range(m)])
                for z in (z0, z1): out += ink(np.c_[c, np.full(m, z)], .011, True)
    if line: out.append((*ex(poly.buffer(LINE, quad_segs=4), z0-LINE*.8, z1+LINE*.8, True), BLACK, 'hull'))
    return out
def move(parts, R=None, t=(0, 0, 0)):
    return [((R.apply(p[0]) if R is not None else p[0])+V(*t)*K[0], R.apply(p[1]) if R is not None else p[1], *p[2:]) for p in parts]
rect = lambda x0, y0, x1, y1, r=.0: box(x0+r, y0+r, x1-r, y1-r).buffer(r, quad_segs=4) if r else box(x0, y0, x1, y1)
stroke = lambda pts, w: LineString(pts).buffer(w/2, quad_segs=4)
def hexagon(x, y, r, a=0): return Polygon([(x+r*np.cos(np.radians(a+60*i)), y+r*np.sin(np.radians(a+60*i))) for i in range(6)])
def gearshape(r=.20, hole=.07, n=8): return unary_union([Point(0, 0).buffer(r*.80, quad_segs=10)]+[AF.rotate(Polygon([(-.050, 0), (.050, 0), (.036, r), (-.036, r)]), 360*i/n, origin=(0, 0)) for i in range(n)]).buffer(-.008).buffer(.008).difference(Point(0, 0).buffer(hole, quad_segs=8))
def heart(s): 
    a = np.linspace(0, 2*np.pi, 60, endpoint=False); return Polygon(np.c_[16*np.sin(a)**3, 13*np.cos(a)-5*np.cos(2*a)-2*np.cos(3*a)-np.cos(4*a)]*s/16).buffer(0)
def rays(col, pts, w=.045): return sum([slab(stroke(p, w), -.02, .02, col, line=False) for p in pts], [])
MARK = [[(-.10, .06), (-.06, .30)], [(.05, .0), (.20, .19)], [(.12, -.13), (.33, -.06)]]
PROP = {}                                      # name: (parent joint, rest position in that joint's rest space, parts)
C = lambda n, pos, parts: PROP.__setitem__(n, ('Chest', V(*pos), parts))
def build_props():
    R0 = lambda **k: eu(**k); GRIP = V(.965, AY, .082); H = lambda n, parts: PROP.__setitem__(n, ('HandL', GRIP, parts))
    Rt = lambda n, pos, parts: PROP.__setitem__(n, ('Root', V(*pos), parts)); Hd = lambda n, parts, pos=(0, 1.5, 0): PROP.__setitem__(n, ('Head', V(*pos), parts))
    K[0] = 1.3
    front = (0, .74, .72)
    cube = lambda b: solid(lambda p: rbox(p, (0, 0, 0), (b, b, b), .02), (-b,)*3, (b,)*3, HONEY, .035)+move(slab(rect(-b+.02, -b+.02, b-.02, b-.02, .01), 0, .006, LIGHT, False), Rot.from_euler('x', -90, degrees=True), (0, b-.001, 0))+sum([ink(seg(V(*p)*(b-.006)*K[0], V(*q)*(b-.006)*K[0], 12), .017) for p in [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)] for q in [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)] if p < q and sum(i != j for i, j in zip(p, q)) == 1], [])
    C('Box', front, cube(.18)); C('BoxSmall', (0, .76+.385, .70), cube(.115))
    board = slab(rect(-.20, -.27, .20, .27, .03), -.015, .015, WHITE)
    tick = lambda x, y: slab(Point(x, y).buffer(.055, quad_segs=6), .015, .021, GREEN, False)+slab(stroke([(x-.028, y+.002), (x-.006, y-.022), (x+.032, y+.024)], .018), .021, .025, WHITE, False)
    C('Clipboard', front, board+slab(rect(-.08, .23, .08, .30, .02), .012, .04, TAN)+tick(-.10, .10)+tick(-.10, -.08)+slab(stroke([(.0, .10), (.12, .10)], .03), .015, .021, BLACK, False)+slab(stroke([(.0, -.08), (.12, -.08)], .03), .015, .021, BLACK, False))
    cells = []
    for i in range(4):
        for j in range(2): cells += slab(rect(-.155+i*.082, .02-j*.095, -.093+i*.082, .085-j*.095, .01), .015, .021, ORANGE if (i, j) in ((2, 0), (3, 0), (1, 1)) else TAN, False)
    rings = sum([solid(lambda p, x=x: np.hypot(np.hypot(p[..., 1]-.25, p[..., 2])-.035, p[..., 0]-x)-.013, (x-.02, .19, -.06), (x+.02, .31, .06), GREY, .016) for x in (-.1, 0, .1)], [])
    C('Calendar', front, slab(rect(-.21, -.23, .21, .24, .03), -.015, .015, WHITE)+slab(rect(-.205, .12, .205, .235, .02), .013, .021, TAN, False)+cells+rings)
    K[0] = 1.25
    def laptop(lid, logo):                     # hinge at the far side; the lid's back faces the viewer
        base = solid(lambda p: rbox(p, (0, 0, -.13), (.23, .014, .14), .012), (-.23, -.02, -.27), (.23, .02, .01), STEEL, .028)
        keys = move(slab(rect(-.19, -.08, .19, .08, .01), 0, .004, SLATE, False), Rot.from_euler('x', -90, degrees=True), (0, .013, -.15))
        return base+keys+move(slab(rect(-.23, .0, .23, .31, .025), -.012, .012, lid)+slab(rect(-.205, .03, .205, .285, .01), -.018, -.011, '#2A2627', False)+logo, Rot.from_euler('x', 14, degrees=True), (0, .012, .02))
    lg = lambda g_: slab(g_, .012, .018, WHITE, False)
    y = .16; C('LaptopCode', (0, .52, .72), laptop(SLATE, lg(stroke([(-.065, y+.045), (-.11, y), (-.065, y-.045)], .02))+lg(stroke([(.022, y+.055), (-.022, y-.055)], .02))+lg(stroke([(.065, y+.045), (.11, y), (.065, y-.045)], .02))))
    C('Laptop', (0, .52, .72), laptop(GREY, lg(Point(0, y).buffer(.032, quad_segs=6)))); C('LaptopHive', (0, .52, .72), laptop('#9F8CB4', sum([lg(Point(a, b).buffer(.034, quad_segs=6)) for a, b in ((0, y+.035), (-.04, y-.032), (.04, y-.032))], [])))
    K[0] = 1.4
    mug = lambda p: np.maximum(cyl(p, (0, -.12, 0), (0, .12, 0), .115), -cyl(p, (0, -.08, 0), (0, .2, 0), .09, .005))
    C('Mug', front, solid(mug, (-.12, -.13, -.12), (.12, .13, .12), WHITE, .02)+solid(lambda p: np.hypot(np.hypot(p[..., 0]*.0+(p[..., 2]-.125), p[..., 1])-.06, p[..., 0])-.02, (-.03, -.09, .10), (.03, .09, .22), WHITE, .018, False)+ring((0, .118, 0), .108)+sum([ink(np.stack([np.full(20, x), h_*np.sin(a_), .118+h_*1.0*np.cos(a_)], -1)*K[0], .010) for x in (-.020, .020) for h_ in (.082,) for a_ in [np.linspace(-1.45, 1.45, 20)]], [])+move(slab(Point(0, 0).buffer(.092, quad_segs=6), 0, .004, '#4A2E1F', False), Rot.from_euler('x', -90, degrees=True), (0, .085, 0)))
    wisp = lambda x, s: slab(stroke([(x+.022*np.sin(a*5.2), a*s) for a in np.linspace(0, 1, 12)], .026), -.012, .012, BLACK, False)
    C('Steam', (0, .92, .66), wisp(-.045, .17)+wisp(.045, .13))
    K[0] = 1.3
    hx = unary_union([hexagon(0, .125, .137, 30), hexagon(-.115, -.075, .137, 30), hexagon(.115, -.075, .137, 30)]).buffer(.004)
    C('Honeycomb', front, slab(hx.buffer(-.012), -.04, .04, HONEY)+sum([slab(hexagon(a, b, .137, 30).buffer(.002).difference(hexagon(a, b, .112, 30)), .038, .046, BLACK, False) for a, b in ((0, .125), (-.115, -.075), (.115, -.075))], []))
    C('Gear', front, slab(gearshape(), -.035, .035, STEEL)); C('GearDark', front, slab(gearshape(.20, .085), -.035, .035, GREY)+slab(Point(0, 0).buffer(.05, quad_segs=6), -.02, .02, PLUM, False))
    flask = lambda p: su(np.maximum(cap(p, V(0, -.12, 0), V(0, .10, 0), .165, .055), -.15-p[..., 1]), cyl(p, (0, .05, 0), (0, .20, 0), .05), .02)
    C('Flask', (0, .74, .66), solid(lambda p: np.minimum(np.maximum(flask(p), p[..., 1]*1-.0), 9), (-.18, -.16, -.18), (.18, .01, .18), VIOLET, .026)+solid(lambda p: np.maximum(flask(p)+.004, -p[..., 1]-.004), (-.13, -.01, -.13), (.13, .21, .13), PALE, .024)+solid(lambda p: cyl(p, (0, .195, 0), (0, .225, 0), .066), (-.07, .18, -.07), (.07, .24, .07), PALE, .02))
    C('Bubbles', (0, 1.02, .66), sum([solid(lambda p, c=c, r=r: np.linalg.norm(p-V(*c), axis=-1)-r, V(*c)-r, V(*c)+r, '#B086CF', .016) for c, r in (((-.05, .02, 0), .026), ((.05, .09, .02), .034), ((-.01, .18, 0), .020))], []))
    K[0] = 1.4
    def rocket(a, b):
        hull = lambda p: np.hypot(np.hypot(p[..., 0], p[..., 2]), 0)-np.interp(p[..., 1], [-.23, -.20, -.05, .08, .18, .26, .30], [.07, .085, .115, .108, .075, .032, .0])
        f = lambda p: np.maximum(hull(p)*.85, np.maximum(-.21-p[..., 1], p[..., 1]-.30)); fin = Polygon([(.08, -.06), (.19, -.17), (.19, -.27), (.075, -.18)])
        return solid(lambda p: np.maximum(f(p), p[..., 1]-.15), (-.13, -.22, -.13), (.13, .16, .13), WHITE, .024)+solid(lambda p: np.maximum(f(p)-.002, .145-p[..., 1]), (-.09, .14, -.09), (.09, .31, .09), a, .02)+sum([move(slab(fin.buffer(-.008).buffer(.008), -.014, .014, a), Rot.from_euler('y', d, degrees=True)) for d in (0, 180, 270)], [])+solid(lambda p: cyl(p, (0, .05, .06), (0, .05, .122), .045, .008), (-.05, 0, .05), (.05, .1, .13), b, .016)+ring((0, .05, .122), .046, 'z', 22)+ring((0, .147, 0), .093)
    C('Rocket', front, rocket(ORANGE, SLATE)); C('RocketViolet', front, rocket(VIOLET, PLUM))
    fl = lambda p: ell(p, V(0, 0, 0), V(.055, .10, .055)); C('Flame', (0, .5, .66), solid(fl, (-.06, -.11, -.06), (.06, .11, .06), AMBER, .02)+solid(lambda p: ell(p, V(0, .02, .03), V(.032, .06, .034)), (-.04, -.05, -.01), (.04, .09, .07), YELLOW, .016, False))
    K[0] = 1.3
    C('Heart', (0, .76, .66), slab(heart(.215), -.05, .05, RED)+slab(stroke([(-.13, .02), (-.15, .08), (-.10, .135)], .024), .05, .055, '#F5A09A', False))
    K[0] = 1.65
    Rt('Hearts', (.92, 1.75, .1), slab(AF.translate(AF.rotate(heart(.085), 8), 0, .16), -.02, .02, RED)+slab(AF.translate(AF.rotate(heart(.065), -14), .20, -.02), -.02, .02, RED))
    note = lambda x, y, s: slab(unary_union([AF.rotate(AF.scale(Point(x, y).buffer(.045*s, quad_segs=6), 1.25, .9), 20), stroke([(x+.043*s, y), (x+.075*s, y+.20*s)], .022*s), stroke([(x+.075*s, y+.20*s), (x+.13*s, y+.15*s), (x+.125*s, y+.09*s)], .03*s)]), -.015, .015, BLACK, False)
    Rt('Notes', (.72, 1.75, .1), note(0, .10, 1.2)+note(.20, -.06, .95))
    K[0] = 1.25
    jar = lambda p: su(ell(p, V(0, -.03, 0), V(.20, .175, .19)), cyl(p, (0, .08, 0), (0, .16, 0), .12), .03)
    C('Jar', (0, .72, .68), solid(jar, (-.2, -.21, -.2), (.2, .17, .2), AMBER, .03)+solid(lambda p: su(cyl(p, (0, .145, 0), (0, .20, 0), .14, .025), np.minimum(cap(p, V(.03, .15, .125), V(.03, .085, .14), .026, .024), cap(p, V(-.05, .15, .12), V(-.05, .115, .13), .024, .022)), .015), (-.15, .05, -.15), (.15, .21, .18), HONEY, .02)+sum([slab(hexagon(a, b-.03, .038, 30), .15, .190-.9*(a*a+b*b), YELLOW, False) for a, b in ((0, .062), (-.062, 0), (.062, 0), (0, -.062))], [])+ring((0, .15, 0), .141))
    K[0] = 1.3
    lobes = lambda k: unary_union([Point(a, b).buffer(r*k, quad_segs=6) for a, b, r in ((-.09, .10, .07), (0, .125, .06), (.09, .10, .07), (.145, .02, .07), (.12, -.07, .07), (.04, -.11, .065), (-.04, -.11, .065), (-.12, -.07, .07), (-.145, .02, .07), (0, 0, .12))])
    half = lobes(.80).difference(rect(-.014, -.3, .014, .3)).difference(unary_union([stroke(q, .018) for q in ([(-.12, .07), (-.075, .06), (-.07, .02)], [(-.15, -.02), (-.10, -.03), (-.09, -.075)], [(-.05, .13), (-.045, .09)], [(.12, .07), (.075, .06), (.07, .02)], [(.15, -.02), (.10, -.03), (.09, -.075)], [(.05, .13), (.045, .09)])]))
    C('Brain', front, slab(lobes(1).simplify(.002), -.04, .04, WHITE)+slab(half, .04, .052, VIOLET, False))
    C('Layers', (0, .74, .66), sum([move(slab(Polygon([(-.20, 0), (0, -.17), (.20, 0), (0, .17)]).buffer(-.02).buffer(.02, quad_segs=4), -.016, .016, c), Rot.from_euler('x', -90, degrees=True), (0, h_, 0)) for h_, c in ((-.13, VIOLET), (0, LILAC), (.13, LILAC))], []))
    sh = Polygon([(-.19, .15), (-.10, .17), (0, .22), (.10, .17), (.19, .15), (.185, -.02), (.13, -.14), (0, -.24), (-.13, -.14), (-.185, -.02)])
    C('Shield', front, slab(sh.buffer(-.02).buffer(.02, quad_segs=4), -.02, .02, WHITE)+slab(sh.buffer(-.035), .02, .032, PLUM, False)+slab(stroke([(-.075, -.005), (-.02, -.06), (.085, .07)], .042), .032, .040, WHITE, False))
    book = lambda s: move(slab(rect(0, -.15, .22, .15, .015), .0, .02, PLUM)+slab(rect(.01, -.135, .205, .135, .005), -.032, -.001, WHITE, False)+slab(rect(.03, -.15, .045, .15), .02, .024, NIGHT, False), Rot.from_euler('y', 0, degrees=True)) if s > 0 else None
    B1 = book(1); mir = [(p[0]*[-1, 1, 1], p[1]*[-1, 1, 1], p[2][:, ::-1], *p[3:]) for p in B1]
    C('Book', front, move(B1, eu(y=28))+move(mir, eu(y=-28)))
    K[0] = 1.35
    # tools held in the left fist: the handle runs through the grip along the thumb axis
    wr = unary_union([rect(-.024, -.12, .024, .26), Point(0, .32).buffer(.10, quad_segs=8)]).difference(AF.rotate(rect(-.036, .32, .036, .46), -28, origin=(0, .32))); wr = wr.buffer(-.01).buffer(.01, quad_segs=3)
    H('Wrench', slab(wr, -.018, .018, GREY)); big = unary_union([wr, Point(0, -.17).buffer(.075, quad_segs=8)]).difference(Point(0, -.17).buffer(.032, quad_segs=6)); H('WrenchHive', slab(big, -.018, .018, STEEL))
    H('Spatula', solid(lambda p: cap(p, V(0, -.13, 0), V(0, .20, 0), .022, .016), (-.03, -.16, -.03), (.03, .22, .03), SLATE, .018)+slab(rect(-.085, .20, .085, .40, .02).difference(unary_union([rect(x-.013, .24, x+.013, .36, .01) for x in (-.045, 0, .045)])), -.010, .010, SLATE))
    H('Magnifier', solid(lambda p: cap(p, V(0, -.12, 0), V(0, .16, 0), .024, .020), (-.035, -.16, -.035), (.035, .19, .035), DARK, .02)+solid(lambda p: np.hypot(np.hypot(p[..., 0], p[..., 1]-.34)-.165, p[..., 2])-.026, (-.2, .14, -.03), (.2, .54, .03), PALE, .02)+slab(Point(0, .34).buffer(.155, quad_segs=10), -.006, .006, SKY, False)+slab(stroke([(-.09, .36), (-.075, .41), (-.035, .44)], .022), .006, .010, WHITE, False))
    H('Diploma', solid(lambda p: np.maximum(np.linalg.norm(p[..., [0, 2]], axis=-1)-np.interp(abs(p[..., 1]), [0, .08, .18], [.024, .036, .054]), abs(p[..., 1])-.18), (-.06, -.19, -.06), (.06, .19, .06), WHITE, .018)+solid(lambda p: cyl(p, (0, .075, 0), (0, .105, 0), .046, .006), (-.05, .07, -.05), (.05, .11, .05), ORANGE, .014, False))
    K[0] = 1.0
    # worn on the head
    q = lambda y0: Polygon([(-.40, y0+.055), (-.33, y0+.07), (0, y0+.050), (.33, y0+.07), (.40, y0+.055), (.40, y0+.01), (.375, y0-.08), (.30, y0-.175), (.15, y0-.185), (.022, y0-.10), (.012, y0+.0), (-.012, y0+.0), (-.022, y0-.10), (-.15, y0-.185), (-.30, y0-.175), (-.375, y0-.08), (-.40, y0+.01)]).buffer(-.012).buffer(.012, quad_segs=4)
    v, t = grid_tri(q(1.60), .025); z = zfront(v[:, 0], v[:, 1]); p = np.c_[v, z]; n = grad(head, p); gl = [(p+n*.030-V(0, 1.5, 0), n, t, BLACK, False), (p+n*.001-V(0, 1.5, 0), -n, t[:, ::-1], BLACK, False)]
    sheen = grid_tri(stroke([(-.25, 1.545), (-.21, 1.60)], .02).union(stroke([(.10, 1.545), (.14, 1.60)], .02)), .02); z = zfront(*sheen[0].T); p = np.c_[sheen[0], z]; n = grad(head, p); gl.append((p+n*.034-V(0, 1.5, 0), n, sheen[1], GREY, False))
    for m in (-1, 1): gl += solid(lambda p: tube(p, [V(m*.385, .135, .15), V(m*.45, .10, .06), V(m*.455, .03, -.06)], [.02, .02, .02], .01), (min(m*.36, m*.48), 0, -.09), (max(m*.36, m*.48), .16, .18), BLACK, .014, False)
    Hd('Sunglasses', gl)
    K[0] = 1.4
    def puff(p):
        d = None
        for c, r in (((0, .20, 0), .13), ((-.12, .17, .02), .10), ((.12, .17, .02), .10), ((0, .18, .10), .10), ((0, .18, -.10), .10), ((-.05, .27, .04), .09), ((.07, .26, -.02), .09)): e = np.linalg.norm(p-V(*c), axis=-1)-r; d = e if d is None else su(d, e, .035)
        return d
    Hd('ChefHat', solid(lambda p: cyl(p, (0, -.06, 0), (0, .12, 0), .155, .01), (-.16, -.07, -.16), (.16, .13, .16), CREAM, .026)+solid(puff, (-.23, .06, -.21), (.23, .37, .21), CREAM, .03)+ink(onto(puff, [(-.075, .13), (-.068, .17), (-.075, .21), (-.095, .24)]), .013)+ink(onto(puff, [(.055, .13), (.052, .17), (.062, .205), (.085, .225)]), .013)+ink(onto(puff, [(-.005, .24), (.01, .27), (.03, .285)]), .012), (-.185, 1.91, .02))
    K[0] = 1.1
    Hd('GradCap', solid(lambda p: np.maximum(ell(p, V(0, -.10, 0), V(.235, .20, .25)), -.07-p[..., 1]), (-.25, -.08, -.26), (.25, .11, .26), DARK, .03)+move(slab(rect(-.33, -.27, .235, .27, .015), -.012, .012, '#5B575E'), Rot.from_euler('x', -90, degrees=True)*Rot.from_euler('z', 6, degrees=True), (0, .11, 0))+solid(lambda p: tube(p, [V(-.04, .13, 0), V(-.24, .135, .18), V(-.325, .10, .275), V(-.33, .0, .285)], [.014]*4, .005), (-.35, -.02, -.02), (.0, .15, .31), HONEY, .014)+solid(lambda p: cap(p, V(-.33, .0, .285), V(-.33, -.10, .285), .024, .042), (-.38, -.15, .23), (-.28, .03, .34), HONEY, .018), (-.20, 1.935, -.01))
    K[0] = 1.
    K[0] = 1.0
    dome = lambda p: np.maximum(ell(p, V(0, -.22, 0), V(.455, .445, .455)), -.03-p[..., 1]); ridge = lambda p, x, w: np.maximum(np.maximum(ell(p, V(0, -.22, 0), V(.475, .470, .475)), -.0-p[..., 1]), abs(p[..., 0]-x*(1-.6*np.clip(p[..., 1]/.25, 0, 1)))-w)
    rib = lambda x, w: solid(lambda p: np.maximum(np.maximum(ell(p, V(0, -.22, 0), V(.475, .468, .475)), .02-p[..., 1]), abs(p[..., 0]-x*(1-.5*np.clip(p[..., 1]/.25, 0, 1)))-w), (x-.1, .0, -.48), (x+.1, .27, .48), AMBER, .02, False)
    Hd('HardHat', solid(dome, (-.46, -.05, -.46), (.46, .24, .46), HONEY, .032)+rib(0, .040)+rib(.20, .018)+rib(-.20, .018)+move(slab(AF.scale(Point(0, 0).buffer(.50, quad_segs=14), 1, 1.08), -.018, .018, HONEY), Rot.from_euler('x', -90, degrees=True), (0, -.03, .05)), (0, 1.86, -.03))
    band = [V(.50*np.cos(a), .50*np.sin(a), -.06+.13*np.sin(a)) for a in np.linspace(.12, np.pi-.12, 15)]
    Hd('Headphones', solid(lambda p: tube(p, band, [.032]*15, .004), (-.55, .0, -.12), (.55, .56, .13), DARK, .030)+sum([solid(lambda p, m=m: cyl(p, (m*.475, -.01, -.06), (m*.555, -.01, -.06), .155, .03), (min(m*.46, m*.57), -.18, -.23), (max(m*.46, m*.57), .16, .11), DARK, .028)+solid(lambda p, m=m: cyl(p, (m*.55, -.01, -.06), (m*.585, -.01, -.06), .105, .015), (min(m*.54, m*.6), -.13, -.18), (max(m*.54, m*.6), .11, .06), SLATE, .024, False) for m in (-1, 1)], []))
    drop = lambda x, y: move(slab(unary_union([Point(0, 0).buffer(.022, quad_segs=5), Polygon([(-.019, .010), (0, .055), (.019, .010)])]), -.006, .008, SKY, False)+slab(unary_union([Point(0, 0).buffer(.032, quad_segs=5), Polygon([(-.028, .014), (0, .072), (.028, .014)])]), -.008, .0, BLACK, False), align(V(0, 0, 1), grad(head, V(x, y, float(zfront(np.array([x]), np.array([y]))[0]))[None])[0]), (x, y-1.5, float(zfront(np.array([x]), np.array([y]))[0])+.012))
    Hd('Tears', drop(-.345, 1.50)+drop(.345, 1.51))
    K[0] = 1.0
    # standing on the floor
    Rt('Easel', (1.36, .90, .06), slab(rect(-.38, -.36, .38, .36, .03), -.02, .02, WHITE)+slab(unary_union([rect(-.24+i*.16, -.24, -.13+i*.16, h_) for i, h_ in enumerate((-.13, -.04, .10))]), .02, .028, ORANGE, False)+slab(unary_union([stroke([(-.25, -.02), (-.10, .05), (.06, .14), (.20, .25)], .028), Polygon([(.27, .31), (.15, .275), (.235, .19)])]), .02, .028, BLACK, False)+sum([solid(lambda p, a=a, b=b: cap(p, V(*a), V(*b), .032, .032), np.minimum(a, b)-V(.04, .04, .04), np.maximum(a, b)+V(.04, .04, .04), DARK, .021) for a, b in (((-.24, -.36, -.04), (-.30, -.86, .04)), ((.24, -.36, -.04), (.30, -.86, .04)), ((0, -.30, -.06), (0, -.86, -.32)))], []))
    axis = unit((.80, .36, .28)); e0 = V(-.34*axis[0], -.34*axis[1], -.34*axis[2]); at_ = lambda s: axis*s; bnd = lambda a, b, r: (np.minimum(at_(a), at_(b))-r, np.maximum(at_(a), at_(b))+r)
    tel = lambda a, b, r, c, h=.03: solid(lambda p: cyl(p, at_(a), at_(b), r, .014), *bnd(a, b, r), c, h)
    legs = [(V(0, -.20, 0), V(np.sin(a)*.30, -1.18, np.cos(a)*.30)) for a in (.5, .5+2.094, .5+4.189)]
    Rt('Telescope', (.93, 1.22, .50), tel(-.42, -.32, .055, HONEY)+tel(-.33, -.10, .085, HONEY)+tel(-.11, .22, .115, HONEY)+tel(.20, .40, .145, HONEY)+tel(.39, .43, .118, LIGHT)+sum([ring(at_(a)*1., r_+.001, axis, 34, .013) for a, r_ in ((-.33, .086), (-.105, .116), (.205, .146), (.395, .146))], [])+solid(lambda p: cyl(p, (0, -.24, 0), (0, -.10, 0), .05), (-.05, -.25, -.05), (.05, -.09, .05), DARK, .024)+sum([solid(lambda p, a=a, b=b: cap(p, a, b, .028, .026), np.minimum(a, b)-.03, np.maximum(a, b)+.03, DARK, .018) for a, b in legs], []))
    scr = move(slab(rect(-.27, -.16, .27, .20, .025), -.02, .02, SLATE)+slab(rect(-.27, .165, .27, .20, .015), .018, .026, GREY, False), None)+solid(lambda p: np.minimum(rbox(p, (0, -.19, .035), (.05, .10, .018), .01), rbox(p, (0, -.285, .02), (.12, .012, .08), .01)), (-.13, -.30, -.07), (.13, -.08, .11), GREY, .022)
    Rt('Desk', (0, .50, .76), move(slab(rect(-.66, -.24, .66, .24, .05), -.028, .028, STEEL, h=.2), Rot.from_euler('x', -90, degrees=True))+sum([move(slab(rect(-.15, -.47, .15, -.03, .02), -.025, .025, GREY, h=.2), Rot.from_euler('y', 90, degrees=True), (m*.54, 0, 0)) for m in (-1, 1)], [])+move(scr, eu(y=-14), (.42, .33, .14))+solid(lambda p: rbox(p, (-.06, .042, -.14), (.19, .012, .065), .008), (-.26, .02, -.21), (.14, .06, -.06), WHITE, .02))
    pil = lambda p: su(ell(p, V(-.235, 0, 0), V(.255, .115, .27)), ell(p, V(.235, 0, 0), V(.255, .115, .27)), .025); Rt('Cushion', (0, .115, .13), solid(pil, (-.5, -.12, -.28), (.5, .12, .28), HONEY, .035)+ink(onto(pil, np.c_[np.zeros(14), np.linspace(-.038, .038, 14)]), .018))
    K[0] = 1.2
    PROP['Binoculars'] = ('Chest', V(0, 1.55, .66), sum([solid(lambda p, m=m: np.minimum(cyl(p, (m*.12, 0, -.10), (m*.12, 0, .06), .075), cyl(p, (m*.125, 0, .03), (m*.125, 0, .16), .115)), (min(m*.0, m*.25), -.12, -.11), (max(m*.0, m*.25), .12, .17), DARK, .028)+move(slab(Point(m*.125, 0).buffer(.098, quad_segs=8), .16, .168, GREY, False)+slab(Point(m*.125, 0).buffer(.076, quad_segs=8), .168, .174, SKY, False)+slab(stroke([(m*.125-.04, .005), (m*.125-.02, .038)], .02), .174, .178, WHITE, False)) for m in (-1, 1)], [])+solid(lambda p: rbox(p, (0, .02, .0), (.06, .035, .07), .015), (-.07, -.02, -.08), (.07, .06, .08), DARK, .02))
    K[0] = 1.3
    bulb = lambda p: su(np.linalg.norm(p-V(0, .10, 0), axis=-1)-.125, cyl(p, (0, -.07, 0), (0, .02, 0), .06), .05)
    Rt('Bulb', (-.72, 1.70, .20), solid(bulb, (-.13, -.08, -.13), (.13, .23, .13), HONEY, .024)+solid(lambda p: np.minimum.reduce([cyl(p, (0, -.085-i*.03, 0), (0, -.066-i*.03, 0), .058-.008*i, .008) for i in range(3)]), (-.06, -.17, -.06), (.06, -.06, .06), GREY, .014)+slab(stroke([(-.035, -.02), (-.045, .09), (-.015, .05), (0, .10), (.015, .05), (.045, .09), (.035, -.02)], .014), .10, .138, ORANGE, False)+rays(BLACK, [[(-.17, .27), (-.23, .35)], [(0, .30), (0, .41)], [(.17, .27), (.23, .35)]], .036))
    K[0] = 1.15
    Rt('Marks', (.80, 1.70, .1), rays(BLACK, MARK)); Rt('MarksViolet', (.80, 1.70, .1), rays(NIGHT, MARK))
    Rt('Speed', (0, 0, 0), sum([solid(lambda p, a=a, b=b: cap(p, V(*a), V(*b), .018, .018), np.minimum(a, b)-V(.02, .02, .02), np.maximum(a, b)+V(.02, .02, .02), BLACK, .014, False) for a, b in (((-.42, -.05, -.1), (-.42, -.38, -.1)), ((-.56, .10, .05), (-.56, -.18, .05)), ((.42, -.05, .05), (.42, -.40, .05)), ((.56, .12, -.1), (.56, -.14, -.1)))], []))
    K[0] = 1.0
    # cape: flows out from under the wings, on three bones so it can ripple
    from scipy.interpolate import PchipInterpolator as PI
    crv = lambda q: list(zip(*[PI(np.arange(len(q)), np.array(q)[:, k])(np.linspace(0, len(q)-1, 26)) for k in (0, 1)]))
    pts = crv([(.16, .57), (-.2, .44), (-.5, .335), (-.85, .42), (-1.28, .62)])+crv([(-1.28, .62), (-1.10, .42), (-.98, .20), (-.74, .06), (-.48, .08), (-.30, .19), (-.08, .10), (.16, .24)])
    PROP['CapeA'] = ('Hips', V(0, .50, -.43), move(slab(Polygon(pts).buffer(-.012).buffer(.012), -.008, .008, RED, h=.07, bend=lambda x, y: -.05*np.clip(-x, 0, 2)+.035*np.sin(x*7+y*3)*np.clip(-x*2, 0, 1)), None, (0, -.50, 0)))
    PROP['CapeB'] = ('CapeA', V(-.42, .30, -.45), []); PROP['CapeC'] = ('CapeB', V(-.80, .30, -.47), [])
build_props()
SHOW = {n: 'Prop'+n for n in PROP}
J += [('Prop'+n, 'Prop'+p if p in PROP else p, x) for n, (p, x, _) in PROP.items()]
NAME = [j[0] for j in J]; POS = {j[0]: j[2] for j in J}; PAR = {j[0]: j[1] for j in J}
# ---------- one clip per brand pose, named after its SVG ----------
def show(P, n, pos=None, R=I, s=1.): P['@'+n] = (V(*pos) if pos is not None else PROP[n][1], R, s)
def pop(t, k=1, at=.0): x = (t*k-at) % 1; return float(np.clip(min(x/.10, (1-x)/.12), 0, 1))*(.92+.08*np.cos(x*12.6))
def laugh(P, a=1.): P['Happy'] = 1.; P['MouthOpen'] = a; P['blink'] = 0
def head_add(P, x=0, y=0, z=0): P['Head'] = eu(x=x, y=y, z=z)*P.get('Head', I)
GAP = {'binoculars': {'R': 0.16, 'L': 0.16}, 'box': {'R': 0.083, 'L': 0.075}, 'boxes': {'R': 0.08, 'L': 0.072}, 'check': {'R': 0.091, 'L': 0.11}, 'coffee': {'R': 0.15, 'L': 0.136}, 'comb': {'R': 0.111, 'L': 0.083}, 'experiment': {'R': 0.15, 'L': 0.14}, 'gear': {'R': 0.091, 'L': 0.08}, 'hive-ai': {'R': 0.079, 'L': 0.068}, 'hive-deploy': {'R': 0.115, 'L': 0.105}, 'hive-platform': {'R': 0.106, 'L': 0.085}, 'hive-services': {'R': 0.091, 'L': 0.08}, 'hive-verify': {'R': 0.085, 'L': 0.074}, 'honey': {'R': 0.16, 'L': 0.16}, 'launch': {'R': 0.115, 'L': 0.105}, 'love': {'R': 0.104, 'L': 0.096}, 'read': {'R': 0.16, 'L': 0.16}, 'schedule': {'R': 0.089, 'L': 0.092}}  # solved palm distance per clip, so hands rest on the prop's surface
def grip(P, n, at, fdir=(-.18, -.12, 1), palm=(-1, .0, -.05), curl=.12, sides='RL', pole=(1, -.30, -.30), gap=.034, thumb=None, shrug=(4, 18)):
    """Both palms on a held prop: 'at' is the contact point in the prop's own space (left side; mirrored for the right)."""
    c, R, _ = P['@'+n]; g0 = gap
    for s in sides:
        gap = g0+GAP.get(CUR[0], {}).get(s, 0.)
        f = V(1 if s == 'L' else -1, 1, 1); a = R.apply(V(*at)*f)+c; d, q = unit(R.apply(V(*fdir)*f)), unit(R.apply(V(*palm)*f))
        w = a-d*.085-q*(.050+gap); arm_pose(P, s, d*f, q*f, curl, wrist=w*f, pole=pole, thumb=thumb, shrug=shrug)
def carry(P, t, n, at=(.18, 0, -.02), pos=None, tilt=(0, 0, 0), sway=3., bob=.012, k=1, **kw):
    c = V(*(pos if pos is not None else PROP[n][1])); show(P, n, c+V(.010*sn(t, k), bob*sn(t, 2*k, .1), 0), eu(x=tilt[0]+1.2*sn(t, 2*k, .2), y=tilt[1], z=tilt[2]+sway*sn(t, k, .05))); grip(P, n, at, **kw)
def hips(P, sides='RL'):
    for s in sides: arm_pose(P, s, **HIP)
TCURL = {'cook': (0.62, 0), 'fix': (0.5, 0.016), 'graduate': (0.44, 0.032), 'hive-devtools': (0.5, 0.016), 'search': (0.56, 0.032)}  # solved finger curl and handle offset per clip, so the grip closes on the handle without entering it
def tool(P, t, n, w=(.66, 1.0, .27), f=(.30, -.10, .95), ax=(.42, .90, .12), curl=.60, pole=(1, -.8, -.2), side='L', yaw=-10, thumb=.12):
    """Handle along 'ax', flat side to the viewer; the palm follows from the two."""
    ax = unit(ax); f = unit(V(*f)-ax*(V(*f)@ax)); q = np.cross(f, ax); curl, dz = TCURL.get(CUR[0], (curl, 0.)); arm_pose(P, side, f, q, curl, wrist=w, pole=pole, thumb=thumb, shrug=(5, 8))
    z = frame(f, q, 1).inv().apply(unit((np.sin(np.radians(yaw)), 0, np.cos(np.radians(yaw))))); show(P, n, PROP[n][1]+V(0, 0, dz), eu(y=np.degrees(np.arctan2(z[0], z[2]))))
def thumb_up(P, s, y=0., tw=0.): arm_pose(P, s, (-.50, .14+tw, .86), (-.86, .0, -.50), 1., wrist=(.60, 1.04+y, .30), pole=(.6, -1, -.2), thumb=0., shrug=5)
def walk(P, t, stride=.075, lift=.05, k=1):
    P['HipsT'] = V(.014*sn(t, k), -.022+.008*np.cos(4*np.pi*k*t), 0); P['Hips'] = eu(z=-1.8*sn(t, k), y=4*np.cos(2*np.pi*k*t)); P['Spine'] = eu(y=-3*np.cos(2*np.pi*k*t)); P['Chest'] = eu(x=2, z=1.5*sn(t, k)); P['Head'] = eu(x=-2, z=1*sn(t, k, -.08), y=-1*np.cos(2*np.pi*k*t))
    for s, o in (('L', 0), ('R', .5)):
        a = (t*k+o) % 1
        if a < .55: z, y, r = stride*(1-2*a/.55), 0, 0
        else: u = (a-.55)/.45; e = u*u*(3-2*u); z, y, r = stride*(2*e-1), lift*np.sin(np.pi*u), 16*np.sin(np.pi*u)*(1-1.6*u)
        plant(P, s, (0, y+.0, z), toe=eu(x=r))
    for s, m in (('R', -1), ('L', 1)): P['Wing'+s] = eu(y=-m*(3+3*sn(t, 2*k)))
    antennae(P, t, k, 1.6)
def sit(P, t):
    P['HipsT'] = V(0, -.300, 0); P['Spine'] = eu(x=1+.8*sn(t, 1)); P['Chest'] = eu(x=2+.8*sn(t, 1, -.05)); P['Neck'] = eu(x=2); P['Head'] = eu(x=4+1.2*sn(t, 1, -.1), y=2*sn(t))
    for s, m in (('R', -1), ('L', 1)): hang(P, t, s, -88, 5, -4, 24, 1.0, 1, .1); P['Wing'+s] = eu(y=-m*(3+2*sn(t, 2, -.1)))
    antennae(P, t)
def dangle(P, t, h=.22):
    flap(P, t, 8, 24, 10); antennae(P, t, 1, 1.3, 3); P['Root'] = eu(z=2.5*sn(t), x=3); P['RootT'] = V(0, h+.045*sn(t), 0); P['Spine'] = eu(x=1.2*sn(t, 1, -.1)); P['Chest'] = eu(x=1.2*sn(t, 1, -.14)); P['Head'] = eu(x=-3-1.2*sn(t, 1, -.1), z=-2.0*sn(t, 1, -.05), y=3*sn(t))
    for s in 'RL': hang(P, t, s, -6, 30, 14, 5, 4, 1, .08)
def marks(P, t, n='Marks', k=1, pos=None): show(P, n, pos, eu(z=2*sn(t, k)), pop(t, k))
POSE = {}
def clip(dur, wings=False):
    def d(fn):
        n = fn.__name__.strip('_').replace('_', '-')
        def g(t): CUR[0] = n; P = fn(t); CUR[0] = None; return P
        POSE[n] = (g, dur, wings); return fn
    return d
def start(t, sway=1., bl=.45): P = {}; stand(P, t, sway); P['blink'] = blink(t, bl); return P
def arms_open(P, t, lift, k=2, z=.24):
    b = sn(t, k)
    for s in 'RL': o = sn(t, k, -.1); arm_pose(P, s, (1, lift+.22+.12*o, .22), (.0, .20, 1), .03, upper=(1, lift*.55+.06*b, z), fore=(1, lift+.10*b, .26), shrug=8+3*b)
# ---- body language
@clip(4)
def confident(t): P = start(t, 1.2); hips(P); head_add(P, x=-3+2*sn(t, 2), y=5*sn(t, 1, .1)); P['BrowUpR'] = P['BrowUpL'] = ss(0, 1, max(0, sn(t, 1))); return P
@clip(4)
def hive_charly(t): P = start(t, 1.4); hips(P); head_add(P, z=2*sn(t), y=8*sn(t)); return P
@clip(2, True)
def hero(t): P = {}; dangle(P, t); hips(P); P['blink'] = blink(t, .6); return P
@clip(2, True)
def hover_(t):
    P = {}; dangle(P, t, .26); hips(P, 'R'); w, l = sn(t, 3), sn(t, 3, -.11); A = lambda d: (np.sin(np.radians(d)), np.cos(np.radians(d)), .12)
    arm_pose(P, 'L', A(44+17*l), (-.05, 0, 1), 0, upper=(.96, .02-.03*w, .20), fore=A(41+13*w), thumb=.35, shrug=7); head_add(P, z=4); P['blink'] = blink(t, .6); return P
@clip(2, True)
def fly_(t): P = fly(t); show(P, 'Speed', V(0, .05*sn(t, 4), 0), I, 1.); return P
@clip(2.4)
def wave_(t): P = wave(t); P['MouthOpen'] = 1.; marks(P, t, pos=(.93, 1.58, .15)); return P
@clip(3)
def welcome_(t): return welcome(t)
@clip(1.6)
def celebrate(t): P = start(t, .8); arms_open(P, t, .42); laugh(P); head_add(P, x=-4, z=4*sn(t)); return P
@clip(1.6)
def cheer(t):
    P = start(t, .8); hips(P, 'R'); a = sn(t, 2); arm_pose(P, 'L', (.30, 1, .10), (-.35, .1, .93), 1., wrist=(.735, 1.205+.05*a, .12), pole=(1, -.9, .1), shrug=9+3*a); laugh(P); head_add(P, x=-3, z=5); marks(P, t, 'Marks', 2, (1.05, 1.62, .15)); return P
@clip(16/12)
def chuckle(t):
    P = start(t, .5); hips(P); laugh(P); P['Happy'] = 0; j = sn(t, 4); P['Spine'] = eu(x=2+1.6*j); P['Chest'] = eu(x=1.5+1.6*sn(t, 4, -.06)); head_add(P, x=-3-2*sn(t, 4, -.1), z=3*sn(t)); P['BrowUpR'] = P['BrowUpL'] = .6; show(P, 'Tears', PROP['Tears'][1]+V(0, -.012*(1+sn(t, 2)), 0)); marks(P, t); return P
@clip(1.6)
def jump(t):
    P = {}; g_ = .30; a = (t-g_)/(1-2*g_*.75); air = g_ < t < 1-g_*.5; u = np.clip((t-g_)/(1-1.5*g_), 0, 1); h = 4*u*(1-u)
    q = -.075*np.sin(np.pi*np.clip(t/g_, 0, 1)) if t < g_ else (-.055*np.sin(np.pi*np.clip((t-(1-.5*g_))/(.5*g_), 0, 1)) if t > 1-.5*g_ else 0)
    P['HipsT'] = V(0, -.012+q, 0); P['RootT'] = V(0, .42*h, 0); P['Chest'] = eu(x=-60*-q-4*h); P['Head'] = eu(x=60*-q-6*h, z=3*h); antennae(P, t, 1, 1, -14*np.cos(np.pi*u)*(h > 0)*h*2)
    flap(P, t, 6, 16*min(1, h*3), 4*h)
    for s, m in (('R', -1), ('L', 1)):
        plant(P, s, (.02*h, -.0, -.05*h), toe=eu(x=34*h)); e = 9*q
        arm_pose(P, s, (.80, -.45+.75*h, -.12+.2*h), (.1, -.4, 1), .15, upper=(1, -.62+.62*h, -.10+.2*h), fore=(.90, -.60+1.0*h, .08+.10*h), shrug=8*h)
    laugh(P, 0.); P['SmileWide'] = 1.; return P
@clip(3)
def success(t): P = start(t, .8); hips(P, 'R'); a = sn(t, 2); thumb_up(P, 'L', .02+.025*a); laugh(P); head_add(P, z=4, x=-2+1.5*a); marks(P, t, 'Marks', 2, (.98, 1.55, .15)); return P
@clip(3)
def hardhat(t): P = start(t, .8); hips(P, 'R'); thumb_up(P, 'L', .0+.025*sn(t, 2)); show(P, 'HardHat', None, eu(x=-9)); P['-AntennaL'] = P['-AntennaR'] = 1; head_add(P, x=1.5*sn(t, 2), z=2); return P
@clip(3)
def idea(t):
    P = start(t, .7, .7); hips(P, 'L'); e = ss(.05, .22, t)*(1-ss(.90, 1, t)); thumb_up(P, 'R', -.02+.05*e); show(P, 'Bulb', PROP['Bulb'][1]+V(0, .012*sn(t, 2), 0), eu(z=4*sn(t, 2)), .25+.75*e); P['BrowUpR'] = P['BrowUpL'] = e; head_add(P, x=-3*e, y=-8*e, z=-4*e); return P
@clip(3)
def point(t):
    P = start(t, .8); hips(P, 'R'); a = max(0, sn(t, 2)); arm_pose(P, 'L', (.90, .16, .42), (-.35, -.15, .9), (0, 1., 1.), wrist=(.80+.022*a, 1.0, .22+.01*a), pole=(.2, -1, -.2), thumb=1., shrug=4); head_add(P, y=14, z=-2); return P
@clip(4)
def think(t):
    P = start(t, .7, .3); a = sn(t, 3); hips(P, 'R'); arm_pose(P, 'L', (-.66, .60, .45), (-.35, .25, -.9), 1., wrist=(.215, .915+.006*a, .500), pole=(1, -.9, .15), thumb=.55, shrug=2); head_add(P, x=-3+1.2*a*0, y=-9+3*sn(t), z=-6); P['BrowUpL'] = .9; P['BrowFrown'] = 0; return P
@clip(6, False)
def meditate(t):
    P = {}; b = sn(t, 1); P['HipsT'] = V(0, -.098+.010*b, 0); P['Spine'] = eu(x=-1-.8*b); P['Chest'] = eu(x=-1-1.0*sn(t, 1, -.05)); P['Head'] = eu(x=2+1.0*sn(t, 1, -.1)); antennae(P, t, 1, .7); P['BlinkR'] = P['BlinkL'] = 1.; P['blink'] = 1.
    for s, m in (('R', -1), ('L', 1)):
        plant(P, s, (-.02, .0, .02), knee=(1, .1, .9), toe=eu(y=-m*55)); P['Wing'+s] = eu(y=-m*(3+2*b))
        arm_pose(P, s, (.50, -.22, .84), (-.05, 1, .20), .25, wrist=(.560, .520, .215), pole=(1, -.2, -.6), thumb=.3)
    show(P, 'Cushion', None, I, 1.); return P
@clip(2)
def music(t):
    P = start(t, 1.8); w = sn(t, 2); show(P, 'Headphones'); laugh(P, 0); P['SmileWide'] = .5; head_add(P, z=6*sn(t), x=2+3*sn(t, 2, .1))
    for s, o in (('R', 0), ('L', .5)): u = sn(t, 1, o); arm_pose(P, s, (.05, -.75, .62), (-1, .1, 0), .85, wrist=(.655, .66+.035*u, .15+.05*u), pole=(1, .1, -.8))
    show(P, 'Notes', PROP['Notes'][1]+V(.02*sn(t), .04*sn(t, 1, .25), 0), eu(z=7*sn(t, 2)), 1.); return P
@clip(3)
def super_(t):
    P = start(t, .8); hips(P); head_add(P, x=-4, y=8, z=1); marks(P, t, pos=(.86, 1.66, .1))
    for i, n in enumerate(('CapeA', 'CapeB', 'CapeC')): show(P, n, None, eu(y=(4+5*i)*sn(t, 2, -.16*i), z=(1+3*i)*sn(t, 2, -.1-.16*i)))
    for s, m in (('R', -1), ('L', 1)): P['Wing'+s] = eu(y=-m*(2+2*sn(t, 2)), z=m*9)
    return P
@clip(4)
def cool(t):
    P = start(t, .8); show(P, 'Sunglasses'); n_ = max(0, sn(t, 2)); arm_pose(P, 'L', (-.985, .10, .02), (-.06, .05, -1), .10, wrist=(.115, .885, .450), pole=(1, -.75, .35), thumb=1., shrug=(0, 22)); arm_pose(P, 'R', (-.97, -.12, .16), (-.04, .0, -1), .10, wrist=(.142, .722, .574), pole=(1, -.75, .35), thumb=.9, shrug=(0, 28)); head_add(P, x=-3+4*n_, z=3*sn(t)); P['BrowUpL'] = n_; return P
# ---- things held in front, both palms on them
@clip(3)
def box_(t): P = start(t); carry(P, t, 'Box', (.238, -.05, -.10), bob=.02); marks(P, t, pos=(.70, 1.35, .3)); return P
@clip(1.2)
def boxes(t):
    P = {}; walk(P, t); P['blink'] = 0; c = V(0, .68+.008*np.cos(4*np.pi*t), .67); show(P, 'Box', c, eu(z=1.2*sn(t))); show(P, 'BoxSmall', c+V(.004*sn(t, 1, -.1), .388, .02), eu(z=2.5*sn(t, 1, -.1), y=9)); grip(P, 'Box', (.238, -.05, -.10)); return P
@clip(4)
def check(t): P = start(t); carry(P, t, 'Clipboard', (.26, -.10, -.13), (0, .70, .68), (-6, 0, -4), 2., shrug=(0, 18)); head_add(P, x=4, y=4, z=3); P['BrowUpR'] = ss(.0, 1, max(0, sn(t, 1))); return P
@clip(4)
def schedule(t): P = start(t); carry(P, t, 'Calendar', (.275, -.08, -.13), (0, .72, .68), (-6, 0, -4), 2.); head_add(P, x=3, y=5*sn(t)); return P
@clip(4)
def coffee(t):
    P = start(t, .8); e = ss(0, 1, max(0, sn(t, 1, -.1))); carry(P, t, 'Mug', (.165, -.03, -.09), V(0, .80+.05*e, .66), (0, 0, 0), 1., .006, curl=.35, fdir=(-.35, -.05, 1), palm=(-1, 0, -.25)); c = P['@Mug'][0]; show(P, 'Steam', c+V(0, .20, 0), eu(z=5*sn(t, 2)), .85+.15*sn(t, 2, .2)); head_add(P, x=4*e, z=-2); return P
@clip(3)
def comb(t): P = start(t); carry(P, t, 'Honeycomb', (.31, -.12, -.12), (0, .69, .68), (-4, 0, 0), 4., shrug=(0, 20)); laugh(P, 0); head_add(P, x=0, z=3*sn(t, 1, -.05)); return P
@clip(3)
def gear(t): P = start(t); a = 14*sn(t); show(P, 'Gear', (0, .74, .66), eu(x=-4, z=a)); grip(P, 'Gear', (.262, -.02, -.13), curl=.12); head_add(P, x=2, z=-4*sn(t)); return P
@clip(3)
def hive_services(t): P = start(t); show(P, 'GearDark', (0, .74, .66), eu(x=-4, z=-14*sn(t))); grip(P, 'GearDark', (.262, -.02, -.13), curl=.12); head_add(P, z=4*sn(t)); return P
@clip(2, True)
def experiment(t): P = {}; dangle(P, t, .18); P['blink'] = blink(t, .4); carry(P, t, 'Flask', (.185, -.06, -.09), (0, .74, .68), (0, 0, 0), 9., curl=.3); show(P, 'Bubbles', (.02*sn(t, 2), 1.10+.03*sn(t, 2, .2), .68), eu(y=20*sn(t)), .8+.2*sn(t, 2)); return P
@clip(2)
def launch(t):
    P = start(t, .7); R = eu(z=-24+2*sn(t, 6), x=-4); c = V(0, .80+.012*sn(t, 2), .70); show(P, 'Rocket', c, R); grip(P, 'Rocket', (.170, -.06, -.10), curl=.12, shrug=(2, 33), fdir=(-.2, 0, 1)); show(P, 'Flame', c+R.apply([0, -.40, 0]), R, .85+.15*sn(t, 8)); head_add(P, y=6, x=-2); P['BrowUpR'] = P['BrowUpL'] = .7; return P
@clip(2)
def hive_deploy(t):
    P = start(t, .7); R = eu(z=-24+2*sn(t, 6), x=-4); c = V(0, .80+.012*sn(t, 2), .70); show(P, 'RocketViolet', c, R); grip(P, 'RocketViolet', (.170, -.06, -.10), curl=.12, shrug=(2, 33), fdir=(-.2, 0, 1)); show(P, 'Flame', c+R.apply([0, -.40, 0]), R, .85+.15*sn(t, 8)); marks(P, t, 'MarksViolet', 2, (.70, 1.42, .3)); return P
@clip(2)
def love(t):
    P = start(t, 1.); b = 1+.05*max(0, sn(t, 2)); show(P, 'Heart', (0, .74, .68), eu(z=3*sn(t)), b); grip(P, 'Heart', (.265*b, -.04, -.12), curl=.12, shrug=(0, 18)); laugh(P, 0); P['SmileWide'] = .4; head_add(P, x=3, z=6*sn(t)); show(P, 'Hearts', PROP['Hearts'][1]+V(0, .05*sn(t, 1), 0), eu(z=6*sn(t, 2)), .85+.15*sn(t, 2)); return P
@clip(3)
def honey(t): P = start(t); carry(P, t, 'Jar', (.245, -.05, -.08), (0, .72, .74), (0, 0, 0), 3., curl=.3, fdir=(-.3, -.1, 1), palm=(-1, 0, -.2)); head_add(P, x=3, z=3*sn(t)); P['SmileWide'] = max(0, sn(t)); return P
@clip(3)
def hive_ai(t): P = start(t); carry(P, t, 'Brain', (.285, -.02, -.12), (0, .75, .68), (-4, 0, 0), 3., .02); marks(P, t, 'MarksViolet', 1, (.70, 1.42, .3)); P['BrowUpL'] = pop(t); return P
@clip(3)
def hive_platform(t): P = start(t); carry(P, t, 'Layers', (.20, -.20, -.10), (0, .90, .75), (10, 0, 0), 2., .015, shrug=(0, 33), curl=.2, fdir=(-.35, -.05, 1), palm=(-.55, .85, 0)); return P
@clip(3)
def hive_verify(t): P = start(t, .8); a = max(0, sn(t, 2)); carry(P, t, 'Shield', (.25, .0, -.13), (0, .74, .68+.025*a), (-4, 0, 0), 1.5, .008); marks(P, t, 'MarksViolet', 2, (.70, 1.42, .3)); head_add(P, x=-2+2*a); return P
@clip(4)
def read(t): P = start(t, .7); carry(P, t, 'Book', (.262, -.04, -.17), (0, .72, .76), (-16, 0, 0), 1.5, .008, curl=.35, fdir=(-.32, -.16, 1), palm=(-1, 0, -.2)); head_add(P, x=7, y=9*sn(t, 1), z=1); return P
@clip(4)
def binoculars(t):
    P = start(t, .5); y = 12*sn(t); c = V(0, 1.55, .655); P['Neck'] = eu(y=y*.3); P['Chest'] = eu(y=y*.4)*P['Chest']; P['Head'] = eu(x=-4, y=y*.0); show(P, 'Binoculars', c, eu(x=-2)); arms = dict(at=(.175, -.125, .01)); grip(P, 'Binoculars', (.175, -.10, -.02), fdir=(-.40, -.05, .90), palm=(-.50, .86, -.10), curl=.30, pole=(1, -.35, .1), shrug=(17, 16), gap=.035, thumb=.2); return P
# ---- sitting and at the desk
def typing(P, t, c, spread=.255, k=4):
    for s, o in (('R', 0), ('L', .5)):
        tap = max(0, sn(t, k, o)); arm_pose(P, s, (.02, -.24, .95), (0, -1, -.25), .14+.10*tap, wrist=(spread+.02*sn(t, 1, o), c[1]+.212+.014*(1-tap), c[2]), pole=(1, -.1, -.4), thumb=.15, shrug=(0, 24))
def lap(t, n):
    P = {}; sit(P, t); P['blink'] = blink(t, .5); show(P, n, (0, .555, .84)); typing(P, t, (0, .555, .500)); head_add(P, y=5*sn(t, 1, .2)); return P
@clip(3)
def laptop_(t): return lap(t, 'Laptop')
@clip(3)
def code(t): return lap(t, 'LaptopCode')
@clip(3)
def hive_desktop(t): return lap(t, 'LaptopHive')
@clip(3)
def desk(t): P = start(t, .25); show(P, 'Desk'); typing(P, t, (0, .575, .500), .255); head_add(P, x=4, y=8+6*sn(t)); return P
# ---- one-handed tools, worn things and stands
@clip(2.4)
def fix(t): P = start(t, .7); hips(P, 'R'); a = sn(t, 2); tool(P, t, 'Wrench', ax=(.45+.16*a, .90, .12)); head_add(P, y=10, z=-2); return P
@clip(2.4)
def hive_devtools(t): P = start(t, .7); hips(P, 'R'); a = sn(t, 2); tool(P, t, 'WrenchHive', (.68, 1.02, .24), ax=(.45+.12*a, .90, .12)); marks(P, t, 'MarksViolet', 1, (1.05, 1.62, .3)); head_add(P, y=8); return P
@clip(2)
def cook(t): P = start(t, .9); hips(P, 'R'); a = sn(t, 2); show(P, 'ChefHat', None, eu(z=11+2*sn(t, 1, -.1))); P['-AntennaR'] = 1; tool(P, t, 'Spatula', (.67, 1.0+.02*a, .25), ax=(.42, .90-.1*a, .10+.28*a)); return P
@clip(4)
def graduate(t): P = start(t, .8); hips(P, 'R'); a = sn(t, 2); show(P, 'GradCap', None, eu(z=9, x=2*a)); P['-AntennaR'] = 1; tool(P, t, 'Diploma', (.62, .93+.02*a, .32), ax=(.62, .78, .05), curl=.42); head_add(P, x=-3, z=2*sn(t)); return P
@clip(4)
def search(t):
    P = start(t, .7); hips(P, 'R'); a = sn(t); tool(P, t, 'Magnifier', (.69+.03*a, .99+.025*sn(t, 2), .24), ax=(.52+.10*a, .86, .10), curl=.52); head_add(P, y=12+5*a, z=2); P['BrowUpL'] = .8; return P
@clip(4)
def present(t):
    P = start(t, .8); hips(P, 'R'); show(P, 'Easel'); a = sn(t, 1); arm_pose(P, 'L', (.90, .30+.12*a, .20), (-.2, -.15, .95), (0, 1., 1.), wrist=(.755, 1.04+.05*a, .30), pole=(.3, -1, -.2), thumb=.75, shrug=5); head_add(P, y=8+7*a); return P
@clip(5)
def telescope(t):
    P = start(t, .4); show(P, 'Telescope', None, eu(y=3*sn(t))); arm_pose(P, 'L', (.80, .10, .59), (-.10, .98, -.05), .12, wrist=(.60, .938, .31), pole=(.5, -1, -.1), thumb=.3, shrug=6); hips(P, 'R'); head_add(P, y=16+2*sn(t), z=-3, x=-3); return P
@clip(1.2)
def walk_(t):
    P = {}; walk(P, t); P['blink'] = blink(t, .5)
    for s, o in (('L', .5), ('R', 0)): u = np.cos(2*np.pi*(t+o)); arm_pose(P, s, (.10, -.92, .30+.25*u), (-1, .1, 0), .55, wrist=(.60, .60-.01*u, .02+.17*u), pole=(1, .0, -1))
    return P
TWOS = 12                                      # drawings per second: classic animation on twos, every drawing held
def rest(t): return {'blink': 0, 'ForearmL': eu(y=-10), 'ForearmR': eu(y=10)}      # arms out, elbows a little bent: IK cannot bend a straight arm
CLIPS = [('idle', idle, 4, 48)]+[(n, fn, round(d*TWOS)/TWOS, round(d*TWOS)) for n, (fn, d, w) in sorted(POSE.items())]+[('rest', rest, 1, 1)]

# ---------- glTF writer ----------
def main(OUT):
    g = dict(asset=dict(version='2.0', generator='build_charly.py'), scene=0, scenes=[dict(name='Charly', nodes=[])], nodes=[], meshes=[], materials=[],
             accessors=[], bufferViews=[], buffers=[], skins=[], animations=[], extensionsUsed=['KHR_materials_unlit'])
    buf = bytearray(); CT = {'f4': 5126, 'u2': 5123, 'u4': 5125, 'u1': 5121, 'i1': 5120, 'i2': 5122}
    SEEN = {}
    def acc(a, kind, dt='f4', target=None, mm=False, norm=False):
        a = np.ascontiguousarray(a, '<'+dt if dt[1] != '1' else dt); key = (a.tobytes(), kind, dt, target, mm, norm)
        if key in SEEN: return SEEN[key]
        while len(buf) % 4: buf.append(0)
        bv = dict(buffer=0, byteOffset=len(buf), byteLength=a.nbytes)
        if target: bv['target'] = target
        buf.extend(a.tobytes()); g['bufferViews'].append(bv)
        d = dict(bufferView=len(g['bufferViews'])-1, componentType=CT[dt], count=len(a), type=kind)
        if norm: d['normalized'] = True
        if mm: a2 = a.reshape(len(a), -1); d['min'] = a2.min(0).tolist(); d['max'] = a2.max(0).tolist()
        g['accessors'].append(d); SEEN[key] = len(g['accessors'])-1; return SEEN[key]
    MAT = {}
    def mat(col, outline=False):
        k = (col, outline)
        if k not in MAT:
            c = [((int(col[i:i+2], 16)/255+.055)/1.055)**2.4 if int(col[i:i+2], 16) > 10 else int(col[i:i+2], 16)/255/12.92 for i in (1, 3, 5)]
            m = dict(name='Outline' if outline else {HONEY: 'Honey', DARK: 'Charcoal', BLACK: 'Ink', CREAM: 'Wing', WHITE: 'White'}.get(col, 'Colour '+col[1:]),
                     pbrMetallicRoughness=dict(baseColorFactor=c+[1], metallicFactor=0, roughnessFactor={HONEY: .55, DARK: .5}.get(col, .7)))
            m['extensions'] = {'KHR_materials_unlit': {}}
            MAT[k] = len(g['materials']); g['materials'].append(m)
        return MAT[k]
    TRI = [0]
    SHAPES = ['BlinkR', 'BlinkL', 'BrowUpR', 'BrowUpL', 'BrowFrown', 'SmileWide', 'Happy', 'MouthOpen']
    def JOINTLINE(v, joints):                      # lighter pressure round elbows, wrists and knees
        k = 1.; j0 = joints[0]
        for q, w, a in ((('Forearm', .075, .40), ('Hand', .05, .30)) if j0[:3] == 'Arm' else (('Shin', .055, .45), ('Foot', .06, .40)) if j0[:3] == 'Leg' else ()): d = np.linalg.norm(v-POS[q+j0[-1]], axis=1); k = k*(1-a*np.exp(-(d/w)**2*.7))
        return k if isinstance(k, float) else k[:, None]
    def prim(v, n, t, col, joints, W=None, outline=False, morph=None):    # joints: one name, or a list matching W's columns
        if callable(outline): v = v+n*brush(v, n)*fold(outline, v, n)*(JOINTLINE(v, joints) if isinstance(joints, list) else 1); t = t[:, ::-1]
        elif outline and outline != 'hull': v = v+n*brush(v, n); t = t[:, ::-1]
        outline = bool(outline)
        TRI[0] += len(t); at = dict(POSITION=acc(v, 'VEC3', target=34962, mm=True))
        if W is None: joints, W = [joints], np.ones((len(v), 1))
        o = np.argsort(-W, 1)[:, :4]; w = np.take_along_axis(W, o, 1); o = np.array([NAME.index(j) for j in joints])[o]
        if w.shape[1] < 4: k = 4-w.shape[1]; o = np.pad(o, ((0, 0), (0, k))); w = np.pad(w, ((0, 0), (0, k)))
        w = np.round(w/w.sum(1, keepdims=True)*255); w[:, 0] += 255-w.sum(1); o = np.where(w > 0, o, 0)
        at['JOINTS_0'] = acc(o, 'VEC4', 'u1', 34962); at['WEIGHTS_0'] = acc(w, 'VEC4', 'u1', 34962, norm=True)
        p = dict(attributes=at, indices=acc(t.reshape(-1), 'SCALAR', 'u2' if len(v) < 65535 else 'u4', 34963), material=mat(col, outline))
        if morph is not None: p['targets'] = [dict(POSITION=acc(q, 'VEC3', target=34962, mm=True)) for q in morph]
        return p
    def node(**k): g['nodes'].append(k); return len(g['nodes'])-1
    for n, p, x in J:
        e = dict(extras=dict(maxBendDegrees=limit(n))) if limit(n) else {}; node(name=n, translation=(x-(POS[p] if p else 0)).tolist(), **e)
    ib = np.tile(np.eye(4), (len(J), 1, 1)); ib[:, 3, :3] = [-j[2] for j in J]                   # column-major
    g['skins'].append(dict(name='CharlyRig', joints=list(range(len(J))), skeleton=0, inverseBindMatrices=acc(ib.reshape(-1, 16), 'MAT4')))
    for i, (n, p, _) in enumerate(J):
        if p: g['nodes'][NAME.index(p)].setdefault('children', []).append(i)
    g['scenes'][0]['nodes'].append(0)
    def attach(name, prims, **mk):
        g['meshes'].append(dict(name=name, primitives=prims, **mk)); i = node(name=name, mesh=len(g['meshes'])-1, skin=0); g['scenes'][0]['nodes'].append(i); return i
    h = mesh(head, V(-.6, 1.05, -.5), V(.6, 2, .55), .03)
    attach('HeadMesh', [prim(*h, HONEY, 'Head'), prim(*h, BLACK, 'Head', outline=head)])
    # faces share one mesh so one morph weight closes both eyes
    bycol = {}
    for v, n, t, c, mo in face(): bycol.setdefault(c, []).append((v, n, t, mo))
    fp = []
    for c, L in bycol.items():
        off = np.cumsum([0]+[len(x[0]) for x in L[:-1]])
        fp.append(prim(np.vstack([x[0] for x in L]), np.vstack([x[1] for x in L]), np.vstack([x[2]+k for x, k in zip(L, off)]), c, 'Head', morph=[np.vstack([x[3][k] for x in L]) for k in range(len(SHAPES))]))
    FACE = attach('Face', fp, weights=[0]*len(SHAPES), extras=dict(targetNames=SHAPES))
    BJ = ['Hips', 'Spine', 'Chest', 'Neck']; bp = body()
    attach('BodyMesh', [prim(*x, BJ, body_w(x[0])) for x in bp]+[prim(*x[:3], BLACK, BJ, body_w(x[0]), outline=True) for x in bp])
    for s, m in (('R', -1), ('L', 1)):
        attach('WingMesh'+s, [prim(*x, 'Wing'+s) for x in wing(m)]); v, n, A_, B_, all_, SW, f = antenna(ANT[s]); AJ = ['Antenna'+s, 'AntennaMid'+s, 'AntennaTip'+s]
        ring_ = seam(ANT[s])[0]; attach('AntennaMesh'+s, [prim(v, n, B_, DARK, AJ, SW), prim(v, n, A_, HONEY, AJ, SW), prim(v, n, all_, BLACK, AJ, SW, outline=f), prim(*ring_[:3], BLACK, ['Head', 'Antenna'+s], np.full((len(ring_[0]), 2), .5))])
    AM = mesh(arm, V(.12, AY-.18, -.1), V(1.22, AY+.27, .1), .015); LM = mesh(leg, V(.04, -.03, -.12), V(.36, .52, .24), .02)
    for s, m in (('R', -1), ('L', 1)):
        for nm, M, W, jn in (('Arm', AM, arm_w(AM[0]), ['Arm', 'Forearm', 'Hand', 'Thumb1', 'Thumb2', 'FingerA1', 'FingerA2', 'FingerB1', 'FingerB2', 'FingerC1', 'FingerC2']),
                             ('Leg', LM, leg_w(LM[0]), ['Leg', 'Shin', 'Foot', 'Toe'])):
            X = M if m > 0 else mirror(M); js = [j+s for j in jn]; attach(nm+'Mesh'+s, [prim(*X, DARK, js, W), prim(*X, BLACK, js, W, outline=(lambda p, F=arm if nm == 'Arm' else leg, m=m: F(p*[m, 1, 1])))])
    CAPE = lambda v: np.stack([1-ss(.22, .52, -v[:, 0]), ss(.22, .52, -v[:, 0])*(1-ss(.60, .95, -v[:, 0])), ss(.22, .52, -v[:, 0])*ss(.60, .95, -v[:, 0])], 1)
    for n, (par, pos, parts) in PROP.items():       # merge by colour to keep draw calls low
        G_ = {}
        for v, no, t, col, ol in parts: G_.setdefault((col, bool(ol)), []).append((v+no*brush(v, no) if ol is True else v+weld(v, no)*(brush(v, no)-LINE)*.8 if ol == 'hull' else v, no, t[:, ::-1] if ol is True else t))
        pr = []
        for (col, ol), L in G_.items():
            off = np.cumsum([0]+[len(x[0]) for x in L[:-1]]); v = np.vstack([x[0] for x in L])+pos; cape = n == 'CapeA'
            pr.append(prim(v, np.vstack([x[1] for x in L]), np.vstack([x[2]+k for x, k in zip(L, off)]), col, ['PropCapeA', 'PropCapeB', 'PropCapeC'] if cape else 'Prop'+n, CAPE(v) if cape else None, outline='hull' if ol else False))
        if pr: attach(n, pr)
    for nm, fn, dur, keys in CLIPS:
        T = np.linspace(0, 1, keys+1); F = [fn(t % 1) for t in T]; ti = acc(T*dur, 'SCALAR', mm=True); t0 = acc([0.], 'SCALAR', mm=True); A = dict(name=nm, samplers=[], channels=[])
        def track(n, path, a, kind, per=1):
            b = a.reshape(len(F), -1); c = np.ptp(b, 0).max() < 1e-5
            A['samplers'].append(dict(input=t0 if c else ti, output=acc(np.round((a[:per] if c else a)*32767), kind, 'i2', norm=True) if path == 'rotation' else acc(a[:per] if c else a, kind), interpolation='STEP'))
            A['channels'].append(dict(sampler=len(A['samplers'])-1, target=dict(node=n, path=path)))
        for i, n in enumerate(NAME):                # every joint is keyed so clips can be blended or swapped freely
            q = np.array([f.get(n, I).as_quat() for f in F])
            if n[4:] in PROP: q = np.array([f['@'+n[4:]][1].as_quat() if '@'+n[4:] in f else (0, 0, 0, 1) for f in F], float)
            for k in range(1, len(q)):
                if q[k]@q[k-1] < 0: q[k] *= -1
            track(i, 'rotation', q, 'VEC4')
            if n[4:] in PROP:                       # shown props ride at full size, all others are folded to nothing
                z = np.array([[f['@'+n[4:]][2] if '@'+n[4:] in f else 0.]*3 for f in F]); track(i, 'scale', z, 'VEC3')
                if '@'+n[4:] in F[0]: track(i, 'translation', np.array([f['@'+n[4:]][0]-POS[PAR[n]] for f in F]), 'VEC3')
            if n in ('AntennaL', 'AntennaR'): track(i, 'scale', np.array([[0. if '-'+n in f else 1.]*3 for f in F]), 'VEC3')
        for n in ('Root', 'Hips', 'Neck'):
            base = V(*g['nodes'][NAME.index(n)]['translation']); track(NAME.index(n), 'translation', np.array([base+f.get(n+'T', V(0, 0, 0)) for f in F]), 'VEC3')
        track(FACE, 'weights', np.array([[f.get('blink', 0)]*2+[f.get(k, 0) for k in SHAPES[2:]] for f in F]).reshape(-1, 1), 'SCALAR', len(SHAPES)); g['animations'].append(A)
    # rest transform of the file = first frame of Idle, so viewers without animation still show Charly standing
    P0 = idle(0)
    for i, n in enumerate(NAME): g['nodes'][i]['rotation'] = P0.get(n, I).as_quat().round(9).tolist(); g['nodes'][i].update(dict(scale=[0, 0, 0]) if n[4:] in PROP else {})
    g['buffers'] = [dict(byteLength=len(buf))]; js = json.dumps(g, separators=(',', ':')).encode(); js += b' '*(-len(js) % 4); buf += b'\0'*(-len(buf) % 4)
    with open(OUT, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, 28+len(js)+len(buf))+struct.pack('<I4s', len(js), b'JSON')+js+struct.pack('<I4s', len(buf), b'BIN\0')+buf)
    print(OUT, f'{(28+len(js)+len(buf))/1e6:.2f} MB', TRI[0], 'triangles', len(J), 'joints')

if __name__ == '__main__': main(Path(sys.argv[1]) if len(sys.argv) > 1 else OUT)
