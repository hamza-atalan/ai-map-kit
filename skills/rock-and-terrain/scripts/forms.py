"""Rock and earth bodies over any ground height function.

g = prep(height, (x0, x1, y0, y1))          height(x, y) -> z, numpy arrays, metres, z up
parts = grow(g, mask, "beds", PARAMS["beds"], seed=3)      -> list of (vertices, triangles)
"""
import ctypes, pathlib, sys
import numpy as np
from scipy.ndimage import (binary_dilation, distance_transform_edt as edt, gaussian_filter as gf,
                           grey_dilation, maximum_filter, minimum_filter)
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from skimage.measure import marching_cubes

_lib = ctypes.CDLL(str(pathlib.Path(__file__).parent / "native" / ("forms.dll" if sys.platform == "win32" else "libforms.so")))
_f = np.ctypeslib.ndpointer("f4", flags="C"); _r = ctypes.c_float; _i = ctypes.c_int
_lib.tile.argtypes = [_f, _i, _i, _i, _r, _r, _r, _r, _i] + [_f] * 7 + [_i, _i, _r, _r, _r, _f, _i]
_lib.tile.restype = None; _lib.set_round.argtypes = [_r]

FAMILY = dict(beds=0, slab=1, bank=2, crag=3)
# (bed thickness m, block size m, raise, dip x, dip y, joint angle), voxel m. Approved by the user on 2026-12-26.
PARAMS = {
    "slab":    (1.00, 3.0, 0.90, 0.00, 0.00, 0.6),
    "beds":    (1.55, 4.4, 0.45, 0.17, 0.08, 0.3),
    "crag":    (2.40, 4.2, 0.55, 0.10, 0.12, 0.2),     # a free tower: thickness 3 to 4.2, dip 0.15 to 0.22
    "bank":    (2.10, 12., 0.00, 0.02, 0.01, 0.0),     # block size 12 = the approved broken bank (kind C); 10 = A, 11 = B
    "outcrop": (1.00, 2.2, 0.62, 0.20, -0.12, 1.1),    # family beds
}
VOXEL = dict(slab=0.15, beds=0.13, crag=0.14, bank=0.15, outcrop=0.13)
PAD = 10
CACHE = {}


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def noise3(p, size, seed):
    """value noise in 3d, about -1..1. p: (n, 3)"""
    q = np.asarray(p, float) / size; i = np.floor(q).astype(np.int64); f = q - i; f = f * f * (3 - 2 * f); out = 0
    def h(a, b, c):
        n = (a * 73856093 ^ b * 19349663 ^ c * 83492791 ^ seed * 2654435761) & 0xffffffff
        n = (n ^ (n >> 13)) * 1274126177 & 0xffffffff
        return ((n ^ (n >> 16)) & 0xffff) / 32767.5 - 1
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                out = out + h(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz) * np.where(dx, f[:, 0], 1 - f[:, 0]) \
                    * np.where(dy, f[:, 1], 1 - f[:, 1]) * np.where(dz, f[:, 2], 1 - f[:, 2])
    return out


def noise2(X, Y, size, seed):
    return noise3(np.c_[X.ravel(), Y.ravel(), 0 * X.ravel()], size, seed).reshape(X.shape)


def _signed(m, gs):
    return ((edt(m) - edt(~m)) * gs).astype("f4")


def _lid(Z, gs, r):
    n = int(r / gs); y, x = np.mgrid[-n:n + 1, -n:n + 1]
    return gf(grey_dilation(Z, footprint=x * x + y * y <= n * n), 0.6 / gs).astype("f4")


def prep(height, box, step=0.25, lip=0.10, reach=1.5):
    """ground grids. lip: how far an earth bank may stand above the ground behind it.
    Beside a path use lip = -0.24, else the bank becomes a wall along the path."""
    x0, x1, y0, y1 = box
    X, Y = np.meshgrid(np.arange(x0, x1 + step / 2, step), np.arange(y0, y1 + step / 2, step))
    Z = np.asarray(height(X, Y)).astype("f4")
    gy, gx = np.gradient(gf(Z, 0.8 / step), step); S = np.hypot(gx, gy).astype("f4")
    ry, rx = np.gradient(gf(Z, 0.25 / step), step); R = np.hypot(rx, ry)
    hi, lo = _lid(Z, step, reach), -_lid(-Z, step, reach)
    top = Z - .15 + (hi + lip - Z) * np.maximum(smooth(.34, .62, R), smooth(.45, .8, hi - Z))
    low = Z - .17 + .26 * smooth(.34, .52, R)
    k = int(9 / step); big = gf(maximum_filter(Z, k) - minimum_filter(Z, k), 1 / step)
    e = gf(np.clip(_signed(Z > (hi + lo) / 2, step), -3, 3), .3 / step)
    single = binary_dilation((hi - lo > .45) & (big < 1.55 * (hi - lo) + .25), iterations=int(1 / step))
    c = lambda a: np.ascontiguousarray(a, "f4")
    return dict(X=X, Y=Y, G=c(Z), Gs=c(gf(Z, 1.5 / step)), S=c(S), top=c(top), low=c(low), lo=c(lo),
                face=c(np.where(single, e, -9.)), step=step, x0=x0, y0=y0)


def at(g, V, key="G"):
    A = g[key]; h, w = A.shape
    u = np.clip((V[:, 0] - g["x0"]) / g["step"], 0, w - 1.001); v = np.clip((V[:, 1] - g["y0"]) / g["step"], 0, h - 1.001)
    i, j = u.astype(int), v.astype(int); a, b = u - i, v - j
    return A[j, i] * (1 - a) * (1 - b) + A[j, i + 1] * a * (1 - b) + A[j + 1, i] * (1 - a) * b + A[j + 1, i + 1] * a * b


def bodies(F, n):
    """-> number of connected bodies, body number of every vertex"""
    return connected_components(coo_matrix((np.ones(2 * len(F)), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), (n, n)), directed=False)


def _weld(L, tile, g, least=260):
    """the computed tiles become ONE mesh. Simplify first, cut into game tiles afterwards: else holes open where tiles meet"""
    if not L:
        return L
    n = 0; Vs, Fs = [], []
    for V, F in L:
        Vs.append(V); Fs.append(F + n); n += len(V)
    V, F = np.concatenate(Vs), np.concatenate(Fs); edge = lambda a, o: abs((a - o + tile / 2) % tile - tile / 2) < 4e-3
    b = np.where(edge(V[:, 0], g["x0"]) | edge(V[:, 1], g["y0"]))[0]; to = np.arange(n)
    def root(i):
        while to[i] != i:
            i = to[i]
        return i
    if len(b):
        for i, j in cKDTree(V[b]).query_pairs(3e-3, output_type="ndarray"):
            p, q = root(b[i]), root(b[j]); to[max(p, q)] = min(p, q)
        for i in b:
            to[i] = root(i)
    F = to[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    _, l = bodies(F, n); c = np.bincount(l[F[:, 0]], minlength=l.max() + 1); F = F[c[l[F[:, 0]]] > least]
    if not len(F):
        return []
    u, i = np.unique(F, return_inverse=True); return [(V[u], i.reshape(-1, 3))]


def drop_floating(V, F, ground, others=None, touch=.15):
    """keep bodies that reach into the ground or touch one that does. others: points of rocks that already stand there"""
    n, l = bodies(F, len(V)); h = np.full(n, 9e9); np.minimum.at(h, l, V[:, 2] - ground(V[:, 0], V[:, 1])); ok = h < 0
    P = [V[ok[l]]] + ([others] if others is not None else [])
    for _ in range(4):
        T = cKDTree(np.concatenate(P)); more = [c for c in np.where(~ok)[0] if (l == c).sum() > 8 and len(T.data) and (T.query(V[l == c])[0] < touch).mean() > .02]
        if not more:
            break
        ok[more] = True; P += [V[l == c] for c in more]
    F = F[ok[l[F[:, 0]]]]; u, i = np.unique(F, return_inverse=True); return V[u], i.reshape(-1, 3)


def cut(V, F, size=20.):
    """finished (simplified) mesh -> {(i, j): (V, F)} game tiles by the middle of each triangle"""
    c = V[F].mean(1); k = np.floor(c[:, :2] / size).astype(int); out = {}
    for t in np.unique(k, axis=0):
        u, i = np.unique(F[(k == t).all(1)], return_inverse=True); out[tuple(t.tolist())] = (V[u], i.reshape(-1, 3))
        out[tuple(t.tolist())] = skirt(*out[tuple(t.tolist())])
    return out


def _disc(r):
    n = int(r); y, x = np.mgrid[-n:n + 1, -n:n + 1]; return (x * x + y * y <= r * r)[:, :, None]


def heal(o, z, G, vx, k):
    """o: field of one tile. solid: everything under rock is rock (no hole, no overhang, no leaning horn).
    slim: at any height a piece narrower than 2 x slim m is worn away; 1.2 m above the ground twice that"""
    if k["solid"]:
        o = np.maximum.accumulate(o[:, :, ::-1], axis=2)[:, :, ::-1]
    if k["slim"] > 0:
        op = lambda r: maximum_filter(minimum_filter(o, footprint=_disc(r)), footprint=_disc(r))
        a = op(max(1.5, k["slim"] / vx)); b = op(min(PAD / 2 - .1, 2 * k["slim"] / vx)); o = np.where((z[None, None] - G[:, :, None]) > 1.2, b, a)
        if k["solid"]:
            o = np.maximum.accumulate(o[:, :, ::-1], axis=2)[:, :, ::-1]
    return gf(o, max(.5, k["wear"] / vx), mode="nearest", truncate=3)


V1 = dict(round=0., solid=False, slim=0., wear=.07)                     # how it was until 2026-12-26


_WORK = None


def _call(j):
    return _WORK(j)


def grow(g, mask, kind, params=None, seed=3, voxel=None, tile=20., shape=V1):
    """mask: bool grid, where this kind stands. Decide it block by block (placement.block_mask), never by distance to a path."""
    params = np.ascontiguousarray(params or PARAMS[kind], "f4"); voxel = voxel or VOXEL[kind]
    _lib.set_round(shape['round'])
    fam = FAMILY["beds" if kind == "outcrop" else kind]
    D = _signed(mask, g["step"]); h, w = D.shape; n = round(tile / voxel); vx = tile / n; out = []; jobs = []; s = g["step"]
    for tx in np.arange(g["x0"], g["x0"] + (w - 1) * s, tile):
        for ty in np.arange(g["y0"], g["y0"] + (h - 1) * s, tile):
            a = slice(max(0, int((ty - g["y0"]) / s) - 3), int((ty + tile - g["y0"]) / s) + 4)
            b = slice(max(0, int((tx - g["x0"]) / s) - 3), int((tx + tile - g["x0"]) / s) + 4)
            k = D[a, b] > -.6
            if not k.any():
                continue
            q = g["G"][a, b][k]; z0 = float(np.floor((q.min() - .9) / vx) * vx); nz = int((q.max() + 5.2 - z0) / vx) + 2; m = n + 1 + 2 * PAD
            key = hash((D[a, b].tobytes(), g["G"][a, b].tobytes(), fam, params.tobytes(), seed, vx, tuple(sorted(shape.items()))))
            if key in CACHE:                                                      # the same tile as in the last round
                if CACHE[key] is not None:
                    out.append(CACHE[key])
                continue
            CACHE[key] = None; jobs.append((key, tx, ty, z0, nz, m, a, b))
    def work(job):
        key, tx, ty, z0, nz, m, a, b = job
        o = np.empty((m, m, nz), "f4")
        _lib.tile(o, m, m, nz, tx - PAD * vx, ty - PAD * vx, z0, vx, fam, g["G"], g["lo"] if kind == "bank" else g["Gs"], g["S"], D,
                  g["top"], g["low"], g["face"], w, h, g["x0"], g["y0"], s, params, seed)
        o = np.minimum(o, maximum_filter(minimum_filter(o, 3), 3) + .20)            # no needles thinner than 3 voxels
        ax = tx + (np.arange(m) - PAD) * vx; ay = ty + (np.arange(m) - PAD) * vx; AX, AY = np.meshgrid(ax, ay, indexing="ij")
        Q_ = np.c_[AX.ravel(), AY.ravel()]; gz = at(g, Q_).reshape(m, m); zz = z0 + np.arange(nz) * vx; o = heal(o, zz, gz, vx, shape)
        if shape["solid"]:                                                    # inside its border rock always stands at least 12 cm over the soil
            inn = at(dict(g, D=D), Q_, "D").reshape(m, m)[:, :, None] > .3; o = np.where(inn, np.maximum(o, ((gz + .16)[:, :, None] - zz[None, None]) * .7), o)
        o = o[PAD:-PAD, PAD:-PAD]                            # no steps of the voxel grid (they read as thin lines)
        if o.max() <= 0 or o.min() >= 0:
            return key, None
        V, F, _, _ = marching_cubes(-o, 0.); V = V * vx + np.array([tx, ty, z0])
        F = F[((V[:, 2] - at(g, V))[F] > -.28).any(1)]                               # what lies deep in the ground is not kept
        if not len(F):
            return key, None
        u, i = np.unique(F, return_inverse=True); return key, (V[u], i.reshape(-1, 3))

    global _WORK
    _WORK = work
    if jobs:
        def take(res):
            for key, r in res:
                CACHE[key] = r
                if r is not None:
                    out.append(r)
        if sys.platform == "win32" or len(jobs) < 4:                              # no fork on Windows: one process
            take(map(work, jobs))
        else:
            import multiprocessing as mp
            with mp.get_context("fork").Pool(2) as p:
                take(p.imap(_call, jobs))
    return _weld(out, tile, g)


def simplify(V, F, share):
    """fewer triangles, open edges get a skirt. Needs fast-simplification."""
    import fast_simplification as fs
    v, f = fs.simplify(V.astype("f4"), F.astype("i4"), target_count=max(60, int(len(F) * share)), agg=5)
    return skirt(np.asarray(v, float), np.asarray(f, int))


def skirt(v, f):
    """a flap of 34 cm into the body along open edges, so that tiles at different detail show no gap"""
    N = np.zeros_like(v); t = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for k in range(3):
        np.add.at(N, f[:, k], t)
    N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9
    d = np.r_[f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]; _, i, c = np.unique(np.sort(d, 1), axis=0, return_index=True, return_counts=True); b = d[i[c == 1]]
    if len(b):
        q = np.unique(b); m = np.full(len(v), -1); m[q] = np.arange(len(q)) + len(v); W = v[q] - N[q] * .34; W[:, 2] -= .05
        f = np.r_[f, np.stack([b[:, 1], b[:, 0], m[b[:, 0]]], 1), np.stack([b[:, 1], m[b[:, 0]], m[b[:, 1]]], 1)]; v = np.r_[v, W]
    return v, f


def colors(V, F, g):
    """vertex colour for the skin shader: r tone / 2 with darker cracks, g dirt at the foot, b worn edges, a shift"""
    N = np.zeros_like(V); t = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    for k in range(3):
        np.add.at(N, F[:, k], t)
    N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9
    d = ((V[F] - V[F].mean(1)[:, None]) * N[F]).sum(-1); q = np.zeros(len(V)); w = np.zeros(len(V))
    for k in range(3):
        np.add.at(q, F[:, k], d[:, k]); np.add.at(w, F[:, k], 1)
    cv = q / np.maximum(w, 1); c = np.zeros((len(V), 4))
    c[:, 0] = (.5 + .10 * noise3(V, 4.5, 2) + .05 * noise3(V, 1.2, 3)) * (1 - np.clip(-cv * 16, 0, .5))
    c[:, 1] = np.clip(1 - (V[:, 2] - at(g, V)) / .35, 0, 1) * .6; c[:, 2] = np.clip(cv * 28, 0, 1); c[:, 3] = .2
    return np.clip(c, 0, 1)


def write_obj(path, parts):
    with open(path, "w") as fo:
        n = 1
        for name, V, F in parts:
            fo.write("o %s\n" % name)
            fo.writelines("v %.4f %.4f %.4f\n" % (x, z, -y) for x, y, z in V)            # y up for Unity and Blender
            fo.writelines("f %d %d %d\n" % (a + n, b + n, c + n) for a, b, c in F); n += len(V)
