"""Self test. Starts with the settings that made the bad map of 2026-12-26 and must repair it by itself.
python demo.py [output folder]      2 to 6 minutes, opens no window, prints one line per round"""
import pathlib, sys, time
import numpy as np
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import build, forms, library

f = lambda x: 10 * np.sin(x / 27. + 22) + 4 * np.sin(x / 11. + 44)


def N(x, y, size, seed):
    return forms.noise3(np.c_[np.ravel(x), np.ravel(y), 0 * np.ravel(x)], size, seed).reshape(np.shape(x))


def base(x, y):
    h = 9 * N(x, y, 46., 22) + 4 * N(x, y, 21., 23); k = np.floor(h / 5.); t = h / 5. - k; return 5. * (k + 1 / (1 + np.exp(-(t - .5) * 13))) + .5 * N(x, y, 9., 24)


def height(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float); c = np.mean([base(x + a, f(x + a)) for a in np.linspace(-14, 14, 9)], 0); d = np.abs(y - f(x)); w = 1 / (1 + np.exp(-(d - 8 - 4 * N(x, y, 19., 25)) / 1.8)); return c * (1 - w) + base(x, y) * w


if __name__ == "__main__":
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "."); out.mkdir(parents=True, exist_ok=True); t = time.time(); X = np.arange(-60, 61, 2.); st = library.own(); box = (-40., 40., -32., 32.)
    sc, m, _, first, knob, rounds = build.solve(height, box, [(np.c_[X, f(X)], 2.6)], build.OLD, st, library.slabs(), seed=22, rounds=8, small=st)
    parts = [("rock", V, F) for V, F in sc["rock"]] + [("stone", p["V"], p["F"]) for p in sc["loose"]] + [("earth", V, F) for V, F in sc["earth"] if len(F)]; forms.write_obj(out / "demo.obj", parts)
    print("faults at the start:", len(build.faults(first)), "| at the end:", build.faults(m) or "none", "| rounds", rounds, "| %.0f s" % (time.time() - t)); sys.exit(1 if build.faults(m) else 0)
