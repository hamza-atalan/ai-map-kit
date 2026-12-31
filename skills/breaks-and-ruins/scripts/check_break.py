#!/usr/bin/env python3
"""Break check. Measures the model without trusting the script that made it: draws the faces itself, re-reads the map.

  python3 check_break.py MODEL.npz MAP.npz [WALL.png]     checks one break (exit code 2 on failure)
  python3 check_break.py --selftest MAP.npz [WALL.png]    tests the checks: each must catch a deliberately spoiled sample
Check 8 needs a picture: without WALL.png the wall picture in MODEL.mtl is used (in the self test it is skipped and reported).

1 joint    : is the hole edge on the joints
2 half     : is there a half stone or a thin sliver left in the wall
3 gap      : from 13 directions, does the hole show emptiness, the inside of the wall or the back of a face
4 floating : is every stone connected to the wall through touching stones
5 stretch  : is the picture stretched or mis-scaled on visible faces, is there a joint line on a side face
6 spike    : are there sharp stone tips like torn paper on the hole edge
7 bent     : are the faces of torn and loose stones made of flat parts
8 face     : is a broken face the colour of its stone, a bit darker and detailed (not like pale flat paper)
The check says "not broken", not "good looking": always look at the picture."""
import json, os, sys
import cv2
import numpy as np
import break_wall as DK


def drawing(V, F, direction_, px, box_):
    """draws the model flat (no perspective) along a direction. returns: visible triangle at every point (-1 none), distance, right/up axes"""
    d = np.array(direction_, float); d /= np.linalg.norm(d); right_ = np.cross(d, [0, 0, 1.]); right_ /= np.linalg.norm(right_); ust = np.cross(right_, d)
    P = np.c_[V @ right_, V @ ust, V @ d]; k = box_ @ np.c_[right_, ust]; lo, hi = k.min(0), k.max(0); W, H = np.ceil((hi - lo) / px).astype(int)
    T = P[F]; q = (T[..., :2] - lo) / px; a = np.floor(q.min(1) - .5).astype(int) + 1; b = np.floor(q.max(1) - .5).astype(int)
    a = np.maximum(a, 0); b = np.minimum(b, [W - 1, H - 1]); n = (b - a + 1); good = (n > 0).all(1); z = np.full(W * H, 1e9); no = np.full(W * H, -1)
    n1, n2 = q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]; det = n1[:, 0] * n2[:, 1] - n1[:, 1] * n2[:, 0]; good &= np.abs(det) > 1e-9
    cls = np.ceil(np.log2(np.maximum(n.max(1), 1))).astype(int)
    for s in np.unique(cls[good]):
        K = 2 ** s; hep = np.where(good & (cls == s))[0]; gx, gy = np.meshgrid(np.arange(K), np.arange(K)); step_size = max(1, 3000000 // K ** 2)
        for i in range(0, len(hep), step_size):
            t = hep[i:i + step_size]; X = a[t, 0][:, None] + gx.ravel(); Y = a[t, 1][:, None] + gy.ravel(); rx, ry = X + .5 - q[t, 0, 0][:, None], Y + .5 - q[t, 0, 1][:, None]
            u = (rx * n2[t, 1][:, None] - ry * n2[t, 0][:, None]) / det[t][:, None]; v = (ry * n1[t, 0][:, None] - rx * n1[t, 1][:, None]) / det[t][:, None]
            m = (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (X <= b[t, 0][:, None]) & (Y <= b[t, 1][:, None])
            D = T[t, 0, 2][:, None] + u * (T[t, 1, 2] - T[t, 0, 2])[:, None] + v * (T[t, 2, 2] - T[t, 0, 2])[:, None]; c = (Y * W + X)[m]; D = D[m]; e = np.broadcast_to(t[:, None], m.shape)[m]
            o = np.lexsort((-D, c)); c, D, e = c[o], D[o], e[o]; last_ = np.r_[c[1:] != c[:-1], True] if len(c) else np.zeros(0, bool); c, D, e = c[last_], D[last_], e[last_]; y = D < z[c]; z[c[y]] = D[y]; no[c[y]] = e[y]
    return no.reshape(H, W), z.reshape(H, W), (lo, right_, ust, d)


def coverage(V, F, uv, mat, info, stone_map):
    """for every triangle: how stretched is the picture (aspect and scale), does it fall on a joint line"""
    height = np.array([[info['image_width'], info['image_height']], info.get('inner_height_m', [1, 1])]); T = V[F]; u = uv[F] * height[mat][:, None]
    a, b = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; la = np.linalg.norm(a, axis=1) + 1e-12; bx = (a * b).sum(1) / la; by = np.linalg.norm(np.cross(a, b), axis=1) / la + 1e-12
    p, q = (u[:, 1] - u[:, 0]) / la[:, None], (u[:, 2] - u[:, 0]); q = (q - p * bx[:, None]) / by[:, None]                        # picture metres / real metres
    s = (p ** 2).sum(1) + (q ** 2).sum(1); d = np.abs(p[:, 0] * q[:, 1] - p[:, 1] * q[:, 0]); k = np.sqrt(np.maximum(s * s - 4 * d * d, 0)); bu, kc = np.sqrt((s + k) / 2), np.sqrt(np.maximum((s - k) / 2, 1e-12))
    m = uv[F].mean(1); H, W = stone_map.E.shape; e = stone_map.E[np.floor((1 - m[:, 1] % 1) * H).astype(int) % H, np.floor(m[:, 0] % 1 * W).astype(int) % W]
    return (bu / kc > 1.7) | (kc < .55) | (bu > 1.8), (mat == 0) & (e > .6)


def flat_share_(T, b):
    """how much of a face is explained by at most 8 flat parts"""
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); A = np.linalg.norm(n, axis=1); n = n / (A[:, None] + 1e-15); c = T.mean(1); stay = np.ones(len(T), bool); top = 0.
    for _ in range(8):
        if not stay.any(): break
        width = (0, None)
        for i in np.where(stay)[0][np.argsort(-A[stay])[:12]]:
            m = stay & (n @ n[i] > np.cos(np.radians(6))) & (np.abs((c - c[i]) @ n[i]) < .012 * b); a = A[m].sum()
            if a > width[0]: width = (a, m)
        if width[1] is None: break
        if width[0] / 2 > .02 * b * b: top += width[0]
        stay &= ~width[1]
    return top / A.sum()


def spikes(hole, px, b):
    """sharp corners on the hole edge: a stone tip narrower than 80 degrees or a tear into stone narrower than 65. measured with two arm lengths"""
    m = cv2.GaussianBlur(np.pad(hole, 3).astype('f4'), (0, 0), 1.) > .5; C, _ = cv2.findContours(m.astype('u1'), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE); o = []
    for c in C:
        c = c[:, 0].astype(float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.r_[c, c[:1]], axis=0), axis=1))]
        if s[-1] * px < 1.2 * b: continue
        n = int(s[-1]); t = np.arange(n) * s[-1] / n; k = np.r_[c, c[:1]]; q = np.c_[np.interp(t, s, k[:, 0]), np.interp(t, s, k[:, 1])]; q = (np.roll(q, 1, 0) + 2 * q + np.roll(q, -1, 0)) / 4; bad_ = np.zeros(n, bool); width = np.full(n, 180.)
        for w in {max(6, round(.12 * b / px)), max(8, round(.20 * b / px))}:
            A, B = np.roll(q, w, 0) - q, np.roll(q, -w, 0) - q; a = np.degrees(np.arccos(np.clip((A * B).sum(1) / (np.linalg.norm(A, axis=1) * np.linalg.norm(B, axis=1) + 1e-9), -1, 1)))
            y = np.round(q + .4 * w * (A + B) / (np.linalg.norm(A + B, axis=1)[:, None] + 1e-9)).astype(int); stone = ~m[np.clip(y[:, 1], 0, m.shape[0] - 1), np.clip(y[:, 0], 0, m.shape[1] - 1)]
            bad_ |= np.where(stone, a < 80, a < 65); width = np.minimum(width, a)
        while bad_.any():                                             # count one per end
            i = np.where(bad_)[0][width[bad_].argmin()]; o.append((q[i] - 3, width[i])); w = max(8, round(.20 * b / px)); bad_[(np.arange(-w, w + 1) + i) % n] = False
    return o


def check_map(V, F, P, name, info, stone_map, detail=False, uv=None, mat=None):
    b, width, height = info['stone_size_m'], info['width'], info['height']; m = info['break_width_m'] * .95 + 1.5 * b; (x, z), T = info['place'], V[F]
    x0, x1 = max(.02, x - m), min(width - .02, x + m); z0, z1 = max(.02, z - m), min(height - .02, z + m); tip = np.array([a.split('_')[0] for a in name])[P]; is_back = np.isin(tip, ['back', 'bottom'])
    px = stone_map.h; box_ = np.array([[a, 0., c] for a in (x0, x1) for c in (z0, z1)]); no, D, lo = drawing(V, F, (0, 1, 0), px, box_); I, _, _ = stone_map.pencere(x0, x1, z0, z1)
    H, W = min(no.shape[0], I.shape[0]), min(no.shape[1], I.shape[1]); I = I[:H, :W]; hole = (is_back[no] & (no >= 0))[:H, :W]; R = {}
    # 1 joint: distance of the hole edge to the joint
    joint = np.zeros((H, W), 'u1'); e = I[1:] != I[:-1]; joint[1:] |= e; joint[:-1] |= e; e = I[:, 1:] != I[:, :-1]; joint[:, 1:] |= e; joint[:, :-1] |= e
    spread_d = cv2.distanceTransform(1 - joint, cv2.DIST_L2, 5) * px; ke = hole & (cv2.erode(hole.astype('u1'), np.ones((3, 3), 'u1')) == 0); pay = float((spread_d[ke] < .05 * b + 1.5 * px).mean()) if ke.any() else 0.
    _, _, st, _ = cv2.connectedComponentsWithStats((ke & (spread_d >= .05 * b + 1.5 * px)).astype('u1'), connectivity=8); long_ = max([max(s[2], s[3]) * px / b for s in st[1:]], default=0.)
    R['joint'] = (pay >= .96 and long_ < .3, '%%%.0f of the hole edge is on joints (min 96), longest piece off a joint %.2f stone sizes (max 0.30)' % (100 * pay, long_))
    # 2 half stone, sliver
    n = np.bincount(I.ravel()); g = np.bincount(I.ravel(), hole.ravel()); o = g / np.maximum(n, 1); ye = np.where((n > max(40, (.12 * b / px) ** 2)) & (o > .15) & (o < .85))[0]
    foot = (~hole).astype('u1'); k = max(3, int(.2 * b / px) | 1); ac = cv2.morphologyEx(np.pad(foot, k, constant_values=1), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))[k:-k, k:-k]
    _, _, st, _ = cv2.connectedComponentsWithStats((foot & (1 - ac)).astype('u1')); slivers = [s for s in st[1:] if s[4] * px * px > .02 * b * b]
    R['half'] = (not len(ye) and not slivers, 'half stones %d, slivers %d' % (len(ye), len(slivers)))
    # 3 gap
    N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); bottom_ = tip == 'bottom'; back_side = (tip == 'wall') & (T[..., 1].min(1) > info['thickness_m'] - 1e-3); worst = (0, None); top = 0; seen_set = np.zeros(len(F)); pb = max(b / 45, .003); g = info['break_width_m'] * .8 + b; place = []
    kb = np.array([[a, 0., c] for a in (max(.1, x - g), min(width - .1, x + g)) for c in (max(.1, z - g), min(height - .1, z + g))])
    for yx, yz in [(0, 0), (30, 0), (-30, 0), (58, 0), (-58, 0), (0, 30), (0, -30), (0, 55), (0, -55), (40, 35), (-40, 35), (40, -35), (-40, -35)]:
        a, c = np.radians(yx), np.radians(yz); d = np.array([np.sin(a) * np.cos(c), np.cos(a) * np.cos(c), np.sin(c)]); q, _, lo = drawing(V, F, d, pb, kb)
        o_, right_, ust, dd = lo; uu, vv = np.meshgrid(o_[0] + (np.arange(q.shape[1]) + .5) * pb, o_[1] + (np.arange(q.shape[0]) + .5) * pb); ss = -(right_[1] * uu + ust[1] * vv) / dd[1]
        fx, fz = right_[0] * uu + ust[0] * vv + dd[0] * ss, right_[2] * uu + ust[2] * vv + dd[2] * ss; look_at = (fx > kb[:, 0].min()) & (fx < kb[:, 0].max()) & (fz > kb[:, 2].min()) & (fz < kb[:, 2].max())      # only views entering from the front of the wall
        seen_set += np.bincount(q[look_at & (q >= 0)], minlength=len(F))
        bad_ = (q < 0) | bottom_[q] | back_side[q] | ((N[q] @ d) > 1e-12); bad_ &= look_at
        _, l, st, me = cv2.connectedComponentsWithStats(bad_.astype('u1')); s = [i for i in range(1, len(st)) if st[i][4] >= 5]; area_of = sum(int(st[i][4]) for i in s); top += area_of
        if area_of > worst[0]: worst = (area_of, (yx, yz))
        if detail and s:
            i = max(s, key=lambda i: st[i][4]); r, c_ = np.argwhere(l == i)[len(np.argwhere(l == i)) // 2]; f = q[r, c_]; place.append(((yx, yz), int(st[i][4]), 'none' if f < 0 else name[P[f]], None if f < 0 else T[f].mean(0).round(3).tolist(), bool(f >= 0 and N[f] @ d > 0)))
    R['gap'] = (top == 0, '%d bad points from 13 directions' % top + (', worst %s' % (worst[1],) if top else ''))
    if detail: R['place'] = place
    # 4 floating: the depth range each body covers into the wall is compared point by point
    pc = max(b / 25, .004); G = {}
    for i in [i for i, a in enumerate(name) if a.split('_')[0] not in ('wall', 'bottom')]:
        f = F[P == i]; q, on, _ = drawing(V, f, (0, 1, 0), pc, box_); _, ar, _ = drawing(V, f, (0, -1, 0), pc, box_); ar = ar[:, ::-1]; mm = q >= 0
        rr, cc = np.where(mm); G[i] = (rr, cc, on[mm], np.maximum(-ar[mm], on[mm]) if ar.shape == on.shape else on[mm])
    q, dv, _ = drawing(V, F[np.isin(tip, ['wall', 'bottom'])], (0, 1, 0), pc, box_); linked = set(); Hh, Wh = dv.shape; tol = .006
    tex_a = np.full((Hh + 2, Wh + 2), 1e9); tex_b = np.full((Hh + 2, Wh + 2), -1e9); tex_a[1:-1, 1:-1] = np.where(q >= 0, dv, 1e9); tex_b[1:-1, 1:-1] = info['thickness_m']; layer_ = [(tex_a, tex_b)]
    while layer_:
        A, B = layer_.pop()
        for i, (rr, cc, on, ar) in G.items():
            if i in linked: continue
            if any(((A[rr + 1 + dy, cc + 1 + dx] <= ar + tol) & (B[rr + 1 + dy, cc + 1 + dx] >= on - tol)).sum() > 3 for dy, dx in ((0, 0), (0, 1), (0, -1), (1, 0), (-1, 0))):
                linked.add(i); A2 = np.full_like(A, 1e9); B2 = np.full_like(B, -1e9); A2[rr + 1, cc + 1] = on; B2[rr + 1, cc + 1] = ar; layer_.append((A2, B2))
    hav = [name[i] for i in G if i not in linked]; R['floating'] = (not hav, '%d floating parts / %d' % (len(hav), len(G)) + (' ' + ', '.join(hav[:4]) if hav else ''))
    # 5 stretch: only faces seen in the hole, counted as much as they are seen
    unit_ = N / (np.linalg.norm(N, axis=1)[:, None] + 1e-15)
    if uv is not None:
        g = seen_set * ~((tip == 'wall') & (unit_[:, 1] < -.999)); pull, dz = coverage(V, F, uv, np.zeros(len(F), int) if mat is None else mat, info, stone_map); side = np.abs(unit_[:, 1]) < .6
        a, c = 100 * (g * pull).sum() / g.sum(), 100 * (g * (dz & side)).sum() / max((g * side).sum(), 1); R['stretch'] = (a <= 3 and c <= 3, '%%%.1f of the visible faces stretched, %%%.1f of the side faces on a joint line (both max 3)' % (a, c))
    # 6 spike
    s = spikes(hole, px, b); R['spike'] = (not s, 'spikes %d' % len(s) + (', narrowest %.0f degrees' % min(q[1] for q in s) if s else ''))
    if detail: R['tips'] = s
    # 7 bent
    p = [flat_share_(T[k], b) for k in ((P == i) & (unit_[:, 1] < -.35) for i, a in enumerate(name) if a.split('_')[0] in ('torn', 'loose')) if k.any()]
    R['bent'] = (min(p, default=1.) >= .72, 'worst stone %%%.0f flat (min 72), failing stones %d / %d' % (100 * min(p, default=1.), sum(q < .72 for q in p), len(p)))
    return R


def measure_face(V, F, P, name, uv, mat, stone_map, wall_, inner):
    """samples points on broken faces; compares them with the wall picture of the stone under the same points.
    returns: for every torn-face stone (brightness ratio, colour distance, detail ratio)"""
    lab = lambda a: cv2.cvtColor(a.astype('f4') / 255, cv2.COLOR_BGR2LAB)
    D, I = lab(wall_), lab(inner); r = np.random.RandomState(1); thin = lambda X: X[..., 0] - cv2.GaussianBlur(X[..., 0], (0, 0), 3)     # fine detail: painted light and shadow do not count
    Di, Ii = thin(D), thin(I); T = V[F]; n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); A = np.linalg.norm(n, axis=1); n = n / (A[:, None] + 1e-15)
    area_of = lambda X, u, v: X[np.floor((1 - v % 1) * X.shape[0]).astype(int) % X.shape[0], np.floor(u % 1 * X.shape[1]).astype(int) % X.shape[1]]
    o = {}
    for i, a in enumerate(name):
        if not a.startswith('torn'): continue
        k = np.where((P == i) & (n[:, 1] < -.35) & (mat == 1))[0]
        if A[k].sum() <= 0: continue
        t = k[r.choice(len(k), 1500, p=A[k] / A[k].sum())]; q = r.rand(1500, 2); q[q.sum(1) > 1] = 1 - q[q.sum(1) > 1]; w = np.c_[1 - q.sum(1), q]
        p = (V[F[t]] * w[..., None]).sum(1); s = (uv[F[t]] * w[..., None]).sum(1)
        face_ = area_of(I, s[:, 0], s[:, 1]); u, v = p[:, 0] / stone_map.width, p[:, 2] / stone_map.height
        in_stone = area_of(stone_map.E, u, v) < .5; stone = area_of(D, u, v)[in_stone]     # points falling on a joint do not count as the stone's colour
        if len(stone) < 100: continue
        o[a] = (float(np.median(face_[:, 0]) / max(np.median(stone[:, 0]), 1)), float(np.linalg.norm(np.median(face_[:, 1:], 0) - np.median(stone[:, 1:], 0))),
                float(np.std(area_of(Ii, s[:, 0], s[:, 1])) / max(np.std(area_of(Di, u, v)[in_stone]), .5)))
    return o


def face_result(o):
    bad_ = [a for a, (p, colour, ay) in o.items() if not (.68 <= p <= .98 and colour <= 7 and ay >= .45)]
    if not o: return True, 'no torn-face stone'
    p, colour, ay = np.array(list(o.values())).T
    return not bad_, 'brightness %%%.0f-%.0f of the stone (68-98), colour distance up to %.1f (7), detail at least %%%.0f (45); failing stones %d / %d' % (100 * p.min(), 100 * p.max(), colour.max(), 100 * ay.min(), len(bad_), len(o))


def read_(y):
    return cv2.imdecode(np.fromfile(y, 'u1'), cv2.IMREAD_COLOR)


def spoil(M, info, ne):
    """spoils the clean model by hand"""
    V, F, U, P, K = M.array_(); V = V.copy(); U = U.copy(); name = list(M.name); tip = [a.split('_')[0] for a in name]; T = V[F].mean(1); u = np.hypot(T[:, 0] - info['place'][0], T[:, 2] - info['place'][1]); b = info['stone_size_m']
    s = sorted((i for i, t in enumerate(tip) if t == 'back'), key=lambda i: u[P == i].min()); s = [i for i in s if (P == i).sum() > 20]
    height = np.array([[info['image_width'], info['image_height']], info['inner_height_m']]); mk = np.zeros(len(V), int); mk[F.ravel()] = np.repeat(K, 3)
    if ne == 'stretch': U[mk == 1, 1] *= .4
    uv = U / height[mk]
    if ne == 'gap': k = ~np.isin(P, s[:2]); F, P, K = F[k], P[k], K[k]
    if ne == 'floating': V[np.unique(F[P == s[0]]), 1] -= info['depth_m'] + .25
    if ne == 'bent': k = np.unique(F[np.isin(P, [i for i, t in enumerate(tip) if t in ('torn', 'loose')])]); k = k[V[k, 1] < info['depth_m'] - .01]; V[k, 1] += .10 * b * np.sin(V[k, 0] * 7 / b) * np.sin(V[k, 2] * 7 / b)
    return V, F, P, name, uv, K


def selftest(map_path, image=None, width=5., height=3., seed=1):
    hr = DK.StoneMap(map_path); result_ = True; print('testing the checks:', map_path)
    for name, expect in (('clean', None), ('ring', 'joint'), ('half', 'half'), ('sliver', 'half'), ('lip', 'joint'), ('gap', 'gap'), ('floating', 'floating'), ('stretch', 'stretch'), ('spike', 'spike'), ('bent', 'bent')):
        M, bl = DK.break_it(hr, width, height, (width / 2, height * .45), seed, spoil=name if name in ('ring', 'half', 'sliver', 'lip', 'spike') else None); V, F, P, a, uv, K = spoil(M, bl, name); R = check_map(V, F, P, a, bl, hr, uv=uv, mat=K)
        ok = all(R[k][0] for k in R) if expect is None else not R[expect][0]; result_ &= ok
        print('  %-7s %s | %s' % (name, ('passed' if expect is None else 'CAUGHT') if ok else ('REJECTED THE CLEAN ONE' if expect is None else 'MISSED'), ' ; '.join('%s: %s' % (k, v[1]) for k, v in R.items() if (not v[0] if expect is None else k == expect))))
    if image is None:
        print('  face    SKIPPED | no wall picture given')
        return result_
    im = read_(image); groups_ = DK.inner_texture(hr, im)
    for t in range(seed, seed + 12):                                # find a break with a torn-face stone
        M, bl = DK.break_it(hr, width, height, (width / 2, height * .45), t)
        if bl['torn']: break
    inner = DK.inner_atlas(hr, groups_, im, bl); V, F, P, a, uv, K = spoil(M, bl, None)
    flat_ = np.full_like(inner, 0); flat_[:] = np.clip(np.median(im.reshape(-1, 3), 0) * 1.25, 0, 255)          # pale flat paper
    for name, inner_image, expect in (('clean', inner, True), ('paper', flat_, False), ('dark', (inner * .5).astype('u1'), False)):
        v = face_result(measure_face(V, F, P, a, uv, K, hr, im, inner_image)); ok = v[0] == expect and bl['torn'] > 0; result_ &= ok
        print('  face/%-6s %s | %s' % (name, ('passed' if expect else 'CAUGHT') if ok else ('REJECTED THE CLEAN ONE' if expect else 'MISSED'), v[1]))
    return result_


if __name__ == '__main__':
    if sys.argv[1] == '--selftest':
        h = [a for a in sys.argv[2:] if a.endswith('.npz')]; res = [a for a in sys.argv[2:] if not a.endswith('.npz')]
        sys.exit(0 if all([selftest(y, res[0] if res else None) for y in h]) else 2)
    d = np.load(sys.argv[1]); V, F, P, name = d['V'].astype(float), d['F'], d['P'], [str(a) for a in d['name']]; uv = d['uv'].astype(float); mat = d['mat'] if 'mat' in d else None; hr = DK.StoneMap(sys.argv[2])
    R = check_map(V, F, P, name, json.loads(str(d['info'])), hr, uv=uv, mat=mat)
    root_ = sys.argv[1][:-4]; wall_ = sys.argv[3] if len(sys.argv) > 3 else None
    if wall_ is None and os.path.exists(root_ + '.mtl'):
        s = open(root_ + '.mtl').read().split('newmtl stone_inner')[0]
        if 'map_Kd ' in s: wall_ = os.path.join(os.path.dirname(root_), s.split('map_Kd ')[1].strip())
    if wall_ and os.path.exists(wall_) and os.path.exists(root_ + '_inner.png') and mat is not None:
        R['face'] = face_result(measure_face(V, F, P, name, uv, mat, hr, read_(wall_), read_(root_ + '_inner.png')))
    else:
        R['face'] = (False, 'not measured: wall picture or _inner.png missing')
    print(sys.argv[1]); [print('  %-7s %s  %s' % (k, 'passed' if v[0] else 'FAILED', v[1])) for k, v in R.items()]; sys.exit(0 if all(v[0] for v in R.values()) else 2)
