"""Shape checks on FINISHED meshes: does a rock look like a rock from 3 m? Every check returns (value, limit, places)."""
import math
import numpy as np
from scipy.ndimage import label
from scipy.spatial import cKDTree
from forms import bodies

LIMIT = dict(folds=0, slits=0, cut_edges=45., flat=44., overhang=1.0, tunnels=0, upright=0, beads=5, spires=0, stumps=0, busy=22., lone_earth=0, earth_on_small=0, earth_rim=25., lumps=56., bare=2.5, line=7., floating=0, width_main=4.5, width_side=2.5, path_mean=45., path_low=12.)


def weld(V, F, d=3):
    u, i = np.unique(np.round(V, d), axis=0, return_inverse=True); F = i.ravel()[F]; return u, F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]


def faces(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]]); a = np.linalg.norm(n, axis=1) / 2; return V[F].mean(1), n / (2 * a[:, None] + 1e-12), a


def _edges(F):
    e = np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1); t = np.tile(np.arange(len(F)), 3); o = np.lexsort((e[:, 1], e[:, 0])); e, t = e[o], t[o]
    i = np.where((e[1:] == e[:-1]).all(1))[0]; return e[i], t[i], t[i + 1]


def rock(V, F, H, angle=52):
    """cut_edges: m of outward edges sharper than 52 deg per 100 m2 | overhang: % of the surface that looks down | tunnels: holes through a body
    busy: % of the surface whose direction differs over 30 deg from the 1 m around it"""
    V, F = weld(V, F); c, n, a = faces(V, F); vis = c[:, 2] > H(c[:, 0], c[:, 1]) + .05; A = a[vis].sum(); e, p, q = _edges(F)
    d = np.degrees(np.arccos((n[p] * n[q]).sum(1).clip(-1, 1))); L = np.linalg.norm(V[e[:, 0]] - V[e[:, 1]], axis=1); out = ((c[q] - c[p]) * n[p]).sum(1) < 0; s = vis[p] & vis[q] & out & (d > angle)
    dn = vis & (n[:, 2] < -.35)
    ne = len(np.unique(np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1), axis=0)); u, k = np.unique(np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1), axis=0, return_counts=True); b = u[k == 1]; nb = 0
    if len(b):
        z, i = np.unique(b, return_inverse=True); i = i.reshape(-1, 2); nb = bodies(np.c_[i, i[:, :1]], len(z))[0]
    _, l = bodies(F, len(V)); nc = len(np.unique(l[F[:, 0]])); tun = max(0, (2 * nc - nb - (len(np.unique(F)) - ne + len(F))) // 2)
    w = np.where(vis)[0]; r = np.random.RandomState(0).permutation(w)[:6000]; T = cKDTree(c[w]); b_ = 0; ar = 0
    for i, js in zip(r, T.query_ball_point(c[r], 1.)):
        js = w[js]; m = (n[js] * a[js][:, None]).sum(0); m /= np.linalg.norm(m) + 1e-9; ar += a[i]; b_ += a[i] * ((m * n[i]).sum() < .866)
    return dict(cut_edges=(L[s].sum() / A * 100, V[e[s, 0]]), overhang=(100 * a[dn].sum() / A, c[dn]), tunnels=(int(tun), []), busy=(100 * b_ / ar, []))


def standing(V, H):
    """(height above ground, narrow width of what shows, share of the height that is in the ground)"""
    h = V[:, 2] - H(V[:, 0], V[:, 1]); s = h > 0
    if s.sum() < 5:
        return 0., 1., 1.
    w = 4 * np.sqrt(max(np.linalg.eigvalsh(np.cov(V[s][:, :2].T))[0], 1e-6)); return float(h.max()), float(w), float(np.clip(-h.min() / (h.max() - h.min()), 0, 1))


def upright(pieces, H, limit=1.15):
    """loose rocks that stand taller than they are wide"""
    return [i for i, V in enumerate(pieces) if (lambda q: q[0] > .5 and q[0] > limit * q[1])(standing(V, H))]


def earth(A, step, rocks_big, big=1.5, rim=.06):
    """A: height of laid earth over the ground (grid). rocks_big: grid, True where a rock over `big` m stands.
    -> lone heaps, steepest 95 % rim angle"""
    m = A > rim; l, n = label(m, np.ones((3, 3))); lone = 0; P = []
    for i in range(1, n + 1):
        q = l == i
        if A[q].max() > .2 and q.sum() * step ** 2 < 40 and not (q & rocks_big).any():
            lone += 1; j = np.argwhere(q).mean(0); P.append(j)
    gy, gx = np.gradient(A, step); s = np.degrees(np.arctan(np.hypot(gx, gy))); r = (A > .01) & (A < .15); return lone, float(np.percentile(s[r], 95)) if r.any() else 0., P


def path_cover(stone, X, Y, L, S, state_len=10.):
    """stone: grid of stone tops. L: metres to the path edge (<0 on it), S: metres along the path -> % per stretch"""
    on = L < 0; k = (S / state_len).astype(int); n = np.bincount(k[on]); return 100 * np.bincount(k[on], stone[on].astype(float)) / np.maximum(n, 1)


def lumps(V, F, H, near=.6, wide=2.5, bend=25.):
    """% of the surface whose direction (seen over 0.6 m) differs over 25 deg from the 2.5 m around it. High = everything is lumps of one size,
    even if no single edge is sharp. Works on even samples, so it does not depend on the triangle size"""
    c, n, a = faces(V, F); w = c[:, 2] > H(c[:, 0], c[:, 1]) + .05; r = np.random.RandomState(1); m = r.choice(np.where(w)[0], int(min(60000, a[w].sum() * 12)), p=a[w] / a[w].sum()); T = V[F[m]]; u, v = r.rand(2, len(m)); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]
    P = T[:, 0] + u[:, None] * (T[:, 1] - T[:, 0]) + v[:, None] * (T[:, 2] - T[:, 0]); N = n[m]; K = cKDTree(P); q = r.permutation(len(P))[:2500]; b = 0
    for i, j, k in zip(q, K.query_ball_point(P[q], near), K.query_ball_point(P[q], wide)):
        x, y = N[j].sum(0), N[k].sum(0); b += x @ y < math.cos(math.radians(bend)) * np.linalg.norm(x) * np.linalg.norm(y)
    return 100 * b / len(q)


def see_through(V, F, up):
    """share of what a player sees of a loose rock (from above and four sides at 35 deg) that is the inside of its shell. Limit 2 %"""
    c, n, a = faces(V, F); st = np.ptp(V, axis=0).max() / 90; bad = tot = 0; up = up / np.linalg.norm(up); t = np.cross(up, [1, 0, 0] if abs(up[0]) < .8 else [0, 1, 0]); t /= np.linalg.norm(t); s = np.cross(up, t)
    r = np.random.RandomState(0); T = V[F]; m = r.randint(0, len(F), 200000); m = r.choice(len(F), 200000, p=a / a.sum()); u, v = r.rand(2, 200000); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]; P = T[m, 0] + u[:, None] * (T[m, 1] - T[m, 0]) + v[:, None] * (T[m, 2] - T[m, 0])
    for d in [up] + [up * .57 + .82 * (math.cos(k) * t + math.sin(k) * s) for k in (0, 1.57, 3.14, 4.71)]:
        x = np.cross(d, up if abs(d @ up) < .95 else t); x /= np.linalg.norm(x); y = np.cross(d, x); key = np.rint(P @ x / st).astype(int) * 100003 + np.rint(P @ y / st).astype(int); o = np.lexsort((-(P @ d), key)); k = key[o]; first = o[np.r_[True, k[1:] != k[:-1]]]; b = n[m[first]] @ d < 0; bad += b.sum(); tot += len(b)
    return bad / tot


def flat_share(V, F, H, near=.45, bend=7.):
    """% of the surface that is really flat over about 1 m. Low = melted, no broken faces"""
    c, n, a = faces(V, F); w = c[:, 2] > H(c[:, 0], c[:, 1]) + .05; r = np.random.RandomState(1); m = r.choice(np.where(w)[0], int(min(60000, a[w].sum() * 25)), p=a[w] / a[w].sum()); T = V[F[m]]; u, v = r.rand(2, len(m)); f = u + v > 1; u[f], v[f] = 1 - u[f], 1 - v[f]
    P = T[:, 0] + u[:, None] * (T[:, 1] - T[:, 0]) + v[:, None] * (T[:, 2] - T[:, 0]); N = n[m]; K = cKDTree(P); q = r.permutation(len(P))[:4000]; k = 0
    for i, j in zip(q, K.query_ball_point(P[q], near)):
        x = N[j].mean(0); k += np.linalg.norm(x) > math.cos(math.radians(bend))
    return 100 * k / len(q)


def folds(V, F, H=None, angle=150):
    """-> places of neighbour faces folded back on each other (black darts in game), open edges above ground inside the surface (slits). Limit 0"""
    V, F = weld(V, F); c, n, a = faces(V, F); e, p, q = _edges(F); up = lambda x: np.ones(len(x), bool) if H is None else x[:, 2] > H(x[:, 0], x[:, 1]) + .02
    m = V[e].mean(1); w = ((n[p] * n[q]).sum(1) < math.cos(math.radians(angle))) & (np.minimum(a[p], a[q]) > 1e-9) & up(m); u, k = np.unique(np.sort(np.r_[F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]], 1), axis=0, return_counts=True); o = V[u[k == 1]].mean(1); o = o[up(o)]; return m[w], o
