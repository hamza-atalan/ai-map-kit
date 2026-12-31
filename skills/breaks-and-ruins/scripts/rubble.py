# Makes a rubble pile in front of a break and crumbs along the wall foot (stones only; no props).
# Usage: python rubble.py ROOM.json OUT        -> OUT.obj, OUT.npz (each part: name.V, name.N, name.F; y up)
# ROOM.json (metres; x east, y up, z north; example: rubble.example.json):
#   room   : [xMin, zMin, xMax, zMax]        floor: floor height
#   piles  : {name, x, z, along:[x,z] along the wall, inward:[x,z] into the room, spread: along spread, out: distance from the wall, count}
#   walls  : {origin:[x,z], along:[x,z], inward:[x,z], length, gaps:[[start,end]] (doors)}
# Name "rubble_": give a collider to those over 17 cm. Name "crumb_": no collider and no shadow.
import json, sys
import numpy as np
import break_wall as DK


def grid_box(n=6):
    V, F = [], []
    g = np.linspace(-1, 1, n + 1)
    for ax in range(3):
        for s in (-1, 1):
            a, b = [i for i in range(3) if i != ax]; m = len(V)
            for y in g:
                for x in g:
                    p = [0, 0, 0]; p[ax] = s; p[a] = x; p[b] = y; V.append(p)
            for j in range(n):
                for i in range(n):
                    q = m + j * (n + 1) + i; F += [[q, q + 1, q + n + 2], [q, q + n + 2, q + n + 1]]
    V = np.array(V, float); u, inv = np.unique(np.round(V, 5), axis=0, return_inverse=True); F = inv.ravel()[np.array(F)]
    n_ = np.cross(u[F][:, 1] - u[F][:, 0], u[F][:, 2] - u[F][:, 0]); k = (n_ * u[F].mean(1)).sum(1) < 0; F[k] = F[k][:, ::-1]
    return u, F


def stone(size3, r, yuvar=.22, cut_off=4, rough_=.05, n=6):
    """a broken or worn single stone at the origin; size = (sx, sy, sz)"""
    V, F = grid_box(n); h = np.array(size3) / 2
    k = np.linalg.norm(V, axis=1); V = V * (1 - yuvar + yuvar * (1.0 / k * np.abs(V).max(1)))[:, None]
    for _ in range(cut_off):
        d = r.normal(size=3); d /= np.linalg.norm(d); s = V @ d; lim = s.max() * r.uniform(.62, .88)
        V = V - np.clip(s - lim, 0, None)[:, None] * d
    for _ in range(5):
        d = r.normal(size=3) * 2.6; V = V + (np.sin(V @ d + r.uniform(0, 6)) * rough_)[:, None] * r.normal(size=3) * .6
    V = V * h
    return V, F


def smooth_noise(V, F, angle_=38):
    nr = DK.normaller(V, F, np.zeros(len(F), int), ['stone'], angle_=angle_)
    return V[F].reshape(-1, 3), nr.reshape(-1, 3), np.arange(F.size).reshape(-1, 3)


def don(ax, a):
    c, s = np.cos(a), np.sin(a)
    return np.array([[[1, 0, 0], [0, c, -s], [0, s, c]], [[c, 0, s], [0, 1, 0], [-s, 0, c]], [[c, -s, 0], [s, c, 0], [0, 0, 1]]][ax])


class Upper:
    """top height field for dropping onto the floor (2 cm)"""
    def __init__(s, room, floor, r):
        s.h = 0.02; s.o = np.array([room[0] - 1.0, room[1] - 1.0]); s.r = r
        s.A = np.full((int((room[3] - room[1] + 2) / s.h) + 1, int((room[2] - room[0] + 2) / s.h) + 1), float(floor))
    def ij(s, P): q = np.floor((P[:, [0, 2]] - s.o) / s.h).astype(int); return np.clip(q[:, 1], 0, s.A.shape[0] - 1), np.clip(q[:, 0], 0, s.A.shape[1] - 1)
    def sample_of(s, V, F, n=900):
        a, b = s.r.rand(2, len(F), 12); k = a + b > 1; a[k], b[k] = 1 - a[k], 1 - b[k]; T_ = V[F]
        return (T_[:, None, 0] + a[..., None] * (T_[:, None, 1] - T_[:, None, 0]) + b[..., None] * (T_[:, None, 2] - T_[:, None, 0])).reshape(-1, 3)
    def leave(s, V, F, gom=.012):
        P = s.sample_of(V, F); i, j = s.ij(P); dy = (s.A[i, j] - P[:, 1]).max() - gom; V = V + [0, dy, 0]; P = P + [0, dy, 0]
        np.maximum.at(s.A, (i, j), P[:, 1]); return V


def piles(room_, add, seed=31):
    r = np.random.RandomState(seed); room = room_['room']; base_ = room_.get('floor', 0.0); yuk = Upper(room, base_, np.random.RandomState(seed + 1))
    for y in room_.get('piles', []):
        c = np.array([y['x'], y['z']], float); yay = np.array(y['along'], float); inner = np.array(y['inward'], float); n = y['count']; spread_d = y.get('out', 1.0)
        for i in range(n):
            height = r.uniform(.22, .38) if i < n // 6 else (r.uniform(.11, .2) if i < n // 2 else r.uniform(.04, .1))
            limit_ = .17 if height < .2 else .02
            V, F = stone((height * r.uniform(1, 1.45), height * r.uniform(.5, .8), height * r.uniform(.75, 1.1)), r, yuvar=.14, cut_off=5, rough_=.07, n=5)
            V = V @ (don(1, r.uniform(0, 6.3)) @ don(0, r.normal(0, .18)) @ don(2, r.normal(0, .18))).T
            for trial in range(30):
                d = abs(r.normal(0, spread_d * .5)) + height * .5 + .02
                p = c + yay * r.normal(0, y.get('spread', .55)) + inner * d
                p = np.clip(p, np.array(room[:2]) + height * .7, np.array(room[2:]) - height * .7)
                old_ = yuk.A.copy(); W = yuk.leave(V + [p[0], base_ + height, p[1]], F)
                if W[:, 1].min() <= base_ + limit_: break
                yuk.A = old_
            else: continue
            add('rubble_%s_%d' % (y['name'], i), W, F)


def crumbs(room_, add, seed=41):
    """small stones clustered at the wall foot"""
    r = np.random.RandomState(seed); no = 0; x0, z0, x1, z1 = room_['room']; base_ = room_.get('floor', 0.0)
    for w in room_.get('walls', []):
        o, a, i = np.array(w['origin'], float), np.array(w['along'], float), np.array(w['inward'], float); s = 0.
        while s < w['length']:
            s += r.gamma(1.3, .22)
            for _ in range(r.randint(1, 11)):
                height = .022 + .075 * r.rand() ** 2.4
                q = s + r.normal(0, .13); u = abs(r.normal(0, .07)) + height * .4
                p = o + a * q + i * u
                if not (x0 + .02 < p[0] < x1 - .02 and z0 + .02 < p[1] < z1 - .02) or any(g0 - .1 < q < g1 + .1 for g0, g1 in w.get('gaps', [])): continue
                V, F = stone((height * 1.3, height * .65, height), r, yuvar=.1, cut_off=3, rough_=.08, n=2)
                V = V @ don(1, r.uniform(0, 6.3)).T
                V += [p[0], base_ - V[:, 1].min() - .006, p[1]]
                add('crumb_%d' % no, V, F); no += 1


def main(input_, out):
    room_ = json.load(open(input_, encoding='utf-8')); pieces_ = []
    def add(name, V, F): pieces_.append((name,) + smooth_noise(V, F))
    piles(room_, add); crumbs(room_, add)
    np.savez_compressed(out + '.npz', **{n + '.' + k: a for n, V, N, F in pieces_ for k, a in (('V', V.astype('f4')), ('N', N.astype('f4')), ('F', F.astype('i4')))})
    with open(out + '.obj', 'w') as f:            # x is written mirrored: Unity's OBJ import flips it back
        no = 1
        for n, V, N, F in pieces_:
            f.write('g %s\n' % n); np.savetxt(f, V * [-1, 1, 1], 'v %.4f %.4f %.4f'); np.savetxt(f, N * [-1, 1, 1], 'vn %.3f %.3f %.3f')
            q = F[:, ::-1] + no; np.savetxt(f, np.repeat(q, 2, 1), 'f %d//%d %d//%d %d//%d'); no += len(V)
    print('rubble %d, crumbs %d, triangles %d' % (sum(n.startswith('rubble') for n, *_ in pieces_), sum(n.startswith('crumb') for n, *_ in pieces_), sum(len(p[3]) for p in pieces_)))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
