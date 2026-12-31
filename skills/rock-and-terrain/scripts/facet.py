"""worn rock -> broken faces. The surface is split into areas that look the same way (position + direction), every area becomes one flat face.
Neighbours share their edge, so nothing tears; the rock keeps its place and volume."""
import numpy as np
from scipy.spatial import cKDTree
import shape


def _acc(i, v, n):
    return np.stack([np.bincount(i, v[:, k], n) for k in range(3)], 1)


def areas(c, n, a, size, turn, r, rounds=8):
    m = r.choice(len(c), max(6, int(a.sum() / size ** 2 * 1.15)), p=a / a.sum(), replace=False) if len(c) > 6 else np.arange(len(c)); s, q = c[m].copy(), n[m].copy()
    for _ in range(rounds):
        l = cKDTree(np.c_[s / size, q * turn]).query(np.c_[c / size, n * turn])[1]; w = np.bincount(l, a, len(s)); ok = w > 0; s[ok] = _acc(l, c * a[:, None], len(s))[ok] / w[ok][:, None]; t = _acc(l, n * a[:, None], len(s)); q[ok] = t[ok] / (np.linalg.norm(t[ok], axis=1)[:, None] + 1e-9)
    return l, q


def flatten(V, F, size=1.8, turn=1.3, boost=1.35, rounds=40, seed=3, pin=None, up=.06):
    """size: m of a face. boost: 1 = only flat, over 1 the faces also lean more against each other"""
    r = np.random.RandomState(seed); c, n, a = shape.faces(V, F); l, q = areas(c, n, a, size, turn, r); g = cKDTree(c); big = np.zeros_like(q); s = _acc(l, c * a[:, None], len(q)) / np.maximum(np.bincount(l, a, len(q)), 1e-9)[:, None]
    T = cKDTree(s); w = np.bincount(l, a, len(q))
    for i, j in enumerate(T.query_ball_point(s, size * 1.9)):
        big[i] = (q[j] * w[j][:, None]).sum(0)
    big /= np.linalg.norm(big, axis=1)[:, None] + 1e-9; q = big + boost * (q - big); q[:, 2] = np.maximum(q[:, 2], up); q /= np.linalg.norm(q, axis=1)[:, None]
    N = q[l]; W = V.copy(); I = F.T.ravel(); k = np.maximum(np.bincount(I, minlength=len(V)), 1)[:, None]
    for _ in range(rounds):
        C = W[F].mean(1); d = np.concatenate([N * (N * (C - W[F[:, j]])).sum(1)[:, None] for j in range(3)]); W = W + _acc(I, d, len(V)) / k * .9
        if pin is not None:
            W[pin] = V[pin]
    return W, l


def split(V, F):
    e = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); u, i = np.unique(e, axis=0, return_inverse=True); m = len(F); i = i.ravel() + len(V); a, b, c = i[:m], i[m:2 * m], i[2 * m:]
    return np.r_[V, (V[u[:, 0]] + V[u[:, 1]]) / 2], np.r_[np.c_[F[:, 0], a, c], np.c_[F[:, 1], b, a], np.c_[F[:, 2], c, b], np.c_[a, b, c]]


def fair(V, F, n=2):
    e = np.unique(np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1), axis=0); k = np.maximum(np.bincount(e.ravel(), minlength=len(V)), 1)[:, None]
    for _ in range(n):
        V = V + .5 * ((_acc(e[:, 0], V[e[:, 1]], len(V)) + _acc(e[:, 1], V[e[:, 0]], len(V))) / k - V)
    return V


def _sides(F):
    return np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1)


def _unit(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); l = np.linalg.norm(n, axis=1); return n / (l[:, None] + 1e-15), l


def clean(F):
    """drop triangles without area and two triangles that lie back to back on the same three corners"""
    F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]
    while True:
        _, i, k = np.unique(np.sort(F, 1), axis=0, return_inverse=True, return_counts=True); bad = k[i.ravel()] > 1
        if not bad.any():
            return F
        F = F[~bad]


def mend(a, b, F, H=None, steps=(0, .1, .2, .4, .6, .8, 1.), deg=125., rounds=30):
    """no fold in the soft shape, the sharp shape or any shape between. A fold = two neighbour faces turned over `deg` against each other, seen in game
    as a black dart. Its few vertices go to the mean of their neighbours, all others stay. Open borders end up in the ground.
    -> soft, sharp, triangles, folded triangles that are left"""
    from scipy.sparse import coo_matrix
    a, b, F = a.copy(), b.copy(), clean(F); n = len(a); e = _sides(F); t = np.tile(np.arange(len(F)), 3); o = np.lexsort((e[:, 1], e[:, 0])); e, t = e[o], t[o]; i = np.where((e[1:] == e[:-1]).all(1))[0]; p, q = t[i], t[i + 1]
    e, k = np.unique(e, axis=0, return_counts=True); rim = np.unique(e[k == 1]); A = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr(); d = np.maximum(np.asarray(A.sum(1)).ravel(), 1); c = np.cos(np.radians(deg)); age = np.zeros(n)
    fixed = np.zeros(n, bool); fixed[rim] = True
    for r in range(rounds):
        bad = np.zeros(len(F), bool)
        for s in steps:
            u, l = _unit(a + s * (b - a), F); w = ((u[p] * u[q]).sum(1) < c) | (l[p] < 1e-7) | (l[q] < 1e-7); bad[p[w]] = bad[q[w]] = True
        m = np.zeros(n, bool); m[F[bad].ravel()] = True
        if not m.any():
            break
        age[m] += 1; g = m | ((A @ (m & (age >= 6)).astype(float)) > 0)
        if r < rounds // 2:
            g &= ~fixed
        g = np.where(g)[0]; S = A[g]
        for x in (a, b):
            x[g] += .6 * (S @ x / d[g][:, None] - x[g])
    if H is not None and len(rim):
        for x in (a, b):
            h = x[rim, 2] - H(x[rim, 0], x[rim, 1]); z = (h > -.05) & (h < .6); x[rim[z], 2] -= h[z] + .05
    u, i = np.unique(F, return_inverse=True); return a[u], b[u], i.reshape(-1, 3), int(bad.sum())


def fewer(soft, sharp, F, count, agg=6, H=None):
    """simplify the sharp shape and carry the soft one along: same vertices, same triangles in both. The carrying folds triangles, so mend after it"""
    import fast_simplification as fs
    _, _, col = fs.simplify(sharp.astype("f4"), F.astype("i4"), target_count=int(count), agg=agg, return_collapses=True); p, t, m = fs.replay_simplification(sharp.astype("f4"), F.astype("i4"), col); p, t, m = np.asarray(p, float), np.asarray(t), np.asarray(m)
    D = _acc(m, soft - sharp, len(p)) / np.maximum(np.bincount(m, minlength=len(p)), 1)[:, None]; return mend(p + D, p, t, H)[:3]


def pair(V, F, H=None, size=2.0, boost=1.7, share=1., seed=3):
    """-> soft, sharp, triangles. Any shape between them is soft + s * (sharp - soft), s = 0 to 1"""
    v, f = split(V, clean(F)); b = fair(v, f)
    if H is None:
        return fewer(*mend(v, flatten(b, f, size=size, boost=boost, seed=seed, up=-1.)[0], f, rounds=10)[:3], len(F) * share)
    h = v[:, 2] - H(v[:, 0], v[:, 1]); w = flatten(b, f, size=size, boost=boost, seed=seed, pin=h < -.1)[0]; g = H(w[:, 0], w[:, 1]) + np.minimum(h, .10); w[:, 2] = np.where(h > 0, np.maximum(w[:, 2], g), w[:, 2])
    return fewer(*mend(v, w, f, H, rounds=10)[:3], len(F) * share, H=H)
