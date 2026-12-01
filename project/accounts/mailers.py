"""E-maile demonstracyjne; konfiguracja EMAIL_BACKEND w settings.py."""
import logging
from django.conf import settings
from django.core.mail import send_mail
from .models import Rezerwacja, Payment, NotificationPreference, UserNotification
logger=logging.getLogger(__name__)

def purchase_confirmation(booking_id):
    booking=Rezerwacja.objects.select_related('user','seans__film').filter(pk=booking_id).first()
    if not booking or not Payment.objects.filter(booking=booking).exists(): return False
    pref,_=NotificationPreference.objects.get_or_create(user=booking.user)
    if not pref.purchases: return False
    if not UserNotification.objects.filter(user=booking.user, kind='purchase', link=f'/bilet/{booking.pk}/').exists():
        UserNotification.objects.create(user=booking.user,kind='purchase',title='Zakup biletu potwierdzony',body=f'{booking.seans.film.title} - {booking.seans.date} {booking.seans.time}',link=f'/bilet/{booking.pk}/')
    if not booking.user.email: return False
    try:
        send_mail('KinoMania - potwierdzenie zakupu',f'Zakup DEMO potwierdzony. Film: {booking.seans.film.title}. Data: {booking.seans.date}, godzina: {booking.seans.time}. Bilet: /bilet/{booking.pk}/',getattr(settings,'DEFAULT_FROM_EMAIL','kinomania@example.invalid'),[booking.user.email],fail_silently=False)
        return True
    except Exception:
        logger.exception('Nie udało się wysłać potwierdzenia zakupu %s',booking_id)
        return False
