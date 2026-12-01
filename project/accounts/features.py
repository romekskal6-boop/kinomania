from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Avg, Count, Q
from django.http import HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST
from .models import Film, FilmInteraction, Seans
from .curation import public_films
from django.utils import timezone


def catalog(request):
    films = public_films(Film.objects.select_related('extra').prefetch_related('gatunki')).annotate(avg_rating=Avg('interactions__rating'), rating_count=Count('interactions__rating')).order_by('-premiere_date', 'title')
    q = request.GET.get('q','').strip()[:100]
    genre = request.GET.get('genre','').strip()[:80]
    order = request.GET.get('sort','new')
    if q: films = films.filter(Q(title__icontains=q)|Q(description__icontains=q)|Q(extra__genre__icontains=q)|Q(gatunki__nazwa__icontains=q)).distinct()
    if genre: films = films.filter(Q(gatunki__nazwa__iexact=genre)|Q(extra__genre__icontains=genre)).distinct()
    if order == 'title': films = films.order_by('title')
    elif order == 'rated': films = films.order_by('-avg_rating','title')
    genres = sorted(set([x for x in public_films(Film.objects).values_list('gatunki__nazwa', flat=True) if x] + [x.strip() for v in public_films(Film.objects).exclude(extra__genre='').values_list('extra__genre',flat=True) if v for x in v.split(',') if x.strip()]))
    return render(request,'portal/catalog.html',{'page':Paginator(films,12).get_page(request.GET.get('page')),'q':q,'genre':genre,'genres':genres,'sort':order})


def film_detail(request, pk):
    film = get_object_or_404(Film.objects.select_related('extra', 'rezyser').prefetch_related('aktorzy', 'gatunki'),pk=pk)
    interaction = FilmInteraction.objects.filter(user=request.user,film=film).first() if request.user.is_authenticated else None
    reviews = FilmInteraction.objects.filter(film=film).exclude(review='').select_related('user').order_by('-updated_at')[:30]
    related = Film.objects.exclude(pk=pk).order_by('-premiere_date')[:6]
    return render(request,'portal/detail.html',{'film':film,'interaction':interaction,'reviews':reviews,'related':related,'screenings':Seans.objects.filter(film=film, date__gte=timezone.localdate()).select_related('sala').order_by('date','time')[:12]})

@login_required
@require_POST
def interact(request,pk):
    film=get_object_or_404(Film,pk=pk)
    obj,_=FilmInteraction.objects.get_or_create(user=request.user,film=film)
    action=request.POST.get('action')
    if action=='favorite': obj.favorite=not obj.favorite
    elif action=='watchlist': obj.watchlist=not obj.watchlist
    elif action=='review':
        raw=request.POST.get('rating','').strip()
        if raw and (not raw.isdigit() or not 1<=int(raw)<=10): return HttpResponseBadRequest('Ocena musi być od 1 do 10.')
        obj.rating=int(raw) if raw else None
        obj.review=request.POST.get('review','').strip()[:3000]
    else: return HttpResponseBadRequest('Nieznana operacja')
    obj.save()
    messages.success(request,'Zapisano zmiany.')
    return redirect('film_detail',pk=pk)

@login_required
def profile(request):
    entries=FilmInteraction.objects.filter(user=request.user).select_related('film').order_by('-updated_at')
    from .models import Rezerwacja, LoyaltyWallet, Voucher, UserNotification
    from .notifications import upcoming_bookings
    bookings = Rezerwacja.objects.filter(user=request.user).select_related('seans__film').order_by('-data_rezerwacji')[:8]
    wallet = LoyaltyWallet.objects.filter(user=request.user).first()
    vouchers = Voucher.objects.filter(used_by=request.user, active=True, used_at__isnull=True)
    unread = UserNotification.objects.filter(user=request.user, read_at__isnull=True).count()
    return render(request,'portal/profile.html',{'entries':entries,'favorites':entries.filter(favorite=True),'watchlist':entries.filter(watchlist=True),'recent_bookings':bookings,'wallet_points':wallet.points if wallet else 0,'vouchers':vouchers,'unread_notifications':unread,'upcoming_bookings':upcoming_bookings(request.user)})
