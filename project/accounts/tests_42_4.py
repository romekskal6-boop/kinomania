"""Testy bezpieczeństwa i eksportów panelu Cinema Management PRO."""
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse


class CinemaManagementProTests(TestCase):
    exports = ('manager_sales_csv', 'manager_schedule_csv', 'manager_occupancy_csv',
               'manager_transactions_csv', 'manager_refunds_csv', 'manager_inventory_csv')

    def test_anonymous_cannot_download_reports(self):
        for name in self.exports:
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 302)

    def test_regular_user_cannot_download_reports(self):
        user = get_user_model().objects.create_user(username='zwykly_424', password='pass1234')
        self.client.force_login(user)
        for name in self.exports:
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 403)

    def test_non_owner_superuser_cannot_download_reports(self):
        user = get_user_model().objects.create_superuser(username='inny_admin_424', password='pass1234', email='admin@example.test')
        self.client.force_login(user)
        for name in self.exports:
            with self.subTest(name=name):
                self.assertEqual(self.client.get(reverse(name)).status_code, 403)

    def test_owner_can_download_all_reports(self):
        user = get_user_model().objects.create_superuser(username='romek', password='pass1234', email='owner@example.test')
        self.client.force_login(user)
        for name in self.exports:
            with self.subTest(name=name):
                response = self.client.get(reverse(name))
                self.assertEqual(response.status_code, 200)
                self.assertIn('text/csv', response['Content-Type'])
                self.assertTrue(response.content.startswith(b'\xef\xbb\xbf'))

    def test_owner_dashboard_has_operational_section(self):
        user = get_user_model().objects.create_superuser(username='romek', password='pass1234', email='owner@example.test')
        self.client.force_login(user)
        response = self.client.get(reverse('manager_dashboard'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Centrum operacyjne PRO')
