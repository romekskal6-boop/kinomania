"""Generator bez przesuwania istniejących seansów i rezerwacji."""
from datetime import datetime, timedelta, time
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone
from accounts.models import Film, Sala, Seans
from accounts.schedule import bounds, overlaps, runtime_minutes, OPENING, LAST_START

# Zgodność ze starszym interfejsem generatora używanym przez testy i integracje.
# Obie funkcje delegują do wspólnego modułu harmonogramu (jedna logika przerw).
def duration_minutes(film):
    return runtime_minutes(film)


def interval(date, start, minutes):
    return bounds(date, start, minutes)

SLOTS = (time(10),time(13),time(16),time(19),time(22))

class Command(BaseCommand):
    help = 'Tworzy przyszłe seanse bez kolizji czasowych i z 20-minutową przerwą techniczną.'
    def add_arguments(self, parser):
        parser.add_argument('--dni',type=int,default=14)
        parser.add_argument('--na-sucho',action='store_true')
    def handle(self,*args,**options):
        days=options['dni']
        if not 1 <= days <= 60:
            raise CommandError('--dni musi być liczbą od 1 do 60.')
        films=list(Film.objects.select_related('extra').order_by('pk'))
        rooms=list(Sala.objects.order_by('pk'))
        if not films or not rooms:
            self.stdout.write(self.style.WARNING('Brak filmów lub sal.'))
            return
        today=timezone.localdate(); now=timezone.localtime(); end=today+timedelta(days=days-1)
        existing=list(Seans.objects.filter(date__range=(today-timedelta(days=1),end+timedelta(days=1))).select_related('film__extra'))
        occupied={r.pk:[] for r in rooms}
        counts={f.pk:0 for f in films}
        for show in existing:
            if show.sala_id in occupied:
                occupied[show.sala_id].append(bounds(show.date,show.time,runtime_minutes(show.film)))
            if today <= show.date <= end and show.film_id in counts:
                counts[show.film_id]+=1
        created=0
        with transaction.atomic():
            for day in range(days):
                date=today+timedelta(days=day)
                for start in SLOTS:
                    if not OPENING <= start <= LAST_START:
                        continue
                    if timezone.make_aware(datetime.combine(date,start),timezone.get_current_timezone()) <= now:
                        continue
                    for room in rooms:
                        possible=[f for f in films if not any(overlaps(bounds(date,start,runtime_minutes(f)),slot) for slot in occupied[room.pk])]
                        if not possible:
                            continue
                        film=min(possible,key=lambda f:(counts[f.pk],f.pk))
                        occupied[room.pk].append(bounds(date,start,runtime_minutes(film)))
                        counts[film.pk]+=1; created+=1
                        if not options['na_sucho']:
                            Seans.objects.create(film=film,sala=room,date=date,time=start,cena=25)
        label='Zaplanowano (bez zapisu)' if options['na_sucho'] else 'Utworzono'
        self.stdout.write(self.style.SUCCESS(f'{label} {created} seansów na {days} dni w {len(rooms)} salach.'))
