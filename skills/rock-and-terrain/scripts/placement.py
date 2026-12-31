"""Where things stand. The formulas are explained in reference/edge-math.md."""
import math
import numpy as np
from scipy.ndimage import binary_dilation, distance_transform_edt as edt, gaussian_filter as gf, label, maximum, maximum_filter, minimum, minimum_filter
from scipy.spatial import cKDTree
from forms import noise2, smooth


def seg_dist(x, y, P):
    P = np.asarray(P, float); x, y = np.atleast_1d(x).astype(float), np.atleast_1d(y).astype(float); A, d = P[:-1], P[1:] - P[:-1]
    t = np.clip(((x[:, None] - A[:, 0]) * d[:, 0] + (y[:, None] - A[:, 1]) * d[:, 1]) / (d ** 2).sum(1), 0, 1)
    return np.hypot(x[:, None] - A[:, 0] - t * d[:, 0], y[:, None] - A[:, 1] - t * d[:, 1]).min(1)


def lane(X, Y, paths):
    """metres to the edge of the nearest path, negative on it. paths: [(polyline, half width)]"""
    return np.min([np.concatenate([seg_dist(a, b, P) for a, b in zip(X, Y)]).reshape(X.shape) - w for P, w in paths], 0)


def cells(g, size, seed, warp=.7):
    X, Y = g["X"], g["Y"]; r = np.random.RandomState(seed); nx, ny = int(np.ptp(X) / size) + 3, int(np.ptp(Y) / size) + 3
    P = np.stack(np.meshgrid(np.arange(nx), np.arange(ny)), -1).reshape(-1, 2).astype(float)
    P = (P - 1 + r.uniform(.02, .98, P.shape)) * size + [X.min(), Y.min()]
    q = np.c_[(X + warp * noise2(X, Y, 1.9, seed)).ravel(), (Y + warp * noise2(X, Y, 1.9, seed + 1)).ravel()]
    return cKDTree(P).query(q)[1], len(P), r


def cell_mean(i, n, v):
    return np.bincount(i, v.ravel().astype(float), n) / np.maximum(np.bincount(i, minlength=n), 1)


def setback(X, Y, seed=201):
    """how far rock stands back from the path edge: three waves, 0.3 to 3.4 m"""
    return np.clip(1.5 + 1.5 * noise2(X, Y, 9., seed) + .9 * noise2(X, Y, 3.3, seed + 1) + .35 * noise2(X, Y, 1.1, seed + 2), .3, 3.4)


def block_mask(g, wanted, L, size=1.6, seed=303):
    """a block stands or does not stand as a whole: the border can never copy the line of the path"""
    i, n, r = cells(g, size, seed); near = np.full(n, 99.); np.minimum.at(near, i, L.ravel())
    keep = (cell_mean(i, n, wanted) > r.uniform(.14, .55, n)) & (near > cell_mean(i, n, setback(g["X"], g["Y"], seed - 102)))
    return keep[i].reshape(L.shape)


def choose_kinds(g, L, min_height=.8, edge=0):
    """steep ground -> {kind: mask}. Low faces: earth bank or beds. Middle: beds or slab. High: crag or slab. Changes every 15 to 40 m."""
    X, Y, G, S = g["X"], g["Y"], g["G"], g["S"]; st = g["step"]; core = S > .50
    l, n = label(maximum_filter(core, 5)); k = np.arange(n + 1); h = np.asarray(maximum(G, l, k)) - np.asarray(minimum(G, l, k)); h[0] = 0; core &= h[l] > min_height
    c = gf(G, 1); w = int(9 / st); H = gf(maximum_filter(c, w) - minimum_filter(c, w), 6)
    n1 = noise2(X, Y, 24., 51) + .35 * noise2(X, Y, 8., 53); n2 = noise2(X, Y, 30., 57) + .3 * noise2(X, Y, 9., 58)
    fam = np.where(H < 3.3, np.where(n1 > -.12, 2, 0), np.where(H > 7.5, np.where(n2 > -.25, 3, 1), np.where(n1 > .16, 1, np.where(n2 < -.38, 2, 0))))
    rock = block_mask(g, core, L, seed=303 + 17 * edge); M = {k_: rock & (fam == f) for f, k_ in enumerate(("beds", "slab", "bank", "crag"))}
    rest = core & ~binary_dilation(rock & (fam != 2), iterations=1) & (L > -.2); M["bank"] = M["bank"] | rest      # what stays bare gets earth
    return M


def apron(g, rock, L, height=.42, width=1.15, reach=9.):
    """a little earth at the foot of rocks: highest at the rock, fades out, missing in places. rock: bool grid (rock above ground)"""
    X, Y, G = g["X"], g["Y"], g["G"]; d = edt(~rock) * g["step"]
    w = np.maximum(width * (.75 + .6 * noise2(X, Y, 2.6, 211)), .4)
    h = height * np.clip(.55 + .95 * noise2(X, Y, 3.1, 212) + .3 * noise2(X, Y, .8, 213), 0, 1.25)
    t = np.clip(1 - d / w, 0, 1); A = (h * t * t * (3 - 2 * t) + .05 * noise2(X, Y, .45, 214) * t) * smooth(-.35, .5, L)
    m = (d < w + .3) & (L > -.6) & (L < reach); Z = G + A - .07 * (1 - smooth(0, .25, t)) - .02
    k = np.full(X.shape, -1); k[m] = np.arange(m.sum()); V = np.c_[X[m], Y[m], Z[m]]
    a, b, c, e = k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]; q = (a >= 0) & (b >= 0) & (c >= 0) & (e >= 0)
    F = np.concatenate([np.stack([a[q], b[q], c[q]], 1), np.stack([a[q], c[q], e[q]], 1)]); F = F[((Z - G)[m][F] > -.05).any(1)]
    if not len(F):
        return np.zeros((0, 3)), np.zeros((0, 3), int)
    u, i = np.unique(F, return_inverse=True); return V[u], i.reshape(-1, 3)


def small_stones(paths, seed=5):
    """broken stones in uneven heaps along the path sides -> list of (x, y, size, yaw). Seat them 12 percent deep, tilt sigma 0.3 rad."""
    r = np.random.RandomState(seed); out = []
    for P, hw in paths:
        P = np.asarray(P, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        for side in (-1, 1):
            s = r.exponential(4.)
            while s < d[-1]:
                x, y = np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1])
                tx, ty = np.interp(s + 1, d, P[:, 0]) - np.interp(s - 1, d, P[:, 0]), np.interp(s + 1, d, P[:, 1]) - np.interp(s - 1, d, P[:, 1]); q = math.hypot(tx, ty) or 1
                o = hw + r.uniform(.35, 2.6); cx, cy = x - ty / q * side * o, y + tx / q * side * o; s += 2.2 + r.exponential(5.5)
                for k in range(1 + r.poisson(1.8)):
                    e = float(np.clip(r.lognormal(-.75, .55), .22, 1.7)) * (1 if k else 1.35); a = r.uniform(0, 6.28); R = 0 if k == 0 else .35 + .8 * e + r.exponential(.5)
                    px, py = cx + R * math.cos(a), cy + R * math.sin(a); l = min(float(seg_dist(px, py, Q)[0]) - w for Q, w in paths)
                    if l > .30 + .45 * e and all(math.hypot(px - u[0], py - u[1]) > .42 * (e + u[2]) for u in out):
                        out.append((px, py, e, r.uniform(0, 6.28)))
    return out
