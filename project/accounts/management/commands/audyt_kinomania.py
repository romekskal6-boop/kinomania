"""Bezpieczny audyt danych: nie zmienia rekordów ani rezerwacji."""
from django.core.management.base import BaseCommand
from django.db.models import Count, F
from accounts.models import Miejsce, SeatClaim, Rezerwacja, Seans


class Command(BaseCommand):
    help = "Audyt integralności sal, miejsc i rezerwacji (tylko odczyt)."

    def handle(self, *args, **options):
        duplicates = list(
            Miejsce.objects.values('sala_id', 'rzad', 'numer')
            .annotate(liczba=Count('id')).filter(liczba__gt=1)
            .order_by('sala_id', 'rzad', 'numer')[:30]
        )
        wrong_room = SeatClaim.objects.exclude(miejsce__sala_id=F('seans__sala_id')).count()
        wrong_booking = SeatClaim.objects.exclude(rezerwacja__seans_id=F('seans_id')).count()
        cancelled_claims = SeatClaim.objects.filter(rezerwacja__status='CANCELLED').count()
        shows_without_room = Seans.objects.filter(sala__isnull=True).count()
        bookings_without_claims = Rezerwacja.objects.filter(status='ACTIVE').annotate(
            claim_count=Count('seat_claims')
        ).filter(claim_count=0).count()
        self.stdout.write(f'Duplikaty współrzędnych miejsc (pierwsze 30): {len(duplicates)}')
        for row in duplicates:
            self.stdout.write(f"  sala={row['sala_id']} rzad={row['rzad']} numer={row['numer']} sztuk={row['liczba']}")
        self.stdout.write(f'Miejsca przypisane do innej sali: {wrong_room}')
        self.stdout.write(f'Roszczenia z innym seansem niż rezerwacja: {wrong_booking}')
        self.stdout.write(f'Roszczenia anulowanych rezerwacji: {cancelled_claims}')
        self.stdout.write(f'Seanse bez sali: {shows_without_room}')
        self.stdout.write(f'Aktywne rezerwacje bez SeatClaim: {bookings_without_claims}')
        if duplicates or wrong_room or wrong_booking or cancelled_claims:
            self.stdout.write(self.style.WARNING('Wykryto niezgodności. Nie usuwaj danych automatycznie; najpierw wykonaj kopię bazy.'))
        else:
            self.stdout.write(self.style.SUCCESS('Brak krytycznych niezgodności w sprawdzonych relacjach.'))
