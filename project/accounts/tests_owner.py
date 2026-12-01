from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from .owner_access import is_owner

class OwnerAccessTests(TestCase):
    def setUp(self):
        User = get_user_model()
        self.owner = User.objects.create_superuser('romek','owner@example.com','pw')
        self.other_admin = User.objects.create_superuser('another_admin','other@example.com','pw')
        self.client_user = User.objects.create_user('customer','customer@example.com','pw')

    def test_owner_sees_menu_and_can_open_both_panels(self):
        self.client.force_login(self.owner)
        response = self.client.get(reverse('home'))
        self.assertContains(response, '<a class="km39-owner-link"')
        self.assertContains(response, 'Menedżer')
        self.assertEqual(self.client.get(reverse('manager_dashboard')).status_code, 200)
        self.assertEqual(self.client.get(reverse('admin:index')).status_code, 200)

    def test_other_superuser_is_denied_both_panels(self):
        self.client.force_login(self.other_admin)
        self.assertNotContains(self.client.get(reverse('home')), '<a class="km39-owner-link"')
        self.assertEqual(self.client.get(reverse('manager_dashboard')).status_code, 403)
        self.assertEqual(self.client.get(reverse('manager_sales_csv')).status_code, 403)
        self.assertEqual(self.client.get(reverse('admin:index')).status_code, 302)

    def test_customer_does_not_see_owner_menu(self):
        self.client.force_login(self.client_user)
        self.assertNotContains(self.client.get(reverse('home')), '<a class="km39-owner-link"')
        self.assertEqual(self.client.get(reverse('manager_dashboard')).status_code, 403)

    def test_name_alone_does_not_grant_access(self):
        self.owner.is_superuser = False
        self.owner.is_staff = False
        self.owner.save()
        self.assertFalse(is_owner(self.owner))
        self.client.force_login(self.owner)
        self.assertEqual(self.client.get(reverse('manager_dashboard')).status_code, 403)
        self.assertEqual(self.client.get(reverse('admin:index')).status_code, 302)

    def test_inactive_owner_is_denied(self):
        self.owner.is_active = False
        self.owner.save()
        self.assertFalse(is_owner(self.owner))
