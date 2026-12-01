"""Uzupełnia metadane istniejących filmów na podstawie TMDb ID (bez usuwania repertuaru)."""
import os
import requests
from django.core.management.base import BaseCommand, CommandError
from accounts.models import FilmExtra, Gatunek, Aktor, Rezyser

class Command(BaseCommand):
    help = 'Uzupełnia gatunki, aktorów i reżyserów filmów powiązanych z TMDb.'
    def add_arguments(self, parser):
        parser.add_argument('--overwrite', action='store_true', help='Nadpisz istniejące powiązania')
    def handle(self, *args, **options):
        key = os.getenv('TMDB_API_KEY')
        if not key:
            raise CommandError('Brak TMDB_API_KEY. Ustaw klucz API TMDb w środowisku.')
        updated = 0
        for extra in FilmExtra.objects.filter(tmdb_id__isnull=False).select_related('film'):
            try:
                response = requests.get(f'https://api.themoviedb.org/3/movie/{extra.tmdb_id}', params={'api_key':key,'language':'pl-PL','append_to_response':'credits'}, timeout=12)
                response.raise_for_status()
                info = response.json()
            except (requests.RequestException, ValueError) as exc:
                self.stderr.write(f'Pominięto {extra.film.title}: {exc}')
                continue
            film = extra.film
            if options['overwrite'] or not film.gatunki.exists():
                genres = [Gatunek.objects.get_or_create(nazwa=g['name'][:100])[0] for g in info.get('genres',[]) if g.get('name')]
                if genres: film.gatunki.set(genres)
            if options['overwrite'] or not film.aktorzy.exists():
                actors=[]
                for person in info.get('credits',{}).get('cast',[])[:8]:
                    name=(person.get('name') or '').strip().split(' ',1)
                    if len(name)==2:
                        actor,_=Aktor.objects.get_or_create(imie=name[0][:100],nazwisko=name[1][:100]); actors.append(actor)
                if actors: film.aktorzy.set(actors)
            if options['overwrite'] or film.rezyser_id is None:
                director=next((p for p in info.get('credits',{}).get('crew',[]) if p.get('job')=='Director'),None)
                if director:
                    name=(director.get('name') or '').strip().split(' ',1)
                    if len(name)==2:
                        film.rezyser,_=Rezyser.objects.get_or_create(imie=name[0][:100],nazwisko=name[1][:100]); film.save(update_fields=['rezyser'])
            updated+=1
        self.stdout.write(self.style.SUCCESS(f'Przetworzono {updated} filmów.'))
