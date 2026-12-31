"""Rebuild the native part from forms.c. Needs: pip install ziglang (ask the user before installing)."""
import pathlib, subprocess, sys
here = pathlib.Path(__file__).parent / "native"
targets = {"forms.dll": "x86_64-windows-gnu", "libforms.so": "x86_64-linux-gnu"}
for name, target in targets.items():
    cmd = [sys.executable, "-m", "ziglang", "cc", "-target", target, "-O3", "-ffast-math", "-shared", "-s", "-o", str(here / name), str(here / "forms.c")]
    if "linux" in target:
        cmd += ["-fPIC", "-lm"]
    subprocess.run(cmd, check=True)
    print("built", name)
