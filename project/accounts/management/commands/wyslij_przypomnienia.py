"""Uruchamiaj co 15 minut; tworzy przypomnienia 23–25h przed seansem.
Nieudane e-maile są ponawiane w oknie wysyłki, bez powielania powiadomień.
"""
from datetime import datetime, timedelta
import logging
from django.core.management.base import BaseCommand
from django.core.mail import send_mail
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from accounts.models import Rezerwacja, Payment, UserNotification, NotificationPreference, ReminderDelivery

logger = logging.getLogger(__name__)

class Command(BaseCommand):
    help = 'Przypomnienia o opłaconych seansach 23–25 godzin przed startem.'

    def handle(self, *args, **kwargs):
        now = timezone.now()
        created = 0
        delivered = 0
        qs = Rezerwacja.objects.filter(
            status='ACTIVE',
            seans__date__range=(timezone.localdate(), timezone.localdate() + timedelta(days=2)),
            payment__isnull=False,
            refund__isnull=True,
        ).select_related('user', 'seans__film')
        for booking in qs:
            start = timezone.make_aware(
                datetime.combine(booking.seans.date, booking.seans.time),
                timezone.get_current_timezone(),
            )
            if not timedelta(hours=23) <= start - now <= timedelta(hours=25):
                continue
            pref, _ = NotificationPreference.objects.get_or_create(user=booking.user)
            if not pref.reminders:
                continue
            link = f'/bilet/{booking.pk}/'
            with transaction.atomic():
                delivery, _ = ReminderDelivery.objects.select_for_update().get_or_create(booking=booking)
                if delivery.notification_id is None:
                    note = UserNotification.objects.create(
                        user=booking.user, kind='reminder', title='Przypomnienie o seansie',
                        body=f'{booking.seans.film.title}: {booking.seans.date} {booking.seans.time}',
                        link=link,
                    )
                    delivery.notification = note
                    delivery.save(update_fields=['notification'])
                    created += 1
                if delivery.email_sent_at or not booking.user.email:
                    continue
                # Przypomnienie jest utrwalone przed próbą wysyłki; błędy SMTP nie blokują kolejnych uruchomień.
                delivery.attempts += 1
                delivery.save(update_fields=['attempts'])
                try:
                    send_mail(
                        'KinoMania - jutro Twój seans',
                        f'Przypominamy o seansie {booking.seans.film.title} w dniu {booking.seans.date} o {booking.seans.time}. Bilet: {link}',
                        settings.DEFAULT_FROM_EMAIL, [booking.user.email], fail_silently=False,
                    )
                except Exception as exc:
                    logger.exception('Błąd e-mail przypomnienia %s', booking.pk)
                    delivery.last_error = str(exc)[:2000]
                    delivery.save(update_fields=['last_error'])
                else:
                    delivery.email_sent_at = timezone.now()
                    delivery.last_error = ''
                    delivery.save(update_fields=['email_sent_at', 'last_error'])
                    delivered += 1
        self.stdout.write(self.style.SUCCESS(
            f'Zapisano {created} przypomnień. Wysłano {delivered} e-maili.'
        ))
