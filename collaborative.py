import pandas as pd
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from pathlib import Path
from poster_fetcher import get_poster

class CollaborativeRecommender:

    def __init__(self, ratings_file, movies_file):

        print("Loading collaborative model...")

        self.ratings = pd.read_csv(ratings_file)
        self.movies = pd.read_csv(movies_file)

        # Movie-User matrix
        self.user_movie_matrix = self.ratings.pivot_table(
            index="movieId",
            columns="userId",
            values="rating"
        ).fillna(0)

        # store index mapping once
        self.movie_ids = self.user_movie_matrix.index.tolist()

        # movie_id -> row position, so we're not doing list.index() scans everywhere
        self.movie_id_to_pos = {mid: pos for pos, mid in enumerate(self.movie_ids)}

        # per-movie similarity vectors, computed lazily on first request
        self._sim_cache = {}

        # lookup tables
        self.movie_id_to_title = dict(
            zip(self.movies["movieId"], self.movies["title"])
        )

        self.title_to_movie_id = dict(
            zip(self.movies["title"], self.movies["movieId"])
        )

        print(f"✓ Collaborative model loaded ({len(self.movie_ids)} movies)")

    def _get_similarities(self, movie_id):
        # cache hit avoids recomputing cosine similarity against the whole matrix
        if movie_id in self._sim_cache:
            return self._sim_cache[movie_id]

        idx = self.movie_id_to_pos.get(movie_id)
        if idx is None:
            return None

        movie_vector = self.user_movie_matrix.iloc[idx].values.reshape(1, -1)

        sims = cosine_similarity(
            movie_vector,
            self.user_movie_matrix.values
        ).flatten()

        self._sim_cache[movie_id] = sims
        return sims

    def get_similarity_score(self, title, candidate_title):
        """
        Single-pair lookup for hybrid scoring, so we don't have to run the
        full recommend() pipeline (rank + sort + slice) per candidate movie.
        Reuses the cached similarity vector from _get_similarities.
        """
        movie_id = self.title_to_movie_id.get(title)
        candidate_id = self.title_to_movie_id.get(candidate_title)

        if movie_id is None or candidate_id is None:
            return 0.0

        sims = self._get_similarities(movie_id)
        if sims is None:
            return 0.0

        candidate_pos = self.movie_id_to_pos.get(candidate_id)
        if candidate_pos is None:
            return 0.0

        return round(float(sims[candidate_pos]), 3)

    def recommend(self, title, n=10):

        movie_id = self.title_to_movie_id.get(title)

        if movie_id is None:
            return []

        sims = self._get_similarities(movie_id)

        if sims is None:
            return []

        scored = list(enumerate(sims))

        scored = sorted(scored, key=lambda x: x[1], reverse=True)

        results = []

        for idx, score in scored[1:n+1]:

            similar_movie_id = self.movie_ids[idx]

            results.append({
                "title": self.movie_id_to_title.get(similar_movie_id, "Unknown"),
                "score": round(float(score), 3)
            })
        
        return results


if __name__ == "__main__":

    collab = CollaborativeRecommender(
        (Path.cwd() / "ratings.csv"),
        (Path.cwd() / "movies.csv")
    )
    results = collab.recommend("Toy Story (1995)", n=10)

    print("\nRecommendations:\n")

    for movie in results:
        print(f"- {movie['title']} ({movie['score']})")
