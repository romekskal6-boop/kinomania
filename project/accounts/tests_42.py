from django.test import TestCase
from django.contrib.auth import get_user_model
from django.urls import reverse
from accounts.models import Rezerwacja

class TicketPdfSecurityTests(TestCase):
    def test_anonymous_redirected(self):
        self.assertEqual(self.client.get(reverse('ticket_pdf',args=[999])).status_code,302)

    def test_missing_booking_returns_404(self):
        user=get_user_model().objects.create_user(username='pdf_tester',password='testpass123')
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse('ticket_pdf',args=[999])).status_code,404)


class TicketPdfActionTests(TestCase):
    def test_anonymous_print_redirected(self):
        self.assertEqual(self.client.get(reverse('ticket_print', args=[999])).status_code, 302)

    def test_missing_print_booking_returns_404(self):
        user = get_user_model().objects.create_user(username='print_tester', password='testpass123')
        self.client.force_login(user)
        self.assertEqual(self.client.get(reverse('ticket_print', args=[999])).status_code, 404)

    def test_download_and_print_have_distinct_routes(self):
        self.assertNotEqual(reverse('ticket_pdf', args=[1]), reverse('ticket_print', args=[1]))
