"""Bezpieczne uzupełnianie brakujących zwiastunów z TMDB, bez usuwania danych."""
import os
import re
import time
import requests
from django.core.management.base import BaseCommand, CommandError
from accounts.models import Film, FilmExtra

BASE = "https://api.themoviedb.org/3"
KEY_PATTERN = re.compile(r"^[A-Za-z0-9_-]{11}$")

class Command(BaseCommand):
    help = "Uzupełnia zwiastuny na podstawie TMDB. Nie usuwa filmów, seansów ani rezerwacji."

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Tylko podgląd zmian")
        parser.add_argument("--limit", type=int, default=0, help="Maksymalna liczba filmów do sprawdzenia")

    def handle(self, *args, **options):
        key = os.getenv("TMDB_API_KEY", "").strip()
        if not key:
            raise CommandError("Brak TMDB_API_KEY. Ustaw klucz API TMDB w terminalu i ponów polecenie.")
        session = requests.Session()
        def get(path, **params):
            response = session.get(BASE + path, params={"api_key": key, **params}, timeout=15)
            response.raise_for_status()
            return response.json()
        films = Film.objects.select_related("extra").order_by("id")
        if options["limit"] > 0:
            films = films[:options["limit"]]
        found = missing = skipped = 0
        for film in films:
            extra = getattr(film, "extra", None)
            if extra and KEY_PATTERN.fullmatch(extra.trailer_key or ""):
                skipped += 1
                continue
            try:
                tmdb_id = extra.tmdb_id if extra else None
                if not tmdb_id:
                    results = get("/search/movie", query=film.title, language="pl-PL").get("results", [])
                    # Dopasowanie ścisłe, aby nie przypisać zwiastuna innego filmu.
                    def norm(text):
                        return re.sub(r"[^\w]+", "", (text or "").casefold())
                    year = film.premiere_date.year if film.premiere_date else None
                    matches = [x for x in results if norm(x.get("title")) == norm(film.title) or norm(x.get("original_title")) == norm(film.title)]
                    matches = [x for x in matches if not year or not x.get("release_date") or abs(int(x["release_date"][:4]) - year) <= 1]
                    if len(matches) != 1:
                        self.stdout.write(f"Pominięto niejednoznaczny tytuł: {film.title}")
                        missing += 1
                        continue
                    tmdb_id = matches[0]["id"]
                videos = []
                for language in ("pl-PL", "en-US"):
                    videos.extend(get(f"/movie/{tmdb_id}/videos", language=language).get("results", []))
                candidates = [v for v in videos if v.get("site") == "YouTube" and KEY_PATTERN.fullmatch(v.get("key", "")) and v.get("type") in ("Trailer", "Teaser")]
                candidates.sort(key=lambda v: (v.get("type") != "Trailer", not v.get("official", False)))
                if not candidates:
                    missing += 1
                    self.stdout.write(f"Brak zwiastuna w TMDB: {film.title}")
                    continue
                trailer = candidates[0]["key"]
                self.stdout.write(f"{film.title}: {trailer}" + (" [podgląd]" if options["dry_run"] else ""))
                if not options["dry_run"]:
                    if extra is None:
                        extra = FilmExtra(film=film)
                    extra.tmdb_id = tmdb_id
                    extra.trailer_key = trailer
                    extra.save()
                found += 1
                time.sleep(0.08)
            except (requests.RequestException, ValueError, KeyError) as exc:
                missing += 1
                self.stderr.write(f"Błąd dla {film.title}: {exc}")
        self.stdout.write(self.style.SUCCESS(f"Zwiastuny znalezione: {found}; bez dostępnego zwiastuna: {missing}; już zapisane: {skipped}."))
        self.stdout.write("Uwaga: TMDB nie gwarantuje dostępności osadzania filmu w YouTube.")
