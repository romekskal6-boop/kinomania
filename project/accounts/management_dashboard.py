"""Raporty DEMO dla menedżera, wyłącznie na podstawie danych w bazie."""
from datetime import datetime, timedelta
from decimal import Decimal
from django.contrib.auth.decorators import login_required
from django.db.models import Count, Sum, F, Q
from django.db.models.functions import TruncDate
from django.http import HttpResponse
import csv
from django.http import HttpResponseForbidden
from django.shortcuts import render
from django.utils import timezone
from .owner_access import is_owner
from .models import Payment, BookingRefund, Rezerwacja, Seans, SeatClaim, TicketEntry, Voucher, Promotion, PromotionRedemption, LoyaltyWallet, BookingBenefit, ShopProduct, OrderItem, Sala, Miejsce
from .schedule import conflicts_in_range, runtime_minutes

def manager_only(user):
    return is_owner(user)


def sales_rows(start, end):
    """Jedno źródło danych dla wykresu i eksportu; grupowanie po lokalnej dacie."""
    paid = (Payment.objects.filter(paid_at__date__range=(start,end))
            .annotate(day=TruncDate('paid_at', tzinfo=timezone.get_current_timezone()))
            .values('day').annotate(amount=Sum('amount'), orders=Count('pk')))
    refunded = (BookingRefund.objects.filter(created_at__date__range=(start,end))
                .annotate(day=TruncDate('created_at', tzinfo=timezone.get_current_timezone()))
                .values('day').annotate(amount=Sum('amount'), orders=Count('pk')))
    payments = {x['day']:x for x in paid}
    refunds = {x['day']:x for x in refunded}
    result = []
    for n in range((end-start).days+1):
        day=start+timedelta(days=n)
        gross=payments.get(day,{}).get('amount') or Decimal('0.00')
        returned=refunds.get(day,{}).get('amount') or Decimal('0.00')
        result.append({'day':day,'gross':gross,'returned':returned,'net':gross-returned,
                       'orders':payments.get(day,{}).get('orders',0),
                       'refunds':refunds.get(day,{}).get('orders',0)})
    return result


@login_required
def export_sales_csv(request):
    if not manager_only(request.user):
        return HttpResponseForbidden('Brak uprawnień.')
    today=timezone.localdate()
    days=7 if request.GET.get('days')=='7' else 30
    rows=sales_rows(today-timedelta(days=days-1),today)
    response=HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition']='attachment; filename="kinomania_sprzedaz_demo.csv"'
    response.write('\ufeff')
    writer=csv.writer(response, delimiter=';')
    writer.writerow(['Data','Płatności','Wpływy brutto PLN','Zwroty liczba','Zwroty PLN','Saldo PLN'])
    for r in rows:
        writer.writerow([r['day'].isoformat(), r['orders'], f"{r['gross']:.2f}", r['refunds'], f"{r['returned']:.2f}", f"{r['net']:.2f}"] )
    return response


@login_required
def manager_dashboard(request):
    if not manager_only(request.user):
        return HttpResponseForbidden('Panel menedżera dostępny tylko dla administratora kina.')
    today = timezone.localdate()
    days = 7 if request.GET.get('days') == '7' else 30
    start = today - timedelta(days=days-1)
    paid = Payment.objects.filter(paid_at__date__gte=start, paid_at__date__lte=today)
    refunds = BookingRefund.objects.filter(created_at__date__gte=start, created_at__date__lte=today)
    gross = paid.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    returned = refunds.aggregate(total=Sum('amount'))['total'] or Decimal('0.00')
    # Dane DEMO: przychód netto to płatności pomniejszone o zwroty w wybranym okresie.
    popular = (Payment.objects.filter(paid_at__date__gte=start, paid_at__date__lte=today)
               .values('booking__seans__film__title').annotate(tickets=Count('id'), revenue=Sum('amount'))
               .order_by('-tickets', 'booking__seans__film__title')[:10])
    types = (Payment.objects.filter(paid_at__date__gte=start, paid_at__date__lte=today)
             .values('booking__benefit__ticket_type').annotate(sales=Count('id')).order_by('-sales'))
    upcoming = Seans.objects.filter(date__gte=today).select_related('film','sala').order_by('date','time')[:50]
    # Jedno grupowanie zamiast dwóch zapytań SQL na każdy seans.
    from .models import Miejsce
    room_ids = {show.sala_id for show in upcoming if show.sala_id}
    room_sizes = dict(Miejsce.objects.filter(sala_id__in=room_ids).values('sala_id').annotate(n=Count('pk')).values_list('sala_id', 'n'))
    show_ids = [show.pk for show in upcoming]
    taken_by_show = dict(SeatClaim.objects.filter(seans_id__in=show_ids).values('seans_id').annotate(n=Count('pk')).values_list('seans_id', 'n'))
    occupancy = []
    for show in upcoming:
        total = room_sizes.get(show.sala_id, 0)
        taken = taken_by_show.get(show.pk, 0)
        occupancy.append({'show':show,'taken':taken,'total':total,'percentage':round(taken * 100 / total,1) if total else 0})
    clashes = conflicts_in_range(today, today+timedelta(days=14))[:30]
    calendar = [{'show':s,'end':(datetime.combine(s.date,s.time)+timedelta(minutes=runtime_minutes(s.film))).time(),
                 'runtime':runtime_minutes(s.film)} for s in
                Seans.objects.filter(date__range=(today,today+timedelta(days=6))).select_related('film__extra','sala').order_by('date','sala__nazwa','time')[:150]]
    trend=sales_rows(start,today)
    maximum=max((max(row['gross'],row['returned']) for row in trend),default=Decimal('0'))
    for row in trend:
        row['gross_pct']=round(float(row['gross']/maximum)*100,1) if maximum else 0
        row['refund_pct']=round(float(row['returned']/maximum)*100,1) if maximum else 0
    voucher_stats={'available':Voucher.objects.filter(active=True,used_at__isnull=True).count(),
                   'used':Voucher.objects.filter(used_at__isnull=False).count()}
    empty_shows=[x for x in occupancy if x['taken']==0]
    promotion_stats={'campaigns':Promotion.objects.count(),'active':Promotion.objects.filter(active=True).count(),'redemptions':PromotionRedemption.objects.count(),'saved':PromotionRedemption.objects.aggregate(s=Sum('amount'))['s'] or Decimal('0.00')}
    loyalty_stats = {'members': LoyaltyWallet.objects.count(),
                     'available_points': LoyaltyWallet.objects.aggregate(s=Sum('points'))['s'] or 0,
                     'earned_points': BookingBenefit.objects.filter(booking__payment__isnull=False).aggregate(s=Sum('points_earned'))['s'] or 0}
    customer_stats = {'paying_customers': paid.values('booking__user_id').distinct().count(), 'repeat_customers': paid.values('booking__user_id').annotate(n=Count('pk')).filter(n__gt=1).count()}
    monthly = list(Payment.objects.filter(paid_at__year=today.year).annotate(month=__import__('django.db.models.functions', fromlist=['TruncMonth']).TruncMonth('paid_at')).values('month').annotate(revenue=Sum('amount'), transactions=Count('pk')).order_by('month'))
    # Centrum operacyjne 42.4: wskaźniki pochodzą wyłącznie z rzeczywistych danych DEMO.
    stock_alerts = list(ShopProduct.objects.filter(active=True, stock__lte=10).order_by('stock', 'name')[:15])
    inventory_stats = {'active': ShopProduct.objects.filter(active=True).count(),
                       'low_stock': ShopProduct.objects.filter(active=True, stock__lte=10).count(),
                       'sold_units': OrderItem.objects.filter(booking__payment__paid_at__date__range=(start, today)).aggregate(n=Sum('quantity'))['n'] or 0}
    refund_recent = (BookingRefund.objects.select_related('booking__seans__film')
                     .order_by('-created_at')[:10])
    rooms = []
    for room in Sala.objects.all().order_by('pk'):
        scheduled = Seans.objects.filter(sala=room, date__range=(today, today + timedelta(days=13))).count()
        rooms.append({'name': room.nazwa, 'shows': scheduled,
                      'seats': Miejsce.objects.filter(sala=room).count()})
    return render(request,'manager_dashboard.html',{
        'inventory_stats':inventory_stats,'stock_alerts':stock_alerts,'refund_recent':refund_recent,'rooms':rooms,
        'start':start,'today':today,'gross':gross,'returned':returned,'net':gross-returned,
        'average_order': (gross / paid.count()) if paid.exists() else Decimal('0.00'), 'payments_count':paid.count(),'refunds_count':refunds.count(),
        'bookings_count':Rezerwacja.objects.filter(data_rezerwacji__date__gte=start,data_rezerwacji__date__lte=today).count(),
        'entries_count':TicketEntry.objects.filter(checked_at__date__gte=start,checked_at__date__lte=today).count(),
        'popular':popular,'types':types,'occupancy':occupancy,'clashes':clashes,'calendar':calendar,
        'trend':trend,'days':days,'customer_stats':customer_stats,'monthly':monthly,'voucher_stats':voucher_stats,'promotion_stats':promotion_stats,'empty_shows':empty_shows,'loyalty_stats':loyalty_stats,
    })
