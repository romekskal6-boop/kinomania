"""Centrum obsługi: bezpieczny dostęp właściciela i pracownika do zgłoszeń."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import Http404, HttpResponseForbidden, HttpResponseNotAllowed
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from .models import ContactMessage, SupportReply

STATUSES = {'NEW', 'IN_PROGRESS', 'ANSWERED', 'CLOSED'}


def _staff(user):
    return user.is_authenticated and user.is_active and user.is_staff


@login_required
def my_tickets(request):
    tickets = ContactMessage.objects.filter(user=request.user).order_by('-created_at')
    unread = tickets.filter(status='ANSWERED').count()
    return render(request, 'support_my_tickets.html', {'tickets': tickets, 'unread': unread})


@login_required
def staff_tickets(request):
    if not _staff(request.user):
        return HttpResponseForbidden('Panel zgłoszeń dostępny tylko dla obsługi.')
    status = request.GET.get('status', '').strip().upper()
    tickets = ContactMessage.objects.select_related('user').order_by('-created_at')
    if status in STATUSES:
        tickets = tickets.filter(status=status)
    return render(request, 'support_staff_tickets.html', {'tickets': tickets[:150], 'selected_status': status, 'statuses': ContactMessage._meta.get_field('status').choices})


@login_required
def ticket_detail(request, ticket_id):
    ticket = get_object_or_404(ContactMessage.objects.select_related('user'), pk=ticket_id)
    staff = _staff(request.user)
    if not staff and ticket.user_id != request.user.pk:
        raise Http404('Nie znaleziono zgłoszenia.')
    if request.method == 'POST':
        if not staff:
            return HttpResponseForbidden('Odpowiedzi i statusy zmienia tylko obsługa.')
        body = request.POST.get('body', '').strip()
        new_status = request.POST.get('status', '').strip().upper()
        if new_status not in STATUSES or len(body) > 5000:
            messages.error(request, 'Niepoprawny status lub za długa odpowiedź.')
        elif not body and new_status == ticket.status:
            messages.error(request, 'Wpisz odpowiedź lub zmień status.')
        else:
            with transaction.atomic():
                ticket = ContactMessage.objects.select_for_update().get(pk=ticket.pk)
                if body:
                    SupportReply.objects.create(ticket=ticket, author=request.user, body=body)
                    # Odpowiedź jest widoczna dla klienta w Moich zgłoszeniach.
                    if new_status == 'NEW':
                        new_status = 'ANSWERED'
                ticket.status = new_status
                ticket.resolved = new_status == 'CLOSED'
                ticket.save(update_fields=['status', 'resolved', 'updated_at'])
            messages.success(request, 'Zgłoszenie zostało zaktualizowane.')
            return redirect('support_ticket_detail', ticket_id=ticket.pk)
    return render(request, 'support_ticket_detail.html', {
        'ticket': ticket, 'staff': staff, 'replies': ticket.replies.select_related('author'),
        'statuses': ContactMessage._meta.get_field('status').choices,
    })
