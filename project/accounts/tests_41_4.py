from pathlib import Path
from django.test import SimpleTestCase
from django.conf import settings

class NeonStepperTemplateTests(SimpleTestCase):
    def test_neon_stepper_and_line_total(self):
        template = (Path(settings.BASE_DIR) / "templates" / "booking_extras.html").read_text(encoding="utf-8")
        for marker in ("km414-product", "km414-line-total", "data-km414-line-total", "km414-selected", "data-step=\"-1\"", "data-step=\"1\""):
            self.assertIn(marker, template)

    def test_stock_and_accessibility_kept(self):
        template = (Path(settings.BASE_DIR) / "templates" / "booking_extras.html").read_text(encoding="utf-8")
        for marker in ("data-stock", "aria-label", "Math.min(10", "prefers-reduced-motion"):
            self.assertIn(marker, template)
