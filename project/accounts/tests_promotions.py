from datetime import timedelta
from decimal import Decimal
from django.contrib.auth import get_user_model
from django.test import TestCase
from django.utils import timezone
from .models import Promotion
from .promotions import find_promotion, promotion_discount

class PromotionTests(TestCase):
    def setUp(self):
        now=timezone.now()
        self.promo=Promotion.objects.create(code='PREMIERA20',name='Premiera',discount_type='PERCENT',value=Decimal('20'),starts_at=now-timedelta(days=1),ends_at=now+timedelta(days=1),usage_limit=2)
    def test_percent(self):
        self.assertEqual(promotion_discount(self.promo,Decimal('125.00')),Decimal('25.00'))
    def test_amount_capped(self):
        self.promo.discount_type='AMOUNT';self.promo.value=Decimal('100')
        self.assertEqual(promotion_discount(self.promo,Decimal('30')),Decimal('30'))
    def test_valid_code(self):
        self.assertEqual(find_promotion('premiera20').pk,self.promo.pk)
    def test_limit(self):
        self.promo.uses=2;self.promo.save()
        self.assertIsNone(find_promotion('PREMIERA20'))
    def test_expired(self):
        self.promo.ends_at=timezone.now()-timedelta(seconds=1);self.promo.save()
        self.assertIsNone(find_promotion('PREMIERA20'))
    def test_inactive(self):
        self.promo.active=False;self.promo.save()
        self.assertIsNone(find_promotion('PREMIERA20'))
