import os
import requests
from datetime import date
from django.core.management.base import BaseCommand, CommandError
from accounts.models import Film, FilmExtra

BASE='https://api.themoviedb.org/3'
class Command(BaseCommand):
    help='Importuje aktualny repertuar kinowy z TMDB dla Polski (wymaga TMDB_API_KEY).'
    def add_arguments(self,parser):
        parser.add_argument('--pages',type=int,default=2)
        parser.add_argument('--replace',action='store_true',help='Usuń stare filmy oraz powiązane seanse, rezerwacje i recenzje; wykonaj kopię SQLite')
        parser.add_argument('--confirm-delete',action='store_true',help='Potwierdź świadome usunięcie powiązanych danych')
    def handle(self,*args,**options):
        key=os.getenv('TMDB_API_KEY')
        if not key: raise CommandError('Ustaw zmienną środowiskową TMDB_API_KEY')
        if options['replace'] and not options['confirm_delete']:
            raise CommandError('Aby usunąć stare filmy, użyj --replace --confirm-delete. Operacja usuwa też ich seanse, rezerwacje i recenzje!')
        if options['replace']:
            import sqlite3
            from datetime import datetime
            from django.conf import settings
            from django.db import transaction
            from pathlib import Path
            db=Path(settings.DATABASES['default']['NAME'])
            if not db.is_file(): raise CommandError('Nie znaleziono pliku SQLite; przerwano usuwanie.')
            backup=db.with_name('db_backup_before_tmdb_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'.sqlite3')
            with sqlite3.connect(str(db)) as src, sqlite3.connect(str(backup)) as dst: src.backup(dst)
            self.stdout.write('Kopia bazy: '+str(backup))
        session=requests.Session()
        def get(path,**params):
            response=session.get(BASE+path,params={'api_key':key,'language':'pl-PL',**params},timeout=12)
            response.raise_for_status()
            return response.json()
        # Pobierz listę przed usunięciem czegokolwiek: awaria API nie opróżni bazy.
        results_all=[]
        for page in range(1,min(5,max(1,options['pages']))+1):
            try: results_all.extend(get('/movie/now_playing',page=page,region='PL').get('results',[]))
            except requests.RequestException as exc: raise CommandError('Błąd TMDB: '+str(exc)) from exc
        if not results_all: raise CommandError('TMDB nie zwrócił filmów. Baza nie została zmieniona.')
        details_all=[]
        for item in results_all:
            try: details_all.append((item,get('/movie/'+str(item['id']),append_to_response='videos,credits')))
            except (requests.RequestException,KeyError,ValueError) as exc: self.stderr.write('Pominięto: '+str(exc))
        allowed = {'US','GB','IE','FR','DE','IT','ES','PL','SE','NO','DK','FI','NL','BE','AT','CH','CZ','SK','HU','RO','GR','PT','UA','IS','LU','HR','SI','EE','LV','LT','BG','RS','BA','ME','MK','AL','MT','CY'}
        details_all = [(item, details) for item, details in details_all if any(c.get('iso_3166_1') in allowed for c in details.get('production_countries', []))]
        if not details_all: raise CommandError('Brak filmów z USA lub Europy; baza nie została zmieniona.')
        if options['replace']:
            from django.db import transaction
            with transaction.atomic(): Film.objects.all().delete()
        count=0
        for item, details in details_all:
            try:
                release=details.get('release_date') or '2000-01-01'
                release=date.fromisoformat(release)
                title=details.get('title') or item.get('title') or 'Bez tytułu'
                extra=FilmExtra.objects.filter(tmdb_id=item['id']).select_related('film').first()
                film=extra.film if extra else Film.objects.create(title=title[:200],description=details.get('overview') or 'Brak opisu.',premiere_date=release)
                film.title=title[:200];film.description=details.get('overview') or 'Brak opisu.';film.premiere_date=release;film.save()
                videos=details.get('videos',{}).get('results',[])
                if not any(v.get('site') == 'YouTube' and v.get('type') == 'Trailer' for v in videos):
                    try:
                        english=session.get(BASE+'/movie/'+str(item['id'])+'/videos',params={'api_key':key,'language':'en-US'},timeout=12)
                        english.raise_for_status()
                        videos += english.json().get('results',[])
                    except (requests.RequestException,ValueError):
                        pass
                trailer=next((v.get('key','') for v in videos if v.get('site')=='YouTube' and v.get('type')=='Trailer' and len(v.get('key',''))==11),'')
                FilmExtra.objects.update_or_create(film=film,defaults={'tmdb_id':item['id'],'genre':', '.join(g['name'] for g in details.get('genres',[]))[:160],'runtime':details.get('runtime'),'backdrop_url':'https://image.tmdb.org/t/p/original'+details['backdrop_path'] if details.get('backdrop_path') else '', 'poster_url':'https://image.tmdb.org/t/p/w500'+details['poster_path'] if details.get('poster_path') else '', 'trailer_key':(trailer or (getattr(getattr(film, 'extra', None), 'trailer_key', '') or ''))[:30], 'cast':', '.join(c['name'] for c in details.get('credits',{}).get('cast',[])[:8]),'tmdb_rating':details.get('vote_average')})
                count+=1
            except (requests.RequestException,ValueError,KeyError) as exc: self.stderr.write('Pominięto film: '+str(exc))
        self.stdout.write(self.style.SUCCESS(f'Zaimportowano/zaktualizowano {count} filmów.'))
