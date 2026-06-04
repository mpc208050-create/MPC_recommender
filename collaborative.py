import pandas as pd
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from pathlib import Path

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

        # lookup tables
        self.movie_id_to_title = dict(
            zip(self.movies["movieId"], self.movies["title"])
        )

        self.title_to_movie_id = dict(
            zip(self.movies["title"], self.movies["movieId"])
        )

        print(f"✓ Collaborative model loaded ({len(self.movie_ids)} movies)")

    #
    # FAST similarity (computed only when needed)
    #
    def _get_similarities(self, movie_id):

        if movie_id not in self.movie_ids:
            return None

        idx = self.movie_ids.index(movie_id)

        movie_vector = self.user_movie_matrix.iloc[idx].values.reshape(1, -1)

        sims = cosine_similarity(
            movie_vector,
            self.user_movie_matrix.values
        ).flatten()

        return sims

    # 
    # Recommendation
    # 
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
    Path.glob()
    
    results = collab.recommend("Toy Story (1995)", n=10)

    print("\nRecommendations:\n")

    for movie in results:
        print(f"- {movie['title']} ({movie['score']})")