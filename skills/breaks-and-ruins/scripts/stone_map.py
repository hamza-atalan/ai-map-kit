#!/usr/bin/env python3
"""Stone map: finds the stones of a wall texture and numbers each one.

Usage:
  python3 stone_map.py COLOUR.png --width 2.0 --out FOLDER [--heightmap HEIGHT.png] [--name NAME]

  --width   real width of the texture in metres (on the texture's page). It does not change the shapes, only the cm figures.

Steps:
  1. Which signal shows the joints? Dark, light, colour difference and (if given) depth are tried, the cleanest wins.
  2. How many pixels thick is a joint? A line filter is tried at every scale; the strongest answer is the thickness.
     The working resolution follows from it: joints get the same pixel width on every texture (no fixed cm).
  3. The picture is cut into small parts; parts with the weakest joint between them are merged first. What stays are stones.
     The stopping point is not given by hand: it is where the stone count changes least with the threshold ("drift" small).
     Signal and filter length are chosen by the same measure.
  4. A notched part (two merged stones) is split; crumbs inside a joint join a neighbour.
  5. The map is checked. If doubtful it prints WARNING and exits with code 2.
  6. WIDE JOINTS (painted textures, thick mortar): 1-4 look for lines and may read the two sides of a wide joint as two
     joints. If the line method warns, or counted joint bands as stones, stones are searched as areas: brightness /
     colour is split in two classes and every stone grows to the middle of the joint. Accepted only if the stones are
     full, of similar size and the joint is one net.
  --mask MASK.png   hand-made mask (white = stone, black = joint). Last resort when nothing is found.
  --selftest        plants faults in this texture's map; the check must catch them (exit code 2: it missed one).

Texture edges are connected (tiling picture): a stone leaving on the right continues on the left with the same number.
Needs only numpy and opencv. One texture takes about a minute.

Clarity = joint strength on stone edges / stain strength inside stones. Measured: 4.2-6.6 on four textures with joints,
1.7-2.8 on five samples without. The limit is 3.5. The check cannot know one wrongly drawn stone: always look at the picture."""
import argparse, heapq, json, os, sys
import cv2
import numpy as np

JOINT_PX = 6            # filter width: step 2 looks for the scale that makes the joint this wide
MARGIN = 1.4              # working resolution = found scale x MARGIN (so thin joints are not lost)
LENGTHS = (14, 30, 50)  # filter length: short sees curved joints, long sees straight joints in rough stone
THRESHOLDS = [round(.25 + .05 * i, 2) for i in range(15)]   # thresholds tried (1 = a strong joint of this texture)
WINDOW = 3            # stability is measured over this many threshold steps
SMALL_PART = 4 * JOINT_PX    # parts smaller than this join a neighbour more easily (pixels)
SCALES = [260, 330, 420, 540, 690, 880, 1120, 1430, 1820, 2320]
SIGNAL_NAMES = {'L-': 'dark joint', 'L+': 'light joint', 'a-': 'joint greener', 'a+': 'joint redder',
          'b-': 'joint bluer/greyer', 'b+': 'joint yellower', 'h': 'recessed joint (height map)'}


def wrap_(a, p):
    return cv2.copyMakeBorder(a, p, p, p, p, cv2.BORDER_WRAP)


def blurred(a, s):
    p = min(int(3 * s) + 2, min(a.shape[:2]))
    return cv2.GaussianBlur(wrap_(a, p), (0, 0), s)[p:-p, p:-p]


def polyline(s, w=JOINT_PX, length=14, direction_=16):
    """at every point, the strength of being on a line of that width (best of all directions)"""
    r = int(max(3 * w, 1.6 * length)) + 1
    y, x = np.mgrid[-r:r + 1, -r:r + 1].astype('f4')
    p = wrap_(s.astype('f4'), r)
    best = None
    for k in range(direction_):
        t = np.pi * k / direction_
        u, v = x * np.cos(t) + y * np.sin(t), -x * np.sin(t) + y * np.cos(t)
        q = w / 2
        g = (1 - v * v / q ** 2) * np.exp(-v * v / 2 / q ** 2) * np.exp(-u * u / 2 / (length / 2) ** 2)
        g -= g.mean()
        g /= np.abs(g).sum() / 2
        c = cv2.filter2D(p, -1, g.astype('f4'))[r:-r, r:-r]
        best = c if best is None else np.maximum(best, c)
    return np.maximum(best, 0)


def signals(colour, yuk, W):
    H = round(colour.shape[0] * W / colour.shape[1])
    shrink = lambda a: cv2.resize(a.astype('f4'), (W, H), interpolation=cv2.INTER_AREA)
    a = shrink(colour) / 255
    lab = cv2.cvtColor(a, cv2.COLOR_BGR2LAB)
    o = {}
    for i, n in enumerate('Lab'):
        o[n + '-'], o[n + '+'] = -lab[..., i], lab[..., i]
    if yuk is not None:
        o['h'] = -shrink(yuk)
    return a, o


def find_scale(colour, yuk):
    """for every signal the scale where joints show strongest, and the joint-to-noise ratio there"""
    T = {}
    for W in [w for w in SCALES if w <= colour.shape[1] * 1.01]:
        for k, s in signals(colour, yuk, W)[1].items():
            r = polyline(s)
            g = float(np.percentile(r, 96))
            T.setdefault(k, []).append((W, g, g / (float(np.median(r[r > 0])) + 1e-9)))
    candidate = {}
    for k, l in T.items():
        i = max(range(len(l)), key=lambda j: l[j][1])
        W = l[i][0]
        if 0 < i < len(l) - 1:                                        # the peak may lie between two scales
            a, b, c = l[i - 1][1], l[i][1], l[i + 1][1]
            W *= (SCALES[1] / SCALES[0]) ** (.5 * (a - c) / (a - 2 * b + c + 1e-9))
        candidate[k] = dict(scale=int(W), ratio=round(l[i][2], 2), peak=0 < i < len(l) - 1)
    return candidate


def basin(E):
    """every point walks downhill to the nearest pit; points reaching the same pit form one part"""
    H, W = E.shape
    ix = np.arange(H * W).reshape(H, W)
    good, git = E.copy(), ix.copy()
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy or dx:
                e = np.roll(E, (dy, dx), (0, 1))
                m = e < good
                good[m] = e[m]
                git[m] = np.roll(ix, (dy, dx), (0, 1))[m]
    p = git.ravel()
    while True:
        q = p[p]
        if (q == p).all():
            break
        p = q
    return np.unique(p, return_inverse=True)[1].reshape(H, W)


def tree_(L, E):
    """merges parts in order, starting with the weakest joint between them; returns the whole order"""
    n = int(L.max()) + 1
    A, B, V = [], [], []
    for ax in (0, 1):
        l2 = np.roll(L, -1, ax)
        m = L != l2
        A.append(np.minimum(L, l2)[m]); B.append(np.maximum(L, l2)[m])
        V.append(np.maximum(E, np.roll(E, -1, ax))[m])
    A, B, V = map(np.concatenate, (A, B, V))
    u, i = np.unique(A.astype('i8') * n + B, return_inverse=True)
    top, count_ = np.bincount(i, V), np.bincount(i)
    G = {k: {} for k in range(n)}
    for x, y, p, q in zip((u // n).tolist(), (u % n).tolist(), top.tolist(), count_.tolist()):
        G[x][y] = G[y][x] = (p, q)
    area_ = np.bincount(L.ravel(), minlength=n).tolist()

    def strength(t, x, y):                                                 # a small crumb joins its neighbour more easily
        return t[0] / t[1] * min(1., min(area_[x], area_[y]) ** .5 / SMALL_PART)

    h = [(strength(t, x, y), x, y) for x in G for y, t in G[x].items() if x < y]
    heapq.heapify(h)
    node_ = list(range(n))                                            # current name of the part in the merge tree
    order_ = []
    while h:
        v, x, y = heapq.heappop(h)
        if x not in G or y not in G[x] or strength(G[x][y], x, y) != v:     # stale entry
            continue
        if len(G[x]) < len(G[y]):
            x, y = y, x
        gy = G.pop(y)
        del G[x][y], gy[x]
        big_ones = area_[x] ** .5 >= SMALL_PART                                 # if big, its strength with the other neighbours does not change
        area_[x] += area_[y]
        for z, (p, q) in gy.items():
            del G[z][y]
            o = G[x].get(z, (0, 0))
            G[x][z] = G[z][x] = (o[0] + p, o[1] + q)
        for z in (gy if big_ones else G[x]):
            heapq.heappush(h, (strength(G[x][z], min(x, z), max(x, z)), min(x, z), max(x, z)))
        order_.append((node_[x], node_[y], v)); node_[x] = n + len(order_) - 1
    return n, order_


def cut_at(L, n, order_, threshold):
    """applies the merges up to the threshold"""
    par = np.arange(n + len(order_))
    for k, (x, y, v) in enumerate(order_):
        if v > threshold:                                                  # stop at the first strong joint in the order
            break
        par[x] = par[y] = n + k
    while (par[par] != par).any():
        par = par[par]
    return np.unique(par[:n][L], return_inverse=True)[1].reshape(L.shape) + 1


def wrapping(L):
    """is there a part running unbroken from one texture edge to the other? (not a stone, a merged course)"""
    for d in (L, L.T):
        v = np.zeros((int(d.max()) + 1, d.shape[1]), bool)
        v[d, np.arange(d.shape[1])[None]] = True
        if v.all(1).any():
            return True
    return False


def stability(L, E):
    """the range where the stone count changes least with the threshold. returns (drift, threshold, map, tree). small drift = clear joints"""
    n, order_ = tree_(L, E)
    best = []
    for t in THRESHOLDS:
        M = cut_at(L, n, order_, t)
        if M.max() < 6 or wrapping(M):
            break
        best.append((int(M.max()), t, M))
    if len(best) <= WINDOW:
        return 9., None, None, None
    k = min(range(len(best) - WINDOW), key=lambda i: np.log(best[i][0] / best[i + WINDOW][0]))
    return float(np.log(best[k][0] / best[k + WINDOW][0])), best[k + 1][1], best[k + 1][2], (L, n, order_)


def join_neighbor(L, limit_):
    """merges a crumb below the limit into the neighbour sharing the longest edge"""
    L = L.copy()
    while True:
        n = int(L.max()) + 1
        area_ = np.bincount(L.ravel(), minlength=n)
        k = [i for i in range(1, n) if 0 < area_[i] < limit_]
        if not k:
            return np.unique(L, return_inverse=True)[1].reshape(L.shape) + 1
        i = min(k, key=lambda j: area_[j])
        m = L == i
        count_ = np.zeros(n, int)
        for ax in (0, 1):
            for d in (-1, 1):
                count_ += np.bincount(np.roll(L, d, ax)[m], minlength=n)
        count_[i] = 0
        L[m] = int(count_.argmax())


def fullness(m):
    """how free of notches is the stone? 1 = convex. (a stone crossing the edge is put together first)"""
    y, x = np.where(m)
    p = []
    for a, N in ((x, m.shape[1]), (y, m.shape[0])):
        u = np.unique(a)
        b = np.diff(np.r_[u, u[0] + N])
        p.append((a - u[(int(b.argmax()) + 1) % len(u)]) % N)
    g = cv2.convexHull(np.stack(p, 1).astype('i4'))
    return len(x) / (cv2.contourArea(g) + cv2.arcLength(g, True) / 2 + 1)


def split_concave(M, L0, n, order_, threshold):
    """a big notched part is usually two merged stones: split at a weaker joint if that fixes it"""
    M = M.copy()
    ort = np.median(np.bincount(M.ravel())[1:])
    alt = [cut_at(L0, n, order_, threshold - .05 * i) for i in range(1, 6)]
    for i in range(1, int(M.max()) + 1):
        m = M == i
        if m.sum() < 1.7 * ort:                                       # do not split a sound stone: two stones would be big
            continue
        d = fullness(m)
        if d > .90:
            continue
        best = None
        for A in alt:
            p = np.where(m, A, 0)
            name, count_ = np.unique(p[m], return_counts=True)
            big_ones = name[count_ > .15 * ort]
            if not 2 <= len(big_ones) <= 4 or count_[count_ > .15 * ort].sum() < .8 * m.sum():
                continue
            q = sum(fullness(p == j) * (p == j).sum() for j in big_ones) / sum((p == j).sum() for j in big_ones)
            if q > d + .04 and (best is None or q > best[0] + .02):
                best = (q, p, name)
        if best:
            t = int(M.max())
            for k, j in enumerate(best[2][1:]):
                M[best[1] == j] = t + 1 + k
    return M


def joint_strength(s, length):
    E = polyline(s, length=length)
    E = E / (np.percentile(E, 97) + 1e-9)
    envelope = np.sqrt(blurred(np.minimum(E, 1.5) ** 2, 8 * JOINT_PX))      # in faded areas the joints are faded too: local adjustment
    return E / np.clip(envelope / np.median(envelope), .6, 1.6)


def stone_map(colour, yuk=None, detail=True):
    """returns L (stone number, from 1), E (joint strength), small picture, info"""
    if yuk is not None and float(yuk.std()) < 1e-3 * max(float(yuk.max()), 1):
        print('  height map is empty, using colour instead'); yuk = None
    candidate = find_scale(colour, yuk)
    ordered = sorted((k for k in candidate if candidate[k]['peak']), key=lambda k: -candidate[k]['ratio']) or list(candidate)
    last_ = lambda E: np.minimum(blurred(E, 1.), 1.5)
    D = []
    for k in ordered[:4]:
        W = min(int(candidate[k]['scale'] * MARGIN), colour.shape[1])
        im, o = signals(colour, yuk, W)
        for length in LENGTHS:
            E = last_(joint_strength(o[k], length)); kay, t, M, G = stability(basin(E), E)
            D.append((kay, k, length, W, t, M, E, G))
    D.sort(key=lambda d: d[0])
    kay, main_, length, W, t, M, E, G = D[0]
    signal = main_
    if M is None:
        sys.exit('  FAILED: no joints found in this texture')
    im, o = signals(colour, yuk, W)                                    # the second signal is added if it helps
    E0 = joint_strength(o[main_], length)
    for k in dict.fromkeys(d[1] for d in D[1:] if d[1][0] != main_[0]):
        E2 = last_((E0 * 2 + joint_strength(o[k], length)) / 3); q, t2, M2, G2 = stability(basin(E2), E2)
        if q < kay:
            kay, t, M, E, G, signal = q, t2, M2, E2, G2, main_ + ' and ' + k
    M = split_concave(M, *G, t)
    M = join_neighbor(M, .06 * np.median(np.bincount(M.ravel())[1:]))
    if detail:
        for d in D: print('    %-3s len %2d  %4d px  drift %.2f  stones %s' % (d[1], d[2], d[3], d[0], d[5].max() if d[5] is not None else '-'))
    return M, E, im, dict(signal=signal, signal_name=SIGNAL_NAMES[main_], length=length, threshold=t, drift=round(kay, 3), W=W, H=M.shape[0], joint_px=round(JOINT_PX * W / candidate[main_]['scale'], 1), candidates=candidate)


# ---------------------------------------------------------------- wide joints: find stones as areas
def label_parts(m):
    """numbers the stones in a tiled mask (True = stone); a stone crossing the edge gets one number. returns (L 0 = joint, areas)"""
    H, W = m.shape
    l = cv2.connectedComponents(np.tile(m, (3, 3)).astype('u1'), connectivity=4)[1]
    count_ = np.bincount(l.ravel())
    y, x = np.indices(l.shape)
    cy = np.bincount(l.ravel(), y.ravel()) / np.maximum(count_, 1)
    cx = np.bincount(l.ravel(), x.ravel()) / np.maximum(count_, 1)
    middle_ = (cy >= H - .25) & (cy < 2 * H - .25) & (cx >= W - .25) & (cx < 2 * W - .25)
    middle_[0] = False
    L = np.zeros((H, W), int)
    area_ = []
    for i in np.where(middle_)[0]:
        if count_[i] < .0003 * H * W:                                    # paint stain
            continue
        r, c = np.where(l == i)
        L[r % H, c % W] = len(area_) + 1
        area_.append(int(count_[i]))
    return L, np.array(area_, float)


def fill_in(L):
    """grows every stone to the middle of the joint (tiled picture)"""
    H, W = L.shape
    T = np.tile(L, (3, 3))
    _, lab = cv2.distanceTransformWithLabels((T == 0).astype('u1'), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    name = np.zeros(int(lab.max()) + 1, int)
    name[lab[T > 0]] = T[T > 0]
    return name[lab][H:2 * H, W:2 * W]


def grow_stones(m):
    """closes small paint holes inside a stone"""
    n, l, st, _ = cv2.connectedComponentsWithStats((~m).astype('u1'), connectivity=4)
    small_ones = st[:, 4] < .002 * m.size
    small_ones[0] = False
    return m | small_ones[l]


def measure_mask(m):
    """does this mask look like a stone wall? returns (accept, measures, L)"""
    L, area_ = label_parts(m)
    if len(area_) < 6:
        return False, dict(stone=len(area_)), L
    d = np.array([fullness(L == i) for i in range(1, len(area_) + 1)])
    n, _, st, _ = cv2.connectedComponentsWithStats((~m).astype('u1'), connectivity=4)
    o = dict(stone=len(area_), fullness=round(float(np.median(d)), 3), broken_share=round(float((d < .8).mean()), 3),
             coverage=round(float((L > 0).mean()), 3), largest_ratio=round(float(area_.max() / np.median(area_)), 1),
             joint_one_net=round(float(st[1:, 4].max() / max(st[1:, 4].sum(), 1)), 3) if n > 1 else 0.,
             lost=round(float((m & (L == 0)).mean()), 3))
    accept = (o['fullness'] >= .90 and o['broken_share'] <= .10 and .45 <= o['coverage'] <= .90
             and o['largest_ratio'] <= 4 and o['joint_one_net'] >= .9 and o['lost'] <= .05)
    return accept, o, L


def find_mask(colour, yuk=None):
    """looks for a stone / joint split in the colour (and height) channels. returns (L, stone mask, small picture, signal, measures) or None"""
    W = min(1024, colour.shape[1])
    im, o = signals(colour, yuk, W)
    best = None
    for name, s in o.items():                                           # o[name]: large = joint
        g = cv2.normalize(-s, None, 0, 255, cv2.NORM_MINMAX).astype('u1')
        p = W // 25
        g = cv2.bilateralFilter(wrap_(g, p), 11, 30, 7)
        _, m = cv2.threshold(g, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        for k in (W // 200 | 1, W // 80 | 1):
            a = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))[p:-p, p:-p]
            a = grow_stones(a > 0)
            accept, measures, L = measure_mask(a)
            if accept and (best is None or measures['fullness'] > best[0]):
                best = (measures['fullness'], fill_in(L), a, im, name, measures)
    return best[1:] if best else None


def read_mask(mask, colour):
    """mask given by hand: white = stone"""
    W = min(1024, colour.shape[1])
    im, _ = signals(colour, None, W)
    m = cv2.resize(mask, (W, im.shape[0]), interpolation=cv2.INTER_NEAREST) > 127
    accept, measures, L = measure_mask(m)
    if L.max() < 1:
        sys.exit('  FAILED: no stone in the mask (white = stone)')
    return fill_in(L), m, im, 'mask', measures


def maskeden(L, m, im, signal, measures):
    """same form as stone_map(). E = joint area (the break script keeps the inner picture away from it)"""
    E = blurred((~m).astype('f4'), 1.5)
    joint = cv2.distanceTransform((~m).astype('u1'), cv2.DIST_L2, 5)
    s = joint[(joint > 0) & (joint >= cv2.dilate(joint, np.ones((3, 3), 'u1')) - 1e-3)]
    return L, E, im, dict(signal=signal, signal_name='wide joint (%s)' % ('hand mask' if signal == 'mask' else 'area split: ' + signal),
                          length=0, threshold=0, drift=0., W=L.shape[1], H=L.shape[0],
                          joint_px=round(2 * float(np.median(s)), 1) if len(s) else 0., candidates={}, mask_measures=measures)


# ---------------------------------------------------------------- shape check
def thin_parts(L):
    """long thin "stones" like joint bands. returns (share of count, share of area)"""
    T = np.tile(L, (3, 3))
    H, W = L.shape
    count_ = area_ = 0
    for i in range(1, int(L.max()) + 1):
        r, c = np.where(L == i)
        if not len(r):
            continue
        u, v = [], []
        for a, N, outside in ((r, H, u), (c, W, v)):                      # put a stone crossing the edge back together
            q = np.unique(a)
            b = np.diff(np.r_[q, q[0] + N])
            outside.append((a - q[(int(b.argmax()) + 1) % len(q)]) % N)
        k = np.zeros((int(u[0].max()) + 3, int(v[0].max()) + 3), 'u1')
        k[u[0] + 1, v[0] + 1] = 1
        if 2 * cv2.distanceTransform(k, cv2.DIST_L2, 5).max() < .4 * len(r) ** .5:
            count_ += 1
            area_ += len(r)
    return count_ / max(L.max(), 1), area_ / L.size


def joint_counted_as_stone(L, m):
    """how many of the parts counted as stones really lie inside the joint (outside the stones of the mask)"""
    m = cv2.resize(m.astype('u1'), (L.shape[1], L.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
    n = np.bincount(L.ravel())[1:]
    g = np.bincount(L.ravel(), (~m).ravel())[1:]
    return float(((g / np.maximum(n, 1)) > .6).mean())


def selftest(L, E, cm, drift, mask_img, from_line):
    """deliberately spoiled maps: the check must catch each one and pass the sound one"""
    ort = float(np.median(np.bincount(L.ravel())[1:])) ** .5
    k = max(3, int(.12 * ort) | 1)
    side_ = cv2.dilate(((L != np.roll(L, 1, 0)) | (L != np.roll(L, 1, 1))).astype('u1'), np.ones((k, k), 'u1')) > 0
    band = L.copy()                                                   # joint bands become "stones" of their own
    n, l = cv2.connectedComponents(side_.astype('u1') * (((np.indices(L.shape).sum(0) // int(3 * ort)) % 2) == 0).astype('u1'))
    band[l > 0] = l[l > 0] + L.max()
    band = np.unique(band, return_inverse=True)[1].reshape(L.shape) + 1
    broken = np.unique((np.indices(L.shape)[0] // 6) * 100000 + np.indices(L.shape)[1] // 6, return_inverse=True)[1].reshape(L.shape) + 1
    ok = True
    for name, H, expect in (('clean', L, None), ('joint band as stone', band, 'joint band'), ('crumbled', broken, 'too small')):
        u = check_map(H, E, cm, drift, mask_img, from_line)['warnings']
        good = not u if expect is None else any(expect in x for x in u)
        ok &= good
        print('  %-16s %s %s' % (name, ('passed' if expect is None else 'CAUGHT') if good else ('REJECTED THE CLEAN ONE' if expect is None else 'MISSED'), '' if good and expect is None else u))
    return ok


def draw(im, L, best=2000, colour=(0, 0, 255)):
    k = max(1, round(best / L.shape[1]))
    b = cv2.resize((im * 255).astype('u1'), None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
    l = np.kron(L, np.ones((k, k), L.dtype))
    e = (l != np.roll(l, 1, 0)) | (l != np.roll(l, 1, 1))
    b[cv2.dilate(e.astype('u1'), np.ones((2, 2), 'u1')) > 0] = colour
    return b


def check_map(L, E, cm, drift, mask_img=None, from_line=True):
    """is the map believable? cm = centimetres per pixel"""
    n = int(L.max())
    area_ = np.bincount(L.ravel(), minlength=n + 1)[1:].astype(float)
    ort = float(np.median(area_))
    e = (L != np.roll(L, 1, 0)) | (L != np.roll(L, 1, 1))
    side_ = float(E[e].mean()) if e.any() else 0.
    b = dict(stone_count=n, median_stone_cm=round(ort ** .5 * cm, 1), largest_ratio=round(float(area_.max() / ort), 1), crumb=int((area_ < ort * .08).sum()), largest_share=round(float(area_.max() / area_.sum()), 3), edge_strength=round(side_, 2), inner_strength=round(float(E[~cv2.dilate(e.astype('u1'), np.ones((5, 5), 'u1')).astype(bool)].mean()), 2))
    u = []
    if n < 6: u.append('too few stones: no joints found')
    if b['largest_share'] > .35: u.append('one stone is over a third of the texture: stones are merged')
    if b['largest_ratio'] > 8: u.append('largest stone is %s times the median: may be merged stones' % b['largest_ratio'])
    if b['crumb'] > .15 * n: u.append('many crumbs (%d): stains may have been read as joints' % b['crumb'])
    if drift > .45: u.append('result depends strongly on the threshold (drift %.2f): joints are unclear' % drift)
    b['clarity'] = round(b['edge_strength'] / max(b['inner_strength'], .01), 1)
    if from_line and b['clarity'] < 3.5: u.append('joints unclear: lines barely differ from stains inside stones (%.1f, needs 3.5)' % b['clarity'])       # in the area method E is not line strength but the joint area
    s, a = thin_parts(L)
    b['thin_share'] = round(s, 3)
    if s > .08 or a > .05: u.append('joint bands counted as stones: %%%.0f of the parts are long and thin' % (100 * s))
    if b['median_stone_cm'] < 4.5: u.append('stones too small (median %.1f cm): wrong --width or stains counted as stones' % b['median_stone_cm'])
    if mask_img is not None:
        d = joint_counted_as_stone(L, mask_img)
        b['stones_in_joint'] = round(d, 3)
        if d > .08: u.append('joint bands counted as stones: %%%.0f of the parts lie inside the joint area' % (100 * d))
    b['warnings'] = u
    return b


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('colour'); p.add_argument('--heightmap'); p.add_argument('--width', type=float, required=True)
    p.add_argument('--out', required=True); p.add_argument('--name'); p.add_argument('--mask'); p.add_argument('--selftest', action='store_true')
    a = p.parse_args()
    read_ = lambda y, m: cv2.imdecode(np.fromfile(y, 'u1'), m)             # for paths with non-ASCII letters on Windows
    colour = read_(a.colour, cv2.IMREAD_COLOR)
    yuk = read_(a.heightmap, cv2.IMREAD_UNCHANGED) if a.heightmap else None
    if colour is None or (a.heightmap and yuk is None): sys.exit('cannot read the image')
    if yuk is not None:
        yuk = (yuk if yuk.ndim == 2 else yuk[..., 0]).astype('f4'); yuk *= 100 / np.iinfo('u2').max if yuk.max() > 255 else 100 / 255
    name = a.name or os.path.splitext(os.path.basename(a.colour))[0]
    print(name)
    def measure_(L, E, b, mask_img):
        cm = a.width * 100 / b['W']
        b.update(name=name, width_m=a.width, height_m=round(a.width * b['H'] / b['W'], 3), cm_per_px=round(cm, 3), joint_cm=round(b['joint_px'] * cm, 1), map_check=check_map(L, E, cm, b['drift'], mask_img, b['length'] > 0))
        return cm
    if a.mask:
        m = read_(a.mask, cv2.IMREAD_GRAYSCALE)
        if m is None: sys.exit('cannot read the mask')
        r = read_mask(m, colour)
        L, E, im, b = maskeden(*r); mask_img = r[1]
        cm = measure_(L, E, b, mask_img)
        if not measure_mask(mask_img)[0]: b['map_check']['warnings'].append('the mask does not look like a stone wall: %s' % b['mask_measures'])
    else:
        L, E, im, b = stone_map(colour, yuk)
        r = find_mask(colour, yuk); mask_img = r[1] if r else None           # if the two classes split cleanly, the place of the joints is known
        cm = measure_(L, E, b, mask_img)
        if b['map_check']['warnings'] and r:
            print('  the line method warned (%s); trying the wide-joint method' % '; '.join(b['map_check']['warnings']))
            L, E, im, b = maskeden(*r)
            cm = measure_(L, E, b, mask_img)
        elif b['map_check']['warnings']:
            print('  wide joints not separated either: try --mask MASK.png (white = stone)')
    os.makedirs(a.out, exist_ok=True); y = os.path.join(a.out, name)
    np.savez_compressed(y + '.npz', L=L.astype('u2' if L.max() < 65536 else 'u4'), E=E.astype('f2'), width=a.width, height=b['height_m'])
    cv2.imencode('.jpg', draw(im, L), [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tofile(y + '_map.jpg')
    json.dump(b, open(y + '.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    d = b['map_check']
    print('  signal: %s (%s, len %d, threshold %.2f, drift %.2f) | joint %.1f cm | %dx%d pixels (%.2f cm/px)' % (b['signal_name'], b['signal'], b['length'], b['threshold'], b['drift'], b['joint_cm'], b['W'], b['H'], cm))
    print('  stones: %d | median %.0f cm | crumbs %d | largest x%.1f | clarity %.1f' % (d['stone_count'], d['median_stone_cm'], d['crumb'], d['largest_ratio'], d['clarity']))
    for u in d['warnings']: print('  WARNING:', u)
    if a.selftest: sys.exit(0 if selftest(L, E, cm, b['drift'], mask_img, b['length'] > 0) else 2)
    sys.exit(2 if d['warnings'] else 0)


if __name__ == '__main__':
    main()
