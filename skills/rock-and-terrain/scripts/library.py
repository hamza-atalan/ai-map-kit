"""Stones the builder works with. own(): 12 full worn stones made from nothing. slabs(): 128 broken road slabs of our own. unity_kit(): ready rocks of the project"""
import json, pathlib
import numpy as np


def own(count=12, sharp=.2):
    import fast_simplification as fs
    import facet
    from boulders import boulder
    o = {}
    for i in range(count):
        V, F = boulder(700 + 7 * i); w = facet.flatten(V, F, size=.75, boost=1.5, seed=i, up=-1.)[0]; a, b, f = facet.fewer(*facet.mend(V, w, F, rounds=10)[:3], 900, 5); o["Stone_%02d" % (i + 1)] = (a + sharp * (b - a), f)
    return o


def slabs():
    z = np.load(pathlib.Path(__file__).parents[1] / "assets" / "slabs.npz"); n = len([k for k in z.files if k.endswith("_m")])
    return [dict(V=z["%d_V" % i].astype(float), F=z["%d_F" % i].astype(int), top=z["%d_top" % i], n=int(z["%d_m" % i][0]), a=float(z["%d_m" % i][1])) for i in range(n)]


def unity_kit(meshes_json, group="rock", only=()):
    """rocks of a package file (version 2) -> {name: (V, F)}, z up, faces outwards. only: name endings, for example ("06a", "06b")"""
    p = pathlib.Path(meshes_json); m = json.load(open(p)); out = {}
    for f in m["files"]:
        A = [a for a in f["assets"] if a["group"] == group and (not only or a["name"].endswith(tuple(only)))]
        if not A:
            continue
        b = open(p.parent / f["file"], "rb").read(); P = np.frombuffer(b, "<f4", f["vertexTotal"] * 3, f["layout"]["positions"]["offset"]).reshape(-1, 3); I = np.frombuffer(b, "<u4", f["indexTotal"], f["layout"]["indices"]["offset"])
        for a in A:
            s = a["lods"][0][0]; V = P[s["vertexStart"]:s["vertexStart"] + s["vertexCount"]].astype(float); F = I[s["indexStart"]:s["indexStart"] + s["indexCount"]].reshape(-1, 3).astype(int)
            u, i = np.unique(np.round(V, 3), axis=0, return_inverse=True); F = i.ravel()[F]; F = F[(F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2])]; out[a["name"]] = (u[:, [0, 2, 1]], F[:, ::-1])
    return out
