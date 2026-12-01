from datetime import timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.core import signing
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from .models import Film, Sala, Seans, Rezerwacja, Payment, TicketEntry, BookingRefund

class StaffEntryTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.staff = User.objects.create_user('employee', password='pw', is_staff=True)
        self.customer = User.objects.create_user('customer393', password='pw')
        film = Film.objects.create(title='QR test', description='Test', premiere_date=timezone.localdate())
        room = Sala.objects.create(nazwa='Sala QR')
        show = Seans.objects.create(film=film, sala=room, date=timezone.localdate()+timedelta(days=1), time='19:00', cena=25)
        self.booking = Rezerwacja.objects.create(user=self.customer, seans=show)
        self.payment = Payment.objects.create(booking=self.booking, method='card', amount=Decimal('25'), reference='QR-TEST-393')
        self.token = signing.dumps({'booking':self.booking.pk,'payment':self.payment.pk}, salt='kinomania-ticket-v1')
        self.url = reverse('verify_ticket')
    def test_customer_cannot_use_staff_panel(self):
        self.client.force_login(self.customer)
        self.assertEqual(self.client.get(reverse('staff_dashboard')).status_code,403)
        self.assertEqual(self.client.post(self.url, {'token':self.token}).status_code,403)
    def test_valid_qr_admitted_once(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(self.url, {'token':self.token}).status_code,200)
        self.assertEqual(self.client.post(self.url, {'token':self.token}).status_code,200)
        self.assertEqual(TicketEntry.objects.count(),1)
        self.assertEqual(self.client.post(self.url, {'token':self.token}).status_code,400)
        self.assertEqual(TicketEntry.objects.count(),1)
    def test_invalid_token_get_returns_400_and_empty_form_200(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(self.url).status_code, 200)
        self.assertEqual(self.client.get(self.url, {'token': 'invalid'}).status_code, 400)
        self.assertFalse(TicketEntry.objects.exists())

    def test_invalid_token_rejected(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.post(self.url, {'token':'invalid'}).status_code,400)
        self.assertFalse(TicketEntry.objects.exists())
    def test_refunded_ticket_rejected(self):
        BookingRefund.objects.create(booking=self.booking, payment=self.payment, amount=self.payment.amount)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.post(self.url, {'token':self.token}).status_code,400)
    def test_get_does_not_register_entry(self):
        self.client.force_login(self.staff)
        self.client.get(self.url, {'token':self.token})
        self.assertFalse(TicketEntry.objects.exists())
