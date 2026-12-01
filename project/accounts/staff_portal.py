"""Panel obsługi i jednorazowa kontrola biletów QR."""
from django.contrib.auth.decorators import login_required
from django.core import signing
from django.db import IntegrityError, transaction
from django.http import HttpResponseForbidden, HttpResponseNotAllowed
from django.shortcuts import render
from django.utils import timezone
from .models import Rezerwacja, Payment, TicketEntry, Seans, SeatClaim


def _staff(request):
    return request.user.is_authenticated and request.user.is_active and request.user.is_staff


@login_required
def dashboard(request):
    if not _staff(request):
        return HttpResponseForbidden('Panel dostępny tylko dla obsługi kina.')
    query = request.GET.get('q', '').strip()[:80]
    bookings = Rezerwacja.objects.select_related('user', 'seans__film', 'seans__sala').order_by('-pk')
    if query:
        if query.isdecimal():
            bookings = bookings.filter(pk=int(query))
        else:
            bookings = bookings.filter(user__username__icontains=query)
    shows = Seans.objects.filter(date__gte=timezone.localdate()).select_related('film', 'sala').order_by('date','time')[:25]
    occupancy = []
    for show in shows:
        occupancy.append({'show': show, 'taken': SeatClaim.objects.filter(seans=show).count(), 'total': show.sala.miejsca.count() if show.sala_id else 0})
    return render(request, 'staff_dashboard.html', {'bookings': bookings[:50], 'occupancy': occupancy, 'q': query, 'entries': TicketEntry.objects.select_related('checked_by', 'booking__seans__film').order_by('-checked_at')[:30]})


@login_required
def verify_ticket(request):
    if not _staff(request):
        return HttpResponseForbidden('Kontrola dostępna tylko dla obsługi kina.')
    if request.method not in ('GET', 'POST'):
        return HttpResponseNotAllowed(['GET', 'POST'])
    token = (request.POST if request.method == 'POST' else request.GET).get('token', '')
    booking = payment = None
    valid = False
    error = ''
    if token:
        try:
            payload = signing.loads(token, salt='kinomania-ticket-v1', max_age=60 * 60 * 24 * 14)
            booking = Rezerwacja.objects.select_related('seans__film').get(pk=payload['booking'])
            payment = Payment.objects.get(pk=payload['payment'], booking=booking)
            valid = booking.status == 'ACTIVE' and not hasattr(payment, 'refund') and not TicketEntry.objects.filter(booking=booking).exists()
            if not valid:
                error = 'Bilet anulowany, zwrócony lub już wykorzystany.'
        except (signing.BadSignature, signing.SignatureExpired, Rezerwacja.DoesNotExist, Payment.DoesNotExist, KeyError, TypeError, ValueError):
            error = 'Nieprawidłowy lub wygasły kod QR.'
    if request.method == 'POST':
        if valid:
            try:
                with transaction.atomic():
                    locked = Rezerwacja.objects.select_for_update().get(pk=booking.pk)
                    if locked.status != 'ACTIVE' or hasattr(payment, 'refund') or TicketEntry.objects.filter(booking=locked).exists():
                        valid = False
                        error = 'Bilet nie jest już ważny.'
                    else:
                        TicketEntry.objects.create(booking=locked, payment=payment, checked_by=request.user)
            except IntegrityError:
                valid = False
                error = 'Bilet został już wykorzystany.'
        if valid:
            return render(request, 'verify_ticket.html', {'valid': True, 'admitted': True, 'booking': booking, 'payment': payment, 'token': token})
        return render(request, 'verify_ticket.html', {'valid': False, 'error': error or 'Brak ważnego kodu.', 'token': token}, status=400)
    # Pusty formularz GET jest poprawny (200), lecz przesłany nieważny token to błąd (400).
    return render(request, 'verify_ticket.html', {'valid': valid, 'error': error, 'booking': booking, 'payment': payment, 'token': token}, status=400 if token and not valid else 200)
