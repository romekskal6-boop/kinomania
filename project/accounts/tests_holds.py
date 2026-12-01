from datetime import timedelta
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from .models import Film, Sala, Seans, Miejsce, Rezerwacja, RezerwowaneMiejsce, SeatClaim, Payment
from .seat_holds import expire_holds
from decimal import Decimal

class SeatHoldTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="holdtest", password="safe-test-pass")
        self.film = Film.objects.create(title="Test blokady", description="Test", premiere_date=timezone.localdate())
        self.sala = Sala.objects.create(nazwa="Test blokady sali")
        self.seans = Seans.objects.create(film=self.film, sala=self.sala, date=timezone.localdate()+timedelta(days=2), time="19:00", cena=25)
        self.miejsce = Miejsce.objects.create(sala=self.sala, rzad=1, numer=1)
    def reserve(self, expired=True):
        when = timezone.now() + timedelta(minutes=-1 if expired else 10)
        b = Rezerwacja.objects.create(user=self.user, seans=self.seans, hold_expires_at=when)
        SeatClaim.objects.create(rezerwacja=b, seans=self.seans, miejsce=self.miejsce)
        RezerwowaneMiejsce.objects.create(rezerwacja=b, miejsce=self.miejsce)
        return b
    def test_expired_unpaid_releases_seat(self):
        b = self.reserve()
        self.assertEqual(expire_holds(), 1)
        b.refresh_from_db()
        self.assertEqual(b.status, "CANCELLED")
        self.assertFalse(SeatClaim.objects.filter(rezerwacja=b).exists())
    def test_active_hold_remains(self):
        b = self.reserve(expired=False)
        self.assertEqual(expire_holds(), 0)
        self.assertTrue(SeatClaim.objects.filter(rezerwacja=b).exists())
    def test_paid_seat_never_released(self):
        b = self.reserve()
        Payment.objects.create(booking=b, method="card", amount=Decimal("25.00"), reference="HOLDTESTREF")
        self.assertEqual(expire_holds(), 0)
        self.assertTrue(SeatClaim.objects.filter(rezerwacja=b).exists())
