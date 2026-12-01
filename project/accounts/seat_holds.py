"""Blokady miejsc na 15 minut; opłacone rezerwacje nie wygasają."""
from datetime import timedelta
from django.db import transaction
from django.utils import timezone
from .models import Rezerwacja, SeatClaim, RezerwowaneMiejsce, Payment

HOLD_MINUTES = 15

def expire_holds(seans_id=None):
    """Zwalnia miejsca z nieopłaconych, wygasłych koszyków. Zwraca liczbę rezerwacji."""
    expired = Rezerwacja.objects.filter(status="ACTIVE", hold_expires_at__isnull=False, hold_expires_at__lte=timezone.now()).exclude(pk__in=Payment.objects.values("booking_id"))
    if seans_id is not None:
        expired = expired.filter(seans_id=seans_id)
    ids = list(expired.values_list("pk", flat=True))
    if not ids:
        return 0
    with transaction.atomic():
        # Ponownie sprawdzam stan płatności wewnątrz transakcji.
        eligible = Rezerwacja.objects.select_for_update().filter(pk__in=ids, status="ACTIVE", hold_expires_at__lte=timezone.now()).exclude(pk__in=Payment.objects.values("booking_id"))
        ids = list(eligible.values_list("pk", flat=True))
        if ids:
            eligible.update(status="CANCELLED")
            SeatClaim.objects.filter(rezerwacja_id__in=ids).delete()
            RezerwowaneMiejsce.objects.filter(rezerwacja_id__in=ids).delete()
    return len(ids)

def is_expired(booking):
    return booking.hold_expires_at is not None and booking.hold_expires_at <= timezone.now()
