from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Miejsce, Sala


@receiver(post_save, sender=Sala)
def utworz_miejsca(sender, instance, created, **kwargs):
    if not created:
        return

    for rzad in range(1, instance.liczba_rzedow + 1):
        for numer in range(1, instance.miejsca_w_rzedzie + 1):
            Miejsce.objects.create(
                sala=instance,
                rzad=rzad,
                numer=numer,
            )

# Powiadomienia tworzymy wyłącznie dla nowo zapisanych zdarzeń.
from .models import Payment, BookingRefund, SupportReply

@receiver(post_save, sender=Payment)
def notify_purchase(sender, instance, created, **kwargs):
    if created:
        from .notifications import notify
        notify(instance.booking.user, 'purchase', 'Bilet opłacony', f'Rezerwacja #{instance.booking_id} została opłacona (DEMO).', f'/bilet/{instance.booking_id}/')

@receiver(post_save, sender=BookingRefund)
def notify_refund(sender, instance, created, **kwargs):
    if created:
        from .notifications import notify
        notify(instance.booking.user, 'refund', 'Zwrot biletu', f'Zarejestrowano zwrot DEMO rezerwacji #{instance.booking_id}.', '/rezerwacje/')

@receiver(post_save, sender=SupportReply)
def notify_support(sender, instance, created, **kwargs):
    if created and instance.ticket.user_id and instance.author_id != instance.ticket.user_id:
        from .notifications import notify
        notify(instance.ticket.user, 'support', 'Nowa odpowiedź obsługi', f'Odpowiedź w zgłoszeniu #{instance.ticket_id}.', f'/pomoc/zgloszenie/{instance.ticket_id}/')
