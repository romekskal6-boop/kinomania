"""Silnik kodów rabatowych KinoMania 40.0."""
from decimal import Decimal, ROUND_HALF_UP
from django.utils import timezone
from django.db.models import F
from .models import Promotion

def find_promotion(code):
    code = (code or '').strip().upper()[:32]
    if not code:
        return None
    now = timezone.now()
    return Promotion.objects.filter(code=code, active=True, starts_at__lte=now, ends_at__gte=now, uses__lt=F('usage_limit')).first()

def promotion_discount(promo, subtotal):
    if promo is None:
        return Decimal('0.00')
    if promo.discount_type == 'PERCENT':
        amount = (subtotal * promo.value / Decimal('100')).quantize(Decimal('0.01'), rounding=ROUND_HALF_UP)
    else:
        amount = promo.value
    return min(subtotal, max(Decimal('0.00'), amount))
