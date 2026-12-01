"""Testy regresji raportów i ochrony dostępu — KinoMania 41.1."""
from datetime import timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase, SimpleTestCase
from django.urls import reverse
from django.utils import timezone
from .loyalty_levels import level_for
from .management_dashboard import sales_rows

class LoyaltyThresholdTests(SimpleTestCase):
    def test_no_negative_points(self):
        self.assertEqual(level_for(-100)['name'], 'Start')
        self.assertEqual(level_for(-100)['earned'], 0)

    def test_vip_has_no_next_level(self):
        self.assertEqual(level_for(9999)['progress'], 100)
        self.assertIsNone(level_for(9999)['next_name'])

class ManagerSecurityTests(TestCase):
    def test_anonymous_redirected(self):
        for name in ('manager_dashboard', 'manager_sales_csv'):
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 302)

    def test_regular_user_cannot_view_or_export(self):
        user = get_user_model().objects.create_user(username='zwykly411', password='safe-test-pass')
        self.client.force_login(user)
        for name in ('manager_dashboard', 'manager_sales_csv'):
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 403)

    def test_empty_sales_days_and_net(self):
        today = timezone.localdate()
        rows = sales_rows(today-timedelta(days=6), today)
        self.assertEqual(len(rows), 7)
        self.assertTrue(all(r['gross'] == Decimal('0.00') and r['net'] == Decimal('0.00') for r in rows))

    def test_csv_access_does_not_leak_to_regular_user(self):
        user = get_user_model().objects.create_user(username='csv411', password='safe-test-pass')
        self.client.force_login(user)
        response = self.client.get(reverse('manager_sales_csv') + '?days=30')
        self.assertEqual(response.status_code, 403)
        self.assertNotIn('attachment', response.get('Content-Disposition', ''))
