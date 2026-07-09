from pathlib import Path
import os
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from rapidfuzz import process
import numpy as np
import json
from collaborative import CollaborativeRecommender 

class MovieRecommender:

    def __init__(self, csv_file):
        self.BASE_DIR = os.path.dirname(os.path.abspath(__file__))
        
        # path for json history file
        self.user_history_file = os.path.join(
            self.BASE_DIR, "data", "user_history.json"
        )
        data_dir=os.path.join(self.BASE_DIR,"datasets")
        
        self.collab = CollaborativeRecommender(
        os.path.join(data_dir, "ratings.csv"),
        os.path.join(data_dir, "movies.csv")
        )
        #loading links for forward searching the results
        
        self.links = pd.read_csv(os.path.join(data_dir,"links.csv"))
        
        self.movieId_to_imdb=dict(zip(self.links["movieId"],self.links["imdbId"]))
        
        
        # Load and prepare dataset
        self.movies = pd.read_csv(csv_file)
        self.movies["content"] = self.movies.apply(self.build_content, axis=1)

        # Computing quality score: rating × log(vote_count), then normalizing
        self.movies["movie_score"] = (
            self.movies["avg_rating"] * np.log1p(self.movies["rating_count"])
        )
        self.movies["movie_score"] /= self.movies["movie_score"].max()

        # TF-IDF vectorization
        self.vectorizer = TfidfVectorizer(stop_words="english")
        self.tfidf_matrix = self.vectorizer.fit_transform(self.movies["content"])

        print(f"✓ Loaded {len(self.movies)} movies.")

    # 
    #  Content builder
    # 

    def build_content(self, row):
        genres     = str(row["genres"]).replace("|", " ")
        tags       = str(row["tags"])
        popularity = "popular"     if row["rating_count"] >= 100 else ""
        quality    = "high_rating" if row["avg_rating"]   >= 4   else ""
        return f"{genres} {tags} {popularity} {quality}"
    #
    #  making the link to imdb
    #
    
    def get_imdb_link(self,movie_id):
        imdb_id=self.movieId_to_imdb.get(movie_id)
        
        if pd.isna(imdb_id) or imdb_id is None:
            return None
        imdb_id=str(int(imdb_id)).zfill(7)
        return f"https://www.imdb.com/title/tt{imdb_id}"
    
    
    #
    #  Core recommendation engine
    # 

    def recommend(self, title, n=5, genre_filter=None):
        """
        Recommend movies similar to a given title.

        NEW: genre_filter — optional string (e.g. "Sci-Fi") to narrow results.
        NEW: disliked movies are fully excluded from results.
        FIX: loop variable renamed (idx → i) to stop shadowing the outer idx.
        """
        movie_idx = self.find_movie(title)
        if movie_idx is None:
            return []

        movie_vector = self.tfidf_matrix[movie_idx]
        sim_scores   = cosine_similarity(movie_vector, self.tfidf_matrix).flatten()

        # 70% content similarity + 30% quality score
        scored = []
        for i, sim in enumerate(sim_scores):
            if i == movie_idx:
                continue  # skip the movie itself
            quality = self.movies.iloc[i]["movie_score"]
            score   = 0.7 * sim + 0.3 * quality
            scored.append((i, score))

        if genre_filter:
            scored = [
                (i, s) for i, s in scored
                if genre_filter.lower() in str(self.movies.iloc[i]["genres"]).lower()
            ]

        # Excluding disliked movies
        disliked = self.load_history().get("disliked", [])
        scored = [
            (i, s) for i, s in scored
            if self.movies.iloc[i]["title"] not in disliked
        ]

        # Sort, take wider pool, then apply diversity
        scored.sort(key=lambda x: x[1], reverse=True)
        diverse = self._apply_diversity(scored[:n * 5], n)

        return self._build_output(diverse)

    def get_collaborative_score(self, title, candidate_title):
        """
        Returns collaborative similarity between two movies.

        FIX: previously called self.collab.recommend(title, n=200), which
        recomputes and re-sorts a full similarity pass over ALL movies —
        and this function was being called once per candidate inside
        hybrid_recommend's loop, so a single hybrid_recommend() call was
        redoing that full expensive pass thousands of times.
        Now uses a direct pairwise lookup that reuses a cached similarity
        vector, so it's a single fast lookup instead of a full re-rank.
        """
        return self.collab.get_similarity_score(title, candidate_title)
    
    def hybrid_recommend(self, title, n=10, genre_filter=None):

        movie_idx = self.find_movie(title)
        if movie_idx is None:
            return []

        movie_vector = self.tfidf_matrix[movie_idx]
        sim_scores = cosine_similarity(movie_vector, self.tfidf_matrix).flatten()

        scored = []

        for i, content_sim in enumerate(sim_scores):

            if i == movie_idx:
                continue

            movie = self.movies.iloc[i]

            # 1. content signal
            content_score = content_sim

            # 2. quality signal
            quality_score = movie["movie_score"]

            # 3. collaborative signal
            collab_score = self.get_collaborative_score(
                title,
                movie["title"]
            )

            # FINAL HYBRID SCORE
            final_score = (
                0.55 * content_score +
                0.25 * quality_score +
                0.20 * collab_score
            )

            scored.append((i, final_score))

        # optional filter
        if genre_filter:
            scored = [
                (i, s) for i, s in scored
                if genre_filter.lower() in str(self.movies.iloc[i]["genres"]).lower()
            ]

        scored.sort(key=lambda x: x[1], reverse=True)

        diverse = self._apply_diversity(scored[:n * 5], n)

        return self._build_output(diverse)
    
    def recommend_from_titles(self, titles, n=5):
        """
        Recommend by averaging multiple movie taste vectors together.
        Great for: "I liked Inception AND Interstellar AND Dune — what's next?"
        """
        valid_vectors  = []
        found_titles   = []

        for title in titles:
            idx = self.find_movie(title)
            if idx is not None:
                valid_vectors.append(self.tfidf_matrix[idx].toarray())
                found_titles.append(self.movies.iloc[idx]["title"])

        if not valid_vectors:
            return []

        # Fuse all vectors into one combined taste profile
        combined    = np.mean(np.vstack(valid_vectors), axis=0).reshape(1, -1)
        sim_scores  = cosine_similarity(combined, self.tfidf_matrix).flatten()

        input_indices = {self.find_movie(t) for t in titles if self.find_movie(t) is not None}
        disliked      = self.load_history().get("disliked", [])

        scored = []
        for i, sim in enumerate(sim_scores):
            if i in input_indices:
                continue
            if self.movies.iloc[i]["title"] in disliked:
                continue
            quality = self.movies.iloc[i]["movie_score"]
            score   = 0.7 * sim + 0.3 * quality
            scored.append((i, score))

        scored.sort(key=lambda x: x[1], reverse=True)
        diverse = self._apply_diversity(scored[:n * 5], n)

        result = self._build_output(diverse)
        for item in result:
            item["reason"] = f"Based on: {', '.join(found_titles[:3])}"
        return result

    def recommend_from_history(self, n=10):
        """
        Personalized recommendations based on watch history + ratings.

        FIX:  was missing `return final` at the end — now fixed.
        ---  user ratings (1-5) are used to weight source movies.
        ---  cold start fallback when no history exists.
        ---  explains why each movie was recommended.
        """
        history  = self.load_history()
        watched  = history.get("watched", {})
        disliked = history.get("disliked", [])

        # Cold start — no history yet
        if not watched:
            return self._cold_start_recommendations(n)

        aggregated = {}

        for movie, user_rating in watched.items():
            # Weight by user rating (1–5 → 0.2–1.0)
            weight  = (user_rating / 5.0) if isinstance(user_rating, (int, float)) else 0.6
            results = self.recommend(movie, n=15)

            if not results:
                continue

            for item in results:
                t = item["title"]
                if t in watched or t in disliked:
                    continue

                if t not in aggregated:
                    aggregated[t] = {
                        "score":      0.0,
                        "avg_rating": item["avg_rating"],
                        "votes":      item["votes"],
                        "genres":     item["genres"],
                        "sources":    []
                    }

                aggregated[t]["score"] += item["score"] * weight
                aggregated[t]["sources"].append(movie)

        if not aggregated:
            return self._cold_start_recommendations(n)

        sorted_movies = sorted(
            aggregated.items(),
            key=lambda x: x[1]["score"],
            reverse=True
        )

        final = []
        for title, data in sorted_movies[:n]:
            # Unique sources, capped at 3 for readability
            sources = list(dict.fromkeys(data["sources"]))[:3]
            final.append({
                "title":      title,
                "score":      round(data["score"], 3),
                "avg_rating": data["avg_rating"],
                "votes":      data["votes"],
                "genres":     data["genres"],
                "reason":     f"Because you watched: {', '.join(sources)}"
            })

        return final

    # 
    #  Helpers
    # 

    def _apply_diversity(self, scored_movies, target_n):
        """
        Greedy MMR-style diversity selection.
        Penalizes genres that are already well-represented so you
        don't get 6 Sci-Fi movies in a row.
        """
        genre_count = {}
        selected    = []
        remaining   = list(scored_movies)

        while len(selected) < target_n and remaining:
            best_score = -1
            best_pos   = 0

            for j, (movie_i, base_score) in enumerate(remaining):
                genres    = str(self.movies.iloc[movie_i]["genres"]).split("|")
                max_count = max((genre_count.get(g, 0) for g in genres), default=0)
                penalty   = 1.0 / (1.0 + max_count * 0.4)
                adjusted  = base_score * penalty

                if adjusted > best_score:
                    best_score = adjusted
                    best_pos   = j

            chosen_i, _ = remaining.pop(best_pos)
            selected.append((chosen_i, best_score))

            for g in str(self.movies.iloc[chosen_i]["genres"]).split("|"):
                genre_count[g] = genre_count.get(g, 0) + 1

        return selected

    def _build_output(self, scored_movies, reason=None):
        """Convert (index, score) pairs into clean result dicts."""
        result = []
        for movie_i, score in scored_movies:
            movie = self.movies.iloc[movie_i]
            result.append({
                "title":      movie["title"],
                "score":      round(float(score), 3),
                "avg_rating": round(float(movie["avg_rating"]), 2),
                "votes":      int(movie["rating_count"]),
                "genres":     str(movie["genres"]),
                "reason":     reason,
                "imdb": self.get_imdb_link(movie["movieId"])
            })
        return result

    def _cold_start_recommendations(self, n=10):
        """
        Fallback for users with no history.
        Returns the highest-scoring movies (quality x popularity).
        """
        top = self.movies.nlargest(n, "movie_score")
        result = []
        for _, movie in top.iterrows():
            result.append({
                "title":      movie["title"],
                "score":      round(float(movie["movie_score"]), 3),
                "avg_rating": round(float(movie["avg_rating"]), 2),
                "votes":      int(movie["rating_count"]),
                "genres":     str(movie["genres"]),
                "reason":     "🌟 Highly rated & popular pick"
            })
        return result

    # 
    #  Fuzzy movie finder
    #

    def find_movie(self, title):
        match = process.extractOne(title, self.movies["title"])
        if match is None:
            return None
        _, score, idx = match
        return idx if score >= 60 else None

    # 
    #  History management
    # 

    def load_history(self):
        """
        Load user history from JSON.
        Handles backward compatibility: old format used a list for watched,
        new format uses a dict {title: rating}.
        """
        try:
            with open(self.user_history_file, "r") as f:
                data = json.load(f)
            # Backward compatibility with old list-based watched format
            if isinstance(data.get("watched"), list):
                data["watched"] = {m: 3 for m in data["watched"]}
            return data
        except FileNotFoundError:
            return {"watched": {}, "disliked": []}

    def save_history(self, history):
        """
        makedirs ensures the data/ folder exists before saving.
        Previously would crash if data/ didn't exist yet.(if happend then you
        have touched files in directories)
        """
        os.makedirs(os.path.dirname(self.user_history_file), exist_ok=True)
        with open(self.user_history_file, "w") as f:
            json.dump(history, f, indent=4)

    def add_to_history(self, movie_title, user_rating=None):
        """
        Now stores a 1-5 rating alongside each watched movie.
        Old version just stored the title with no rating.
        """
        history = self.load_history()
        if "watched" not in history:
            history["watched"] = {}

        # FIX: int(user_rating) used to crash with an uncaught ValueError
        # if user_rating was non-numeric (e.g. "abc"). Now falls back to
        # the default rating of 3 for any invalid input instead of crashing.
        try:
            rating = max(1, min(5, int(float(user_rating)))) if user_rating else 3
        except (TypeError, ValueError):
            rating = 3

        history["watched"][movie_title] = rating
        self.save_history(history)
        print(f"  ✓ '{movie_title}' saved — rated {rating}/5")

    def dislike_movie(self, movie_title):
        """Mark a movie as disliked so it never appears in results."""
        history = self.load_history()
        if "disliked" not in history:
            history["disliked"] = []

        if movie_title not in history["disliked"]:
            history["disliked"].append(movie_title)
            self.save_history(history)
            print(f"  ✓ '{movie_title}' added to disliked list.")
        else:
            print(f"  '{movie_title}' is already disliked.")

    def show_history(self):
        """ Displaying watch history with star ratings and disliked movies."""
        history  = self.load_history()
        watched  = history.get("watched",  {})
        disliked = history.get("disliked", [])

        if watched:
            print("\n  📽️  Watch History:") #used emojies for better presents
            for title, rating in watched.items():
                stars = "⭐" * rating #also emojies here😂
                print(f"     {title} — {stars} ({rating}/5)")
        else:
            print("\n  No watch history yet.")

        if disliked:
            print("\n  👎 Disliked Movies:")# and here😊
            for title in disliked:
                print(f"     {title}")

# if you are reading this ... gotta tell you, you got a lotta nerves, it's boring right?

# 
#  Pretty printer with emojeis
#

def print_recommendations(results, header="Recommendations"):
    print(f"\n  🎬  {header}")
    print("  " + "─" * 56)
    if not results:
        print("  No recommendations found.")
        return
    for item in results:
        print(f"  📌 {item['title']}")
        print(f"     Score: {item['score']}  |  ⭐ {item['avg_rating']}  |  {item['votes']:,} votes")
        print(f"     Genres: {item['genres']}")
        if item.get("reason"):
            print(f"     💡 {item['reason']}")
        print(f"IMDB: {item['imdb']}")
        print()


# 
#  Main menu
# 
# 😒
MENU = """
  ╔══════════════════════════════════╗
  ║     🎬  Movie Recommender        ║
  ╠══════════════════════════════════╣
  ║  1.  Recommend by title          ║
  ║  2.  Recommend (multi-title)     ║
  ║  3.  Personalized (history)      ║
  ║  4.  Add to watch history        ║
  ║  5.  Dislike a movie             ║
  ║  6.  View my history             ║
  ║  7.  Exit                        ║
  ╚══════════════════════════════════╝"""


def main():
    BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
    csv_path  = os.path.join(BASE_DIR, "movie_masterdf.csv")
    recommender = MovieRecommender(csv_path)

    print(MENU)

    while True:
        print()
        choice = input("  Option (1-7): ").strip()

        if choice == "1":
            title  = input("  Movie title: ").strip()
            genre  = input("  Genre filter (blank = none): ").strip() or None
            results = recommender.recommend(title, n=6, genre_filter=genre)
            print_recommendations(results)
            if results:
                if input("  Add to watch history? (y/n): ").strip().lower() == "y":
                    rating = input("  Your rating (1-5): ").strip()
                    recommender.add_to_history(title, rating)

        elif choice == "2":
            raw    = input("  Titles (comma-separated): ")
            titles = [t.strip() for t in raw.split(",") if t.strip()]
            results = recommender.recommend_from_titles(titles, n=6)
            print_recommendations(results, "Multi-Title Recommendations")

        elif choice == "3":
            results = recommender.recommend_from_history(n=8)
            print_recommendations(results, "Personalized For You")

        elif choice == "4":
            title  = input("  Movie title: ").strip()
            rating = input("  Your rating (1-5): ").strip()
            recommender.add_to_history(title, rating)

        elif choice == "5":
            title = input("  Movie to dislike: ").strip()
            recommender.dislike_movie(title)

        elif choice == "6":
            recommender.show_history()

        elif choice == "7":
            print("\n  Goodbye! 🎬\n")
            break

        else:
            print("  Invalid option. Choose 1-7.")


if __name__ == "__main__":
    main()