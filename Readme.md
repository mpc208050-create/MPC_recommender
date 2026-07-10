# MPC Movie Recommender

A hybrid movie recommendation engine with a proper desktop app on top of it. Give it a movie you like, and it'll find similar ones using a mix of content matching, community rating patterns, and quality scoring — all wrapped in a dark, cinematic UI.

This started as a Python script exploring recommender systems and grew into something you can actually double-click and use.

---

## What it does

- **Content-based recommendations** — matches on genre, tags, popularity, and rating quality
- **Collaborative filtering** — learns from how real MovieLens users rated things, so it catches similarity that genre tags alone would miss
- **Hybrid mode** — blends content similarity, collaborative signal, and a quality score into one ranked list
- **Fuzzy search** — typos and partial titles still work ("interstelar" finds *Interstellar*)
- **Multi-title input** — feed it a few movies you liked and it'll build a combined taste profile
- **Watch history & ratings** — rate what you've seen, and personalized picks improve over time
- **Dislike list** — tell it what to stop suggesting
- **IMDb links** — every recommendation links straight to its IMDb page

---

## Two ways to run this

You don't need to touch a terminal for either of these. Pick whichever fits:

| Option | What it is | Best for |
|---|---|---|
| `run_app.bat` | Runs the app using your local Python install | Development, or if you're fine having Python installed |
| `.exe` (built via `build_exe.bat`) | A standalone Windows executable | Sharing with someone who doesn't have Python, or just not wanting to deal with dependencies |

Both open the same app — a desktop window with the same UI. The only difference is what's running underneath.

---

## Option 1: Running with the `.bat` file

This is the simplest path if you already have Python installed.

1. **Install Python 3.8 or newer**, if you haven't already — [python.org](https://python.org). During install, make sure you check **"Add Python to PATH"**, or the script won't be able to find it.
2. **Double-click `run_app.bat`.**

That's it. On the first run, it'll install the required packages automatically (pandas, numpy, scikit-learn, rapidfuzz, flask, pywebview) — this only happens once, so the first launch is a bit slower than the rest. After that, it just opens the app.

A native desktop window should pop up. If `pywebview` fails to install or load for any reason, the script automatically falls back to opening the app in your default browser instead — either way, you're looking at the same app.

**If something goes wrong:** the console window stays open after the app closes, so you can read whatever error got printed before it closes on you.

### Running it manually instead

If you'd rather run things yourself instead of using the `.bat` file:

```bash
pip install -r Requirements.txt flask pywebview
python app.py
```

Add `--browser` if you want it to open in your browser instead of a native window:

```bash
python app.py --browser
```

---

## Option 2: Building and running the `.exe`

This packages the whole app — Python, dependencies, and all — into a single folder you can hand to someone else without them needing Python installed at all.

### Building it

1. **Double-click `build_exe.bat`.**
2. It checks for PyInstaller and installs it if it's missing, then runs the build. This takes a few minutes — it's bundling scikit-learn, numpy, and scipy, which aren't small.
3. Once it finishes, you'll find the executable at:

   ```
   dist/MPC_MovieRecommender/MPC_MovieRecommender.exe
   ```

### Running it

Just double-click `MPC_MovieRecommender.exe` inside that `dist` folder. No Python required, no pip installs — it's fully self-contained.

A few things worth knowing:

- The whole `dist/MPC_MovieRecommender/` folder needs to travel together. The `.exe` isn't standalone by itself — it depends on the other files sitting next to it in that folder.
- Your watch history and ratings are saved in a `data/` folder created **next to the .exe**, not inside the temp folder it unpacks to. So your history sticks around between runs and updates.
- First launch might take a couple of seconds longer than usual while it unpacks itself into memory — that's normal for PyInstaller apps.

### Building manually instead

```bash
pip install pyinstaller
python build_exe.py
```

`build_exe.py` also patches a known scipy bug that breaks PyInstaller builds (a `NameError` in `scipy.stats._distn_infrastructure` under certain conditions) before running PyInstaller itself — you don't need to do anything extra for that, it happens automatically as part of the build.

---

## Using the app

Once it's open, it's fairly self-explanatory:

1. **Search for a movie** — start typing and fuzzy search will find it even with a typo or two.
2. **Pick a mode** — *Content* is instant and based purely on genre/tags/quality. *Hybrid* also factors in collaborative filtering (what similar users liked), which tends to give better results but takes a touch longer.
3. **Optionally filter by genre** to keep results focused.
4. **Rate what you watch** — this feeds into your personalized recommendations over time.
5. **Dislike anything you don't want to see again** — it'll be excluded from every future recommendation.
6. Check the **Personalized tab** for picks built entirely from your history — if you haven't rated anything yet, it'll just show you the highest-rated, most popular movies as a starting point.

---

## Project structure

```
app.py                       — desktop app entry point (Flask + pywebview)
main.py                      — core recommendation engine
collaborative.py             — collaborative filtering logic
poster_fetcher.py            — fetches movie posters from IMDb
templates/index.html         — the UI
MPC_MovieRecommender.spec    — PyInstaller build config
run_app.bat                  — one-click launcher (Python required)
build_exe.bat                — one-click .exe builder
build_exe.py                 — build script (patches scipy, runs PyInstaller)
movie_masterdf.csv           — combined movie dataset
datasets/                    — raw MovieLens data
data_customization_process/  — notebook showing how the dataset was built
data/user_history.json       — your watch history & ratings (created on first use)
```

---

## How it works, roughly

`app.py` starts a small Flask server on `127.0.0.1:5199` — localhost only, nothing external-facing. The recommendation engine (`main.py` + `collaborative.py`) loads in the background while the window opens, so you're not staring at a blank screen waiting for pandas to finish loading a CSV. `pywebview` then opens a native window pointed at that local server; if `pywebview` isn't available, it just opens the same page in your browser instead. The UI talks to the Flask backend over a small REST API, and everything you rate or dislike gets written to `data/user_history.json`.

Under the hood, recommendations come from three signals blended together:

- **Content similarity** — TF-IDF over genres, tags, and quality/popularity flags, compared with cosine similarity
- **Quality score** — average rating weighted by vote count, so a movie with 10 five-star ratings doesn't outrank one with 10,000
- **Collaborative similarity** — built from the MovieLens user-rating matrix, so it can catch "people who liked this also liked that" patterns that content alone wouldn't

---

## Requirements

- Python 3.8+ (only needed if you're running via `.bat` or manually — not needed for the `.exe`)
- pandas, numpy, scikit-learn, rapidfuzz, flask
- pywebview (optional — the app falls back to your browser if it's missing)
- pyinstaller (only needed if you're building the `.exe` yourself)

---
## additional explanation
- **process of data customization** - the whole process of customization of datasets (/datasets) are inside
     the path /data_customization_process as a jupiter notebook openly explaining every step

## Author

Built by Denver as a hands-on exploration of recommender systems, from the original command-line engine through to a packaged desktop app.
