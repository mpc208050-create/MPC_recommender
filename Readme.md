

# Movie Recommendation System

A hybrid movie recommendation system built in Python using content-based filtering, collaborative filtering, and user preference tracking.

This project started as a simple movie recommender and gradually evolved into a more complete recommendation engine that combines multiple recommendation strategies and personalized user history.

---

## Features

- Content-based recommendations using:
  - Genres
  - User-generated tags
  - Movie popularity
  - Average ratings

- Collaborative filtering using MovieLens user ratings

- Hybrid recommendation system that combines:
  - Content similarity
  - Community behavior
  - Movie quality metrics

- Fuzzy title matching
  - Handles spelling mistakes and partial titles

- Personalized recommendations
  - Stores watch history
  - Stores user ratings
  - Excludes disliked movies

- Multi-movie recommendations
  - Example:
    - Interstellar
    - The Matrix
    - Inception

  Generates recommendations based on the combined taste profile.

- IMDb integration
  - Generates direct IMDb links for recommended movies

---

## Dataset

Built using the MovieLens dataset.

Data sources include:

- Movies
- User ratings
- Tags
- IMDb links

The project combines these sources into a unified movie dataset used by the recommendation engine.
.
The method of combining these data sets is mentioned in the data_customization_process folder + the code

---

## Recommendation Methods

### Content-Based Filtering

Uses TF-IDF vectorization on:

- Genres
- Tags
- Popularity indicators
- Quality indicators

Similarity is calculated using cosine similarity.

### Collaborative Filtering

Uses real user rating behavior.

Movies liked by similar users become candidates for recommendation.

### Hybrid System

Final recommendations are produced by combining:

- Content similarity
- Collaborative similarity
- Movie quality score

This approach generally performs better than using a single recommendation technique.

---

## Project Goals

The goal was not only to recommend movies.

The main objectives were:

- Learn recommender system fundamentals
- Work with real-world datasets
- Practice feature engineering
- Implement collaborative filtering
- Build a maintainable Python project
- Create a portfolio project suitable for internships and graduate-school applications

---

## Technologies Used

- Python
- Pandas
- NumPy
- Scikit-Learn
- RapidFuzz

---

## Running the Project

Install dependencies:

```bash
pip install -r requirements.txt
```

Run:

```bash
python main.py
```

---

## Future Improvements

Potential future additions:

- Web interface
- User accounts
- Recommendation explanations
- Poster artwork support
- Streaming service links
- FastAPI backend
- Deployment as a web application

---

## Author

Built by Denver as a practical exploration of recommendation systems and machine learning concepts.
