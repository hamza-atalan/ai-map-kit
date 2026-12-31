"""The tiling noise picture the shaders read (_JoinNoise). 512 x 512 RGBA value noise, fixed seed:
R = large fields (8 cells), G = patches (39), B = colour (64), A = joints and wetness (21).
Each channel has the mean and spread of a 3D fbm with the same octaves; the thresholds in the shaders rely on that.
Import in Unity: linear (sRGB off), repeat, mip maps, BC7, alpha is transparency off.

  python noise_map.py OUT.png
"""
import argparse
import cv2, numpy as np

N = 512
sm = lambda f: f * f * (3 - 2 * f)


def vn2(cells, rs):
    g = rs.rand(cells, cells)
    x = np.arange(N) / N * cells
    i = np.floor(x).astype(int)
    f = sm(x - i)
    j = (i + 1) % cells
    i %= cells
    a = g[np.ix_(i, i)]; b = g[np.ix_(i, j)]; c = g[np.ix_(j, i)]; d = g[np.ix_(j, j)]
    fx = f[None, :]; fy = f[:, None]
    return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


def fb2(c, o, rs):
    s = 0; t = 0; a = .5
    for k in range(o):
        s = s + a * vn2(c * 2 ** k, rs); t += a; a *= .5
    return s / t


def st3(o):                          # mean and spread of the 3D version
    rs = np.random.RandomState(1)
    P = rs.rand(60000, 3) * 400
    s = 0; t = 0; a = .5
    G = rs.rand(64, 64, 64)
    for k in range(o):
        i = np.floor(P).astype(int); f = sm(P - i); v = 0
        for q in range(8):
            d = np.array([q & 1, q >> 1 & 1, q >> 2 & 1])
            w = np.prod(np.where(d, f, 1 - f), 1)
            j = (i + d) % 64
            v = v + w * G[j[:, 0], j[:, 1], j[:, 2]]
        s = s + a * v; t += a; a *= .5; P = P * 2.03 + 11.7
    s /= t
    return s.mean(), s.std()


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('out')
    a = p.parse_args()
    R = np.random.RandomState(12)
    ch = []
    for c, o in ((8, 5), (39, 3), (64, 2), (21, 3)):
        v = fb2(c, o, R)
        m, s = st3(o)
        v = (v - v.mean()) / v.std() * s + m
        ch.append(np.clip(v * 255, 0, 255).round().astype(np.uint8))
    cv2.imwrite(a.out, np.dstack([ch[2], ch[1], ch[0], ch[3]]))


if __name__ == '__main__':
    main()
