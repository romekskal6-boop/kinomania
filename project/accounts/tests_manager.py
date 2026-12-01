from datetime import timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from .models import Film, Sala, Seans, Rezerwacja, Payment, BookingRefund

class ManagerDashboardTests(TestCase):
    def setUp(self):
        User=get_user_model()
        self.manager=User.objects.create_superuser('romek','manager@example.com','pw')
        self.staff=User.objects.create_user('staff394',password='pw',is_staff=True)
        self.customer=User.objects.create_user('customer394',password='pw')
        self.url=reverse('manager_dashboard')
    def test_anonymous_redirected(self):
        self.assertEqual(self.client.get(self.url).status_code,302)
    def test_customer_forbidden(self):
        self.client.force_login(self.customer)
        self.assertEqual(self.client.get(self.url).status_code,403)
    def test_staff_without_manager_rights_forbidden(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(self.url).status_code,403)
    def test_empty_dashboard(self):
        self.client.force_login(self.manager)
        response=self.client.get(self.url)
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.context['gross'],Decimal('0.00'))
    def test_payments_and_refunds_are_accounted(self):
        film=Film.objects.create(title='Raport film',description='test',premiere_date=timezone.localdate())
        room=Sala.objects.create(nazwa='Sala raport')
        show=Seans.objects.create(film=film,sala=room,date=timezone.localdate()+timedelta(days=1),time='19:00',cena=25)
        booking=Rezerwacja.objects.create(user=self.customer,seans=show)
        payment=Payment.objects.create(booking=booking,method='card',amount=Decimal('25.00'),reference='MANAGER394')
        BookingRefund.objects.create(booking=booking,payment=payment,amount=Decimal('25.00'))
        self.client.force_login(self.manager)
        response=self.client.get(self.url)
        self.assertEqual(response.status_code,200)
        self.assertEqual(response.context['gross'],Decimal('25.00'))
        self.assertEqual(response.context['returned'],Decimal('25.00'))
        self.assertEqual(response.context['net'],Decimal('0.00'))
    def test_duplicate_showtime_is_reported(self):
        film=Film.objects.create(title='Konflikt',description='test',premiere_date=timezone.localdate())
        room=Sala.objects.create(nazwa='Sala konflikt')
        for _ in range(2):
            Seans.objects.create(film=film,sala=room,date=timezone.localdate()+timedelta(days=1),time='19:00',cena=25)
        self.client.force_login(self.manager)
        response=self.client.get(self.url)
        self.assertEqual(len(response.context['clashes']),1)
