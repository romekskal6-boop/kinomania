from django.contrib.auth import get_user_model
from django.test import TestCase
from django.urls import reverse
from datetime import date, timedelta, time
from .models import Film, Aktor, Rezyser, Gatunek, Sala, Seans, Rezerwacja

class ExamModelTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="egzamin", password="test-pass-123")
        self.director = Rezyser.objects.create(imie="Jan", nazwisko="Przykład")
        self.actor = Aktor.objects.create(imie="Anna", nazwisko="Przykład")
        self.genre = Gatunek.objects.create(nazwa="Dramat")
        self.film = Film.objects.create(title="Film testowy", description="Opis", premiere_date=date.today(), rezyser=self.director)
        self.film.aktorzy.add(self.actor)
        self.film.gatunki.add(self.genre)
        self.room = Sala.objects.create(nazwa="Sala 1")
        self.show = Seans.objects.create(film=self.film, sala=self.room, date=date.today()+timedelta(days=1), time=time(19,0), cena=30)

    def test_exam_relations(self):
        self.assertIn(self.film, self.actor.filmy.all())
        self.assertIn(self.film, self.genre.filmy.all())
        self.assertEqual(self.director.filmy.get(), self.film)
        self.assertEqual(self.film.seanse.get(), self.show)

    def test_booking_belongs_to_user(self):
        booking = Rezerwacja.objects.create(user=self.user, seans=self.show, ilosc_miejsc=2)
        self.assertEqual(booking.ilosc_miejsc, 2)
        self.assertEqual(booking.status, "ACTIVE")
        self.assertEqual(booking.user, self.user)

    def test_repertoire(self):
        response = self.client.get(reverse("repertuar"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Film testowy")

class ExamFunctionalTests(TestCase):
    """Testy filtrowania i kontroli dostępu wymaganych na egzaminie."""
    def setUp(self):
        self.user = get_user_model().objects.create_user(username="uczestnik", password="test-pass-123")
        self.other = get_user_model().objects.create_user(username="inny", password="test-pass-123")
        self.genre = Gatunek.objects.create(nazwa="Komedia")
        self.film = Film.objects.create(title="Komedia testowa", description="Lekka opowieść", premiere_date=date.today())
        self.film.gatunki.add(self.genre)
        self.second = Film.objects.create(title="Dramat testowy", description="Poważny film", premiere_date=date.today())
        self.room = Sala.objects.create(nazwa="Sala egzaminacyjna")
        self.show = Seans.objects.create(film=self.film, sala=self.room, date=date.today()+timedelta(days=2), time=time(18,30), cena=25)

    def test_repertoire_search_by_title(self):
        response = self.client.get(reverse("repertuar"), {"q": "Komedia"})
        self.assertEqual(response.status_code, 200)
        self.assertQuerySetEqual(response.context["filmy"], [self.film])

    def test_repertoire_filter_by_genre(self):
        response = self.client.get(reverse("repertuar"), {"gatunek": str(self.genre.pk)})
        self.assertEqual(response.status_code, 200)
        self.assertQuerySetEqual(response.context["filmy"], [self.film])

    def test_show_filter_by_film_and_date(self):
        response = self.client.get(reverse("seanse"), {"film": str(self.film.pk), "data": self.show.date.isoformat()})
        self.assertEqual(response.status_code, 200)
        self.assertQuerySetEqual(response.context["seanse"], [self.show])

    def test_my_bookings_requires_login(self):
        response = self.client.get(reverse("rezerwacje"))
        self.assertEqual(response.status_code, 302)

    def test_my_bookings_excludes_other_users(self):
        own = Rezerwacja.objects.create(user=self.user, seans=self.show)
        foreign = Rezerwacja.objects.create(user=self.other, seans=self.show)
        self.client.force_login(self.user)
        response = self.client.get(reverse("rezerwacje"))
        self.assertEqual(response.status_code, 200)
        ids = {r.pk for r in response.context["rezerwacje"]}
        self.assertIn(own.pk, ids)
        self.assertNotIn(foreign.pk, ids)


class ExamBookingSafetyTests(TestCase):
    """Testy zabezpieczeń faktycznego procesu rezerwacji i e-biletu."""
    def setUp(self):
        from .models import Miejsce
        self.user = get_user_model().objects.create_user(username="kupujacy", password="test-pass-123")
        self.other = get_user_model().objects.create_user(username="obcy", password="test-pass-123")
        self.staff = get_user_model().objects.create_user(username="pracownik", password="test-pass-123", is_staff=True)
        self.film = Film.objects.create(title="Film rezerwacyjny", description="Opis", premiere_date=date.today())
        self.room = Sala.objects.create(nazwa="Sala bezpieczeństwa")
        self.show = Seans.objects.create(film=self.film, sala=self.room, date=date.today()+timedelta(days=3), time=time(18,0), cena=25)
        self.seat = Miejsce.objects.get(sala=self.room, rzad=1, numer=1)

    def test_seat_cannot_be_booked_twice(self):
        from .models import SeatClaim
        self.client.force_login(self.user)
        url = reverse("wybor_miejsc", args=[self.show.pk])
        first = self.client.post(url, {"selected_seats": "A1"})
        self.assertEqual(first.status_code, 302, first.content.decode("utf-8", errors="replace")[:1500])
        self.assertEqual(SeatClaim.objects.filter(seans=self.show, miejsce=self.seat).count(), 1)
        self.client.force_login(self.other)
        second = self.client.post(url, {"selected_seats": "A1"})
        self.assertEqual(second.status_code, 200)
        self.assertEqual(SeatClaim.objects.filter(seans=self.show, miejsce=self.seat).count(), 1)
        self.assertEqual(Rezerwacja.objects.filter(seans=self.show).count(), 1)

    def test_booking_seats_requires_login(self):
        response = self.client.get(reverse("wybor_miejsc", args=[self.show.pk]))
        self.assertEqual(response.status_code, 302)

    def test_checkout_rejects_foreign_booking(self):
        booking = Rezerwacja.objects.create(user=self.other, seans=self.show)
        self.client.force_login(self.user)
        response = self.client.get(reverse("checkout", args=[booking.pk]))
        self.assertEqual(response.status_code, 404)

    def test_cancelled_booking_cannot_be_paid(self):
        from .models import Payment
        booking = Rezerwacja.objects.create(user=self.user, seans=self.show, status="CANCELLED")
        self.client.force_login(self.user)
        response = self.client.post(reverse("checkout", args=[booking.pk]), {"method": "card"})
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Payment.objects.filter(booking=booking).exists())

    def test_ticket_verification_rejects_nonstaff(self):
        self.client.force_login(self.user)
        response = self.client.get(reverse("verify_ticket"), {"token": "invalid"})
        self.assertEqual(response.status_code, 403)

    def test_ticket_verification_rejects_invalid_token_for_staff(self):
        self.client.force_login(self.staff)
        response = self.client.get(reverse("verify_ticket"), {"token": "invalid"})
        self.assertEqual(response.status_code, 400)


class ExamDataIntegrityTests(TestCase):
    """Testy audytu i automatycznego tworzenia siatki miejsc."""

    def test_room_creation_populates_seats_once(self):
        from .models import Miejsce
        room = Sala.objects.create(nazwa='Sala kontrolna', liczba_rzedow=2, miejsca_w_rzedzie=3)
        self.assertEqual(Miejsce.objects.filter(sala=room).count(), 6)
        room.nazwa = 'Sala kontrolna po zmianie'
        room.save()
        self.assertEqual(Miejsce.objects.filter(sala=room).count(), 6)

    def test_audit_command_reports_clean_room(self):
        from io import StringIO
        from django.core.management import call_command
        Sala.objects.create(nazwa='Sala audytu', liczba_rzedow=1, miejsca_w_rzedzie=2)
        output = StringIO()
        call_command('audyt_kinomania', stdout=output)
        self.assertIn('Brak krytycznych niezgodności', output.getvalue())

    def test_audit_command_detects_duplicate_seats(self):
        from io import StringIO
        from django.core.management import call_command
        from .models import Miejsce
        room = Sala.objects.create(nazwa='Sala duplikatów', liczba_rzedow=1, miejsca_w_rzedzie=1)
        Miejsce.objects.create(sala=room, rzad=1, numer=1)
        output = StringIO()
        call_command('audyt_kinomania', stdout=output)
        self.assertIn('sztuk=2', output.getvalue())
        self.assertIn('Wykryto niezgodności', output.getvalue())


class ExamAdminTests(TestCase):
    """Testy uprawnień i konfiguracji panelu administratora."""

    def setUp(self):
        self.staff = get_user_model().objects.create_user(username="romek", password="test-pass-123", is_staff=True, is_superuser=True)
        self.regular = get_user_model().objects.create_user(username="klient_test", password="test-pass-123")

    def test_admin_requires_staff(self):
        self.client.force_login(self.regular)
        response = self.client.get(reverse("admin:index"))
        self.assertEqual(response.status_code, 302)

    def test_admin_lists_required_models(self):
        from django.contrib import admin
        from .models import Film, Aktor, Rezyser, Gatunek, Sala, Seans, Rezerwacja
        for model in (Film, Aktor, Rezyser, Gatunek, Sala, Seans, Rezerwacja):
            with self.subTest(model=model.__name__):
                self.assertIn(model, admin.site._registry)

    def test_admin_movie_changelist_available(self):
        self.client.force_login(self.staff)
        response = self.client.get(reverse("admin:accounts_film_changelist"))
        self.assertEqual(response.status_code, 200)

    def test_admin_actor_changelist_available(self):
        self.client.force_login(self.staff)
        response = self.client.get(reverse("admin:accounts_aktor_changelist"))
        self.assertEqual(response.status_code, 200)

class ScreeningGeneratorTests(TestCase):
    """Generator nie zmienia istniejących rezerwacji i nie nakłada seansów."""
    def setUp(self):
        self.film = Film.objects.create(title='Lalka test', description='Test', premiere_date=date.today())
        self.second = Film.objects.create(title='Film drugi', description='Test', premiere_date=date.today())
        self.room = Sala.objects.create(nazwa='Sala generatora')

    def test_generator_creates_future_shows_and_is_idempotent(self):
        from django.core.management import call_command
        from django.utils import timezone
        call_command('generuj_seanse', dni=3, verbosity=0)
        count = Seans.objects.count()
        self.assertGreater(count, 0)
        self.assertTrue(Seans.objects.filter(film=self.film, date__gte=timezone.localdate()).exists())
        call_command('generuj_seanse', dni=3, verbosity=0)
        self.assertEqual(Seans.objects.count(), count)

    def test_generator_respects_existing_show_and_booking(self):
        from django.core.management import call_command
        from django.contrib.auth import get_user_model
        from django.utils import timezone
        tomorrow = timezone.localdate() + timedelta(days=1)
        show = Seans.objects.create(film=self.film, sala=self.room, date=tomorrow, time=time(13, 0))
        user = get_user_model().objects.create_user(username='generator-test', password='test123')
        booking = Rezerwacja.objects.create(user=user, seans=show)
        call_command('generuj_seanse', dni=3, verbosity=0)
        self.assertTrue(Rezerwacja.objects.filter(pk=booking.pk, seans=show).exists())
        self.assertEqual(Seans.objects.filter(sala=self.room, date=tomorrow, time=time(13, 0)).count(), 1)
        from accounts.management.commands.generuj_seanse import interval, duration_minutes
        shows = list(Seans.objects.filter(sala=self.room).select_related('film__extra'))
        for i, a in enumerate(shows):
            a_start, a_end = interval(a.date, a.time, duration_minutes(a.film))
            for b in shows[i+1:]:
                b_start, b_end = interval(b.date, b.time, duration_minutes(b.film))
                self.assertFalse(a_start < b_end and b_start < a_end)

    def test_generator_dry_run_does_not_write(self):
        from django.core.management import call_command
        call_command('generuj_seanse', dni=2, na_sucho=True, verbosity=0)
        self.assertEqual(Seans.objects.count(), 0)


from django.contrib.auth.models import User as AuthUser
from django.test import TestCase as DjangoTestCase
from django.urls import reverse as reverse_url

class Cinema384Tests(DjangoTestCase):
    def test_registration_creates_account_and_logs_in(self):
        response = self.client.post(reverse_url("register"), {"username":"nowywidz", "email":"widz@example.com", "password1":"BardzoSilneHaslo432!", "password2":"BardzoSilneHaslo432!"})
        self.assertEqual(response.status_code, 302)
        self.assertTrue(AuthUser.objects.filter(username="nowywidz").exists())
        self.assertEqual(self.client.get(reverse_url("profile")).status_code, 200)

    def test_public_premieres_hide_excluded_titles(self):
        from datetime import date
        from .models import Film
        Film.objects.create(title="Bleach: Hell Verse", description="test", premiere_date=date(2026,10,29))
        Film.objects.create(title="Film europejski", description="test", premiere_date=date(2026,10,29))
        response = self.client.get(reverse_url("premiery"))
        self.assertContains(response, "Film europejski")
        self.assertNotContains(response, "Bleach: Hell Verse")

    def test_film_detail_does_not_show_admin_placeholder(self):
        from datetime import date
        from .models import Film
        film=Film.objects.create(title="Film testowy",description="Opis filmu",premiere_date=date(2026,10,29))
        response=self.client.get(reverse_url("film_detail",args=[film.pk]))
        self.assertContains(response,"Opis filmu")
        self.assertNotContains(response,"Do uzupełnienia w panelu admin")


class AdminPublicSyncTests(TestCase):
    """Sprawdza prawdziwy zapis z admina i odczyt na publicznych podstronach."""
    def setUp(self):
        self.staff = get_user_model().objects.create_superuser("romek", "admin@example.com", "test-pass-123")
        self.film = Film.objects.create(title="Film powiązań", description="Opis testowy", premiere_date=date.today())
        self.actor = Aktor.objects.create(imie="Maria", nazwisko="Testowa")
        self.director = Rezyser.objects.create(imie="Piotr", nazwisko="Testowy")
        self.genre = Gatunek.objects.create(nazwa="Przygodowy")
        self.client.force_login(self.staff)

    def test_admin_save_relationships_visible_on_film_page(self):
        url = reverse("admin:accounts_film_change", args=[self.film.pk])
        response = self.client.post(url, {
            "title": self.film.title, "description": self.film.description,
            "premiere_date": self.film.premiere_date.isoformat(),
            "rezyser": str(self.director.pk), "aktorzy": [str(self.actor.pk)],
            "gatunki": [str(self.genre.pk)], "_save": "Zapisz",
        })
        self.assertEqual(response.status_code, 302, response.content.decode()[:500])
        self.film.refresh_from_db()
        self.assertEqual(self.film.rezyser, self.director)
        self.assertIn(self.actor, self.film.aktorzy.all())
        self.assertIn(self.genre, self.film.gatunki.all())
        page = self.client.get(reverse("film_detail", args=[self.film.pk]))
        self.assertContains(page, "Maria Testowa")
        self.assertContains(page, "Piotr Testowy")
        self.assertContains(page, "Przygodowy")

    def test_genre_visible_in_repertoire_and_catalog_filter(self):
        self.film.gatunki.add(self.genre)
        self.assertContains(self.client.get(reverse("repertuar")), "Przygodowy")
        self.assertContains(self.client.get(reverse("catalog"), {"genre": "Przygodowy"}), self.film.title)

    def test_changes_after_admin_edit_are_immediately_visible(self):
        self.film.aktorzy.add(self.actor)
        self.assertContains(self.client.get(reverse("film_detail", args=[self.film.pk])), "Maria Testowa")
        self.actor.nazwisko = "Zmieniona"
        self.actor.save()
        page = self.client.get(reverse("film_detail", args=[self.film.pk]))
        self.assertContains(page, "Maria Zmieniona")
        self.assertNotContains(page, "Maria Testowa")


class AdminFormRenderingRegressionTests(TestCase):
    """GET formularzy administracyjnych musi działać w Django 6.1."""

    def setUp(self):
        self.staff = get_user_model().objects.create_superuser(
            username="romek", email="adminforms@example.com", password="test-pass-123"
        )
        self.client.force_login(self.staff)
        self.film = Film.objects.create(
            title="Lalka - test formularza", description="Opis", premiere_date=date.today()
        )
        self.actor = Aktor.objects.create(imie="Anna", nazwisko="Testowa")
        self.director = Rezyser.objects.create(imie="Jan", nazwisko="Testowy")
        self.genre = Gatunek.objects.create(nazwa="Dramat testowy")

    def test_film_change_form_renders_including_readonly_instructions(self):
        response = self.client.get(reverse("admin:accounts_film_change", args=[self.film.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Wybierz reżysera, aktorów i gatunki")

    def test_film_add_form_renders(self):
        self.assertEqual(self.client.get(reverse("admin:accounts_film_add")).status_code, 200)

    def test_people_and_genre_change_forms_render(self):
        for model, obj in (("aktor", self.actor), ("rezyser", self.director), ("gatunek", self.genre)):
            with self.subTest(model=model):
                response = self.client.get(reverse(f"admin:accounts_{model}_change", args=[obj.pk]))
                self.assertEqual(response.status_code, 200)

    def test_people_and_genre_add_forms_render(self):
        for model in ("aktor", "rezyser", "gatunek"):
            with self.subTest(model=model):
                self.assertEqual(self.client.get(reverse(f"admin:accounts_{model}_add")).status_code, 200)


class Footer386Tests(TestCase):
    def test_footer_has_working_internal_links(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, reverse("newsletter"))
        self.assertContains(response, reverse("footer_page", args=["prywatnosc"]))
        self.assertContains(response, reverse("footer_page", args=["cookies"]))

    def test_information_pages(self):
        for slug in ("aktualnosci", "kariera", "urodziny", "wydarzenia", "dla-firm", "dostepnosc", "reklama", "prywatnosc", "cookies"):
            with self.subTest(slug=slug):
                self.assertEqual(self.client.get(reverse("footer_page", args=[slug])).status_code, 200)
        self.assertEqual(self.client.get(reverse("footer_page", args=["nie-istnieje"])).status_code, 404)

    def test_newsletter_subscribe_and_unsubscribe(self):
        from .models import NewsletterSubscription
        url = reverse("newsletter")
        self.client.post(url, {"email": "TEST@example.com", "action": "subscribe"})
        self.assertTrue(NewsletterSubscription.objects.get(email="test@example.com").active)
        self.client.post(url, {"email": "test@example.com", "action": "subscribe"})
        self.assertEqual(NewsletterSubscription.objects.count(), 1)
        self.client.post(url, {"email": "test@example.com", "action": "unsubscribe"})
        self.assertFalse(NewsletterSubscription.objects.get(email="test@example.com").active)

    def test_newsletter_rejects_invalid_email(self):
        from .models import NewsletterSubscription
        self.client.post(reverse("newsletter"), {"email": "niepoprawny", "action": "subscribe"})
        self.assertEqual(NewsletterSubscription.objects.count(), 0)
