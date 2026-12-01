from datetime import timedelta, time
from io import StringIO
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from .models import Film, FilmExtra, Sala, Seans, Rezerwacja
from .schedule import conflicts_for, validate_show, conflicts_in_range
from .admin import SeansScheduleForm

class ScheduleTests(TestCase):
    def setUp(self):
        self.day=timezone.localdate()+timedelta(days=2)
        self.room=Sala.objects.create(nazwa='Sala 395')
        self.other=Sala.objects.create(nazwa='Sala 395 B')
        self.film=Film.objects.create(title='Długi film',description='Opis',premiere_date=self.day)
        FilmExtra.objects.create(film=self.film,runtime=170)
        self.first=Seans.objects.create(film=self.film,sala=self.room,date=self.day,time=time(19),cena=25)
    def test_overlapping_show_is_detected(self):
        second=Seans(film=self.film,sala=self.room,date=self.day,time=time(21,30))
        self.assertEqual(conflicts_for(second),[self.first])
        with self.assertRaises(ValidationError): validate_show(second)
    def test_other_room_is_available(self):
        validate_show(Seans(film=self.film,sala=self.other,date=self.day,time=time(19)))
    def test_break_between_shows_is_required(self):
        with self.assertRaises(ValidationError): validate_show(Seans(film=self.film,sala=self.room,date=self.day,time=time(22)))
    def test_schedule_conflicts_reported(self):
        Seans.objects.create(film=self.film,sala=self.room,date=self.day,time=time(21,30),cena=25)
        self.assertEqual(len(conflicts_in_range(self.day,self.day)),1)
    def test_admin_form_rejects_overlap(self):
        form=SeansScheduleForm(data={'film':self.film.pk,'sala':self.room.pk,'date':self.day.isoformat(),'time':'21:30','cena':'25'})
        self.assertFalse(form.is_valid())
    def test_existing_reservation_blocks_move(self):
        user=get_user_model().objects.create_user('client395',password='pw')
        Rezerwacja.objects.create(user=user,seans=self.first)
        form=SeansScheduleForm(data={'film':self.film.pk,'sala':self.other.pk,'date':self.day.isoformat(),'time':'19:00','cena':'25'},instance=self.first)
        self.assertFalse(form.is_valid())
    def test_generator_dry_run_preserves_database(self):
        before=Seans.objects.count()
        call_command('generuj_seanse','--dni','3','--na-sucho',stdout=StringIO())
        self.assertEqual(Seans.objects.count(),before)
    def test_generator_preserves_existing_show(self):
        call_command('generuj_seanse','--dni','3',stdout=StringIO())
        self.assertTrue(Seans.objects.filter(pk=self.first.pk).exists())
        self.assertEqual(len(conflicts_for(self.first)),0)


class GeneratorCompatibilityTests(TestCase):
    def test_legacy_interval_matches_shared_schedule(self):
        from datetime import date, time
        from accounts.management.commands.generuj_seanse import interval
        from accounts.schedule import bounds
        self.assertEqual(interval(date(2026, 11, 2), time(13), 120), bounds(date(2026, 11, 2), time(13), 120))
