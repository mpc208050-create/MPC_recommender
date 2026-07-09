# -*- mode: python ; coding: utf-8 -*-
"""
PyInstaller .spec file for MPC Movie Recommender.

Build with:
    pyinstaller MPC_MovieRecommender.spec

The key to making scipy/sklearn work in a frozen .exe is:
  1. collect_all('scipy') — grabs every .pyd/.so Cython extension
  2. collect_all('sklearn') — same for scikit-learn
  3. collect_all('numpy') — numpy internals

Without these, PyInstaller misses compiled Cython modules like
scipy._cyutility, scipy.sparse._csparsetools, etc.
"""

import os
import sys

block_cipher = None

# Project root = directory containing this .spec file
PROJECT_DIR = os.path.dirname(os.path.abspath(SPEC))

# Collect ALL files from these packages (the fix for scipy._cyutility etc.)
from PyInstaller.utils.hooks import collect_all

scipy_datas, scipy_binaries, scipy_hiddens = collect_all('scipy')
sklearn_datas, sklearn_binaries, sklearn_hiddens = collect_all('sklearn')
numpy_datas, numpy_binaries, numpy_hiddens = collect_all('numpy')
rapidfuzz_datas, rapidfuzz_binaries, rapidfuzz_hiddens = collect_all('rapidfuzz')

all_datas = scipy_datas + sklearn_datas + numpy_datas + rapidfuzz_datas
all_binaries = scipy_binaries + sklearn_binaries + numpy_binaries + rapidfuzz_binaries
all_hiddens = scipy_hiddens + sklearn_hiddens + numpy_hiddens + rapidfuzz_hiddens

# Our project data files
project_datas = [
    (os.path.join(PROJECT_DIR, 'movie_masterdf.csv'), '.'),
    (os.path.join(PROJECT_DIR, 'main.py'), '.'),
    (os.path.join(PROJECT_DIR, 'collaborative.py'), '.'),
    (os.path.join(PROJECT_DIR, 'datasets'), 'datasets'),
    (os.path.join(PROJECT_DIR, 'templates'), 'templates'),
]

a = Analysis(
    [os.path.join(PROJECT_DIR, 'app.py')],
    pathex=[PROJECT_DIR],
    binaries=all_binaries,
    datas=project_datas + all_datas,
    hiddenimports=all_hiddens + [
        # Flask and dependencies
        'flask', 'jinja2', 'werkzeug', 'markupsafe', 'click', 'blinker', 'itsdangerous',
        # pywebview (optional — app handles ImportError gracefully)
        'webview',
        # rapidfuzz submodules
        'rapidfuzz.fuzz', 'rapidfuzz.process', 'rapidfuzz.utils', 'rapidfuzz.distance',
        # Threading driver
        'engineio.async_drivers.threading',
        # Standard library
        'json', 'csv', 'threading', 'webbrowser',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        # Only exclude packages we are 100% certain are never imported
        # by scipy, sklearn, or numpy at runtime.
        # DO NOT exclude unittest or doctest — numpy.testing needs unittest.TestCase
        # and scipy's import chain reaches it during startup.
        'pytest',
        'tkinter',
        'matplotlib',
        'IPython',
        'notebook',
        'jupyter',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='MPC_MovieRecommender',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,  # No console window — it's a GUI app
    disable_windowed_traceback=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='MPC_MovieRecommender',
)
