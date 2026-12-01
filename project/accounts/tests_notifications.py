from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from .models import UserNotification, NotificationPreference
from .notifications import notify

class NotificationTests(TestCase):
    def setUp(self):
        self.a=User.objects.create_user('alice',password='pass12345')
        self.b=User.objects.create_user('bob',password='pass12345')

    def test_anonymous_redirect(self):
        self.assertEqual(self.client.get(reverse('notification_center')).status_code,302)

    def test_empty_center(self):
        self.client.force_login(self.a)
        self.assertEqual(self.client.get(reverse('notification_center')).status_code,200)

    def test_notification_created(self):
        note=notify(self.a,'purchase','Test')
        self.assertEqual(note.user,self.a)

    def test_preference_blocks_notifications(self):
        NotificationPreference.objects.create(user=self.a,purchases=False)
        self.assertIsNone(notify(self.a,'purchase','Test'))

    def test_other_users_hidden(self):
        notify(self.b,'purchase','Secret')
        self.client.force_login(self.a)
        self.assertNotContains(self.client.get(reverse('notification_center')),'Secret')

    def test_other_users_cannot_mark_read(self):
        note=notify(self.b,'purchase','Secret')
        self.client.force_login(self.a)
        self.assertEqual(self.client.post(reverse('notification_mark_read',args=[note.pk])).status_code,404)

    def test_get_does_not_mark_read(self):
        note=notify(self.a,'purchase','Test')
        self.client.force_login(self.a)
        self.assertEqual(self.client.get(reverse('notification_mark_read',args=[note.pk])).status_code,405)
        note.refresh_from_db()
        self.assertIsNone(note.read_at)

    def test_mark_read(self):
        note=notify(self.a,'purchase','Test')
        self.client.force_login(self.a)
        self.assertEqual(self.client.post(reverse('notification_mark_read',args=[note.pk])).status_code,302)
        note.refresh_from_db()
        self.assertIsNotNone(note.read_at)

    def test_mark_all_only_own(self):
        own=notify(self.a,'purchase','Own')
        other=notify(self.b,'purchase','Other')
        self.client.force_login(self.a)
        self.client.post(reverse('notification_mark_all_read'))
        own.refresh_from_db(); other.refresh_from_db()
        self.assertIsNotNone(own.read_at)
        self.assertIsNone(other.read_at)

    def test_preferences_post(self):
        self.client.force_login(self.a)
        self.client.post(reverse('notification_preferences'),{'support':'on'})
        pref=NotificationPreference.objects.get(user=self.a)
        self.assertTrue(pref.support)
        self.assertFalse(pref.purchases)

    def test_preferences_get_not_allowed(self):
        self.client.force_login(self.a)
        self.assertEqual(self.client.get(reverse('notification_preferences')).status_code,405)

    def test_profile_renders(self):
        self.client.force_login(self.a)
        self.assertEqual(self.client.get(reverse('profile')).status_code,200)
