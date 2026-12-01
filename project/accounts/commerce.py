from decimal import Decimal
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.db.models import F
from django.shortcuts import get_object_or_404, redirect, render
from django.http import JsonResponse
from django.utils import timezone
from .models import BookingBenefit, BookingRefund, LoyaltyWallet, Payment, Rezerwacja, Voucher
import secrets
from .models import Promotion, PromotionRedemption
from .promotions import find_promotion, promotion_discount

PRICES = {'normal': Decimal('25.00'), 'student': Decimal('19.00'), 'vip': Decimal('39.00'), 'family': Decimal('21.00')}
LABELS = {'normal':'Normalny', 'student':'Studencki', 'vip':'VIP', 'family':'Rodzinny'}

def price_for(booking, ticket_type, voucher=None, points=0, promo=None):
    count = booking.miejsca.count()
    if not count: raise ValueError('Brak wybranych miejsc.')
    if ticket_type not in PRICES: raise ValueError('Nieprawidłowy rodzaj biletu.')
    if ticket_type == 'family' and count < 3: raise ValueError('Bilet rodzinny wymaga co najmniej 3 miejsc.')
    tickets = PRICES[ticket_type] * count
    extras = sum((x.unit_price*x.quantity for x in booking.extras.all()), Decimal('0'))
    subtotal = tickets + extras
    voucher_discount = min(voucher.value, subtotal) if voucher else Decimal('0')
    promo_discount = promotion_discount(promo, subtotal) if not voucher else Decimal('0')
    points_discount = min(Decimal(points)/Decimal('10'), subtotal-voucher_discount-promo_discount)
    return subtotal, voucher_discount+promo_discount+points_discount, subtotal-voucher_discount-promo_discount-points_discount

@login_required
def checkout_v9(request, booking_id):
    booking = get_object_or_404(Rezerwacja.objects.select_related('seans__film'),pk=booking_id,user=request.user)
    from .seat_holds import expire_holds, is_expired
    expire_holds(booking.seans_id)
    booking.refresh_from_db()
    if booking.status == 'CANCELLED':
        messages.error(request, 'Anulowana rezerwacja nie może zostać opłacona.')
        return redirect('rezerwacje')
    if Payment.objects.filter(booking=booking).exists(): return redirect('ticket',booking_id=booking.pk)
    wallet,_=LoyaltyWallet.objects.get_or_create(user=request.user)
    data=request.POST if request.method=='POST' else request.GET
    ticket_type=data.get('ticket_type','normal')
    if ticket_type not in PRICES: ticket_type='normal'
    code=data.get('voucher','').strip().upper()[:32]
    voucher=Voucher.objects.filter(code=code,active=True,used_at__isnull=True).first() if code else None
    promo_code=data.get('promo_code','').strip().upper()[:32]
    promo=find_promotion(promo_code)
    try: points=int(data.get('points','0') or '0')
    except ValueError: points=-1
    if request.method=='POST':
        if code and promo_code: messages.error(request,'Nie można łączyć vouchera z kodem promocyjnym.')
        # Nieaktywny kod promocyjny pomijamy; zamówienie można opłacić bez rabatu.
        elif code and not voucher: messages.error(request,'Kod vouchera jest nieprawidłowy lub został wykorzystany.')
        elif promo_code and not promo: messages.error(request,'Kod promocyjny jest nieprawidłowy, wygasł lub wyczerpał limit.')
        elif points<0 or points>wallet.points: messages.error(request,'Niewystarczająca liczba punktów.')
        elif points%10: messages.error(request,'Punkty wykorzystuj w wielokrotnościach 10.')
        elif data.get('method') not in ('card','blik'): messages.error(request,'Wybierz metodę płatności.')
        elif data.get('method')=='blik' and (len(data.get('blik_code',''))!=6 or not data.get('blik_code','').isdigit()): messages.error(request,'Testowy BLIK musi mieć 6 cyfr.')
        else:
            try:
                with transaction.atomic():
                    booking=Rezerwacja.objects.select_for_update().get(pk=booking.pk,user=request.user)
                    if Payment.objects.filter(booking=booking).exists(): return redirect('ticket',booking_id=booking.pk)
                    if booking.status != "ACTIVE" or is_expired(booking):
                        raise ValueError("Blokada miejsc wygasła. Wybierz miejsca ponownie.")
                    wallet=LoyaltyWallet.objects.select_for_update().get(pk=wallet.pk)
                    if wallet.points<points: raise ValueError('Niewystarczająca liczba punktów.')
                    if voucher:
                        voucher=Voucher.objects.select_for_update().get(pk=voucher.pk,active=True,used_at__isnull=True)
                    if promo:
                        # Ponowna walidacja i atomowe zwiększenie licznika użyć.
                        promo = find_promotion(promo_code)
                        if not promo:
                            raise ValueError('Kod promocyjny nie jest już dostępny.')
                        from django.db.models import F as Field
                        changed = Promotion.objects.filter(pk=promo.pk, active=True, starts_at__lte=timezone.now(), ends_at__gte=timezone.now(), uses__lt=Field('usage_limit')).update(uses=Field('uses')+1)
                        if not changed:
                            raise ValueError('Limit kodu promocyjnego został wyczerpany.')
                    subtotal,discount,total=price_for(booking,ticket_type,voucher,points,promo)
                    if points: LoyaltyWallet.objects.filter(pk=wallet.pk).update(points=F('points')-points)
                    if voucher:
                        voucher.active=False; voucher.used_by=request.user; voucher.used_at=timezone.now(); voucher.save(update_fields=['active','used_by','used_at'])
                    earned=int(total // Decimal('5'))
                    BookingBenefit.objects.create(booking=booking,ticket_type=ticket_type,voucher=voucher,points_used=points,points_earned=earned,discount=discount)
                    if promo:
                        PromotionRedemption.objects.create(promotion=promo, booking=booking, user=request.user, amount=promotion_discount(promo, subtotal))
                    Payment.objects.create(booking=booking,method=data['method'],amount=total,reference=secrets.token_hex(8).upper())
                    LoyaltyWallet.objects.filter(pk=wallet.pk).update(points=F('points')+earned)
                from .mailers import purchase_confirmation
                transaction.on_commit(lambda: purchase_confirmation(booking.pk))
                messages.success(request,'Płatność DEMO zakończona. Punkty KinoMania+ naliczone.')
                return redirect('ticket',booking_id=booking.pk)
            except (ValueError,Voucher.DoesNotExist) as e: messages.error(request,str(e) or 'Voucher niedostępny.')
    try: subtotal,discount,total=price_for(booking,ticket_type,voucher,max(0,min(points,wallet.points)) if points >= 0 and points % 10 == 0 else 0,promo if not voucher and not code else None)
    except ValueError: ticket_type='normal'; subtotal,discount,total=price_for(booking,ticket_type)
    extras_items = list(booking.extras.select_related('product').all())
    extras_subtotal = sum((item.unit_price * item.quantity for item in extras_items), Decimal('0.00'))
    ticket_subtotal = PRICES[ticket_type] * booking.miejsca.count()
    if request.method == 'GET' and request.GET.get('preview') == '1':
        return JsonResponse({'can_checkout':(not code or bool(voucher)) and not (code and promo_code) and points >= 0 and points <= wallet.points and points % 10 == 0 and not (ticket_type == 'family' and booking.miejsca.count() < 3),'voucher_discount':str(min(voucher.value, subtotal) if voucher else Decimal('0.00')),'promotion_discount':str(promotion_discount(promo,subtotal) if promo and not code else Decimal('0.00')),'points_discount':str(discount - (min(voucher.value, subtotal) if voucher else promotion_discount(promo,subtotal) if promo and not code else Decimal('0.00'))),'ticket_subtotal':str(ticket_subtotal),'extras_subtotal':str(extras_subtotal),'subtotal':str(subtotal),'discount':str(discount),'amount':str(total),'ticket_type':ticket_type,'voucher_valid':not code or bool(voucher),'promo_valid':(not promo_code or bool(promo)) and not (promo_code and code),'points_valid':points >= 0 and points <= wallet.points and points % 10 == 0})
    return render(request,'checkout9.html',{'extras_items':extras_items,'extras_subtotal':extras_subtotal,'ticket_subtotal':ticket_subtotal,'booking':booking,'count':booking.miejsca.count(),'wallet':wallet,'prices':PRICES,'labels':LABELS,'ticket_type':ticket_type,'code':code,'promo_code':promo_code,'points':max(0,points),'subtotal':subtotal,'discount':discount,'amount':total})

@login_required
def club_account(request):
    wallet,_=LoyaltyWallet.objects.get_or_create(user=request.user)
    history=BookingBenefit.objects.filter(booking__user=request.user).select_related('booking__seans__film').order_by('-booking__data_rezerwacji')[:12]
    from .loyalty_levels import level_for_user
    from .models import RewardRedemption
    rewards=RewardRedemption.objects.filter(user=request.user).select_related('voucher').order_by('-created_at')[:15]
    return render(request,'club_account.html',{'wallet':wallet,'history':history,'level':level_for_user(request.user),'rewards':rewards})


@login_required
def redeem_reward(request):
    """Atomowa wymiana 100 punktów na voucher DEMO 10 PLN."""
    from django.views.decorators.http import require_POST
    from .models import RewardRedemption
    from django.contrib import messages
    if request.method != 'POST':
        return redirect('club_account')
    with transaction.atomic():
        wallet, _ = LoyaltyWallet.objects.get_or_create(user=request.user)
        # Warunkowy UPDATE zapobiega zejściu salda poniżej zera również przy równoległych żądaniach.
        changed = LoyaltyWallet.objects.filter(pk=wallet.pk, points__gte=100).update(points=F('points')-100)
        if not changed:
            messages.error(request, 'Potrzebujesz co najmniej 100 punktów.')
            return redirect('club_account')
        code='KMPLUS-'+secrets.token_hex(10).upper()
        voucher=Voucher.objects.create(code=code,value=Decimal('10.00'),active=True)
        RewardRedemption.objects.create(user=request.user,voucher=voucher,points_spent=100)
    messages.success(request, 'Voucher 10 zł jest gotowy. Kod znajdziesz poniżej.')
    return redirect('club_account')
