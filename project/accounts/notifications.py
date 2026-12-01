"""Powiadomienia lokalne: własność, POST i ustawienia użytkownika."""
from datetime import datetime, timedelta
from django.contrib.auth.decorators import login_required
from django.db.models import Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST
from .models import NotificationPreference, UserNotification, Rezerwacja, LoyaltyWallet, Voucher


def notify(user, kind, title, body='', link=''):
    preferences, _ = NotificationPreference.objects.get_or_create(user=user)
    if not getattr(preferences, {'purchase':'purchases', 'refund':'refunds', 'support':'support', 'reminder':'reminders'}[kind]):
        return None
    return UserNotification.objects.create(user=user, kind=kind, title=title, body=body, link=link)


@login_required
def center(request):
    notes = UserNotification.objects.filter(user=request.user)
    prefs, _ = NotificationPreference.objects.get_or_create(user=request.user)
    return render(request, 'notification_center.html', {'notes':notes[:100], 'unread_count':notes.filter(read_at__isnull=True).count(), 'prefs':prefs})


@login_required
@require_POST
def mark_read(request, notification_id):
    note = get_object_or_404(UserNotification, pk=notification_id, user=request.user)
    if note.read_at is None:
        note.read_at = timezone.now()
        note.save(update_fields=['read_at'])
    return redirect('notification_center')


@login_required
@require_POST
def mark_all_read(request):
    UserNotification.objects.filter(user=request.user, read_at__isnull=True).update(read_at=timezone.now())
    return redirect('notification_center')


@login_required
@require_POST
def preferences(request):
    pref, _ = NotificationPreference.objects.get_or_create(user=request.user)
    pref.purchases = request.POST.get('purchases') == 'on'
    pref.refunds = request.POST.get('refunds') == 'on'
    pref.support = request.POST.get('support') == 'on'
    pref.reminders = request.POST.get('reminders') == 'on'
    pref.save(update_fields=['purchases', 'refunds', 'support', 'reminders'])
    return redirect('notification_center')


def upcoming_bookings(user):
    now = timezone.localtime()
    until = now + timedelta(hours=48)
    result = []
    qs = Rezerwacja.objects.filter(user=user, status='ACTIVE', seans__date__range=(now.date(), until.date())).select_related('seans__film').order_by('seans__date','seans__time')
    for booking in qs:
        start = timezone.make_aware(datetime.combine(booking.seans.date, booking.seans.time), timezone.get_current_timezone())
        if now <= start <= until:
            result.append(booking)
    return result
