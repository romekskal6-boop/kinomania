"""Testy anulacji, ochrony własności zamówienia i zwrotów DEMO."""
from datetime import timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from .models import (Film, Sala, Seans, Miejsce, Rezerwacja, RezerwowaneMiejsce,
                     SeatClaim, Payment, BookingRefund, LoyaltyWallet, BookingBenefit)


class RefundTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='refunduser', password='test-pass-123')
        self.other = get_user_model().objects.create_user(username='refundother', password='test-pass-123')
        film = Film.objects.create(title='Film zwroty', description='Test', premiere_date=timezone.localdate())
        sala = Sala.objects.create(nazwa='Sala zwroty')
        self.seans = Seans.objects.create(film=film, sala=sala, date=timezone.localdate()+timedelta(days=3), time='19:00', cena=25)
        seat = Miejsce.objects.create(sala=sala, rzad=1, numer=1)
        self.booking = Rezerwacja.objects.create(user=self.user, seans=self.seans, hold_expires_at=timezone.now()+timedelta(minutes=15))
        SeatClaim.objects.create(rezerwacja=self.booking, seans=self.seans, miejsce=seat)
        RezerwowaneMiejsce.objects.create(rezerwacja=self.booking, miejsce=seat)
        self.url = reverse('cancel_booking', args=[self.booking.pk])

    def test_get_cannot_cancel(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(self.url).status_code, 405)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, 'ACTIVE')

    def test_other_user_cannot_cancel(self):
        self.client.force_login(self.other)
        self.assertEqual(self.client.post(self.url).status_code, 404)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, 'ACTIVE')

    def test_unpaid_cancel_releases_seat(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.post(self.url).status_code, 302)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, 'CANCELLED')
        self.assertFalse(SeatClaim.objects.filter(rezerwacja=self.booking).exists())
        self.assertFalse(BookingRefund.objects.exists())

    def test_paid_refund_preserves_payment_and_restores_points(self):
        payment = Payment.objects.create(booking=self.booking, method='card', amount=Decimal('25.00'), reference='REFUND-TEST-1')
        BookingBenefit.objects.create(booking=self.booking, points_used=10, points_earned=5)
        wallet = LoyaltyWallet.objects.create(user=self.user, points=15)
        self.client.force_login(self.user)
        self.assertEqual(self.client.post(self.url).status_code, 302)
        wallet.refresh_from_db()
        self.assertEqual(wallet.points, 20)
        self.assertTrue(Payment.objects.filter(pk=payment.pk).exists())
        self.assertEqual(BookingRefund.objects.get(booking=self.booking).amount, Decimal('25.00'))
        self.assertFalse(SeatClaim.objects.filter(rezerwacja=self.booking).exists())
        self.assertEqual(BookingRefund.objects.count(), 1)
        self.client.post(self.url)
        self.assertEqual(BookingRefund.objects.count(), 1)

    def test_refund_rejected_if_earned_points_already_spent(self):
        Payment.objects.create(booking=self.booking, method='card', amount=Decimal('25.00'), reference='REFUND-TEST-2')
        BookingBenefit.objects.create(booking=self.booking, points_used=0, points_earned=5)
        LoyaltyWallet.objects.create(user=self.user, points=1)
        self.client.force_login(self.user)
        self.client.post(self.url)
        self.booking.refresh_from_db()
        self.assertEqual(self.booking.status, 'ACTIVE')
        self.assertTrue(SeatClaim.objects.filter(rezerwacja=self.booking).exists())
        self.assertFalse(BookingRefund.objects.exists())
