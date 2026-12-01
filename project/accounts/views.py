from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render, get_object_or_404
from django.db import transaction
from django.db.models import Q
from django.utils import timezone
from datetime import datetime, timedelta
from .tmdb import get_upcoming_movies
from .curation import public_films
from .forms import RegisterForm, RezerwacjaForm
from .models import (
    Sala,
    Film,
    Miejsce,
    Rezerwacja,
    RezerwowaneMiejsce,
    Seans,
    SeatClaim,
    Payment,
)


def register(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("profile")
    else:
        form = RegisterForm()

    return render(
        request,
        "registration/register.html",
        {"form": form},
    )


def repertuar(request):
    query = request.GET.get("q", "").strip()[:100]
    gatunek = request.GET.get("gatunek", "").strip()
    filmy = public_films(Film.objects.select_related("rezyser", "extra").prefetch_related("gatunki", "aktorzy")).order_by("title")
    if query:
        filmy = filmy.filter(Q(title__icontains=query) | Q(description__icontains=query))
    if gatunek.isdigit():
        filmy = filmy.filter(gatunki__pk=int(gatunek))
    from .models import Gatunek
    return render(request, "repertuar.html", {
        "filmy": filmy.distinct(), "query": query, "gatunek_id": gatunek,
        "gatunki_filtr": Gatunek.objects.order_by("nazwa"),
    })


def premiery(request):
    filmy = public_films(Film.objects.select_related("extra")).order_by("-premiere_date")

    return render(
        request,
        "premiery.html",
        {"filmy": filmy},
    )


def seanse(request):
    from datetime import date
    film_id = request.GET.get("film", "")
    data = request.GET.get("data", "")
    wszystkie_seanse = Seans.objects.select_related("film", "sala").filter(date__gte=timezone.localdate())
    if film_id.isdigit():
        wszystkie_seanse = wszystkie_seanse.filter(film_id=int(film_id))
    if data:
        try:
            selected_date = date.fromisoformat(data)
            wszystkie_seanse = wszystkie_seanse.filter(date=selected_date)
        except ValueError:
            data = ""
    return render(request, "seanse.html", {
        "seanse": wszystkie_seanse.order_by("date", "time"),
        "filmy_filtr": Film.objects.order_by("title"),
        "selected_film": film_id, "selected_date": data,
    })

@login_required
def rezerwacje(request):

    rezerwacje_usera = Rezerwacja.objects.filter(
        user=request.user
    ).select_related(
        "seans",
        "seans__film", "seans__sala"
    ).prefetch_related("miejsca__miejsce", "extras__product").order_by("-data_rezerwacji")
    paid_ids = set(Payment.objects.filter(booking__in=rezerwacje_usera).values_list("booking_id", flat=True))
    from .models import BookingRefund
    refunded_ids = set(BookingRefund.objects.filter(booking__in=rezerwacje_usera).values_list("booking_id", flat=True))
    for reservation in rezerwacje_usera:
        reservation.is_paid = reservation.pk in paid_ids
        reservation.is_refunded = reservation.pk in refunded_ids

    return render(
        request,
        "rezerwacje.html",
        {
            "rezerwacje": rezerwacje_usera
        }
    )


def cennik(request):
    return render(request, "cennik.html")


def kino(request):
    return render(request, "kino.html")


def home(request):
    import os
    from django.db.models import Count
    today = timezone.localdate()
    active_ids = list(Seans.objects.filter(date__gte=today).values_list('film_id', flat=True).distinct())
    active_films = list(Film.objects.filter(pk__in=active_ids).select_related('extra').order_by('-premiere_date'))
    catalog = active_films or list(Film.objects.select_related('extra').order_by('-premiere_date')[:80])
    # A curated presentation, without deleting any film or changing existing reservations.
    excluded = ('concert', 'tour', 'unshatter', 'linkin park', 'seventeen', 'act:tomorrow', 'hyde', 'ali g', 'syrenka picassa', 'k-pop', 'kpop')
    def cinema_score(f):
        title = f.title.lower()
        is_concert = any(word in title for word in excluded)
        extra = getattr(f, 'extra', None)
        has_trailer = bool(getattr(extra, 'trailer_key', ''))
        has_backdrop = bool(getattr(extra, 'backdrop_url', ''))
        has_description = bool(f.description and len(f.description.strip()) >= 65)
        return (not is_concert, has_description, has_trailer, has_backdrop, f.title.isascii(), f.premiere_date or today)
    curated = sorted(catalog, key=cinema_score, reverse=True)
    films = curated[:20]
    preferred_id = os.getenv('KINOMANIA_HERO_FILM_ID', '').strip()
    hero = next((f for f in catalog if str(f.pk) == preferred_id), None)
    if hero is None:
        hero = next((f for f in curated if cinema_score(f)[:3] == (True, True, True)), None)
    if hero is None:
        hero = next((f for f in curated if cinema_score(f)[:2] == (True, True)), None)
    if hero is None:
        hero = curated[0] if curated else None
    premieres = get_upcoming_movies()
    stats = {'films': len(films), 'shows': Seans.objects.filter(date=today).count(), 'rooms': Sala.objects.count(), 'bookings': Rezerwacja.objects.count()}
    return render(request, 'home.html', {'films': films, 'hero': hero, 'premieres': premieres, 'stats': stats})

def nowa_rezerwacja(request):
    """Compatibility redirect: all booking flows use the modern wizard."""
    return redirect('booking_start')


@login_required
def wybor_miejsc(request, seans_id):
    seans = get_object_or_404(Seans.objects.select_related("sala", "film"), pk=seans_id)
    if seans.sala_id is None:
        messages.error(request, "Do tego seansu nie przypisano sali.")
        return redirect("seanse")
    if timezone.make_aware(datetime.combine(seans.date, seans.time), timezone.get_current_timezone()) < timezone.now():
        messages.error(request, "Nie można rezerwować miejsc na zakończony seans.")
        return redirect("seanse")
    from .seat_holds import expire_holds, HOLD_MINUTES
    expire_holds(seans.pk)
    if request.method == "POST":
        raw = request.POST.get("selected_seats", "")
        names = [x.strip() for x in raw.split(",") if x.strip()]
        if not names or len(names) != len(set(names)) or len(names) > 20:
            messages.error(request, "Wybierz od 1 do 20 różnych miejsc.")
        else:
            try:
                with transaction.atomic():
                    # SQLite serializuje zapisy; blokada i ponowna kontrola ograniczają wyścigi.
                    Seans.objects.select_for_update().get(pk=seans.pk)
                    seats = []
                    for name in names:
                        if len(name) < 2 or not name[0].isalpha() or not name[1:].isdigit():
                            raise ValueError("Nieprawidłowy numer miejsca.")
                        row, number = ord(name[0].upper()) - 64, int(name[1:])
                        seat = Miejsce.objects.get(sala=seans.sala, rzad=row, numer=number)
                        seats.append(seat)
                    occupied = SeatClaim.objects.filter(seans=seans, miejsce__in=seats).exists()
                    if occupied:
                        raise ValueError("Jedno z wybranych miejsc jest już zajęte. Wybierz inne.")
                    booking = Rezerwacja.objects.create(user=request.user, seans=seans, ilosc_miejsc=len(seats), hold_expires_at=timezone.now() + timedelta(minutes=HOLD_MINUTES))
                    SeatClaim.objects.bulk_create([SeatClaim(rezerwacja=booking, seans=seans, miejsce=seat) for seat in seats])
                    RezerwowaneMiejsce.objects.bulk_create([RezerwowaneMiejsce(rezerwacja=booking, miejsce=seat) for seat in seats])
                messages.success(request, "Rezerwacja została utworzona!")
                return redirect("booking_extras", booking_id=booking.pk)
            except (ValueError, Miejsce.DoesNotExist) as exc:
                messages.error(request, str(exc) if isinstance(exc, ValueError) else "Nie znaleziono wskazanego miejsca.")
            except Exception:
                import logging
                logging.getLogger(__name__).exception("Błąd zapisu rezerwacji miejsc")
                messages.error(request, "Nie udało się zapisać rezerwacji. Odśwież stronę i spróbuj ponownie.")
    seats = Miejsce.objects.filter(sala=seans.sala).order_by("rzad", "numer")
    occupied = set(SeatClaim.objects.filter(seans=seans).values_list("miejsce_id", flat=True))
    rows = {}
    for seat in seats:
        rows.setdefault(seat.rzad, []).append(seat)
    return render(request, "wybor_miejsc.html", {"seans": seans, "rzedy": rows, "zajete_miejsca": occupied})

def kontakt(request):
    from django.core.exceptions import ValidationError
    from django.core.validators import validate_email
    from .models import ContactMessage
    if request.method == "POST":
        name = request.POST.get('imie', '').strip()
        email = request.POST.get('email', '').strip()
        topic = request.POST.get('temat', '').strip()
        message = request.POST.get('wiadomosc', '').strip()
        allowed = {'Rezerwacja lub bilet', 'Płatność demonstracyjna', 'Konto użytkownika', 'Program KinoMania+', 'Problem techniczny', 'Inne pytanie'}
        try:
            validate_email(email)
            valid_email = True
        except ValidationError:
            valid_email = False
        if not (1 <= len(name) <= 120 and valid_email and topic in allowed and 10 <= len(message) <= 5000):
            messages.error(request, 'Sprawdź poprawność formularza i spróbuj ponownie.')
        else:
            ContactMessage.objects.create(name=name, email=email, topic=topic, message=message, user=request.user if request.user.is_authenticated else None)
            messages.success(request, 'Zgłoszenie zostało zapisane w systemie demonstracyjnym.')
            return redirect('kontakt')
    return render(request, "kontakt.html")

@login_required
def checkout(request, booking_id):
    from decimal import Decimal
    import secrets
    booking = get_object_or_404(Rezerwacja.objects.select_related('seans__film'), pk=booking_id, user=request.user)
    payment = Payment.objects.filter(booking=booking).first()
    count = booking.miejsca.count()
    amount = Decimal('25.00') * count + sum((x.unit_price * x.quantity for x in booking.extras.all()), Decimal('0.00'))
    if booking.status == "CANCELLED":
        messages.error(request, "Anulowana rezerwacja nie może zostać opłacona.")
        return redirect("rezerwacje")
    if request.method == 'POST' and not payment:
        method = request.POST.get('method')
        if method not in ('blik', 'card'):
            messages.error(request, 'Wybierz metodę płatności.')
        elif method == 'blik' and not (request.POST.get('blik_code','').isdigit() and len(request.POST.get('blik_code','')) == 6):
            messages.error(request, 'Kod demonstracyjny BLIK musi mieć 6 cyfr.')
        else:
            Payment.objects.create(booking=booking, method=method, amount=amount, reference=secrets.token_hex(8).upper())
            messages.success(request, 'Płatność demonstracyjna została zaakceptowana. To nie jest prawdziwa transakcja.')
            return redirect('ticket', booking_id=booking.pk)
    if payment:
        return redirect('ticket', booking_id=booking.pk)
    extras_items = list(booking.extras.select_related('product').all())
    for item in extras_items:
        item.line_total = item.unit_price * item.quantity
    return render(request, 'checkout.html', {'booking': booking, 'count': count, 'amount': amount, 'ticket_subtotal': Decimal('25.00') * count, 'extras_items': extras_items, 'extras_subtotal': sum((x.unit_price * x.quantity for x in booking.extras.all()), Decimal('0.00'))})


@login_required
def ticket(request, booking_id):
    booking = get_object_or_404(Rezerwacja.objects.select_related('seans__film','seans__sala'), pk=booking_id, user=request.user)
    payment = Payment.objects.filter(booking=booking).first()
    from django.core import signing
    from django.urls import reverse
    from urllib.parse import quote
    import io
    import qrcode
    token = signing.dumps({'booking': booking.pk, 'payment': payment.pk}, salt='kinomania-ticket-v1') if payment else None
    verify_url = request.build_absolute_uri(reverse('verify_ticket') + '?token=' + quote(token)) if token else None
    qr_svg = None
    if verify_url:
        try:
            from qrcode.image.svg import SvgPathImage
            qr_svg = qrcode.make(verify_url, image_factory=SvgPathImage).to_string().decode("utf-8")
        except (ImportError, AttributeError, ValueError):
            qr_svg = None
            messages.warning(request, "Nie udało się wygenerować QR. Dane biletu pozostają dostępne.")
    from decimal import Decimal
    extras_items = list(booking.extras.select_related('product').all())
    for item in extras_items:
        item.line_total = item.unit_price * item.quantity
    extras_subtotal = sum((item.line_total for item in extras_items), Decimal('0.00'))
    return render(request, 'ticket.html', {'booking': booking, 'payment': payment if booking.status == 'ACTIVE' else None, 'qr_svg': qr_svg, 'extras_items': extras_items, 'extras_subtotal': extras_subtotal})


def booking_start(request):
    from .models import Film
    from django.utils import timezone
    film_id = request.GET.get('film')
    films = Film.objects.order_by('title')
    selected = Film.objects.filter(pk=film_id).first() if film_id and film_id.isdigit() else None
    shows = Seans.objects.filter(film=selected, date__gte=timezone.localdate()).select_related('sala').order_by('date','time') if selected else []
    from itertools import groupby
    day_groups = [(day, list(items)) for day, items in groupby(shows, key=lambda show: show.date)]
    return render(request,'booking_start.html',{'films':films,'selected':selected,'shows':shows,'day_groups':day_groups})

@login_required
def booking_extras(request, booking_id):
    from .models import ShopProduct, OrderItem
    booking = get_object_or_404(Rezerwacja, pk=booking_id, user=request.user)
    if booking.status == "CANCELLED":
        messages.error(request, "Rezerwacja została anulowana.")
        return redirect("rezerwacje")
    if Payment.objects.filter(booking=booking).exists(): return redirect('ticket', booking_id=booking.pk)
    if request.method == 'POST':
        from django.db import transaction
        products=list(ShopProduct.objects.filter(active=True).order_by('category','name'))
        quantities={}
        for product in products:
            raw=request.POST.get('qty_'+str(product.pk),'0')
            if not raw.isdigit() or int(raw)>10:
                messages.error(request,'Nieprawidłowa ilość produktów.')
                return redirect('booking_extras',booking_id=booking.pk)
            qty=int(raw)
            if qty>product.stock:
                messages.error(request,'Brak wystarczającej liczby produktów.')
                return redirect('booking_extras',booking_id=booking.pk)
            quantities[product.pk]=qty
        with transaction.atomic():
            booking.extras.all().delete()
            OrderItem.objects.bulk_create([OrderItem(booking=booking,product=product,quantity=quantities[product.pk],unit_price=product.price) for product in products if quantities[product.pk]])
        return redirect('checkout',booking_id=booking.pk)
    existing={item.product_id:item.quantity for item in booking.extras.all()}
    products=list(ShopProduct.objects.filter(active=True).order_by('category','name'))
    for product in products:
        product.selected_qty=existing.get(product.pk,0)
    return render(request,'booking_extras.html',{'booking':booking,'products':products})

def shop(request):
    from .models import ShopProduct
    category = request.GET.get('category', 'all')
    products = ShopProduct.objects.filter(active=True)
    if category in ('bar', 'merch'):
        products = products.filter(category=category)
    else:
        category = 'all'
    return render(request,'shop.html',{'products':products.order_by('category','name'),'category':category})


@login_required
def verify_ticket(request):
    from django.core import signing
    from .models import BookingBenefit
    if not request.user.is_staff:
        from django.http import HttpResponseForbidden
        return HttpResponseForbidden('Weryfikacja dostępna wyłącznie dla obsługi kina.')
    token = request.GET.get('token', '')
    try:
        payload = signing.loads(token, salt='kinomania-ticket-v1', max_age=60 * 60 * 24 * 14)
        booking = Rezerwacja.objects.select_related('seans__film').get(pk=payload['booking'])
        payment = Payment.objects.get(pk=payload['payment'], booking=booking)
    except (signing.BadSignature, signing.SignatureExpired, Rezerwacja.DoesNotExist, Payment.DoesNotExist, KeyError, TypeError, ValueError):
        return render(request, 'verify_ticket.html', {'valid': False}, status=400)
    return render(request, 'verify_ticket.html', {'valid': booking.status == 'ACTIVE' and not hasattr(payment, 'refund'), 'booking': booking, 'payment': payment})


# 38.6: Informacje i usługi demonstracyjne dostępne ze stopki.
FOOTER_PAGES = {
    "aktualnosci": ("Aktualności filmowe", "Wiadomości ze świata KinoMania", [
        ("Co nowego w repertuarze?", "Aktualny wybór filmów oraz godziny projekcji znajdziesz w zakładce Repertuar."),
        ("Premiery", "Sprawdź nadchodzące tytuły i szczegóły produkcji w sekcji Premiery."),
        ("Bilety i seanse", "Dostępność miejsc jest wyliczana na podstawie aktualnych rezerwacji.")]),
    "kariera": ("Kariera", "Współtwórz świat kina", [
        ("Praca w KinoMania", "Portal jest projektem edukacyjnym. Obecnie nie prowadzimy rzeczywistej rekrutacji."),
        ("Zainteresowanie współpracą", "Skorzystaj z formularza kontaktowego i wybierz temat Inne pytanie.")]),
    "urodziny": ("Urodziny w kinie", "Kinowe przyjęcie w wyjątkowym stylu", [
        ("Seans na życzenie", "Koncepcja wydarzenia obejmuje wspólny seans oraz poczęstunek w kinowym barze."),
        ("Organizacja", "To propozycja demonstracyjna. Wyślij zapytanie, aby zapisać zainteresowanie w systemie.")]),
    "wydarzenia": ("Wydarzenia prywatne", "Kino na specjalną okazję", [
        ("Pokazy i spotkania", "Przykładowe zastosowania: spotkania grupowe, premiery tematyczne i wydarzenia firmowe."),
        ("Rezerwacja", "Wydarzenia nie są jeszcze obsługiwane automatycznie. Możesz przesłać zapytanie przez formularz.")]),
    "dla-firm": ("Oferta dla firm", "Firmowe doświadczenia filmowe", [
        ("Vouchery", "Koncepcja voucherów dla zespołów i partnerów biznesowych."),
        ("Wynajem sal", "Projekt przewiduje możliwość rezerwacji całej sali na prywatny pokaz."),
        ("Strefa VIP", "Pokazy specjalne i miejsca premium to propozycje demonstracyjne.")]),
    "dostepnosc": ("Dostępność", "KinoMania dla każdego", [
        ("Czytelność strony", "Portal rozwijany jest z myślą o obsłudze klawiaturą i urządzeniach mobilnych."),
        ("Udogodnienia w obiekcie", "Sale prezentowane w portalu są wizualizacjami. Nie deklarujemy rzeczywistych udogodnień fizycznego kina."),
        ("Pomoc", "W przypadku problemów ze stroną skorzystaj z formularza kontaktowego.")]),
    "reklama": ("Reklama i partnerstwa", "Współpraca z KinoMania", [
        ("Możliwości", "Koncepcja obejmuje promocję wydarzeń, reklamy przed seansami i ekspozycję materiałów."),
        ("Zapytanie", "Nie oferujemy komercyjnej sprzedaży reklam. Możesz przesłać demonstracyjne zapytanie.")]),
    "prywatnosc": ("Polityka prywatności", "Informacje o danych w projekcie", [
        ("Charakter projektu", "KinoMania jest projektem edukacyjnym. Dane z formularzy mogą być zapisywane w lokalnej bazie SQLite."),
        ("Konto i rezerwacje", "Portal przechowuje dane konta, rezerwacje i powiązane zamówienia na potrzeby działania demonstracji."),
        ("Kontakt", "W sprawie danych zapisanych w lokalnej instalacji skontaktuj się z administratorem tej instalacji."),
        ("Ważne", "To informacja demonstracyjna, nie gotowa do wdrożenia polityka prawna ani analiza RODO.")]),
    "cookies": ("Cookies", "Ustawienia prywatności", [
        ("Niezbędne", "Django może używać ciasteczek sesyjnych i CSRF niezbędnych do logowania i bezpieczeństwa formularzy."),
        ("Preferencje", "Wybór dotyczący dodatkowych plików cookie jest zapamiętywany lokalnie w przeglądarce. Portal nie włącza na tej podstawie żadnych usług reklamowych."),
        ("Zarządzanie", "Użyj przycisku Ustawienia cookies, aby zmienić preferencje demonstracyjne.")]),
}


def footer_page(request, slug):
    from django.http import Http404
    if slug not in FOOTER_PAGES:
        raise Http404("Nie znaleziono strony")
    title, subtitle, sections = FOOTER_PAGES[slug]
    return render(request, "footer_info.html", {"page_title": title, "page_subtitle": subtitle, "sections": sections, "slug": slug})


def newsletter(request):
    from django.core.validators import validate_email
    from django.core.exceptions import ValidationError
    from .models import NewsletterSubscription
    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()
        action = request.POST.get("action", "subscribe")
        try:
            validate_email(email)
        except ValidationError:
            messages.error(request, "Podaj poprawny adres e-mail.")
        else:
            if action == "unsubscribe":
                NewsletterSubscription.objects.filter(email=email).update(active=False)
                messages.success(request, "Jeśli adres był zapisany, subskrypcja została wyłączona.")
            else:
                NewsletterSubscription.objects.update_or_create(email=email, defaults={"active": True})
                messages.success(request, "Zapisano adres do demonstracyjnej listy newslettera. Wiadomości e-mail nie są wysyłane.")
        return redirect("newsletter")
    return render(request, "newsletter.html")
