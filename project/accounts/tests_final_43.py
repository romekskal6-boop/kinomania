"""Odbiór wersji 43.0: widoki, uprawnienia, spójność konfiguracji."""
from django.contrib.auth import get_user_model
from django.conf import settings
from django.test import TestCase
from django.urls import reverse


class FinalReleaseSmokeTests(TestCase):
    def test_public_pages_load(self):
        for route in ('home', 'kino', 'experience', 'repertuar', 'cennik'):
            with self.subTest(route=route):
                response = self.client.get(reverse(route))
                self.assertEqual(response.status_code, 200)

    def test_static_and_media_settings(self):
        self.assertEqual(settings.STATIC_URL, '/static/')
        self.assertEqual(settings.MEDIA_URL, '/media/')
        self.assertTrue(settings.MEDIA_ROOT.name == 'media')

    def test_owner_permissions_require_active_staff_superuser(self):
        from accounts.owner_access import is_owner
        User = get_user_model()
        ordinary = User.objects.create_user('romek', password='samplePass43!')
        self.assertFalse(is_owner(ordinary))
        ordinary.is_staff = True
        ordinary.is_superuser = True
        ordinary.save(update_fields=['is_staff', 'is_superuser'])
        self.assertTrue(is_owner(ordinary))
        ordinary.is_active = False
        ordinary.save(update_fields=['is_active'])
        self.assertFalse(is_owner(ordinary))

    def test_manager_requires_login(self):
        response = self.client.get(reverse('manager_dashboard'))
        self.assertIn(response.status_code, (302, 403))
