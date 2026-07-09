"""
MPC Movie Recommender - Desktop Application
============================================
Wraps the existing recommendation engine in a cinematic desktop GUI.

Usage:
    python app.py           # runs with pywebview desktop window
    python app.py --browser # runs in your default browser instead

The app works both as a Python script and as a frozen PyInstaller .exe.
"""

import os
import sys
import json
import threading
import webbrowser
import traceback
import time

# ---------------------------------------------------------------------------
# PATH RESOLUTION
# ---------------------------------------------------------------------------
# When running as a PyInstaller .exe, data files are extracted to a temp dir
# at sys._MEIPASS. When running as a script, everything is next to this file.
#
# DATA_DIR  = where CSV files, datasets/, templates/ live  (read-only)
# WRITE_DIR = where user_history.json is saved               (read-write)
#
# For .exe: DATA_DIR = sys._MEIPASS, WRITE_DIR = folder containing the .exe
# For script: DATA_DIR = WRITE_DIR = folder containing app.py
# ---------------------------------------------------------------------------

FROZEN = getattr(sys, "frozen", False)

if FROZEN:
    DATA_DIR  = sys._MEIPASS
    WRITE_DIR = os.path.dirname(sys.executable)
else:
    DATA_DIR  = os.path.dirname(os.path.abspath(__file__))
    WRITE_DIR = DATA_DIR

# ---------------------------------------------------------------------------
# Make sure our project modules (main.py, collaborative.py) can be imported
# ---------------------------------------------------------------------------
sys.path.insert(0, DATA_DIR)

# ---------------------------------------------------------------------------
# PATCH: Override the BASE_DIR that main.py computes from __file__
# ---------------------------------------------------------------------------
# main.py does: self.BASE_DIR = os.path.dirname(os.path.abspath(__file__))
# When running as .exe, __file__ for main.py points inside the temp dir,
# which is actually correct for reading CSVs. But user_history needs to be
# writable, so we patch that path after construction.
# ---------------------------------------------------------------------------

from flask import Flask, request, jsonify, send_from_directory
from main import MovieRecommender

# ---------------------------------------------------------------------------
# FLASK APP
# ---------------------------------------------------------------------------
app = Flask(
    __name__,
    template_folder=os.path.join(DATA_DIR, "templates"),
    static_folder=os.path.join(DATA_DIR, "static"),
)

# Serve index.html ourselves so we don't depend on Jinja2 template rendering
INDEX_HTML_PATH = os.path.join(DATA_DIR, "templates", "index.html")

# ---------------------------------------------------------------------------
# ENGINE STATE
# ---------------------------------------------------------------------------
recommender = None
engine_ready = threading.Event()
engine_error = ""


def load_engine():
    """Load the recommendation engine in a background thread."""
    global recommender, engine_error
    try:
        csv_path = os.path.join(DATA_DIR, "movie_masterdf.csv")
        rec = MovieRecommender(csv_path)
        # Patch the history file to write next to the .exe (not in temp dir)
        rec.user_history_file = os.path.join(WRITE_DIR, "data", "user_history.json")
        recommender = rec
        print(f"[OK] Engine loaded: {len(rec.movies)} movies")
    except Exception as e:
        engine_error = f"{e}\n{traceback.format_exc()}"
        print(f"[ERROR] Engine failed: {e}")
        traceback.print_exc()
    finally:
        engine_ready.set()


# Start loading immediately
threading.Thread(target=load_engine, daemon=True).start()


def get_engine():
    """Wait for engine to be ready, then return it or raise."""
    engine_ready.wait(timeout=120)
    if recommender is None:
        raise RuntimeError(engine_error or "Engine failed to load")
    return recommender


# ---------------------------------------------------------------------------
# ROUTES
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    """Serve the HTML file directly (no Jinja dependency needed in .exe)."""
    with open(INDEX_HTML_PATH, "r", encoding="utf-8") as f:
        return f.read()


@app.route("/api/status")
def api_status():
    if engine_ready.is_set():
        if recommender is not None:
            return jsonify({"ready": True, "movies": len(recommender.movies)})
        return jsonify({"ready": False, "error": engine_error}), 500
    return jsonify({"ready": False})


@app.route("/api/search")
def api_search():
    q = request.args.get("q", "").strip()
    if not q or len(q) < 2:
        return jsonify([])
    eng = get_engine()
    from rapidfuzz import process as rfp
    matches = rfp.extract(q, eng.movies["title"], limit=8, score_cutoff=45)
    results = []
    for title, score, idx in matches:
        row = eng.movies.iloc[idx]
        results.append({
            "title":      row["title"],
            "genres":     str(row["genres"]),
            "avg_rating": round(float(row["avg_rating"]), 2),
            "votes":      int(row["rating_count"]),
        })
    return jsonify(results)


@app.route("/api/recommend", methods=["POST"])
def api_recommend():
    data = request.get_json(force=True)
    titles       = data.get("titles", [])
    mode         = data.get("mode", "content")
    genre_filter = data.get("genre_filter") or None
    n            = min(int(data.get("n", 8)), 30)
    eng = get_engine()

    if not titles:
        return jsonify({"error": "No titles provided"}), 400

    try:
        if len(titles) == 1:
            t = titles[0]
            if mode == "hybrid":
                results = eng.hybrid_recommend(t, n=n, genre_filter=genre_filter)
            else:
                results = eng.recommend(t, n=n, genre_filter=genre_filter)
        else:
            results = eng.recommend_from_titles(titles, n=n)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

    return jsonify({"results": results})


@app.route("/api/personalized")
def api_personalized():
    eng = get_engine()
    n = min(int(request.args.get("n", 10)), 30)
    try:
        results = eng.recommend_from_history(n=n)
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    return jsonify({"results": results})


@app.route("/api/history")
def api_history():
    return jsonify(get_engine().load_history())


@app.route("/api/history/add", methods=["POST"])
def api_history_add():
    data  = request.get_json(force=True)
    title = data.get("title", "").strip()
    rating = data.get("rating", 3)
    if not title:
        return jsonify({"error": "No title"}), 400
    get_engine().add_to_history(title, rating)
    return jsonify({"ok": True})


@app.route("/api/history/dislike", methods=["POST"])
def api_history_dislike():
    data  = request.get_json(force=True)
    title = data.get("title", "").strip()
    if not title:
        return jsonify({"error": "No title"}), 400
    get_engine().dislike_movie(title)
    return jsonify({"ok": True})


@app.route("/api/history/remove", methods=["POST"])
def api_history_remove():
    data      = request.get_json(force=True)
    title     = data.get("title", "").strip()
    list_type = data.get("list", "watched")
    if not title:
        return jsonify({"error": "No title"}), 400
    eng     = get_engine()
    history = eng.load_history()
    if list_type == "watched" and title in history.get("watched", {}):
        del history["watched"][title]
    elif list_type == "disliked" and title in history.get("disliked", []):
        history["disliked"].remove(title)
    eng.save_history(history)
    return jsonify({"ok": True})


@app.route("/api/genres")
def api_genres():
    eng = get_engine()
    genre_set = set()
    for g in eng.movies["genres"].dropna():
        for part in str(g).split("|"):
            part = part.strip()
            if part and part != "(no genres listed)":
                genre_set.add(part)
    return jsonify(sorted(genre_set))


@app.route("/api/open_imdb", methods=["POST"])
def api_open_imdb():
    data = request.get_json(force=True)
    url  = data.get("url", "")
    if url and url.startswith("https://www.imdb.com/"):
        webbrowser.open(url)
        return jsonify({"ok": True})
    return jsonify({"error": "Invalid URL"}), 400


# ---------------------------------------------------------------------------
# LAUNCH
# ---------------------------------------------------------------------------
PORT = 5199


def run_flask():
    import logging
    logging.getLogger("werkzeug").setLevel(logging.WARNING)
    app.run(host="127.0.0.1", port=PORT, debug=False, use_reloader=False)


def main():
    use_browser = "--browser" in sys.argv

    # Start Flask server
    flask_thread = threading.Thread(target=run_flask, daemon=True)
    flask_thread.start()

    # Give Flask a moment to bind the port
    time.sleep(0.8)
    url = f"http://127.0.0.1:{PORT}"

    if use_browser:
        print(f"\n  Opening in browser: {url}")
        print("  Press Ctrl+C to stop.\n")
        webbrowser.open(url)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n  Shutting down.")
        return

    # Try pywebview for native desktop window
    try:
        import webview
        webview.create_window(
            "MPC Movie Recommender",
            url,
            width=1200,
            height=820,
            min_size=(900, 600),
            resizable=True,
            text_select=True,
        )
        webview.start()
    except ImportError:
        print("\n  pywebview not installed - opening in browser instead.")
        print(f"  Install it with: pip install pywebview")
        print(f"\n  App running at: {url}")
        print("  Press Ctrl+C to stop.\n")
        webbrowser.open(url)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n  Shutting down.")
    except Exception as e:
        print(f"\n  pywebview failed ({e}) - opening in browser.")
        webbrowser.open(url)
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n  Shutting down.")


if __name__ == "__main__":
    main()
