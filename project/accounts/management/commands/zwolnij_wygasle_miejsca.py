from django.core.management.base import BaseCommand
from accounts.seat_holds import expire_holds

class Command(BaseCommand):
    help = "Zwalnia miejsca z nieopłaconych rezerwacji starszych niż 15 minut."
    def handle(self, *args, **kwargs):
        count = expire_holds()
        self.stdout.write(self.style.SUCCESS(f"Zwolniono wygasłe rezerwacje: {count}"))
