"""
MPC Movie Recommender — Build Script
=====================================
Patches known scipy bugs, then runs PyInstaller.

Usage:
    python build_exe.py

Or double-click build_exe.bat
"""

import os
import sys
import subprocess
import importlib


def patch_scipy():
    """
    Work around a scipy 1.17 bug in _distn_infrastructure.py:

        for obj in [s for s in dir() if s.startswith('_doc_')]:
            exec('del ' + obj)
        del obj    # NameError if the loop above ran zero iterations

    In a PyInstaller bundle the _doc_ names sometimes aren't present in
    dir(), so obj never gets assigned and this blows up at import time.
    We patch the installed scipy source before building to avoid it.
    """
    try:
        import scipy.stats._distn_infrastructure as mod
        filepath = mod.__file__
    except Exception:
        print("[WARN] Could not locate scipy.stats._distn_infrastructure — skipping patch")
        return

    if not filepath or not os.path.isfile(filepath):
        print(f"[WARN] File not found: {filepath} — skipping patch")
        return

    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # Check if the bug exists
    bug_pattern = "del obj\n"
    fix_pattern = "try:\n    del obj\nexcept NameError:\n    pass\n"

    if fix_pattern in content:
        print("[OK] scipy _distn_infrastructure already patched")
        return

    if bug_pattern not in content:
        print("[OK] scipy _distn_infrastructure does not have the del obj bug")
        return

    # target only the standalone 'del obj' that follows the exec() line,
    # not the other one inside _gcutils
    old = "    exec('del ' + obj)\ndel obj"
    new = "    exec('del ' + obj)\ntry:\n    del obj\nexcept NameError:\n    pass"

    if old in content:
        content = content.replace(old, new)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"[OK] Patched scipy bug in: {filepath}")
    else:
        # exact pattern didn't match — fall back to scanning line by line
        lines = content.split('\n')
        new_lines = []
        for i, line in enumerate(lines):
            if line.strip() == 'del obj' and (i == 0 or 'exec' in lines[i-1]):
                indent = line[:len(line) - len(line.lstrip())]
                new_lines.append(f"{indent}try:")
                new_lines.append(f"{indent}    del obj")
                new_lines.append(f"{indent}except NameError:")
                new_lines.append(f"{indent}    pass")
            else:
                new_lines.append(line)
        content = '\n'.join(new_lines)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(content)
        print(f"[OK] Patched scipy bug (fallback) in: {filepath}")


def build():
    os.chdir(os.path.dirname(os.path.abspath(__file__)))

    print("=" * 50)
    print("MPC Movie Recommender — Build")
    print("=" * 50)
    print()

    # Step 1: Patch scipy
    print("[1/2] Patching scipy...")
    patch_scipy()
    print()

    # Step 2: Run PyInstaller
    print("[2/2] Running PyInstaller...")
    print()
    spec_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), "MPC_MovieRecommender.spec")
    result = subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", spec_file])

    print()
    if result.returncode == 0:
        print("=" * 50)
        print("BUILD SUCCESSFUL")
        print()
        print("  Your app: dist/MPC_MovieRecommender/MPC_MovieRecommender.exe")
        print("=" * 50)
    else:
        print("BUILD FAILED — check errors above.")
        sys.exit(1)


if __name__ == "__main__":
    build()
