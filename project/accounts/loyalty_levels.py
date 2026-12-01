"""Poziomy KinoMania+ wyliczane z historii opłaconych zamówień.
Saldo punktów nie decyduje o poziomie: wykorzystanie punktów go nie obniża.
"""
from django.db.models import Sum
from .models import BookingBenefit, Payment

LEVELS = ((0, 'Start'), (50, 'Silver'), (150, 'Gold'), (400, 'VIP'))

def level_for(total_earned):
    total_earned = max(0, int(total_earned or 0))
    current = LEVELS[0]
    upcoming = None
    for index, item in enumerate(LEVELS):
        if total_earned >= item[0]:
            current = item
            upcoming = LEVELS[index + 1] if index + 1 < len(LEVELS) else None
    progress = min(100, round((total_earned - current[0]) * 100 / (upcoming[0] - current[0]))) if upcoming else 100
    return {'name': current[1], 'earned': total_earned,
            'next_name': upcoming[1] if upcoming else None,
            'next_threshold': upcoming[0] if upcoming else None,
            'remaining': max(0, upcoming[0] - total_earned) if upcoming else 0,
            'progress': progress}

def level_for_user(user):
    # Uwzględniamy tylko zamówienia z płatnością; bez zwróconych biletów.
    earned = (BookingBenefit.objects.filter(booking__user=user,
              booking__payment__isnull=False, booking__refund__isnull=True)
              .aggregate(total=Sum('points_earned'))['total'] or 0)
    return level_for(earned)
