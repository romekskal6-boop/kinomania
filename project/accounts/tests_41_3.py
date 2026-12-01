from django.test import SimpleTestCase
from pathlib import Path
from django.conf import settings

class ExtrasStepperTests(SimpleTestCase):
    def test_quantity_buttons_and_stock_limit(self):
        html=(Path(settings.BASE_DIR)/'templates'/'booking_extras.html').read_text(encoding='utf-8')
        self.assertIn('data-step="-1"',html)
        self.assertIn('data-step="1"',html)
        self.assertIn('data-stock="{{ product.stock }}"',html)
        self.assertIn('Math.min(limit(el)',html)
        self.assertIn('type="button"',html)
    def test_ticket_has_booking_identifier(self):
        html=(Path(settings.BASE_DIR)/'templates'/'ticket.html').read_text(encoding='utf-8')
        self.assertIn('REZERWACJA #{{ booking.pk }}',html)
