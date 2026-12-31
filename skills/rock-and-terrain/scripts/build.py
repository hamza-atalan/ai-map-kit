"""One call from bare ground to a checked scene. build(...) makes it, inspect(...) measures it, solve(...) repeats: measure -> turn the knob that belongs to the fault -> build again."""
import math, time
import numpy as np
from scipy.ndimage import binary_dilation, binary_opening, distance_transform_edt as edt, gaussian_filter as gf, find_objects, label, maximum_filter, minimum_filter
import checks, forms, placement as pl, shape
from forms import noise2, smooth

# how it was until 2026-12-26. The loop must be able to start here and come out clean
OLD = dict(mend=False, sharp=0., cover=False, edge=0, keep=.5, calm=False, round=0., solid=False, slim=0., wear=.07, agg=5, share=.2, min_face=.8, min_patch=0., earth_from=.12, earth_rim=89., fill_bare=True, mix=True, hero=0., path=.24, path_low=0., flat=False)
CALM = {"slab": (1.0, 4.5, 0.9, 0., 0., 0.6), "beds": (2.6, 8., .45, .10, .06, .3), "crag": (4.2, 9., .45, .08, .10, .2), "high": (10.5, 17., .20, .20, -.15, .2)}        # few big masses
CHOSEN = .2                # sharpness the user chose in Unity on 2026-12-26 (20 of 100). Only he changes it
NEW = dict(mend=True, sharp=CHOSEN, cover=True, edge=0, keep=.5, calm=True, round=1., solid=True, slim=.4, wear=.10, agg=3, share=.2, min_face=1.1, min_patch=9., earth_from=3.5, earth_rim=22., fill_bare=False, mix=False, hero=.6, path=.55, path_low=.20, flat=True, high=12.)


def raster_into(Z, V, F, g, up=2):
    """write the top of a mesh into the grid Z. Only the window of the mesh is touched, so ten thousand stones stay cheap"""
    if not len(F):
        return Z
    st = g["step"]; h, w = Z.shape; T = V[F]; n = np.maximum(1, np.ceil(np.linalg.norm(T[:, 1:] - T[:, :1], axis=2).max(1) / st * up).astype(int))
    for m in np.unique(n):
        t = T[n == m]; a, b = np.meshgrid(np.arange(m + 1), np.arange(m + 1)); k = a + b <= m; a, b = a[k] / m, b[k] / m
        p = (t[:, None, 0] * (1 - a - b)[None, :, None] + t[:, None, 1] * a[None, :, None] + t[:, None, 2] * b[None, :, None]).reshape(-1, 3)
        i, j = np.rint((p[:, 0] - g["x0"]) / st).astype(int), np.rint((p[:, 1] - g["y0"]) / st).astype(int); q = (i >= 0) & (i < w) & (j >= 0) & (j < h); np.maximum.at(Z, (j[q], i[q]), p[q, 2])
    return Z


def raster(V, F, g, up=2):
    return raster_into(np.full(g["G"].shape, -1e9), V, F, g, up)


def rot(yaw, a=0., b=0.):
    c, s = math.cos(yaw), math.sin(yaw); A = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]); c, s = math.cos(a), math.sin(a); B = np.array([[1, 0, 0], [0, c, -s], [0, s, c]]); c, s = math.cos(b), math.sin(b)
    return A @ B @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])


def lay(V, F):
    """turn a rock so that it lies: shortest axis up, longest along x. A scan with an open back lies on that back, so nobody can look into it"""
    c, n, a = shape.faces(V, F); C = V - V.mean(0); o = (n * a[:, None]).sum(0) / a.sum(); _, E = np.linalg.eigh(np.cov(C.T)); up = E[:, 0]
    if np.linalg.norm(o) > .06:
        up = o / np.linalg.norm(o)
    elif np.linalg.norm(o) > .004:
        up = up * (np.sign(up @ o) or 1)
    x = E[:, 2] - up * (E[:, 2] @ up); x /= np.linalg.norm(x); return C @ np.stack([x, np.cross(up, x), up]).T


def sound(lib, limit=.02):
    """gate for the library: rocks that show their hollow inside when they lie are never used"""
    v = {k: shape.see_through(lay(V, F), F, np.array([0, 0, 1.])) for k, (V, F) in lib.items()}; return {k: lib[k] for k in lib if v[k] < limit}, v


def onto(V, x, y, H, size, share=.8):
    """lean the rock back onto the slope: its closed face looks out of the hill, its open back lies in the hill"""
    e = size * .4; n = np.array([-(H(x + e, y) - H(x - e, y)) / 2 / e, -(H(x, y + e) - H(x, y - e)) / 2 / e, 0.]) * share; n[2] = 1; n = n.astype(float) / np.linalg.norm(n); z = np.array([0, 0, 1.]); v = np.cross(z, n); c = n[2]
    K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); return V @ (np.eye(3) + K + K @ K / (1 + c)).T


def seat(W, x, y, H, sink):
    """put a rock on the ground so that `sink` of its height is under the lowest ground at its outline"""
    p = W + [x, y, 0]; h = p[:, 2] - H(p[:, 0], p[:, 1]); a, b = np.percentile(h, [3, 97]); return p - [0, 0, a + sink * (b - a)]            # sink: share of its thickness over the ground it covers


def stands_well(V, F, H, body, show=.5, hollow=.09):
    """a loose rock may not stick out of a cliff as a stump, and it may not hang over: at least half of it shows, under 9 % of what shows looks down"""
    h = V[:, 2] - H(V[:, 0], V[:, 1]) > .03
    if body is not None and h.any():
        g, z = body; i = np.rint((V[:, 0] - g["x0"]) / g["step"]).astype(int).clip(0, z.shape[1] - 1); j = np.rint((V[:, 1] - g["y0"]) / g["step"]).astype(int).clip(0, z.shape[0] - 1)
        if (V[h, 2] > z[j[h], i[h]] + .03).mean() < show:
            return False
    c, n, a = shape.faces(V, F); v = c[:, 2] > H(c[:, 0], c[:, 1]) + .15; return a[v & (n[:, 2] < -.35)].sum() < hollow * a[v].sum()


def zone_a(g, L, free, seed):
    """two looks, chosen by the place. A: big ready rocks, on faces over 4 m, more than 3 m off a path and 6 m off camps, graves and walls.
    B: only the calm rock mass, everywhere else. Even on high faces A and B take turns every 40 to 60 m, so the eye can rest"""
    G = g["Gs"]; st = g["step"]; k = int(9 / st); rel = maximum_filter(G, k) - minimum_filter(G, k); n = noise2(g["X"], g["Y"], 52., 900 + seed) + .35 * noise2(g["X"], g["Y"], 17., 901 + seed); return (rel > 4.) & (L > 3.) & (n > -.12) & (edt(free) * st > 6.)


def clear(g, V):
    """True when no point of a new rock lies in a keep-out place"""
    i = np.rint((V[::3, 0] - g["x0"]) / g["step"]).astype(int); j = np.rint((V[::3, 1] - g["y0"]) / g["step"]).astype(int); h, w = g["free"].shape; q = (i >= 0) & (i < w) & (j >= 0) & (j < h); return q.all() and bool(g["free"][j, i].all())


def heroes(g, H, core, L, lib, r, dens, body=None):
    """ready rocks made big, one scale for all axes: few big ones as tall as the face, some middle ones leaning on them, small ones at the foot"""
    st = g["step"]; G = g["Gs"]; k = int(7 / st); rel = gf(maximum_filter(G, k) - minimum_filter(G, k), 1.5 / st); gy, gx = np.gradient(gf(G, 2 / st), st); C = np.argwhere(core & (rel > 1.6) & (L > 1.2)); C = C[r.permutation(len(C))]; out = []; P = []
    names = sorted(lib)
    def put(x, y, size, yaw, sink, kind):
        if any(math.hypot(x - a, y - b) < .42 * (size + s) and (kind == kd or kind != "small") for a, b, s, kd in P) or float(forms.at(g, np.array([[x, y, 0.]]), "L")[0]) < .46 * size + .5:
            return False
        W = lib[names[r.randint(len(names))]]; V, F = W; V = lay(V, F); V = V * (size / np.ptp(V, axis=0).max()); V = V @ rot(yaw, r.normal(0, .08), r.normal(0, .08)).T; V = onto(V, x, y, H, size) if kind != "small" else V; V = seat(V, x, y, H, sink)
        if not clear(g, V) or shape.upright([V], H) or not stands_well(V, F, H, body):
            return False
        P.append((x, y, size, kind)); out.append(dict(V=V, F=F, size=size, kind=kind)); return True
    for j, i in C:
        e = float(np.clip(rel[j, i] * r.uniform(1.2, 2.0), 3.5, 14.))
        if any(math.hypot(g["X"][j, i] - a, g["Y"][j, i] - b) < .62 / dens * (e + s) for a, b, s, kd in P if kd == "big"):
            continue
        yaw = math.atan2(gx[j, i], -gy[j, i]) + r.normal(0, .3)
        if put(g["X"][j, i], g["Y"][j, i], e, yaw, .38, "big"):
            for _ in range(r.randint(1, 4)):
                a = r.uniform(0, 6.28); d = e * r.uniform(.45, .7); put(g["X"][j, i] + d * math.cos(a), g["Y"][j, i] + d * math.sin(a), e * r.uniform(.28, .5), r.uniform(0, 6.28), .4, "middle")
    return out


def earth_sheet(g, rockz, big, L, knob, seed=0):
    """laid earth as a height over the ground. It ends flat: never steeper than earth_rim, only beside a rock over earth_from"""
    X, Y, st = g["X"], g["Y"], g["step"]; near = edt(~(big & (rockz > g["G"] + .12))) * st; t = np.clip(1 - near / (2.2 * (.75 + .6 * noise2(X, Y, 4.6, 211 + seed))).clip(.8), 0, 1)
    A = .55 * np.clip(.45 + .9 * noise2(X, Y, 3.6, 212 + seed) + .25 * noise2(X, Y, .9, 213 + seed), 0, 1.2) * t * t * (3 - 2 * t) * smooth(.1, 1.2, L)
    return relax(A, st, knob["earth_rim"])


def relax(A, st, rim):
    """lower the sheet until no step is steeper than rim: the greatest surface under A with that slope"""
    lim = math.tan(math.radians(rim * .8)) * st
    for _ in range(80):
        p = np.pad(A, 1, mode="edge"); m = np.minimum.reduce([p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]]) + lim; B = np.minimum(A, m)
        if np.abs(B - A).max() < 1e-4:
            break
        A = B
    return A


def sheet_mesh(g, A, rim=.012):
    m = binary_dilation(A > rim, iterations=1); k = np.full(A.shape, -1); k[m] = np.arange(m.sum()); V = np.c_[g["X"][m], g["Y"][m], (g["G"] + A - .02)[m]]; a, b, c, e = k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]; q = (a >= 0) & (b >= 0) & (c >= 0) & (e >= 0)
    return V, np.concatenate([np.stack([a[q], b[q], c[q]], 1), np.stack([a[q], c[q], e[q]], 1)])


def along(g, paths):
    """metres along the nearest path (all paths one after the other)"""
    X, Y = g["X"], g["Y"]; best = np.full(X.shape, 1e9); S = np.zeros(X.shape); off = 0; own = np.zeros(X.shape, int)
    for q, (P, w) in enumerate(paths):
        P = np.asarray(P, float); d = np.r_[0, np.cumsum(np.hypot(*np.diff(P, axis=0).T))]
        for a, b, s0, s1 in zip(P[:-1], P[1:], d[:-1], d[1:]):
            t = np.clip(((X - a[0]) * (b[0] - a[0]) + (Y - a[1]) * (b[1] - a[1])) / ((b - a) ** 2).sum(), 0, 1); D = np.hypot(X - a[0] - t * (b[0] - a[0]), Y - a[1] - t * (b[1] - a[1])) - w; m = D < best; best[m] = D[m]; S[m] = off + s0 + t[m] * (s1 - s0); own[m] = q
        off += 10 * math.ceil(d[-1] / 10)
    return S, own


def paving(g, L, S, own, stones, knob, r, block):
    """broken slabs: most of the way whole, about a fifth nearly gone, never empty. Cover is measured while laying"""
    st = .125; h, w = g["G"].shape; NOISE = gf(r.rand(4000), 1.); n1 = lambda s: np.interp(s, np.arange(4000) * 6., NOISE)
    from scipy.ndimage import zoom
    zz = lambda A, o=1: zoom(A, 2, order=o); Lf, Sf, Bf = zz(L), zz(S, 0), zz(block.astype("f4")) > .3; ownf = zz(own, 0); on = (Lf < 0) & (ownf == 0); f_ = n1(Sf); a_, b_ = np.quantile(f_[on], [.16, .30]) if on.any() else (0, 1); want = knob["path_low"] + (knob["path"] - knob["path_low"]) * smooth(a_, b_, f_); taken = np.zeros(Lf.shape, bool); out = []; C = np.argwhere(on & ~Bf & (Lf < -.15)); C = C[r.permutation(len(C))][:300000]
    cell = (Sf / 5).astype(int); area = np.maximum(np.bincount(cell[on]), 1); have = np.zeros(len(area)); names = np.argsort([-s["a"] for s in stones])
    for rnd, (lo, hi) in enumerate(((0, .35), (.2, .7), (.5, 1.))):                                          # big slabs first, chips fill
        for j, i in C[rnd::3]:
            c = cell[j, i]
            if taken[j, i] or have[c] / area[c] > want[j, i] * (.6, .85, 1.)[rnd]:
                continue
            s = stones[names[int(r.uniform(lo, hi) * (len(names) - 1))]]; a = r.uniform(0, 6.28); Q = s["V"] @ rot(a).T; u = np.unique(np.rint(np.c_[Q[s["top"], 1], Q[s["top"], 0]] / (st)).astype(int), axis=0) + [j, i]
            if (u < 0).any() or (u[:, 0] >= Lf.shape[0]).any() or (u[:, 1] >= Lf.shape[1]).any() or taken[u[:, 0], u[:, 1]].mean() > .03 or (Lf[u[:, 0], u[:, 1]] > .1).any() or Bf[u[:, 0], u[:, 1]].any():
                continue
            taken[u[:, 0], u[:, 1]] = True; have[c] += len(u); out.append((s, g["x0"] + i * st, g["y0"] + j * st, a))
    m = np.zeros(L.shape, bool); T = taken[:h * 2, :w * 2]; return out, T, on, Sf


def bare_steep(g, L, z, low=1.1, off=.75):
    """steep ground that nothing covers; a step under 1.1 m (1.8 m beside a path) may stay soil with grass"""
    from scipy.ndimage import maximum, minimum
    c = (g["S"] > .52) & (L > off) & (edt(g["free"]) * g["step"] > .8); l, n = label(maximum_filter(c, 3)); k = np.arange(n + 1); h = np.asarray(maximum(g["G"], l, k)) - np.asarray(minimum(g["G"], l, k)); h[0] = 0; return c & (h[l] > np.where(L < 4.5, 1.8, low)) & ~(z > g["G"] + .02)


def close_gaps(sc, lib, r, body, knob, small=1.0, tries=60):
    """steep soil left between a path and the rock: single lying rocks sunk into the slope, each at its own size and distance. They cover it without making a row"""
    g, H, L, st = sc["g"], sc["H"], sc["L"], sc["g"]["step"]; z = body.copy(); names = sorted(lib)
    for p in sc["loose"]:
        raster_into(z, p["V"], p["F"], g)
    idle = 0; spots = [tuple(p["V"].mean(0)[:2]) for p in sc["loose"] if p["kind"] != "big"]
    for _ in range(tries):
        l, n = label(bare_steep(g, L, z)); a = np.bincount(l.ravel()) * st ** 2; a[0] = 0; hit = 0; W = find_objects(l)
        for q in np.where(a > small)[0]:
            w = W[q - 1]; C = np.argwhere(l[w] == q) + [w[0].start, w[1].start]
            for _ in range(12 + int(a[q] * 2)):
                j, i = C[r.randint(len(C))]; x, y = g["X"][j, i], g["Y"][j, i]; room = (L[j, i] - .35) / .5; e = min(float(r.choice([r.uniform(1.1, 2.0), r.uniform(1.8, 3.4), r.uniform(3., 4.6)])), max(room, 1.1)); V, F = lib[names[r.randint(len(names))]]; V = lay(V, F); V = V * (e / np.ptp(V, axis=0).max()) @ rot(r.uniform(0, 6.28), r.normal(0, .08), r.normal(0, .08)).T; V = seat(onto(V, x, y, H, e, 1.), x, y, H, r.uniform(.35, .5))
                if z[j, i] > g["G"][j, i] + .02:
                    continue
                if L[j, i] < 5 and sum(math.hypot(x - a_, y - b_) < 5. for a_, b_ in spots) > 1:                # never a string of beads: at most three together
                    continue
                if float(forms.at(sc["Lg"], V[::5], "L").min()) < .12 or not clear(g, V) or shape.upright([V], H) or not stands_well(V, F, H, None):
                    continue
                sc["loose"].append(dict(V=V, F=F, size=e, kind="gap")); raster_into(z, V, F, g); hit += 1; spots.append((x, y))
        idle = 0 if hit else idle + 1
        if idle > 7 or not (a > small).any():
            break


def spire_cap(g, z, wide=2.0, tall=1.3):
    """how high rock may reach here: what stands more than `tall` over anything 4 m wide is a pillar"""
    from scipy.ndimage import grey_opening
    n = int(wide / g["step"]); y, x = np.mgrid[-n:n + 1, -n:n + 1]; Z = np.maximum(z, g["G"]); return gf(grey_opening(Z, footprint=x * x + y * y <= n * n), .4 / g["step"]) + tall


def round_shapes(lib, least=.55):
    """small stones: only full shapes. share of the hull that is stone"""
    from scipy.spatial import ConvexHull
    o = {}
    for k, (V, F) in lib.items():
        T = V[F] - V.mean(0); v = abs(np.einsum("ij,ij->", T[:, 0], np.cross(T[:, 1], T[:, 2])) / 6) / ConvexHull(V).volume; o[k] = v
    n = [k for k in o if o[k] >= least]; return sorted(n) if len(n) > 3 else sorted(o, key=o.get)[-6:]


def rock_all(M):
    return M["beds"] | M["slab"] | M["crag"]


def build(H, box, paths, knob, lib, stones, seed=11, must=None, keep_out=None, small=None, pave_paths=None, no_pave=None, extra=()):
    """lib: big ready rocks. small: full stones for heaps and gaps (default: the library). keep_out: grid, True where nothing new may stand
    (graves, camps, walls, bridges). pave_paths: numbers of the paths that carry slabs (default the first). extra: places (x, y, size) that need one more stone"""
    r = np.random.RandomState(seed); g = forms.prep(H, box, lip=-.24); g["paths"] = paths; L = pl.lane(g["X"], g["Y"], paths); st = g["step"]; core = g["S"] > .5
    g["L"] = L.astype("f4"); free = np.ones(L.shape, bool) if keep_out is None else ~keep_out; small = small or lib
    M = pl.choose_kinds(g, L, knob["min_face"], knob["edge"])
    M = {k: m & free for k, m in M.items()}
    if knob["cover"]:                                                                                     # what was filled with earth is rock now: the raised ground itself is rock
        i_, n_, r_ = pl.cells(g, 2., 500 + 17 * knob["edge"]); near = np.where(r_.rand(n_) < .3, r_.uniform(-.1, .5, n_), r_.uniform(.5, 2.4, n_)) + knob["keep"] - .5; Lm = np.full(n_, 99.); np.minimum.at(Lm, i_, L.ravel())
        far = ((Lm > near)[i_].reshape(L.shape) & (L > .25)) | ((gf(g["S"], 1.5) > 1.0) & (L > .4));       # soil cannot stand steeper than 45-48 deg: there it is always rock
        M["slab"] = M["slab"] | free & (binary_dilation(M["bank"] | (core & ~rock_all(M)), iterations=int(.5 / st)) & far & ~M["beds"] & ~M["crag"])
        if must is not None:
            M["slab"] = M["slab"] | (must & free & ~M["beds"] & ~M["crag"])                                          # places the last measurement found open
        M["bank"] = np.zeros_like(rock_ := M["bank"])
    rock = M["beds"] | M["slab"] | M["crag"]
    if knob["min_patch"] > 0:                                                                              # nothing grows on a patch smaller than min_patch
        for k in M:
            m = binary_opening(M[k], iterations=int(.5 / st)) | (must & M[k] if must is not None else False); l, n = label(rock if k != "bank" else m); a = np.bincount(l.ravel()) * st ** 2; M[k] = m & ((a[l] > knob["min_patch"]) | (False if must is None else must)) & (l > 0)
    g["free"] = free
    sc = dict(g=g, Lg=g, L=L, H=H, free=free, paths=paths, rock=[], loose=[], bank=[], family=0); shp = {k: knob[k] for k in ("round", "solid", "slim", "wear")}
    import fast_simplification as fs
    if knob.get("high"):                                                                                    # faces over 12 m: few thick bent beds, else ten thin ones pile up like a cake
        n_ = int(16 / st); T_ = gf(maximum_filter(g["Gs"], n_) - minimum_filter(g["Gs"], n_), 3 / st); hi_ = T_ > knob["high"]; al = rock_all(M) & hi_; M["high"] = al
        for k in ("beds", "slab", "crag"):
            M[k] = M[k] & ~hi_
    for k in ("beds", "slab", "crag", "high") + (("bank",) if knob["fill_bare"] else ()):
        if k not in M or M[k].sum() < 40:
            continue
        for V, F in forms.grow(g, M[k], "crag" if k == "high" else k, CALM.get(k) if knob["calm"] else None, seed=seed, shape=shp if k != "bank" else forms.V1):
            V, F = forms.drop_floating(V, F, H)
            if len(F) < 60:
                continue
            v, f = fs.simplify(V.astype("f4"), F.astype("i4"), target_count=int(len(F) * knob["share"]), agg=knob["agg"]); v, f = np.asarray(v, float), np.asarray(f)
            if k != "bank" and knob["solid"] and knob["sharp"] > 0:                                        # the one dial for the look: 0 worn round, 1 broken faces
                import facet
                a_, b_, f = facet.pair(v, f, H); v = a_ + knob["sharp"] * (b_ - a_)
            (sc["bank"] if k == "bank" else sc["rock"]).append((np.asarray(v, float), np.asarray(f)))
    body = np.full(L.shape, -1e9)
    for V, F in sc["rock"]:
        raster_into(body, V, F, g)
    if knob["solid"]:                                                                                      # no pillar on top of a rock mass
        cap = spire_cap(g, body); f = dict(g); f["cap"] = cap.astype("f4")
        for V, F in sc["rock"]:
            V[:, 2] = np.minimum(V[:, 2], np.maximum(forms.at(f, V, "cap"), H(V[:, 0], V[:, 1]) + np.minimum(V[:, 2] - H(V[:, 0], V[:, 1]), .3)))      # never pushed into the hill
        body = np.where(body > cap, np.maximum(cap, g["G"] + .2), body)
    if knob.get("mend"):                                                                                    # last step on every rock surface: no folded triangles, no open border above the soil
        import facet
        for i, (V, F) in enumerate(sc["rock"]):
            V, _, F, _ = facet.mend(V, V, F, H, steps=(0,)); sc["rock"][i] = (V, F)
    if knob["hero"] > 0:
        sc["loose"] += heroes(g, H, binary_dilation(rock, iterations=2) & (g["S"] > .35) & zone_a(g, L, free, seed), L, lib, r, knob["hero"], (g, body))
    names = sorted(small)
    for x, y, e, a in pl.small_stones(paths, seed):                                                       # small stones: lying, sunk 20-35 %, no earth
        if not (box[0] + 2 < x < box[1] - 2 and box[2] + 2 < y < box[3] - 2):
            continue
        V, F = small[names[r.randint(len(names))]]; q = lay(V, F) if knob["flat"] else V - V.mean(0); q = q * (e / np.ptp(q, axis=0).max()); s = (.12, .3)[knob["flat"]]; tl = (.3, .12)[knob["flat"]]
        W = seat(q @ rot(a, r.normal(0, tl), r.normal(0, tl)).T, x, y, H, s)
        if clear(g, W) and not (knob["flat"] and (shape.upright([W], H) or not stands_well(W, F, H, (g, body), .8))):
            sc["loose"].append(dict(V=W, F=F, size=e, kind="small"))
    for x, y, e in extra:                                                                                  # a stone that breaks a row the last measurement found
        for t_ in range(80):
            e = e * (.99 if t_ else 1.); V, F = small[names[r.randint(len(names))]]; q = lay(V, F); q = q * (e / np.ptp(q, axis=0).max()); W = seat(q @ rot(r.uniform(0, 6.28), r.normal(0, .1), r.normal(0, .1)).T, x + r.normal(0, .2 + t_ * .015), y + r.normal(0, .2 + t_ * .015), H, .34)
            if clear(g, W) and forms.at(g, W[::5], "L").min() > .1 and not shape.upright([W], H) and stands_well(W, F, H, None):
                sc["loose"].append(dict(V=W, F=F, size=e, kind="gap")); break
    if knob["cover"]:
        close_gaps(sc, small, r, body, knob)
    z = body.copy(); l, n = label(body > g["G"] + .12); a = np.bincount(l.ravel()) * st ** 2; big = (l > 0) & (a[l] > knob["earth_from"] ** 2 * .7)
    for p in sc["loose"]:
        raster_into(z, p["V"], p["F"], g)
        if p["size"] > knob["earth_from"]:
            lo, hi = p["V"].min(0), p["V"].max(0); w = (slice(max(0, int((lo[1] - g["y0"]) / st) - 1), int((hi[1] - g["y0"]) / st) + 3), slice(max(0, int((lo[0] - g["x0"]) / st) - 1), int((hi[0] - g["x0"]) / st) + 3)); h_ = dict(g, G=g["G"][w], x0=g["x0"] + w[1].start * st, y0=g["y0"] + w[0].start * st); big[w] |= raster(p["V"], p["F"], h_) > h_["G"] + .12
    sc["rockz"], sc["big"], sc["body"] = z, big, body
    if knob["fill_bare"]:                                                                                  # the old apron: around every stone over 12 cm
        V, F = pl.apron(g, z > g["G"] + .12, L, reach=99.); sc["bank"].append((V, F)); A = np.full(L.shape, -1e9)
        for V, F in sc["bank"]:
            A = np.maximum(A, raster(V, F, g))
        sc["A"] = np.maximum(A - g["G"], 0); sc["earth"] = sc["bank"]
    else:
        sc["A"] = earth_sheet(g, z, big, L, knob, seed); sc["earth"] = [sheet_mesh(g, sc["A"])]
    S, own = along(g, paths); sc["pave"], sc["cover"], sc["on"], sc["S"] = paving(g, L, S, own, stones, knob, r, (z > g["G"] + .05) | (np.zeros(L.shape, bool) if no_pave is None else no_pave)); sc["knob"] = dict(knob)
    if no_pave is not None:                                                                                # a bridge has boards, not slabs: it does not count as an empty road
        from scipy.ndimage import zoom
        sc["on"] = sc["on"] & ~(zoom(no_pave.astype("f4"), 2, order=1) > .02)
    return sc


def rows(paths, T, H, limit=7.):
    """places where the first solid thing keeps one distance to the path for more than limit m -> longest, [(x, y, size)] of a stone that breaks each row"""
    best = 0; P_ = []
    for P, hw in paths:
        for side in (-1, 1):
            o = []; at = []; t = np.arange(hw - 1., hw + 4, .12)
            for x, y, nx, ny in checks._along(P):
                px, py = x + nx * side * t, y + ny * side * t; h = np.where(T.at(px, py) > H(px, py) + .15)[0]; o.append(t[h[0]] if len(h) else np.nan); at.append((x, y, nx * side, ny * side))
            o = np.array(o); a = 0; runs = []
            for b in range(len(o)):
                while a <= b and (np.isnan(o[a:b + 1]).any() or np.ptp(o[a:b + 1]) > .5):
                    a += 1
                runs.append((b - a, a, b))
            used = np.zeros(len(o), bool)
            for n, a, b in sorted(runs, reverse=True):
                best = max(best, n * .5)
                if n * .5 <= limit:
                    break
                if used[a:b + 1].any():
                    continue
                used[a:b + 1] = True; m = (a + b) // 2; x, y, nx, ny = at[m]; e = 1.7 if hw > 1.5 else 1.2; d = max(np.nanmean(o[a:b + 1]) - .85, hw + .12) + e * .42; P_.append((x + nx * d, y + ny * d, e))
    return best, P_


def beads(sc, step=3.2, near=5.):
    """longest string of single stones beside a path: each one within 3.2 m of the next. Limit 5"""
    from scipy.spatial import cKDTree
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    P = np.array([p["V"].mean(0) for p in sc["loose"] if p["kind"] != "big" and p["size"] > .6]).reshape(-1, 3)
    if len(P) < 2:
        return len(P)
    P = P[forms.at(sc["Lg"], P, "L") < near]; q = cKDTree(P[:, :2]).query_pairs(step, output_type="ndarray"); n, l = connected_components(coo_matrix((np.ones(len(q)), (q[:, 0], q[:, 1])), (len(P),) * 2), directed=False) if len(P) else (0, np.zeros(1, int)); return int(np.bincount(l).max())


def old_checks(sc, low=1.1):
    """the checks from before stay: a new rule may not bring an old fault back"""
    g, H = sc["g"], sc["H"]; b = (g["x0"], g["x0"] + (g["G"].shape[1] - 1) * g["step"], g["y0"], g["y0"] + (g["G"].shape[0] - 1) * g["step"]); T = checks.Top((b[0] - g["step"] / 2, b[1] + g["step"], b[2] - g["step"] / 2, b[3] + g["step"]))      # cells centred on the ground grid
    for V, F in sc["rock"] + [(p["V"], p["F"]) for p in sc["loose"]]:
        T.add(V, F)
    P = [(np.array([q for q in np.asarray(p) if b[0] + 3 < q[0] < b[1] - 3 and b[2] + 3 < q[1] < b[3] - 3]), w) for p, w in sc["paths"]]; P = [(p, w) for p, w in P if len(p) > 2]; w = checks.free_width(P, T, H)
    bare = bare_steep(g, sc["L"], T.at(g["X"], g["Y"])); m, n = label(bare); a = np.bincount(m.ravel()).astype(float); a[0] = 0; by = np.bincount(m.ravel(), ((sc["L"] < 3.) & bare).ravel()) > .5 * np.maximum(a, 1); a[by] *= 2.5 / 4.; sc["bare"] = bare      # beside a path 4 m2 of grassy soil may stay: a row of rock there is worse
    line, sc["rows"] = rows(P, T, H)
    return dict(beads=beads(sc), bare=a.max() * g["step"] ** 2, line=line, floating=sum(checks.floating(V, F, H) for V, F in sc["rock"]), width_main=min([x for x, (p, q) in zip(w, P) if q > 1.5] or [99]), width_side=min([x for x, (p, q) in zip(w, P) if q <= 1.5] or [99]))


def inspect(sc):
    g, H = sc["g"], sc["H"]; o = {}; V = []; F = []; n = 0
    for v, f in sc["rock"]:
        V.append(v); F.append(f + n); n += len(v)
    if V:
        V, F = np.concatenate(V), np.concatenate(F); w = []; c = V[F].mean(1); b = np.floor(c[:, :2] / 80.).astype(int)                  # the worst block of 80 m counts, an average would hide it
        for q in np.unique(b, axis=0):
            f = F[(b == q).all(1)]; u, i = np.unique(f, return_inverse=True); v = V[u]; f = i.reshape(-1, 3); c_, n_, a_ = shape.faces(v, f)
            if a_[c_[:, 2] > H(c_[:, 0], c_[:, 1]) + .05].sum() > 150:
                w.append(dict({k: x[0] for k, x in shape.rock(v, f, H).items()}, lumps=shape.lumps(v, f, H)))
        o.update({k: max(x[k] for x in w) for k in w[0]} if w else {}); o["tunnels"] = shape.rock(V, F, H)["tunnels"][0]; o["flat"] = shape.flat_share(V, F, H); q = [shape.folds(v, f, H) for v, f in sc["rock"]]; o["folds"] = sum(len(x[0]) for x in q); x = np.concatenate([x[1] for x in q]); X, Y = g["X"], g["Y"]; o["slits"] = int(((x[:, 0] > X.min() + .5) & (x[:, 0] < X.max() - .5) & (x[:, 1] > Y.min() + .5) & (x[:, 1] < Y.max() - .5)).sum())      # the cut at the rim of the area is no slit
    o["spires"] = int(sum(np.bincount(label((sc["body"] > spire_cap(g, sc["body"]) + .25) & (maximum_filter(g["S"], 9) < 1.4))[0].ravel())[1:] > 6)); o["stumps"] = 0 if not sc["loose"] else sum(not stands_well(p["V"], p["F"], H, (g, sc["body"]) if p["kind"] != "gap" else None) for p in sc["loose"]); o["upright"] = len(shape.upright([p["V"] for p in sc["loose"]], H)); lone, rim, _ = shape.earth(sc["A"], g["step"], sc["big"]); o["lone_earth"] = lone; o["earth_rim"] = rim
    o.update(old_checks(sc)); k = 0
    for p in sc["loose"]:
        if p["size"] < 1.5:
            c = p["V"].mean(0); a = np.linspace(0, 6.28, 16, endpoint=False); d = p["size"] / 2 + .3; i = np.rint((c[0] + d * np.cos(a) - g["x0"]) / g["step"]).astype(int).clip(0, g["G"].shape[1] - 1); j = np.rint((c[1] + d * np.sin(a) - g["y0"]) / g["step"]).astype(int).clip(0, g["G"].shape[0] - 1); d = p["size"] / 2 + 1.3; i2 = np.rint((c[0] + d * np.cos(a) - g["x0"]) / g["step"]).astype(int).clip(0, g["G"].shape[1] - 1); j2 = np.rint((c[1] + d * np.sin(a) - g["y0"]) / g["step"]).astype(int).clip(0, g["G"].shape[0] - 1)
            k += bool(~sc["big"][j2, i2].any() and (sc["A"][j, i] > .1).mean() > .33 and sc["A"][j, i].mean() > sc["A"][j2, i2].mean() + .05)                # a heap of its own: earth rises towards the stone
    o["earth_on_small"] = k; q = (sc["S"] / 10).astype(int); on = sc["on"]; n = np.bincount(q[on]); c = 100 * np.bincount(q[on], sc["cover"][on].astype(float)) / np.maximum(n, 1); c = c[n > 800]; c = c if len(c) else np.array([100.]); o["path_mean"], o["path_low"] = float(c.mean()), float(c.min()); sc["stretch"] = c
    return {a: round(float(b), 1) for a, b in o.items()}


LOW = ("flat", "width_main", "width_side", "path_mean", "path_low")
# fault -> what to turn. The root of the fault, never the single stone
CURE = dict(folds=lambda k: k.update(mend=True), slits=lambda k: k.update(mend=True), flat=lambda k: k.update(sharp=max(k["sharp"], CHOSEN), solid=True, calm=True), beads=lambda k: k.update(edge=k["edge"] + 1), bare=lambda k: k.update(again=k.get("again", 0) + 1) if k["cover"] else k.update(cover=True), line=lambda k: k.update(again=k.get("again", 0) + 1) if k["cover"] else k.update(edge=k["edge"] + 1), width_main=lambda k: k.update(keep=k["keep"] + .4), width_side=lambda k: k.update(keep=k["keep"] + .4), floating=lambda k: k.update(solid=True),
            lumps=lambda k: k.update(calm=True, solid=True, round=1., min_patch=9., min_face=1.1),cut_edges=lambda k: k.update(sharp=max(min(k["sharp"], CHOSEN), k["sharp"] - (.2 if k["solid"] else 0.)), round=1., wear=min(.2, k["wear"] + .03), agg=3), overhang=lambda k: k.update(solid=True), tunnels=lambda k: k.update(solid=True, agg=max(1, k["agg"] - 1), share=min(.3, k["share"] + .03)) if k["solid"] else k.update(solid=True), busy=lambda k: k.update(calm=True) if not k["calm"] else k.update(slim=min(.5, k["slim"] + .4), wear=min(.2, k["wear"] + .02)),
            upright=lambda k: k.update(flat=True), spires=lambda k: k.update(solid=True), stumps=lambda k: k.update(flat=True), lone_earth=lambda k: k.update(fill_bare=False, min_patch=9., min_face=1.1), earth_on_small=lambda k: k.update(earth_from=3.5, fill_bare=False), earth_rim=lambda k: k.update(earth_rim=min(k["earth_rim"], 22.), fill_bare=False),
            path_mean=lambda k: k.update(path=min(.7, k["path"] + .16)), path_low=lambda k: k.update(path_low=min(.35, k["path_low"] + .2)))


def faults(m):
    return [k for k, v in m.items() if (v < shape.LIMIT[k] if k in LOW else v > shape.LIMIT[k])]


def solve(H, box, paths, knob, lib, stones, seed=11, rounds=6, say=print, **site):
    knob = dict(knob); must = None; extra = []
    for i in range(rounds):
        t = time.time(); sc = None; sc = build(H, box, paths, knob, lib, stones, seed, must, extra=extra, **site); m = inspect(sc); flat = m.pop("flat", 0) if knob["sharp"] >= CHOSEN and knob["solid"] else None; bad = faults(m); say("round %d (%.0f s)" % (i + 1, time.time() - t), m, "FAULTS:", bad or "none")
        sc0, m0 = None, m                       # keep one round only: a big area needs the memory
        if knob.get('hook'):
            knob['hook'](sc, m, i)
        if not bad:
            break
        was = dict(knob)
        if "bare" in bad and knob["cover"]:
            l, n = label(sc["bare"]); a = np.bincount(l.ravel()) * sc["g"]["step"] ** 2; a[0] = 0; q = binary_dilation(a[l] > 1.5, iterations=3) & (sc["L"] > .35); g_ = sc["g"]; q &= sc["L"] > .35 + np.clip(.7 + 1.1 * noise2(g_["X"], g_["Y"], 3.1, 77) + .5 * noise2(g_["X"], g_["Y"], 1.2, 78), 0, 1.7)      # its border may not copy the path either
            must = q if must is None else must | q
        if "line" in bad:
            extra = extra + sc["rows"]
        for b in bad:
            CURE[b](knob)
        if {k: v for k, v in knob.items()} == was:                                                                                    # no knob left: a new kind of fault. Stop and ask, do not hide it
            say("STOP: no rule repairs this, ask the user ->", bad); break
    return sc, m, sc0, m0, knob, i + 1
