"""Bezpieczne anulacje i demonstracyjne zwroty zamówień."""
from datetime import datetime, timedelta
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect
from django.utils import timezone
from django.views.decorators.http import require_POST
from .models import (BookingBenefit, BookingRefund, LoyaltyWallet, Payment,
                     Rezerwacja, RezerwowaneMiejsce, SeatClaim, Voucher)


def show_starts_at(booking):
    return timezone.make_aware(datetime.combine(booking.seans.date, booking.seans.time), timezone.get_current_timezone())


@require_POST
@login_required
def cancel_booking(request, booking_id):
    """Anuluję tylko własną rezerwację; nie usuwam historii transakcji."""
    try:
        with transaction.atomic():
            booking = get_object_or_404(Rezerwacja.objects.select_for_update().select_related('seans'), pk=booking_id, user=request.user)
            if booking.status != 'ACTIVE':
                raise ValueError('Rezerwacja została już anulowana.')
            if show_starts_at(booking) <= timezone.now():
                raise ValueError('Nie można anulować rezerwacji po rozpoczęciu seansu.')
            payment = Payment.objects.select_for_update().filter(booking=booking).first()
            if payment:
                # Demonstracyjny zwrot jest możliwy najpóźniej 2 godziny przed seansem.
                if show_starts_at(booking) - timezone.now() < timedelta(hours=2):
                    raise ValueError('Zwrot opłaconego biletu jest możliwy najpóźniej 2 godziny przed seansem.')
                if BookingRefund.objects.filter(booking=booking).exists():
                    raise ValueError('Zwrot został już zarejestrowany.')
                benefit = BookingBenefit.objects.select_related('voucher').filter(booking=booking).first()
                if benefit:
                    wallet, _ = LoyaltyWallet.objects.get_or_create(user=request.user)
                    wallet = LoyaltyWallet.objects.select_for_update().get(pk=wallet.pk)
                    # Nie pozwalam odebrać punktów naliczonych za zakup, jeśli zostały już wydane.
                    if wallet.points < benefit.points_earned:
                        raise ValueError('Brak wystarczającej liczby punktów do cofnięcia premii. Skontaktuj się z obsługą.')
                    LoyaltyWallet.objects.filter(pk=wallet.pk).update(points=F('points') - benefit.points_earned + benefit.points_used)
                    if benefit.voucher_id:
                        voucher = Voucher.objects.select_for_update().get(pk=benefit.voucher_id)
                        if voucher.used_by_id == request.user.pk and not voucher.active:
                            voucher.active = True
                            voucher.used_by = None
                            voucher.used_at = None
                            voucher.save(update_fields=['active', 'used_by', 'used_at'])
                BookingRefund.objects.create(booking=booking, payment=payment, amount=payment.amount, reason='Anulowanie przez klienta')
            booking.status = 'CANCELLED'
            booking.save(update_fields=['status'])
            SeatClaim.objects.filter(rezerwacja=booking).delete()
            RezerwowaneMiejsce.objects.filter(rezerwacja=booking).delete()
        if payment:
            messages.success(request, 'Zarejestrowano zwrot DEMO. Nie wykonano rzeczywistego przelewu.')
        else:
            messages.success(request, 'Nieopłacona rezerwacja została anulowana. Miejsca są ponownie dostępne.')
    except ValueError as error:
        messages.error(request, str(error))
    return redirect('rezerwacje')
