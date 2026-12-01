from datetime import timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone
from .models import Film, Sala, Seans, Rezerwacja, Payment, BookingRefund, Voucher
from .management_dashboard import sales_rows

class AnalyticsTests(TestCase):
    def setUp(self):
        User=get_user_model()
        self.manager=User.objects.create_superuser('romek','analytics@example.com','pw')
        self.staff=User.objects.create_user('analytics_staff',password='pw',is_staff=True)
        self.customer=User.objects.create_user('analytics_client',password='pw')
        self.url=reverse('manager_sales_csv')
    def test_csv_requires_login(self):
        self.assertEqual(self.client.get(self.url).status_code,302)
    def test_csv_rejects_customer(self):
        self.client.force_login(self.customer)
        self.assertEqual(self.client.get(self.url).status_code,403)
    def test_csv_rejects_staff(self):
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(self.url).status_code,403)
    def test_csv_manager_and_header(self):
        self.client.force_login(self.manager)
        response=self.client.get(self.url)
        self.assertEqual(response.status_code,200)
        self.assertIn('text/csv',response['Content-Type'])
        self.assertIn('attachment;',response['Content-Disposition'])
        self.assertIn('Saldo PLN',response.content.decode('utf-8-sig'))
    def test_csv_week_has_seven_days(self):
        self.client.force_login(self.manager)
        content=self.client.get(self.url+'?days=7').content.decode('utf-8-sig').splitlines()
        self.assertEqual(len(content),8)
    def test_invalid_days_defaults_to_thirty(self):
        self.client.force_login(self.manager)
        content=self.client.get(self.url+'?days=999').content.decode('utf-8-sig').splitlines()
        self.assertEqual(len(content),31)
    def test_empty_daily_totals(self):
        today=timezone.localdate()
        rows=sales_rows(today-timedelta(days=2),today)
        self.assertEqual(len(rows),3)
        self.assertTrue(all(row['net']==Decimal('0') for row in rows))
    def test_dashboard_weekly_period(self):
        self.client.force_login(self.manager)
        response=self.client.get(reverse('manager_dashboard')+'?days=7')
        self.assertEqual(response.status_code,200)
        self.assertEqual(len(response.context['trend']),7)
    def test_voucher_counters(self):
        Voucher.objects.create(code='ANALYTICS_AVAILABLE',value=10)
        Voucher.objects.create(code='ANALYTICS_USED',value=10,active=False,used_at=timezone.now())
        self.client.force_login(self.manager)
        response=self.client.get(reverse('manager_dashboard'))
        self.assertEqual(response.context['voucher_stats']['available'],1)
        self.assertEqual(response.context['voucher_stats']['used'],1)
    def test_sales_and_refunds_in_csv(self):
        film=Film.objects.create(title='Raport CSV',description='test',premiere_date=timezone.localdate())
        room=Sala.objects.create(nazwa='Sala raport CSV')
        show=Seans.objects.create(film=film,sala=room,date=timezone.localdate()+timedelta(days=1),time='19:00',cena=30)
        booking=Rezerwacja.objects.create(user=self.customer,seans=show)
        payment=Payment.objects.create(booking=booking,method='card',amount=Decimal('30.00'),reference='ANALYTICS_TEST')
        BookingRefund.objects.create(booking=booking,payment=payment,amount=Decimal('10.00'))
        self.client.force_login(self.manager)
        content=self.client.get(self.url+'?days=7').content.decode('utf-8-sig')
        self.assertIn('30.00',content)
        self.assertIn('10.00',content)
        self.assertIn('20.00',content)
        self.assertNotIn(';30;1;10;20', content)
