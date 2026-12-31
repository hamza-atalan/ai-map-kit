"""Measured checks. Every one must report 0 / inside its limit before a package leaves. See reference/checks.md."""
import numpy as np


class Top:
    """highest surface seen from above, on a grid"""
    def __init__(s, box, step=.25):
        s.x0, s.x1, s.y0, s.y1 = box; s.st = step; s.w = int((s.x1 - s.x0) / step); s.h = int((s.y1 - s.y0) / step); s.z = np.full((s.h, s.w), -1e9)

    def add(s, V, F):
        T = np.stack([(V[:, 0] - s.x0) / s.st, (V[:, 1] - s.y0) / s.st, V[:, 2]], -1)[F]; a, b, c = T[:, 0], T[:, 1], T[:, 2]
        lo = np.floor(T.min(1)[:, :2]).astype(int); hi = np.ceil(T.max(1)[:, :2]).astype(int); d = (b[:, 0] - a[:, 0]) * (c[:, 1] - a[:, 1]) - (c[:, 0] - a[:, 0]) * (b[:, 1] - a[:, 1])
        for k in np.where((abs(d) > 1e-9) & (hi > 0).all(1) & (lo[:, 0] < s.w) & (lo[:, 1] < s.h))[0]:
            x = np.arange(max(0, lo[k, 0]), min(s.w, hi[k, 0] + 1)); y = np.arange(max(0, lo[k, 1]), min(s.h, hi[k, 1] + 1))
            if not len(x) or not len(y):
                continue
            X, Y = np.meshgrid(x + .5, y + .5); A, B, C = a[k], b[k], c[k]
            u = ((X - A[0]) * (C[1] - A[1]) - (C[0] - A[0]) * (Y - A[1])) / d[k]; v = ((B[0] - A[0]) * (Y - A[1]) - (X - A[0]) * (B[1] - A[1])) / d[k]
            z = np.where((u >= -.001) & (v >= -.001) & (u + v <= 1.001), A[2] + u * (B[2] - A[2]) + v * (C[2] - A[2]), -1e9)
            q = s.z[y[0]:y[-1] + 1, x[0]:x[-1] + 1]; np.maximum(q, z, out=q)

    def at(s, x, y):
        return s.z[np.clip(((np.asarray(y) - s.y0) / s.st).astype(int), 0, s.h - 1), np.clip(((np.asarray(x) - s.x0) / s.st).astype(int), 0, s.w - 1)]


def bare_steep(g, top, L, limit=.52):
    """m2 of steep ground (slope over 0.52) that nothing covers, and the largest patch. Limit: patch 2.5 m2"""
    from scipy.ndimage import label
    b = (g["S"] > limit) & (L > .75) & ~(top.at(g["X"], g["Y"]) > g["G"] + .02); l, n = label(b); a = np.bincount(l.ravel()); a[0] = 0; k = g["step"] ** 2
    return float(b.sum() * k), float(a.max() * k)


def _along(P):
    P = np.asarray(P, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
    for s in np.arange(1, d[-1] - 1, .5):
        x, y = np.interp(s, d, P[:, 0]), np.interp(s, d, P[:, 1]); tx, ty = np.interp(s + 1, d, P[:, 0]) - np.interp(s - 1, d, P[:, 0]), np.interp(s + 1, d, P[:, 1]) - np.interp(s - 1, d, P[:, 1])
        q = np.hypot(tx, ty) or 1; yield x, y, -ty / q, tx / q


def rock_line(paths, top, height):
    """longest stretch (m) on which the first solid thing keeps one distance (+-0.25 m) to the path. Limit 7 m"""
    best = 0
    for P, hw in paths:
        for side in (-1, 1):
            o = []; t = np.arange(hw - 1., hw + 4, .12)
            for x, y, nx, ny in _along(P):
                px, py = x + nx * side * t, y + ny * side * t; h = np.where(top.at(px, py) > height(px, py) + .15)[0]; o.append(t[h[0]] if len(h) else np.nan)
            a = 0; o = np.array(o)
            for b in range(len(o)):
                while a <= b and (np.isnan(o[a:b + 1]).any() or np.ptp(o[a:b + 1]) > .5):
                    a += 1
                best = max(best, b - a)
    return best * .5


def free_width(paths, top, height):
    """narrowest free width of every path (obstacle = higher than 0.25 m)"""
    out = []; t = np.arange(-4, 4.1, .25)
    for P, hw in paths:
        w = 99.
        for x, y, nx, ny in _along(P):
            px, py = x + nx * t, y + ny * t; b = top.at(px, py) > height(px, py) + .25; a = c = 16
            while a > 0 and not b[a]: a -= 1
            while c < 32 and not b[c]: c += 1
            w = min(w, 0 if b[16] else (c - a - 1) * .25)
        out.append(w)
    return out


def inside_out(V, F):
    """number of closed parts whose faces look inwards (negative volume). Limit 0"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    n, l = connected_components(coo_matrix((np.ones(2 * len(F)), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), (len(V),) * 2), directed=False); bad = 0
    for k in np.unique(l[F[:, 0]]):
        T = V[F[l[F[:, 0]] == k]]; T = T - T.reshape(-1, 3).mean(0); bad += np.einsum("ij,ij->", T[:, 0], np.cross(T[:, 1], T[:, 2])) < -1e-6
    return int(bad)


def comb_marks(picture):
    """wood picture, grain along x: short dark marks across the grain that stand side by side, per 10,000 px. Limit 0"""
    import cv2
    from scipy.spatial import cKDTree
    a = cv2.cvtColor(cv2.imread(str(picture)), cv2.COLOR_BGR2GRAY).astype("f"); b = cv2.GaussianBlur(a, (0, 0), 4) + 4
    m = cv2.morphologyEx((a - b) / b, cv2.MORPH_BLACKHAT, np.ones((1, 7), "u1")); v = cv2.erode(m, np.ones((7, 1), "u1")) > .09
    n, _, s, c = cv2.connectedComponentsWithStats(v.astype("u1"), connectivity=8); k = np.array([c[i] for i in range(1, n) if s[i, 2] <= 6 and s[i, 4] >= 3])
    return 0. if len(k) < 2 else float((cKDTree(k * [1, 1.6]).query(k * [1, 1.6], 2)[0][:, 1] < 24).sum() / a.size * 1e4)


def content_outside(content, r_inside, z):
    """embers in a bowl, water in a basin: points outside the inner profile (r_inside over z). Limit 0"""
    return int((np.hypot(content[:, 0], content[:, 1]) > np.interp(content[:, 2], z, r_inside) + 1e-3).sum())


def floating(V, F, ground, others=None, limit=.03):
    """bodies that hang in the air (lowest point above the ground, touching nothing). Run it on EVERY detail step of the delivered file. Limit 0"""
    from forms import drop_floating
    w, k = np.unique(np.round(V, 3), axis=0, return_inverse=True); G = k.ravel()[F]; G = G[(G[:, 0] != G[:, 1]) & (G[:, 1] != G[:, 2]) & (G[:, 0] != G[:, 2])]
    return len(G) - len(drop_floating(w, G, lambda x, y: ground(x, y) + limit, others, .25)[1])


def bare_everywhere(H, box, rock, built, step=.25, wall_gap=3., slope=.55, least=2.2, tall=2.0):
    """steep ground without rock ANYWHERE, also inside keep-out places. The usual `bare` leaves keep-out places out and so missed a naked cliff of
    15 m at a rope bridge. rock, built: lists of (V, F); built = walls and stairs that stand in front of a step.
    -> [(m2, x, y, height)], only places higher than `tall`"""
    import build, forms
    from scipy.ndimage import distance_transform_edt as edt, label, maximum_filter
    g = forms.prep(H, box, lip=-.24); z = np.full(g["G"].shape, -1e9); w = z.copy()
    for v, f in rock:
        build.raster_into(z, v, f, g)
    for v, f in built:
        build.raster_into(w, v, f, g)
    b = (g["S"] > slope) & ~(z > g["G"] + .02) & ~(edt(~(w > g["G"] - .3)) * step < wall_gap); l, n = label(maximum_filter(b, 3)); o = []
    for i in range(1, n + 1):
        q = (l == i) & b; a = q.sum() * step ** 2; h = float(np.ptp(g["G"][q])) if q.any() else 0.
        if a > least and h > tall:
            j = np.argwhere(q).mean(0); o.append((round(float(a), 1), round(float(j[1] * step + box[0]), 1), round(float(j[0] * step + box[2]), 1), round(h, 1)))
    return sorted(o, reverse=True)
