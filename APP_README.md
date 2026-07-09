# MPC Movie Recommender — Desktop Application

A cinematic desktop application wrapping the MPC recommendation engine.  
Runs as a native desktop window via **pywebview + Flask**.

---

## Quick Start (Python)

```
pip install pandas numpy scikit-learn rapidfuzz flask pywebview
python app.py
```

Or double-click **`run_app.bat`** on Windows (installs dependencies automatically on first run).

To open in your browser instead of a desktop window:

```
python app.py --browser
```

---

## Building a Standalone .exe

Double-click **`build_exe.bat`**, or run:

```
pip install pyinstaller
pyinstaller --noconfirm MPC_MovieRecommender.spec
```

The `.exe` will be at `dist/MPC_MovieRecommender/MPC_MovieRecommender.exe`.

The `.spec` file uses `collect_all('scipy')`, `collect_all('sklearn')`, and `collect_all('numpy')` to bundle all compiled Cython extensions that PyInstaller cannot detect by static analysis.

---

## Features

- **Fuzzy movie search** — handles typos and partial titles
- **Single or multi-movie input** — combine taste profiles
- **Fast / Hybrid mode toggle** — content-only (instant) or content + collaborative (better)
- **Genre filtering** — narrow results to a specific genre
- **Star ratings** — rate movies 1–5 stars
- **Dislike list** — permanently exclude movies from recommendations
- **Personalized tab** — recommendations from your watch history
- **IMDb links** — click to open any movie on IMDb
- **Cinematic dark theme** — gold accents, film-inspired design

---

## File Structure

```
app.py                       ← Desktop app entry point (new)
templates/index.html         ← Cinematic UI (new)
MPC_MovieRecommender.spec    ← PyInstaller build config (new)
run_app.bat                  ← Windows launcher (new)
build_exe.bat                ← .exe build script (new)

main.py                      ← Original engine (unchanged)
collaborative.py             ← Collaborative filtering (unchanged)
movie_masterdf.csv           ← Movie dataset (unchanged)
datasets/                    ← Raw MovieLens data (unchanged)
Requirements.txt             ← Original requirements (unchanged)
```

Your original `main.py` and `collaborative.py` are **not modified**.

---

## How It Works

1. `app.py` starts a Flask server on `127.0.0.1:5199` (localhost only)
2. The recommendation engine loads in a background thread
3. `pywebview` opens a native desktop window pointing to the Flask server
4. If pywebview is missing, it falls back to your default browser
5. The UI communicates with Flask via REST API
6. User history is saved to `data/user_history.json` next to the app

---

## Requirements

- Python 3.8+
- pandas, numpy, scikit-learn, rapidfuzz, flask
- pywebview (optional — falls back to browser)
- pyinstaller (only for building .exe)
