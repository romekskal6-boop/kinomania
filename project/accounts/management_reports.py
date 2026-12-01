"""KinoMania 42.4: eksporty operacyjne, tylko dla właściciela (DEMO)."""
import csv
from datetime import timedelta
from django.contrib.auth.decorators import login_required
from django.db.models import Count
from django.http import HttpResponse, HttpResponseForbidden
from django.utils import timezone
from .owner_access import is_owner
from .models import Seans, Miejsce, SeatClaim, Payment, BookingRefund, Rezerwacja, ShopProduct


def _csv(filename, headers, rows):
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = f'attachment; filename="{filename}"'
    response.write('\ufeff')
    writer = csv.writer(response, delimiter=';')
    writer.writerow(headers)
    writer.writerows(rows)
    return response


def _period(request):
    days = 7 if request.GET.get('days') == '7' else 30
    end = timezone.localdate()
    return end - timedelta(days=days - 1), end


@login_required
def export_schedule_csv(request):
    if not is_owner(request.user):
        return HttpResponseForbidden('Brak uprawnień.')
    start = timezone.localdate()
    end = start + timedelta(days=13)
    shows = (Seans.objects.filter(date__range=(start, end))
             .select_related('film', 'sala').order_by('date', 'time', 'pk')[:3000])
    return _csv('kinomania_repertuar_demo.csv',
                ['Data', 'Godzina', 'Film', 'Sala', 'Cena bazowa PLN'],
                ((s.date.isoformat(), s.time.strftime('%H:%M'), s.film.title,
                  s.sala.nazwa if s.sala else 'Nieprzypisana', f'{s.cena:.2f}') for s in shows))


@login_required
def export_occupancy_csv(request):
    if not is_owner(request.user):
        return HttpResponseForbidden('Brak uprawnień.')
    start = timezone.localdate()
    shows = list(Seans.objects.filter(date__range=(start, start + timedelta(days=13)))
                 .select_related('film', 'sala').order_by('date', 'time', 'pk')[:3000])
    room_ids = {s.sala_id for s in shows if s.sala_id}
    capacities = dict(Miejsce.objects.filter(sala_id__in=room_ids).values('sala_id')
                      .annotate(n=Count('pk')).values_list('sala_id', 'n'))
    occupied = dict(SeatClaim.objects.filter(seans_id__in=[s.pk for s in shows])
                    .values('seans_id').annotate(n=Count('pk')).values_list('seans_id', 'n'))
    rows = []
    for s in shows:
        capacity = capacities.get(s.sala_id, 0)
        taken = occupied.get(s.pk, 0)
        percent = f'{taken * 100 / capacity:.1f}' if capacity else '0.0'
        rows.append((s.date.isoformat(), s.time.strftime('%H:%M'), s.film.title,
                     s.sala.nazwa if s.sala else 'Nieprzypisana', capacity, taken,
                     max(capacity - taken, 0), percent))
    return _csv('kinomania_oblozenie_demo.csv',
                ['Data', 'Godzina', 'Film', 'Sala', 'Pojemność', 'Zajęte', 'Wolne', 'Obłożenie %'], rows)


@login_required
def export_transactions_csv(request):
    if not is_owner(request.user):
        return HttpResponseForbidden('Brak uprawnień.')
    start, end = _period(request)
    payments = (Payment.objects.filter(paid_at__date__range=(start, end))
                .select_related('booking__seans__film', 'booking__user')
                .order_by('-paid_at', '-pk')[:5000])
    rows = ((p.paid_at.strftime('%Y-%m-%d %H:%M'), p.reference,
             p.booking.seans.film.title, p.booking.ilosc_miejsc,
             p.get_method_display(), f'{p.amount:.2f}') for p in payments)
    return _csv('kinomania_transakcje_demo.csv',
                ['Data', 'Referencja', 'Film', 'Miejsca deklarowane', 'Metoda DEMO', 'Kwota PLN'], rows)


@login_required
def export_refunds_csv(request):
    if not is_owner(request.user):
        return HttpResponseForbidden('Brak uprawnień.')
    start, end = _period(request)
    refunds = (BookingRefund.objects.filter(created_at__date__range=(start, end))
               .select_related('booking__seans__film', 'payment').order_by('-created_at', '-pk')[:5000])
    rows = ((r.created_at.strftime('%Y-%m-%d %H:%M'), r.payment.reference,
             r.booking.seans.film.title, f'{r.amount:.2f}', r.reason) for r in refunds)
    return _csv('kinomania_zwroty_demo.csv',
                ['Data', 'Referencja', 'Film', 'Kwota zwrotu PLN', 'Powód'], rows)


@login_required
def export_inventory_csv(request):
    if not is_owner(request.user):
        return HttpResponseForbidden('Brak uprawnień.')
    products = ShopProduct.objects.all().order_by('category', 'name', 'pk')
    rows = ((p.get_category_display(), p.name, f'{p.price:.2f}', p.stock,
             'Tak' if p.active else 'Nie') for p in products)
    return _csv('kinomania_asortyment_demo.csv',
                ['Kategoria', 'Produkt', 'Cena PLN', 'Stan', 'Aktywny'], rows)
