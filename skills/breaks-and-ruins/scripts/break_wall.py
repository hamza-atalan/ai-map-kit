#!/usr/bin/env python3
"""Break along the joints: drops whole stones of a flat wall along the joints of its texture.

Usage:
  python3 break_wall.py MAP.npz --out FOLDER --name NAME [--width 5] [--height 3] [--at 2.5 1.3] [--seed 1] [--break-width 1.4]

MAP.npz is the output of stone_map.py. Needs only numpy and opencv; no Blender.

How it works:
  1. The map is tiled over the wall, every stone gets its own number (a copy of a stone in a repeat is another stone).
  2. The stone size is measured. All depth, bevel and roughness figures are multiples of it; nothing is given in cm.
  3. BIG stones inside the torn area fall as wholes. A small filler stone or mortar pocket starts no break,
     it goes only if it sits between fallen big stones. A stone left with nothing under it falls too.
  4. Some stones around the hole lose their face (crossing flat broken faces), some come loose (tilt as a flat slab).
     Sharp stone tails are rounded before cutting.
  5. A second stone course is put behind: the same picture, shifted.
  6. Side faces and broken faces do not get the wall picture: they get NAME_inner.png, on their own surface, at real scale.
     That picture is quilted from inside the texture's own stones (no joints); 6 colour groups, each stone takes the closest.
     The broken face of a torn stone gets that stone's OWN colour and brightness (a bit darker), in extra rows of the picture.
Axes: x along the wall, t into the wall, z up. Picture coordinates are inside the model (no special shader needed)."""
import argparse, json, os
import cv2
import numpy as np

SMALL_PART = .25          # below this share of the stone size (by area) it is "filler" and cannot start a break
IC = (3, 2)          # number of colour groups in the inner picture (side by side, stacked)
MIN_DEPTH = (1.0, .36)  # back course at least this far behind: (in stone sizes, at most in metres) so a narrow hole is no shallow niche
DARKEN = .85           # a broken face is this much darker than its stone (picture value)
SHIFT = (.43, 0.)   # the second course's picture is shifted sideways by this share. Not upward: its courses stay level
                     # with the front ones, else thin shelf slices show at the top and bottom of the hole


# ---------------------------------------------------------------- map
class StoneMap:
    def __init__(s, path_):
        d = np.load(path_)
        s.L = d['L'].astype(int); s.E = d['E'].astype('f4'); s.width = float(d['width']); s.height = float(d['height'])
        s.h = s.width / s.L.shape[1]                                     # metres per pixel
        a = np.sort(np.bincount(s.L.ravel())[1:])[::-1] * s.h ** 2
        s.b = float(np.sqrt(a[np.searchsorted(np.cumsum(a), a.sum() / 2)]))      # stone size: the smallest of the stones covering half of the wall
        s.cluster_id = np.zeros(int(s.L.max()) + 1, int)                    # colour group of each stone (filled by inner_texture)

    def raw_(s, x, z, kay=(0, 0)):
        """the original map number of the stone at that point"""
        H, W = s.L.shape
        return s.L[np.floor((1 - (np.asarray(z) / s.height + kay[1]) % 1) * H).astype(int) % H, np.floor(((np.asarray(x) / s.width + kay[0]) % 1) * W).astype(int) % W]

    def pencere(s, x0, x1, z0, z1, kay=(0, 0)):
        """stones of that piece of wall; row 0 = bottom. every stone copy has its own number"""
        H, W = s.L.shape
        nx, nz = round((x1 - x0) / s.h), round((z1 - z0) / s.h)
        x = x0 + (np.arange(nx) + .5) * s.h; z = z0 + (np.arange(nz) + .5) * s.h
        c = np.floor(((x / s.width + kay[0]) % 1) * W).astype(int) % W
        r = np.floor((1 - (z / s.height + kay[1]) % 1) * H).astype(int) % H
        return separate(s.L[np.ix_(r, c)]), x, z


def separate(l):
    """separates regions with the same number that stand apart"""
    h, w = l.shape
    b = np.zeros((2 * h - 1, 2 * w - 1), 'u1')
    b[::2, ::2] = 1; b[1::2, ::2] = l[1:] == l[:-1]; b[::2, 1::2] = l[:, 1:] == l[:, :-1]
    return cv2.connectedComponents(b, connectivity=4)[1][::2, ::2].astype(int)


def round_it(I, sigma):
    """smooths every stone outline: thin tails vanish, the meeting point of three stones gets wide angles"""
    width = np.full(I.shape, -1., 'f4'); o = I.copy(); p = int(3 * sigma) + 2; H, W = I.shape; D = np.pad(I, p, mode='edge')
    ys, xs = np.indices(I.shape); n = int(I.max()) + 1; order_ = np.argsort(I.ravel(), kind='stable'); cut_at = np.searchsorted(I.ravel()[order_], np.arange(n + 1))
    for i in range(n):
        k = order_[cut_at[i]:cut_at[i + 1]]
        if not len(k): continue
        y, x = np.divmod(k, W); y0, y1, x0, x1 = max(0, y.min() - p), min(H, y.max() + p + 1), max(0, x.min() - p), min(W, x.max() + p + 1)
        g = cv2.GaussianBlur((D[y0:y1 + 2 * p, x0:x1 + 2 * p] == i).astype('f4'), (0, 0), sigma)[p:-p, p:-p]; m = g > width[y0:y1, x0:x1]; width[y0:y1, x0:x1][m] = g[m]; o[y0:y1, x0:x1][m] = i
    return o


def round_mouth(I, fall, sigma):
    """smooths the hole edge: points changing hands go to the nearest stone"""
    F = np.isin(I, list(fall)); p = int(3 * sigma) + 2; Y = cv2.GaussianBlur(np.pad(F, p, mode='edge').astype('f4'), (0, 0), sigma)[p:-p, p:-p] > .5; o = I.copy()
    for target_ in (True, False):
        k = (Y == target_) & (F != target_)
        if not k.any(): continue
        _, l = cv2.distanceTransformWithLabels(np.where(F == target_, 0, 1).astype('u1'), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        name = np.zeros(l.max() + 1, int); name[l[F == target_]] = I[F == target_]; o[k] = name[l[k]]
    return o


# ---------------------------------------------------------------- inner stone picture
def joint_share(hr, d):
    """distance where the joint ends (map pixels). d: distance of every point to the stone edge"""
    e = np.array([hr.E[(d >= i) & (d < i + 1)].mean() if ((d >= i) & (d < i + 1)).any() else 0 for i in range(40)])
    return int(np.argmax(e < .4 * e[:3].max())) + 1.


def stone_image(hr, image, point_, groups_):
    """broken-face picture of the stone at that point: unmirrored joint-free inner quilt, pulled to this stone's OWN mean
    colour and brightness and darkened by DARKEN"""
    L = hr.L; h, w = L.shape
    c = int(np.floor((point_[0] / hr.width % 1) * w)) % w; r = int(np.floor((1 - point_[1] / hr.height % 1) * h)) % h
    m = L == L[r, c]; inner = m & (cv2.erode(m.astype('u1'), np.ones((3, 3), 'u1'), iterations=max(1, int(.12 * np.sqrt(m.sum())))) > 0) & (hr.E < .4)
    if inner.sum() < 30: inner = m & (hr.E < .5)
    if inner.sum() < 30: inner = m
    colour = cv2.cvtColor(cv2.resize(image, (w, h), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2LAB).astype('f4')[inner].mean(0)
    S = groups_.shape[0] // IC[1]; q = int(hr.cluster_id[L[r, c]]); a, b_ = q // IC[0], q % IC[0]
    P = cv2.cvtColor(groups_[a * S:(a + 1) * S, b_ * S:(b_ + 1) * S], cv2.COLOR_BGR2LAB).astype('f4'); P += colour - P.mean((0, 1))
    thin = lambda X: X - cv2.GaussianBlur(X, (0, 0), 3)               # make the fine detail as visible as the stone's own
    big_ones = cv2.resize(inner.astype('u1'), (image.shape[1], image.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
    target_ = thin(cv2.cvtColor(image, cv2.COLOR_BGR2LAB)[..., 0].astype('f4'))[big_ones].std()
    ay = thin(P[..., 0]); P[..., 0] += ay * (np.clip(target_ / max(ay.std(), .5), 1, 2.5) - 1)
    return np.clip(cv2.cvtColor(np.clip(P, 0, 255).astype('u1'), cv2.COLOR_LAB2BGR) * DARKEN, 0, 255).astype('u1')


def inner_atlas(hr, groups_, image, info):
    """inner picture: the bottom two rows are colour groups, above them the torn stones' own pictures.
    Row 0 in UV = BOTTOM of the picture."""
    S = groups_.shape[0] // IC[1]; T = info['inner_height_m'][0] / IC[0]; row_ = int(round(info['inner_height_m'][1] / T))
    A = np.zeros((row_ * S, IC[0] * S, 3), 'u1'); A[:] = np.median(groups_.reshape(-1, 3), 0)
    def put_(k, P):
        r = row_ - 1 - k // IC[0]; A[r * S:(r + 1) * S, (k % IC[0]) * S:(k % IC[0] + 1) * S] = P
    for q in range(IC[0] * IC[1]):
        a, b_ = q // IC[0], q % IC[0]; put_(q, (groups_[a * S:(a + 1) * S, b_ * S:(b_ + 1) * S] * DARKEN).astype('u1'))        # side faces slightly darker too
    for n, point_ in enumerate(info['face_points']):
        put_(IC[0] * IC[1] + n, stone_image(hr, image, point_, groups_))
    return A


def inner_texture(hr, image, seed=3):
    """quilts a joint-free stone picture from patches inside the texture's own stones. fills hr.cluster_id"""
    r = np.random.RandomState(seed); L = hr.L; h, w = L.shape; H, W = image.shape[:2]; px = W / hr.width; K = IC[0] * IC[1]
    k = (L != np.roll(L, 1, 0)) | (L != np.roll(L, 1, 1)); d = cv2.distanceTransform(np.tile(~k, (3, 3)).astype('u1'), cv2.DIST_L2, 5)[h:2 * h, w:2 * w]
    g = joint_share(hr, d)
    small_ones = cv2.resize(image, (w, h), interpolation=cv2.INTER_AREA); lab = cv2.cvtColor(small_ones, cv2.COLOR_BGR2LAB).astype('f4'); n = int(L.max()) + 1; inner = d > g; dm = np.zeros(n); np.maximum.at(dm, L.ravel(), d.ravel())
    count_ = np.bincount(L[inner], minlength=n); ort = np.stack([np.bincount(L[inner], lab[..., i][inner], n) for i in range(3)], 1) / np.maximum(count_, 1)[:, None]; good = np.where(count_ > 12)[0]
    cv2.setRNGSeed(5); mrk = cv2.kmeans(ort[good].astype('f4'), min(K, len(good)), None, (3, 60, .1), 6, cv2.KMEANS_PP_CENTERS)[2]
    hr.cluster_id = np.argmin(((ort[:, None] - mrk[None]) ** 2).sum(2), 1); hr.cluster_id[count_ <= 12] = np.bincount(hr.cluster_id[good]).argmax()
    S = int(round(2 * hr.b * px)); A = np.zeros((IC[1] * S, IC[0] * S, 3), 'u1'); big_ones = cv2.resize(np.tile(d, (2, 2)).astype('f4'), (2 * W, 2 * H)) * W / w; RL = np.tile(cv2.cvtColor(image, cv2.COLOR_BGR2LAB), (2, 2, 1)); gb = g * W / w
    # patches come from all stones and are pulled to the group colour: large patches are found and nothing repeats
    area_of = np.bincount(L.ravel(), minlength=n); sr = np.argsort(dm); stay = dm[sr[np.searchsorted(np.cumsum(area_of[sr]), .7 * area_of.sum())]] * W / w - gb; p = int(np.clip(1.35 * stay, 10, .6 * S))
    while True:
        y, x = np.where((big_ones > gb + .71 * p)[p:-p, p:-p])
        if len(y) > 1.5 * p * p or p <= 8: break
        p = int(p * .9)
    if not len(y): y, x = np.where((big_ones > .8 * big_ones.max())[p:-p, p:-p])
    for q in range(K):
        q_ = q if q < len(mrk) else 0; used_places = []
        o_ = max(3, p // 3); name = p - o_; N = S // name + 2; T = np.zeros((N * name + o_, N * name + o_, 3), 'f4'); half_ = p // 2; target_ = mrk[q_]
        for i in range(N):
            for j in range(N):
                Y, X = i * name, j * name; width = (1e18, None)
                idx_list = r.randint(0, len(y), 60)
                if used_places: u = np.array(used_places); spread_d = np.hypot((y[idx_list][:, None] - u[:, 0]), (x[idx_list][:, None] - u[:, 1])).min(1); idx_list = idx_list[np.argsort(-spread_d)[:30]]      # those far from places used before
                for c in idx_list:
                    P = RL[y[c] + p - half_:y[c] + p - half_ + p, x[c] + p - half_:x[c] + p - half_ + p].astype('f4'); P = P + (target_ - P.mean((0, 1))); f = ((P - T[Y:Y + p, X:X + p]) ** 2).sum(2); fault = (f[:, :o_].mean() if j else 0) + (f[:o_].mean() if i else 0)
                    if fault < width[0]: width = (fault, P, f, c)
                _, P, f, c = width; used_places.append((y[c], x[c])); M = np.ones((p, p), 'f4')
                for direction_ in ((0, j), (1, i)):                          # the least visible seam line
                    if not direction_[1]: continue
                    f_ = (f if direction_[0] == 0 else f.T)[:, :o_]; C = f_.copy()
                    for a in range(1, p): z = np.pad(C[a - 1], 1, constant_values=1e18); C[a] += np.minimum(np.minimum(z[:-2], z[1:-1]), z[2:])
                    s_ = np.zeros(p, int); s_[-1] = C[-1].argmin()
                    for a in range(p - 2, -1, -1): t0 = max(0, s_[a + 1] - 1); s_[a] = t0 + C[a, t0:s_[a + 1] + 2].argmin()
                    m_ = np.clip((np.arange(p)[None] - s_[:, None]) / 2 + .5, 0, 1); M = np.minimum(M, m_ if direction_[0] == 0 else m_.T)
                T[Y:Y + p, X:X + p] = P * M[..., None] + T[Y:Y + p, X:X + p] * (1 - M[..., None])
        a, b_ = q // IC[0], q % IC[0]; A[a * S:(a + 1) * S, b_ * S:(b_ + 1) * S] = cv2.cvtColor(np.clip(T[:S, :S], 0, 255).astype('u1'), cv2.COLOR_LAB2BGR)
    return A


# ---------------------------------------------------------------- joint lines
class Lines:
    """shared edges of stones. each edge is simplified once and both neighbours use the same points: no slit between them"""
    def __init__(s, I, x0, z0, h, eps):
        H, W = I.shape
        P = np.pad(I, 1, constant_values=-1)
        nbr = {}
        def extra_(a, b, left_side, right_):
            nbr.setdefault(a, []).append((b, left_side, right_)); nbr.setdefault(b, []).append((a, right_, left_side))
        for r, c in zip(*np.where(P[1:, :] != P[:-1, :])):            # horizontal edge: (c,r) -> (c+1,r), its left is up
            if 1 <= c <= W: extra_((c - 1, r), (c, r), P[r + 1, c], P[r, c])
        for r, c in zip(*np.where(P[:, 1:] != P[:, :-1])):            # vertical edge: bottom to top, its left is left
            if 1 <= r <= H: extra_((c, r - 1), (c, r), P[r, c], P[r, c + 1])
        node_ = {k for k, v in nbr.items() if len(v) != 2}
        s.yay = []; walk_ = set()
        def walk_line(a, n):
            b, left_side, right_ = n; p = [a, b]; walk_.add((a, b)); walk_.add((b, a))
            while b not in node_ and b != p[0]:
                m = next(q for q in nbr[b] if q[0] != p[-2]); walk_.add((b, m[0])); walk_.add((m[0], b)); p.append(m[0]); b = m[0]
            q = np.array(p, float); closed_ = p[0] == p[-1]
            for _ in range(4):                                        # smooth the pixel steps
                if closed_:
                    k = q[:-1]; k = (np.roll(k, 1, 0) + 2 * k + np.roll(k, -1, 0)) / 4; q = np.r_[k, k[:1]]
                elif len(q) > 2:
                    q[1:-1] = (q[:-2] + 2 * q[1:-1] + q[2:]) / 4
            if closed_:
                m = len(q) // 2; A, B = (cv2.approxPolyDP(t.astype('f4')[:, None], eps / h, False)[:, 0] for t in (q[:m + 1], q[m:])); q = np.r_[A, B[1:]]
            else:
                q = cv2.approxPolyDP(q.astype('f4')[:, None], eps / h, False)[:, 0]
            s.yay.append((q * h + [x0, z0], left_side, right_, p[0], p[-1]))
        for a in node_:
            for n in nbr[a]:
                if (a, n[0]) not in walk_: walk_line(a, n)
        for a in nbr:
            for n in nbr[a]:
                if a not in node_ and (a, n[0]) not in walk_: walk_line(a, n)

    def outer(s, cluster_id):
        """outlines of a stone cluster; the cluster stays on the left (outer outline counter-clockwise)"""
        cluster_id = set(cluster_id); head = {}
        for q, left_side, right_, a, b in s.yay:
            if (left_side in cluster_id) == (right_ in cluster_id): continue
            if left_side in cluster_id: head.setdefault(a, []).append((q, b))
            else: head.setdefault(b, []).append((q[::-1], a))
        o = []
        while head:
            a = next(iter(head)); first_ = a; p = []
            while True:
                q, b = head[a].pop()
                if not head[a]: del head[a]
                p.append(q[:-1]); a = b
                if a == first_ or a not in head: break
            p = despike(np.concatenate(p))
            if len(p) > 2 and abs(area_(p)) > 1e-5: o.append(p)
        return o


# ---------------------------------------------------------------- small geometry
def area_(p):
    return .5 * float(np.sum(p[:, 0] * np.roll(p[:, 1], -1) - np.roll(p[:, 0], -1) * p[:, 1]))


def inside_(c, L):
    """is the point inside the outlines (even-odd rule)"""
    o = np.zeros(len(c), bool)
    for p in L:
        a, b = p, np.roll(p, -1, 0)
        for i in range(0, len(c), 4000):
            x, y = c[i:i + 4000, 0][:, None], c[i:i + 4000, 1][:, None]
            m = (a[:, 1] > y) != (b[:, 1] > y)
            with np.errstate(divide='ignore', invalid='ignore'):
                o[i:i + 4000] ^= (m & (x < (b[:, 0] - a[:, 0]) * (y - a[:, 1]) / (b[:, 1] - a[:, 1]) + a[:, 0])).sum(1) % 2 == 1
    return o


def to_edge(c, L):
    """distance of points to the outlines"""
    width = np.full(len(c), 1e9)
    for p in L:
        a, d = p, np.roll(p, -1, 0) - p
        k = np.clip(((c[:, None] - a) * d).sum(2) / ((d ** 2).sum(1) + 1e-12), 0, 1)
        width = np.minimum(width, np.linalg.norm(c[:, None] - a - k[..., None] * d, axis=2).min(1))
    return width


def densify(p, ara):
    """splits a polyline into pieces no longer than SPACING"""
    o = []
    for a, b in zip(p, np.roll(p, -1, 0)):
        n = max(1, int(np.ceil(np.linalg.norm(b - a) / ara))); o.append(a + (b - a) * (np.arange(n) / n)[:, None])
    return np.concatenate(o)


def outward(p):
    """outward direction at every corner (for a counter-clockwise outline)"""
    e = np.roll(p, -1, 0) - p; e /= np.linalg.norm(e, axis=1)[:, None] + 1e-12
    n = np.c_[e[:, 1], -e[:, 0]]; m = n + np.roll(n, 1, 0)
    return m / (np.linalg.norm(m, axis=1)[:, None] + 1e-9)


def despike(p):
    """drops corners that go out and come back the same way (one-pixel spikes)"""
    while len(p) > 3:
        a, b = p - np.roll(p, 1, 0), np.roll(p, -1, 0) - p; la, lb = np.linalg.norm(a, axis=1), np.linalg.norm(b, axis=1)
        k = ((a * b).sum(1) < -.96 * la * lb) | (la < 1e-6)
        if not k.any(): break
        p = np.delete(p, int(np.argmax(k)), 0)
    return p


def simplify_line(k, u, min_len):
    """colour group along a polyline: pieces shorter than min_len (mortar pocket, filler) take the neighbouring stone's colour"""
    k = k.copy(); n = len(k)
    for _ in range(n):
        b = np.where(k != np.roll(k, 1))[0]
        if len(b) < 2: break
        height = [u[np.arange(i, j if j > i else j + n) % n].sum() for i, j in zip(b, np.roll(b, -1))]; m = int(np.argmin(height))
        if height[m] >= min_len: break
        i, j = b[m], b[(m + 1) % len(b)]; k[np.arange(i, j if j > i else j + n) % n] = k[i - 1]
    return k


def no_bumps(p, b):
    """drops small short-sided bumps (left where the lines of two stones meet)"""
    while len(p) > 4:
        a, c = np.roll(p, 1, 0), np.roll(p, -1, 0); la, lc = np.linalg.norm(p - a, axis=1), np.linalg.norm(c - p, axis=1); e = c - a
        s = np.abs(e[:, 0] * (p - a)[:, 1] - e[:, 1] * (p - a)[:, 0]) / (np.linalg.norm(e, axis=1) + 1e-9); k = (np.minimum(la, lc) < .06 * b) & (s < .045 * b)
        if not k.any(): break
        p = np.delete(p, int(np.where(k, s, 9e9).argmin()), 0)
    return p


def safe_shift(p, d, u, L):
    """reduces the shift of a point along d if it would approach the opposite edge (faces must not cross in thin corners)"""
    u = np.asarray(u, float).copy()
    for _ in range(5):
        k = np.any([to_edge(p + d * q * u[:, None], L) < w * np.abs(u) for q, w in ((.25, .2), (.5, .4), (1, .8), (2, 1.2))], 0)
        if not k.any(): return u
        u[k] *= .4
    u[k] = 0
    return u


def triangulate(L, inner=np.zeros((0, 2))):
    """triangulates inside the outlines. adds points until every outline segment is a triangle edge. returns points, triangles, outlines"""
    L = [p.copy() for p in L]
    for _ in range(12):
        N = np.concatenate(L + [inner]).astype('f4')
        lo, hi = N.min(0) - 1, N.max(0) + 1
        sd = cv2.Subdiv2D((0, 0, 4096, 4096)); k = 4000 / float((hi - lo).max())
        Q = ((N - lo) * k + 20).astype('f4'); no = {}
        for i, q in enumerate(Q):
            t = (float(q[0]), float(q[1]))
            if t not in no: no[t] = i; sd.insert(t)
        F = np.array([[no.get((float(t[j]), float(t[j + 1])), -1) for j in (0, 2, 4)] for t in sd.getTriangleList()])
        F = F[(F >= 0).all(1)]
        var = set()
        for a, b, c in F.tolist(): var |= {(a, b), (b, c), (c, a), (b, a), (c, b), (a, c)}
        missing = False; b = 0; Y = []
        for p in L:
            n = len(p); y = []
            for i in range(n):
                y.append(p[i]); j = (i + 1) % n
                if (b + i, b + j) not in var and np.linalg.norm(p[i] - p[j]) > .002:
                    y.append((p[i] + p[j]) / 2); missing = True
            Y.append(np.array(y)); b += n
        if not missing: break
        L = Y
    N = N.astype(float); T = N[F]; F = F[inside_(T.mean(1), L)]; T = N[F]
    s = (T[:, 1, 0] - T[:, 0, 0]) * (T[:, 2, 1] - T[:, 0, 1]) - (T[:, 2, 0] - T[:, 0, 0]) * (T[:, 1, 1] - T[:, 0, 1])
    F = F[np.abs(s) > 1e-9]; s = s[np.abs(s) > 1e-9]; F[s < 0] = F[s < 0][:, ::-1]
    return N, F, L


def roughness(p, height, r):
    """smooth noise between -1 and 1; second argument is the wavelength"""
    o = 0
    for k in range(7):
        a = r.uniform(0, 6.28); f = 6.28 / height * r.uniform(.6, 1.7); o = o + np.sin((p[:, 0] * np.cos(a) + p[:, 1] * np.sin(a)) * f + r.uniform(0, 6.28))
    return o / 3.5


# ---------------------------------------------------------------- model
class Model:
    def __init__(s): s.V = []; s.F = []; s.U = []; s.P = []; s.K = []; s.n = 0; s.name = []
    def piece(s, name): s.name.append(name); return len(s.name) - 1
    def append_(s, V, F, U, p, mat=0):
        """V: x,t,z   U: place in the picture, metres   mat: 0 wall picture, 1 inner stone picture"""
        s.V.append(V); s.F.append(np.asarray(F) + s.n); s.U.append(U); s.P.append(np.full(len(F), p)); s.K.append(np.broadcast_to(mat, len(F))); s.n += len(V)
    def strip_(s, S, U, p, flipped=False):
        """weaves faces between stacked rings (all with the same number of points)"""
        n = len(S[0]); i = np.arange(n); j = (i + 1) % n; F = []
        for k in range(len(S) - 1):
            a, b = k * n, (k + 1) * n; F += [np.c_[a + i, b + i, b + j], np.c_[a + i, b + j, a + j]]
        F = np.concatenate(F); s.append_(np.concatenate(S), F[:, ::-1] if flipped else F, np.concatenate(U), p)
    def side(s, S, p, cluster_id, b, r, flipped=False):
        """side face: the picture is unrolled on the surface at real scale (length: along the line, across: along the surface). restarts at corners and stone changes"""
        a0 = S[0]; n = len(a0); j = (np.arange(n) + 1) % n; e = a0[j] - a0; u = np.linalg.norm(e, axis=1); direction_ = np.arctan2(e[:, 2], e[:, 0]); don = np.abs((direction_ - np.roll(direction_, 1) + np.pi) % (2 * np.pi) - np.pi) > np.radians(35)
        path_ = np.zeros((len(S), n))
        for k in range(1, len(S)): path_[k] = path_[k - 1] + np.linalg.norm(S[k] - S[k - 1], axis=1)
        T = 2 * b; pay = .04 * b; der = float(path_[-1].max()); head = don | (cluster_id != np.roll(cluster_id, 1)); head[0] = True; V, F, U = [], [], []; x = 0.
        for i in range(n):
            if head[i] or x + u[i] > T - pay: x = pay + r.uniform(0, .35) * b; v = pay + r.uniform(0, max(T - 2 * pay - der, 0))
            q = np.array([cluster_id[i] % IC[0], cluster_id[i] // IC[0]]) * T; m = len(V) * 4
            for k in range(len(S) - 1):
                m = 4 * len(F); V.append([S[k][i], S[k + 1][i], S[k + 1][j[i]], S[k][j[i]]]); U.append(q + [[x, v + path_[k][i]], [x, v + path_[k + 1][i]], [x + u[i], v + path_[k + 1][j[i]]], [x + u[i], v + path_[k][j[i]]]]); F.append([[m, m + 1, m + 2], [m, m + 2, m + 3]])
            x += u[i]
        F = np.concatenate(F); s.append_(np.concatenate(V), F[:, ::-1] if flipped else F, np.concatenate(U), p, 1)
    def array_(s): return np.concatenate(s.V), np.concatenate(s.F), np.concatenate(s.U), np.concatenate(s.P), np.concatenate(s.K)


xtz = lambda p, t: np.c_[p[:, 0], np.broadcast_to(t, len(p)), p[:, 1]]


def stone(M, name, L, bottom_, b, r, face_, cluster_id, kay=(0, 0), bevel=.10, pit_=.08, near_=None, rough_=0., tile_=None):
    """one stone; edge slightly worn, body goes down to the bottom depth, back closed.
    face: list of planes [(gx, gz, c)]; depth = the largest of them. the first gets the wall picture, the others (broken faces) the inner picture.
    near: 0-1; if given, edge wear is only on the hole side
    tile: (number, stone centre); if given, broken faces get the stone's own picture, upright"""
    face_ = np.array(face_, float); f = lambda p: p @ face_[:, :2].T + face_[:, 2]; kc = min(1., .9 * sum(abs(area_(p)) for p in L) ** .5 / b); bevel, pit_ = bevel * kc, pit_ * kc; width = bevel * b; pair_ = [(i, j) for i in range(len(face_)) for j in range(i)]
    def crossing(p):                                                   # put a point on the outline where two faces meet
        o = []
        for a, c in zip(p, np.roll(p, -1, 0)):
            t = [0.]; A, C = f(a[None])[0], f(c[None])[0]
            for i, j in pair_:
                q, w = A[i] - A[j], C[i] - C[j]
                if q * w < 0:
                    k = q / (q - w); v = A + (C - A) * k
                    if v[i] >= v.max() - 1e-9 and .08 < k < .92: t.append(k)
            o += [a + (c - a) * k for k in sorted(t)]
        return np.array(o)
    L = [crossing(densify(p, .22 * b)) for p in L]; A = np.concatenate(L); lo, hi = A.min(0), A.max(0); G = []
    for i, j in pair_:                                                 # the line where two faces meet
        n = face_[i, :2] - face_[j, :2]; c = face_[i, 2] - face_[j, 2]; nn = np.linalg.norm(n)
        if nn < 1e-6: continue
        n = n / nn; o = (lo + hi) / 2; o = o - n * (o @ n + c / nn); R = np.linalg.norm(hi - lo); q = o + np.arange(-R, R, .06 * b)[:, None] * [-n[1], n[0]]; v = f(q); G.append(q[(v[:, i] >= v.max(1) - 1e-9) & (inside_(q, L))])
    ck = np.concatenate(G) if G else np.zeros((0, 2)); ck = ck[to_edge(ck, L) > .35 * width] if len(ck) else ck
    hal = np.concatenate([p - outward(p) * width for p in L]); g = np.stack(np.meshgrid(np.arange(lo[0], hi[0], .34 * b), np.arange(lo[1], hi[1], .34 * b)), -1).reshape(-1, 2) + r.uniform(-.06, .06, 2) * b
    hal = hal[inside_(hal, L)]; hal = hal[to_edge(hal, L) > .8 * width] if len(hal) else hal; g = g[inside_(g, L)]; g = g[to_edge(g, L) > 1.6 * width] if len(g) else g; inner = np.concatenate([hal, g])
    if len(ck) and len(inner): inner = inner[np.linalg.norm(inner[:, None] - ck, axis=2).min(1) > .05 * b]
    N, F, L = triangulate(L, np.concatenate([inner, ck])); v = f(N); asin = pit_ * b * (1 - np.clip(to_edge(N, L) / width, 0, 1))
    if near_ is not None: asin = asin * near_(N)
    t = v.max(1) + asin + (rough_ * b * roughness(N, .8 * b, r) * np.clip(to_edge(N, L) / width, 0, 1) if rough_ else 0); k = np.array(kay); p = M.piece(name)
    which_ = f(N[F].mean(1)).argmax(1); m = which_ == 0
    if m.any(): M.append_(xtz(N, t), F[m], N + k, p)
    for i in range(1, len(face_)):                                      # broken face: in its own plane, not pulled in
        m = which_ == i
        if not m.any(): continue
        e = face_[i, :2]; w = np.linalg.norm(e); d = e / (w + 1e-12); q = np.unique(F[m]); U = np.c_[N @ [-d[1], d[0]], N @ d * np.sqrt(1 + w * w)]; U = U - U[q].min(0); T = 2 * b; bol = U[q].max(0); U = U * min(1., .92 * T / bol.max()) + .04 * b + r.uniform(0, 1, 2) * np.maximum(T - .08 * b - bol, 0)
        if tile_ is None: M.append_(xtz(N, t), F[m], U + np.array([cluster_id % IC[0], cluster_id // IC[0]]) * T, p, 1); continue
        U = (N - tile_[1]) * np.sqrt(1 + e ** 2); lo_, hi_ = U[q].min(0), U[q].max(0); U = U * min(1., .92 * T / (hi_ - lo_).max()); lo_, hi_ = U[q].min(0), U[q].max(0)
        U = U + np.clip(T / 2, .04 * b - lo_, T - .04 * b - hi_)
        M.append_(xtz(N, t), F[m], U + np.array([tile_[0] % IC[0], tile_[0] // IC[0]]) * T, p, 1)
    i = 0
    for q in L:
        n = len(q); tq = t[i:i + n]; i += n; M.side([xtz(q, tq), xtz(q, np.maximum(bottom_, tq + .01))], p, np.full(n, cluster_id), b, r)
    M.append_(xtz(N, np.full(len(N), bottom_)), F[:, ::-1], N + k, p)
    return p


def torn_face(L, mouth, b, r, min_back):
    """torn-face stone: first plane the sound face (0), then 2-3 flat broken faces going down towards the hole"""
    A = np.concatenate([densify(p, .05 * b) for p in L]); u = to_edge(A, mouth); y = A[u < .03 * b] if (u < .03 * b).any() else A[[u.argmin()]]; o = A.mean(0); d = y.mean(0) - o; a0 = np.arctan2(d[1], d[0]); Y = [(0., 0., 0.)]; der = r.uniform(.24, .36) * b
    for k, deviation in enumerate([r.uniform(-.2, .2), r.choice([-1, 1]) * r.uniform(.5, .9), 0.][:3 if r.rand() < .6 else 2]):
        if k == 2: deviation = -np.sign(Y[2][3]) * r.uniform(.5, .9)
        e = np.array([np.cos(a0 + deviation), np.sin(a0 + deviation)]); s = A @ e; tip = s.max(); span = min(r.uniform(.40, .62) * (tip - s.min()), .75 * b); eg = min(der * (1. if k == 0 else r.uniform(.7, 1.)) / span, 1.1); Y.append((eg * e[0], eg * e[1], -eg * (tip - span), deviation))
    v = [min(1., min_back / max((A @ q[:2] + q[2]).max(), 1e-9)) for q in Y[1:]]
    return [Y[0]] + [(q[0] * k, q[1] * k, q[2] * k) for q, k in zip(Y[1:], v)]


def no_crumbs(J, limit_):
    """merges very small parts (cut at the window edge, mortar pockets) into the neighbour with the longest edge"""
    J = J.copy()
    while True:
        n = np.bincount(J.ravel()); k = np.where((n > 0) & (n < limit_))[0]
        if not len(k): return J
        i = k[n[k].argmin()]; m = J == i; q = np.zeros(len(n), int)
        for ax in (0, 1):
            for d in (-1, 1): q += np.bincount(np.roll(J, d, ax)[m], minlength=len(n))
        q[i] = 0; J[m] = q.argmax()


# ---------------------------------------------------------------- which stones fall
def neighbors(I):
    a = np.concatenate([I[1:].ravel(), I[:, 1:].ravel()]); b = np.concatenate([I[:-1].ravel(), I[:, :-1].ravel()]); m = a != b
    k, c = np.unique(np.stack([np.r_[a[m], b[m]], np.r_[b[m], a[m]]], 1), axis=0, return_counts=True); o = {}
    for (x, y), n in zip(k.tolist(), c.tolist()): o.setdefault(x, {})[y] = n
    return o


def choose(I, x, z, h, b, place, span, r):
    n = int(I.max()) + 1; area_of = np.bincount(I.ravel(), minlength=n) * h * h
    at_edge = set(np.unique(np.r_[I[0], I[-1], I[:, 0], I[:, -1]])); X, Z = np.meshgrid(x, z)
    small_ones = {i for i in range(1, n) if area_of[i] < SMALL_PART * b * b}
    y = r.uniform(.35, .75) * r.choice([-1, 1]); u, v = X - place[0], Z - place[1]; q = np.c_[X.ravel(), Z.ravel()]
    f = 1 - np.hypot((u - y * v) / (span / 2), v / (span * .42)) + .30 * roughness(q, max(2.2 * b, .5 * span), r).reshape(X.shape)     # slanted, irregular tear
    ort = np.bincount(I.ravel(), f.ravel(), n) / np.maximum(np.bincount(I.ravel(), minlength=n), 1)
    K = neighbors(I); fall = {i for i in range(1, n) if ort[i] > 0 and i not in small_ones and i not in at_edge}
    if not fall:
        d = {i: np.hypot(u[I == i].mean(), v[I == i].mean()) for i in range(1, n) if i not in small_ones | at_edge}; fall = {min(d, key=d.get)}
    # one piece: the largest cluster stays
    def clusters(S):
        S = set(S); o = []
        while S:
            t = [S.pop()]; k = set(t)
            while t:
                for j in K[t.pop()]:
                    if j in S: S.remove(j); k.add(j); t.append(j)
            o.append(k)
        return o
    fall = max(clusters(fall), key=lambda k: sum(area_of[i] for i in k)); why = {i: 'torn_shape' for i in fall}
    def alti(i):
        """how much of the stone's lower edge is free"""
        m = I == i; a = np.zeros_like(m); a[:-1] = m[1:] & ~m[:-1]; t = I[a]; return np.isin(t, list(fall)).mean() if len(t) else 0
    first_ = sum(area_of[i] for i in fall); fallen_bottom = 0.
    for _ in range(12):
        new_ = {}
        for i in set(j for d in fall for j in K[d]) - fall - at_edge:
            outline_ = sum(K[i].values()); pay = sum(c for j, c in K[i].items() if j in fall) / outline_
            if i in small_ones and pay > .5: new_[i] = 'filler'
            elif i not in small_ones and pay > .72: new_[i] = 'surrounded'
            elif i not in small_ones and area_of[i] < 1.6 * b * b and fallen_bottom < .3 * first_ and alti(i) > .8: new_[i] = 'nothing below'; fallen_bottom += area_of[i]      # do not let the chain reach the top of the wall
        for k in clusters(set(K) - fall - set(new_)):                   # island cut off from the wall
            if not k & at_edge: new_.update({i: 'island' for i in k})
        if not new_: break
        fall |= set(new_); why.update(new_)
    return fall, why, small_ones, area_of, K, at_edge


def break_it(stone_map, width, height, place, seed=1, span=None, thick_=None, spoil=None):
    """returns Model, info. spoil: deliberate damage to test the checks (see check_break.py)"""
    r = np.random.RandomState(seed); hr = stone_map; b = hr.b
    span = span or max(2.7 * b, 1.1); thick_ = thick_ or max(.35, 2.2 * b); m = span * .95 + 1.5 * b
    x0, x1 = max(.02, place[0] - m), min(width - .02, place[0] + m); z0, z1 = max(.02, place[1] - m), min(height - .02, place[1] + m)
    I, x, z = hr.pencere(x0, x1, z0, z1); I = separate(round_it(no_crumbs(I, max(12, .006 * b * b / hr.h ** 2)), .07 * b / hr.h)); I = no_crumbs(I, max(12, .006 * b * b / hr.h ** 2))
    fall, why, small_ones, area_of, K, at_edge = choose(I, x, z, hr.h, b, place, span, r)
    I0 = I.copy()
    if spoil in ('half', 'lip', 'sliver'):                                    # only to test the check: split the stone through its middle, not along the joint
        Xb = np.broadcast_to(x, I.shape); new_no = int(I.max()) + 1
        if spoil == 'half':
            i = max((j for d in fall for j in K[d] if j not in fall | small_ones | at_edge), key=lambda j: area_of[j]); m2 = I == i
            I[m2 & (Xb < np.median(Xb[m2]))] = new_no; fall.add(new_no)
        elif spoil == 'sliver':                                         # a thin slice stays in the middle of a fallen stone
            i = max(fall, key=lambda j: area_of[j]); m2 = (I == i) & (np.abs(Xb - np.median(Xb[I == i])) < .06 * b); I[m2] = new_no; slice_ = m2
        else:                                                         # a thin lip stays stuck on the neighbour
            i = max((j for j in fall if set(K[j]) - fall), key=lambda j: sum(c for k, c in K[j].items() if k not in fall)); j = max(set(K[i]) - fall, key=lambda k: K[i][k])
            slice_ = (I == i) & (cv2.dilate((I == j).astype('u1'), np.ones((3, 3), 'u1'), iterations=max(3, int(.12 * b / hr.h))) > 0); I[slice_] = new_no
        I = separate(I * 1); area_of = np.bincount(I.ravel()) * hr.h ** 2
        m2 = np.isin(I0, list(fall - {new_no})) & ~slice_ if spoil != 'half' else np.isin(I0, list(fall - {new_no})) | (m2 & (Xb < np.median(Xb[m2])))
        fall = set(np.unique(I[m2])); K = neighbors(I); small_ones = {q for q in range(1, len(area_of)) if area_of[q] < SMALL_PART * b * b}
    if spoil not in ('half', 'lip', 'sliver'): I = round_mouth(I, fall, .075 * b / hr.h)
    if spoil == 'spike':                                                # test only: a sharp tip reaching from the wall into the hole
        m2 = np.isin(I, list(fall)); c = np.array([np.where(m2.any(0))[0].mean(), 0.]); c[1] = np.where(m2[:, int(c[0])])[0].max() + 1; u_ = b / hr.h; n_ = np.zeros(I.shape, 'u1'); cv2.fillPoly(n_, [np.int32([[c[0] - .13 * u_, c[1] + 2], [c[0] + .13 * u_, c[1] + 2], [c[0], c[1] - .5 * u_]])], 1); I[(n_ > 0) & m2] = I[min(int(c[1]) + 1, I.shape[0] - 1), int(c[0])]
    eps = max(.012 * b, .6 * hr.h); C = Lines(I, x0, z0, hr.h, eps)
    # surrounding stones: some have lost their face, some are loose
    around = sorted(set(j for d in fall for j in K[d] if K[d][j] * hr.h > .25 * b) - fall - small_ones - at_edge); torn, loose = [], []
    for i in around:
        u = r.rand()
        if u < .26: torn.append(i)
        elif u < .44: loose.append(i)
    M = Model(); U = fall | set(torn) | set(loose); Dl = C.outer(U); uw = lambda p: p.copy()
    if spoil == 'ring':                                                # a circle that ignores the joints
        t = np.linspace(0, 6.283, 60)[:-1]; Dl = [np.c_[place[0] + span * .45 * np.cos(t), place[1] + span * .38 * np.sin(t)]]; torn, loose = [], []
    # second course
    kay = (SHIFT[0] * hr.width, SHIFT[1] * hr.height); J, _, _ = hr.pencere(x0, x1, z0, z1, SHIFT); J = no_crumbs(separate(round_it(no_crumbs(J, .08 * b * b / hr.h ** 2), .07 * b / hr.h)), .08 * b * b / hr.h ** 2); C2 = Lines(J, x0, z0, hr.h, eps)
    hole = np.isin(I, list(fall)); De = cv2.distanceTransform(np.pad(hole, 1).astype('u1'), cv2.DIST_L2, 5)[1:-1, 1:-1] * hr.h
    mouth = C.outer(fall) if spoil != 'ring' else Dl
    near_ = lambda p: np.exp(-(to_edge(p, mouth) / (.42 * b)) ** 2)      # 1 at the hole edge, 0 far away
    widened = np.isin(I, list(U)) if spoil != 'ring' else cv2.dilate(np.isin(I, list(U)).astype('u1'), np.ones((3, 3), 'u1'), iterations=int(.5 * b / hr.h)) > 0
    back_ = []; area_of2 = np.bincount(J.ravel()) * hr.h ** 2
    for j in np.unique(J[widened]):
        w = hole & (J == j); d = max(.42 * b + .05 * span + .32 * min(float(De[w].mean()) if w.any() else 0, 1.2 * b), min(MIN_DEPTH[0] * b, MIN_DEPTH[1]))
        if area_of2[j] > SMALL_PART * b * b: d += b * (r.normal(0, .035) + (.13 if r.rand() < .16 else 0))
        back_.append((int(j), float(min(d, thick_ - .35 * b))))
    bottom_ = min(max(d for _, d in back_) + .22 * b, thick_ - .08 * b)
    # wall: front with hole, bevelled mouth, side faces of the hole, bottom, back
    w = M.piece('wall'); back_p = None; bevel = .06 * b; grain_noise = lambda q, ky=(0, 0): hr.cluster_id[hr.raw_(q[:, 0], q[:, 1], ky)]; kumI = lambda i, G, ky=(0, 0): int(grain_noise((np.argwhere(G == i)[len(np.argwhere(G == i)) // 2][::-1] * hr.h + [x0, z0])[None], ky)[0]); upright_ = np.array([[0, 0], [width, 0], [width, height], [0, height]], float)
    Dl = [densify(no_bumps(p, b), .2 * b) for p in Dl]; N, F, Lk = triangulate([upright_] + [p + outward(p) * safe_shift(p, outward(p), bevel * np.clip(.8 + .5 * roughness(p, .7 * b, r), .3, 1.4) * np.maximum(near_(p), .06), Dl)[:, None] for p in Dl])
    M.append_(xtz(N, 0.), F, N, w)
    for i, p in enumerate(Lk[1:]):
        # triangulation may have added points on the mouth line: the inner line is built with the same number of points
        q0 = Dl[i]; d = outward(p)
        inner = p.copy()
        for n_, c in enumerate(p):
            a_, dd = q0, np.roll(q0, -1, 0) - q0; t = np.clip(((c - a_) * dd).sum(1) / ((dd ** 2).sum(1) + 1e-12), 0, 1); e = a_ + t[:, None] * dd; inner[n_] = e[np.linalg.norm(e - c, axis=1).argmin()]
        s1 = safe_shift(inner, d, .03 * b * np.clip(.5 * (1 + roughness(inner + 9, .4 * b, r)), 0, 1.2), Dl); T = [0., .9 * np.linalg.norm(p - inner, axis=1) + .001 * b, bottom_ * .45, bottom_]; o = [p, inner, inner + d * s1[:, None], inner + d * .5 * s1[:, None]]
        M.strip_([xtz(q, t) for q, t in zip(o[:2], T[:2])], [p, inner], w, flipped=True)      # worn mouth: wall picture
        ort = (inner + np.roll(inner, -1, 0)) / 2; e = np.roll(inner, -1, 0) - inner; dd = np.c_[e[:, 1], -e[:, 0]] / (np.linalg.norm(e, axis=1)[:, None] + 1e-9)
        M.side([xtz(q, t) for q, t in zip(o[1:], T[1:])], w, simplify_line(grain_noise(ort + dd * .12 * b), np.linalg.norm(e, axis=1), .45 * b), b, r, flipped=True)
        back_p = M.piece('bottom') if back_p is None else back_p
        N, F, _ = triangulate([o[-1]]); M.append_(xtz(N, bottom_), F, N, back_p)
    M.strip_([xtz(upright_, 0.), xtz(upright_, thick_)], [upright_, upright_ - outward(upright_) * thick_], w); M.append_(xtz(upright_, thick_), [[0, 2, 1], [0, 3, 2]], upright_, w)
    # stones
    points_ = []                                                     # where the torn-face stones are on the map
    for n_, i in enumerate(torn):
        L1 = [p + outward(p) * .008 * b for p in C.outer([i])]; m_ = I == i; far_ = cv2.distanceTransform(np.pad(m_, 1).astype('u1'), cv2.DIST_L2, 5)[1:-1, 1:-1]; yy, xx = np.unravel_index(far_.argmax(), far_.shape)
        points_.append([round(float(x0 + (xx + .5) * hr.h), 4), round(float(z0 + (yy + .5) * hr.h), 4)])
        yy, xx = np.where(m_); middle_ = np.array([x0 + (xx.min() + xx.max() + 1) / 2 * hr.h, z0 + (yy.min() + yy.max() + 1) / 2 * hr.h])
        stone(M, 'torn_%d' % i, L1, bottom_, b, r, torn_face(L1, mouth, b, r, bottom_ - .1 * b), kumI(i, I), bevel=.045, pit_=.03, near_=near_, tile_=(IC[0] * IC[1] + n_, middle_))
    for i in loose:                                                   # flat slab: far edge stays, hole side tips forward
        L1 = [p + outward(p) * .008 * b for p in C.outer([i])]; A = np.concatenate(L1); u = to_edge(A, mouth); d = A[u.argmin()] - A.mean(0); d = d / (np.linalg.norm(d) + 1e-9); s1 = A @ d; eg = b * r.uniform(.05, .10) / (s1.max() - s1.min())
        stone(M, 'loose_%d' % i, L1, bottom_, b, r, [(-eg * d[0], -eg * d[1], eg * s1.min())], kumI(i, I), bevel=.06, pit_=.045, near_=near_)
    for n_, (j, d) in enumerate(back_):
        L2 = [p + outward(p) * .012 * b for p in C2.outer([j])]          # hair overlap: the back must not show between two stones
        if L2: o = np.concatenate(L2).mean(0); e = r.normal(0, .05, 2); stone(M, 'back_%d' % j, L2, bottom_ + .002, b, r, [(e[0], e[1], d - e @ o)], kumI(j, J, SHIFT), kay, rough_=.012)
    info = dict(stone_size_m=round(b, 3), break_width_m=round(span, 2), thickness_m=round(thick_, 2), depth_m=round(bottom_, 3), width=width, height=height, place=list(place), seed=seed, fallen=len(fall), fallen_big=len([i for i in fall if i not in small_ones]), fallen_fill=len([i for i in fall if i in small_ones]),
                 why={k: list(why.values()).count(k) for k in sorted(set(why.values()))}, torn=len(torn), loose=len(loose), back_stones=len(back_), hole_area_m2=round(float(sum(area_of[i] for i in fall)), 3), image_width=hr.width, image_height=hr.height, inner_height_m=[IC[0] * 2 * b, (IC[1] + -(-len(torn) // IC[0])) * 2 * b], face_points=points_)
    return M, info


def normaller(V, F, P, name, angle_=42, hard_angle=14):
    """within one piece, faces at a small angle shade smoothly (per triangle corner). broken faces of torn stones stay hard"""
    c = np.cos(np.radians(np.where([a.startswith('torn') for a in name], hard_angle, angle_)))[P]
    T = V[F]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); A = np.linalg.norm(n, axis=1); n = n / (A[:, None] + 1e-15)
    key_ = np.unique(np.c_[np.round(V[F.ravel()] * 2e4).astype('i8'), np.repeat(P, 3)], axis=0, return_inverse=True)[1].ravel()
    s = np.argsort(key_, kind='stable'); cut_at = np.r_[0, np.where(np.diff(key_[s]))[0] + 1, len(s)]; o = np.zeros((len(s), 3))
    for a, b in zip(cut_at[:-1], cut_at[1:]):
        k = s[a:b]; f = k // 3; o[k] = ((n[f] @ n[f].T > c[f][:, None]) * A[f]) @ n[f]
    return (o / (np.linalg.norm(o, axis=1)[:, None] + 1e-15)).reshape(-1, 3, 3)


def write_(M, info, folder, name, image=None, inner=None):
    os.makedirs(folder, exist_ok=True); V, F, U, P, K = M.array_(); y = os.path.join(folder, name)
    height = np.array([[info['image_width'], info['image_height']], info['inner_height_m']]); mk = np.zeros(len(V), int); mk[F.ravel()] = np.repeat(K, 3); uv = U / height[mk]; nr = normaller(V, F, P, M.name)
    if inner is not None: cv2.imencode('.png', inner)[1].tofile(y + '_inner.png')
    np.savez_compressed(y + '.npz', V=V.astype('f4'), F=F.astype('i4'), uv=uv.astype('f4'), nr=nr.astype('f4'), P=P.astype('i4'), mat=K.astype('i4'), name=np.array(M.name), info=json.dumps(info, ensure_ascii=False))
    with open(y + '.obj', 'w') as f:                                  # y up, front of the wall +z
        f.write('mtllib %s.mtl\n' % name); np.savetxt(f, V[:, [0, 2, 1]] * [1, 1, -1], 'v %.4f %.4f %.4f'); np.savetxt(f, uv, 'vt %.5f %.5f'); np.savetxt(f, nr.reshape(-1, 3)[:, [0, 2, 1]] * [1, 1, -1], 'vn %.3f %.3f %.3f'); no = np.arange(len(F) * 3).reshape(-1, 3) + 1
        for i, a in enumerate(M.name):
            for m, mad in enumerate(('wall', 'stone_inner')):
                k = (P == i) & (K == m)
                if not k.any(): continue
                f.write('g %s\nusemtl %s\n' % (a, mad)); q = F[k] + 1; np.savetxt(f, np.stack([q, q, no[k]], 2).reshape(-1, 9), 'f %d/%d/%d %d/%d/%d %d/%d/%d')
    with open(y + '.mtl', 'w') as f: f.write('newmtl wall\nKd 1 1 1\n' + ('map_Kd %s\n' % image if image else '') + 'newmtl stone_inner\nKd 1 1 1\nmap_Kd %s_inner.png\n' % name)
    json.dump(dict(info, tri_=len(F)), open(y + '.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return len(F)


def relative(image, folder):
    try: return os.path.relpath(image, folder).replace(os.sep, '/')
    except ValueError: return os.path.abspath(image).replace(os.sep, '/')   # Windows: different drives


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('stone_map'); p.add_argument('--out', required=True); p.add_argument('--name', required=True); p.add_argument('--width', type=float, default=5.); p.add_argument('--height', type=float, default=3.)
    p.add_argument('--place', type=float, nargs=2); p.add_argument('--seed', type=int, default=1); p.add_argument('--break-width', type=float); p.add_argument('--thickness', type=float); p.add_argument('--image', required=True, help='colour picture of the wall')
    a = p.parse_args(); hr = StoneMap(a.stone_map); inner = inner_texture(hr, cv2.imdecode(np.fromfile(a.image, 'u1'), cv2.IMREAD_COLOR)); M, b = break_it(hr, a.width, a.height, a.place or (a.width / 2, a.height * .45), a.seed, a.break_width, a.thickness); inner = inner_atlas(hr, inner, cv2.imdecode(np.fromfile(a.image, 'u1'), cv2.IMREAD_COLOR), b); n = write_(M, b, a.out, a.name, relative(a.image, a.out), inner)
    print(a.name, '| stone size %.0f cm | fallen %d big + %d filler | torn face %d, loose %d | back course %d | %d triangles' % (b['stone_size_m'] * 100, b['fallen_big'], b['fallen_fill'], b['torn'], b['loose'], b['back_stones'], n)); print('  why they fell:', b['why'])


if __name__ == '__main__': main()
