from django.test import SimpleTestCase, TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from .loyalty_levels import level_for, level_for_user

class LoyaltyLevelTests(SimpleTestCase):
    def test_boundaries(self):
        self.assertEqual([level_for(n)['name'] for n in (0,49,50,149,150,399,400)],
                         ['Start','Start','Silver','Silver','Gold','Gold','VIP'])
        self.assertEqual(level_for(50)['progress'], 0)
        self.assertEqual(level_for(400)['progress'], 100)
        self.assertEqual(level_for(49)['remaining'], 1)

class LoyaltyViewTests(TestCase):
    def test_club_requires_login(self):
        self.assertEqual(self.client.get(reverse('club_account')).status_code,302)

    def test_club_shows_level(self):
        user=get_user_model().objects.create_user(username='klub41',password='demo-test-123')
        self.client.force_login(user)
        self.assertEqual(level_for_user(user)['name'],'Start')
        response=self.client.get(reverse('club_account'))
        self.assertEqual(response.status_code,200)
        self.assertContains(response,'Silver')
        self.assertContains(response,'KinoMania+ Premium')
