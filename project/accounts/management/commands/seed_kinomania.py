"""Bezpieczne, idempotentne uzupełnianie repertuaru bez kasowania danych."""
from datetime import datetime, timedelta, time
from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone
from accounts.models import Film, Sala, Seans, Miejsce

class Command(BaseCommand):
    help = 'Tworzy seanse na 21 dni; każdy film dostaje co najmniej jeden przyszły seans.'

    @transaction.atomic
    def handle(self, *args, **kwargs):
        films = list(Film.objects.order_by('id'))
        if not films:
            self.stdout.write(self.style.WARNING('Brak filmów; nie zmieniono bazy.'))
            return
        rooms = []
        for name in ('Sala MATRIX 1', 'Sala NEON 2', 'Sala CYBER 3'):
            room, _ = Sala.objects.get_or_create(nazwa=name, defaults={'liczba_rzedow': 7, 'miejsca_w_rzedzie': 10})
            Miejsce.objects.bulk_create(
                [Miejsce(sala=room, rzad=r, numer=n)
                 for r in range(1, room.liczba_rzedow + 1)
                 for n in range(1, room.miejsca_w_rzedzie + 1)
                 if not Miejsce.objects.filter(sala=room, rzad=r, numer=n).exists()]
            )
            rooms.append(room)
        now = timezone.localtime()
        today = timezone.localdate()
        created = 0
        slots = [time(h, 0) for h in (11, 13, 15, 17, 19, 21)]
        occupied = set(Seans.objects.filter(date__gte=today, date__lte=today+timedelta(days=20)).values_list('sala_id','date','time'))
        scheduled = set(Seans.objects.filter(date__gte=today).values_list('film_id', flat=True))
        def add(film, date, start, room):
            nonlocal created
            if timezone.make_aware(datetime.combine(date, start), timezone.get_current_timezone()) <= now:
                return False
            key = (room.pk, date, start)
            if key in occupied:
                return False
            Seans.objects.create(film=film, sala=room, date=date, time=start)
            occupied.add(key)
            scheduled.add(film.pk)
            created += 1
            return True
        # Najpierw zapewnij co najmniej jeden seans każdemu filmowi.
        for film in films:
            if film.pk in scheduled:
                continue
            found = False
            for day in range(21):
                date = today + timedelta(days=day)
                for start in slots:
                    for room in rooms:
                        if add(film, date, start, room):
                            found = True
                            break
                    if found: break
                if found: break
            if not found:
                self.stdout.write(self.style.WARNING(f'Brak wolnego terminu dla: {film.title}'))
        # Uzupełnij resztę wolnych terminów, bez naruszania istniejących seansów.
        for day in range(21):
            date = today + timedelta(days=day)
            for slot_index, start in enumerate(slots):
                for room_index, room in enumerate(rooms):
                    film = films[(day * len(slots) * len(rooms) + slot_index * len(rooms) + room_index) % len(films)]
                    add(film, date, start, room)
        self.stdout.write(self.style.SUCCESS(f'Utworzono {created} seansów; filmy: {len(films)}. Istniejące rezerwacje i seanse zachowane.'))
