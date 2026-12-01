from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from .models import LoyaltyWallet, RewardRedemption, Voucher

class RewardTests(TestCase):
    def setUp(self):
        self.user=get_user_model().objects.create_user(username='reward412', password='test123456')
        self.client.force_login(self.user)
        self.wallet=LoyaltyWallet.objects.create(user=self.user, points=150)

    def test_exchange_creates_one_voucher_and_deducts_points(self):
        response=self.client.post(reverse('redeem_reward'))
        self.assertRedirects(response,reverse('club_account'))
        self.wallet.refresh_from_db()
        self.assertEqual(self.wallet.points,50)
        reward=RewardRedemption.objects.get(user=self.user)
        self.assertEqual(reward.voucher.value,10)
        self.assertContains(self.client.get(reverse('club_account')),reward.voucher.code)

    def test_insufficient_balance_does_not_create_reward(self):
        self.client.post(reverse('redeem_reward'))
        self.client.post(reverse('redeem_reward'))
        self.wallet.refresh_from_db()
        self.assertEqual(self.wallet.points,50)
        self.assertEqual(RewardRedemption.objects.count(),1)

    def test_get_does_not_spend_points(self):
        self.client.get(reverse('redeem_reward'))
        self.wallet.refresh_from_db()
        self.assertEqual(self.wallet.points,150)
        self.assertFalse(Voucher.objects.exists())

    def test_anonymous_cannot_exchange(self):
        self.client.logout()
        self.assertEqual(self.client.post(reverse('redeem_reward')).status_code,302)
        self.assertFalse(RewardRedemption.objects.exists())
