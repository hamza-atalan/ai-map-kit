"""Contact maps for wall_foot.hlsl from a floor plan made of rectangles (metres, x east, z north).

  Contact_Wall.png    1 at a wall, 0 at 1.6 m from it (outside the floor: 1)
  Contact_Corner.png  1 in an inner corner, 0 at 1.4 m
  RGBA = level 1..4, top row = north. Import in Unity: linear (sRGB off), clamp, alpha is transparency off.

plan.json:
  {"rect": [xMin, zMin, size],            area of the maps; the same three numbers go to _ContactRect
   "levels": [ {"floors": [[x, z, w, d], [x, z, w, d, 0], ...], "rect": [...]} , ...up to 4 ] }
  Rectangles are painted in order; a fifth value 0 cuts a hole (shaft, pit). "rect" of a level overrides the top one.
Corners are found at rectangle ends where exactly one of four probes (0.25 m) is floor. The corner map is not cut at
walls: a corner can show a little through a thin wall.

  python contact_maps.py plan.json --out FOLDER [--res 2048]
"""
import argparse, json, os
import cv2, numpy as np
from scipy import ndimage as nd

WALL_RADIUS, CORNER_RADIUS, PROBE, S = 1.6, 1.4, 0.25, 2       # radii must match wall_foot.hlsl


def level_maps(rects, area, N):
    x_0, z_0, m = area
    k = N * S / m
    M = np.zeros((N * S, N * S), 'uint8')
    R = []
    for r in rects:
        x, z, w, d = r[:4]
        v = r[4] if len(r) > 4 else 1
        i = lambda q: max(0, int(round((q - x_0) * k)))
        j = lambda q: max(0, int(round((q - z_0) * k)))
        M[j(z):j(z + d), i(x):i(x + w)] = v
        if v:
            R.append((x, z, w, d))
    Mp = np.pad(M, 1)
    d = nd.distance_transform_edt(Mp)[1:-1, 1:-1] / k
    wall = np.clip(1 - d / WALL_RADIUS, 0, 1)
    wall[M == 0] = 1
    pts = set()
    at = lambda q, q0: min(N * S - 1, max(0, int((q - q0) * k)))
    for x, z, a, b in R:
        for X in (x, x + a):
            for Z in (z, z + b):
                q = [M[at(Z + dz, z_0), at(X + dx, x_0)] for dx in (-PROBE, PROBE) for dz in (-PROBE, PROBE)]
                if sum(q) == 1:
                    pts.add((round(X, 2), round(Z, 2)))
    C = np.zeros((N * S, N * S), 'f')
    yy, xx = np.mgrid[0:N * S, 0:N * S]
    zz = (yy + .5) / k + z_0
    xc = (xx + .5) / k + x_0
    for X, Z in sorted(pts):
        i0, i1 = int((Z - z_0 - WALL_RADIUS) * k), int((Z - z_0 + WALL_RADIUS) * k)
        j0, j1 = int((X - x_0 - WALL_RADIUS) * k), int((X - x_0 + WALL_RADIUS) * k)
        s = np.s_[max(0, i0):max(0, i1), max(0, j0):max(0, j1)]
        C[s] = np.maximum(C[s], np.clip(1 - np.hypot(xc[s] - X, zz[s] - Z) / CORNER_RADIUS, 0, 1))
    small = lambda A: cv2.resize((A * 255).astype('uint8'), (N, N), interpolation=cv2.INTER_AREA)
    print('corners', len(pts), '| floor m2', round(float((M > 0).sum()) / k / k, 1),
          '| share within 0.6 m of a wall', round(float(((d < .6) & (M > 0)).sum() / max(1, (M > 0).sum())), 3))
    return small(wall), small(C)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('plan')
    p.add_argument('--out', required=True)
    p.add_argument('--res', type=int, default=2048)
    a = p.parse_args()
    with open(a.plan, encoding='utf-8') as f:
        P = json.load(f)
    levels = P['levels']
    if not 1 <= len(levels) <= 4:
        raise SystemExit('1 to 4 levels (one colour channel each)')
    N = a.res
    walls, corners = [], []
    for L in levels:
        w, c = level_maps(L['floors'], L.get('rect', P.get('rect')), N)
        walls.append(w)
        corners.append(c)
    empty = np.zeros((N, N), 'uint8')
    os.makedirs(a.out, exist_ok=True)
    for name, Q in (('Wall', walls), ('Corner', corners)):
        Q = Q + [empty] * (4 - len(Q))
        cv2.imwrite(os.path.join(a.out, 'Contact_%s.png' % name), np.dstack([Q[2], Q[1], Q[0], Q[3]])[::-1])


if __name__ == '__main__':
    main()
