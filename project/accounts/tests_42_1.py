from unittest.mock import patch
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from accounts.models import NotificationPreference
from accounts.notifications import notify


class ReminderPreferenceTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username='reminder_421', password='testpass123')

    def test_reminder_preference_defaults_enabled(self):
        pref, _ = NotificationPreference.objects.get_or_create(user=self.user)
        self.assertTrue(pref.reminders)

    def test_reminder_preference_blocks_notification(self):
        NotificationPreference.objects.create(user=self.user, reminders=False)
        self.assertIsNone(notify(self.user, 'reminder', 'Przypomnienie'))

    def test_reminder_preference_can_be_changed(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse('notification_preferences'), {
            'purchases': 'on', 'refunds': 'on', 'support': 'on'
        })
        self.assertEqual(response.status_code, 302)
        self.assertFalse(NotificationPreference.objects.get(user=self.user).reminders)

    def test_reminder_preference_can_be_enabled(self):
        self.client.force_login(self.user)
        self.client.post(reverse('notification_preferences'), {'reminders': 'on'})
        self.assertTrue(NotificationPreference.objects.get(user=self.user).reminders)
