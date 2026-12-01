import os
import requests
from django.core.cache import cache


def get_upcoming_movies():
    key = os.environ.get("TMDB_API_KEY", "")
    if not key:
        return []
    cached = cache.get("kinomania_upcoming")
    if cached is not None:
        return cached
    try:
        response = requests.get("https://api.themoviedb.org/3/movie/upcoming", params={"api_key": key, "language": "pl-PL", "region": "PL"}, timeout=5)
        response.raise_for_status()
        movies = [{"title": m.get("title", "Film"), "release_date": m.get("release_date", ""), "poster": "https://image.tmdb.org/t/p/w500" + m["poster_path"] if m.get("poster_path") else None, "backdrop": "https://image.tmdb.org/t/p/original" + m["backdrop_path"] if m.get("backdrop_path") else None, "rating": m.get("vote_average", 0)} for m in response.json().get("results", [])[:8]]
        cache.set("kinomania_upcoming", movies, 3600)
        return movies
    except (requests.RequestException, ValueError, KeyError):
        return []
