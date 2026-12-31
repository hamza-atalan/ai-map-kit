# Floating-part check: every part must connect to the structure (wall, floor, ceiling) through parts whose surface samples are within 2 cm.
# Light version of scan.hangs: needs only numpy and scipy (no embreex, no C compiler).
# Part = dict(name=name, mat=material, V=(n,3) metres, y up, F=(m,3)). Usage:
#   floating.run(parts, structure=('wall', 'floor'), sample='rubble_', free=(x, z), floor=0.0, skip=('flame',))
# Command line: python floating.py PARTS.npz --structure wall,floor --sample rubble_ --free 4,4
#   (npz: like the output of rubble.py; name.V and name.F for every part)
import numpy as np
from scipy.spatial import cKDTree

SPACING, THRESHOLD = .012, .02


def sample_of(V, F, r):
    T = V[F]; A = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2
    n = np.ceil(A / SPACING ** 2 * 1.6).astype(int) + 1; i = np.repeat(np.arange(len(F)), n)
    a, b = r.rand(2, len(i)); k = a + b > 1; a[k], b[k] = 1 - a[k], 1 - b[k]
    return np.concatenate([V, T[i, 0] + a[:, None] * (T[i, 1] - T[i, 0]) + b[:, None] * (T[i, 2] - T[i, 0])])


def find(pieces_, structure, skip=()):
    r = np.random.RandomState(0)
    P = [p for p in pieces_ if p.get('mat') not in (None,) + tuple(skip)]
    struct_ = [p for p in P if p['name'].startswith(tuple(structure))]; others_ = [p for p in P if not p['name'].startswith(tuple(structure))]
    if not struct_: raise SystemExit('floating: no structure part found: %s' % (structure,))
    S = [sample_of(p['V'], p['F'], r) for p in others_]
    linked = cKDTree(np.concatenate([sample_of(p['V'], p['F'], r) for p in struct_]))
    remaining = set(range(len(others_))); new_ = []
    for i in list(remaining):
        if (linked.query(S[i], distance_upper_bound=THRESHOLD)[0] < THRESHOLD).any(): new_.append(i)
    remaining -= set(new_)
    while new_ and remaining:
        t = cKDTree(np.concatenate([S[i] for i in new_])); lo = np.min([S[i].min(0) for i in new_], 0) - THRESHOLD; hi = np.max([S[i].max(0) for i in new_], 0) + THRESHOLD
        new_ = [i for i in remaining if (S[i].max(0) >= lo).all() and (S[i].min(0) <= hi).all() and (t.query(S[i], distance_upper_bound=THRESHOLD)[0] < THRESHOLD).any()]
        remaining -= set(new_)
    return [others_[i]['name'] for i in sorted(remaining)], len(others_)


def run(pieces_, structure, sample, free, floor=0.0, skip=()):
    """self test: a stone planted 30 cm in the air must be caught, one standing on the floor must stay quiet. free: an empty spot away from the structure (x, z).
    Returns: names of unconnected parts; SystemExit if the self test fails"""
    sample_stone = next(p for p in pieces_ if p['name'].startswith(sample))
    V = sample_stone['V'] - sample_stone['V'].mean(0)
    floating_ = dict(sample_stone, name='planted_floating', V=V + [free[0], floor + .30 - V[:, 1].min(), free[1]])
    on_ground = dict(sample_stone, name='planted_grounded', V=V + [free[0] + .6, floor - V[:, 1].min(), free[1] + .6])
    k, _ = find(pieces_ + [floating_, on_ground], structure, skip)
    ok = 'planted_floating' in k and 'planted_grounded' not in k
    print('floating self test:', 'PASSED' if ok else 'FAILED')
    if not ok: raise SystemExit(2)
    k, n = find(pieces_, structure, skip)
    print('floating: %d / %d parts not connected' % (len(k), n), k[:20])
    return k


if __name__ == '__main__':
    import argparse, sys
    a = argparse.ArgumentParser(); a.add_argument('npz'); a.add_argument('--structure', required=True); a.add_argument('--sample', required=True)
    a.add_argument('--free', required=True); a.add_argument('--floor', type=float, default=0.0); a.add_argument('--skip', default=''); a = a.parse_args()
    d = np.load(a.npz); names_ = [k[:-2] for k in d.files if k.endswith('.V')]
    P = [dict(name=n, mat='stone', V=d[n + '.V'], F=d[n + '.F']) for n in names_]
    P += [dict(name='floor', mat='floor', V=np.array([[-50, a.floor, -50], [50, a.floor, -50], [50, a.floor, 50], [-50, a.floor, 50]], float), F=np.array([[0, 2, 1], [0, 3, 2]]))] if 'floor' in a.structure.split(',') and 'floor' not in names_ else []
    sys.exit(1 if run(P, a.structure.split(','), a.sample, tuple(map(float, a.free.split(','))), a.floor, [s for s in a.skip.split(',') if s]) else 0)
