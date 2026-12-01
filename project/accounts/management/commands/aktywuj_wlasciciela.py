from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

class Command(BaseCommand):
    help = "Jednorazowo nadaje uprawnienia właściciela istniejącemu kontu romek."

    def add_arguments(self, parser):
        parser.add_argument('--confirm', action='store_true', help='Potwierdź nadanie pełnych uprawnień.')

    def handle(self, *args, **options):
        if not options['confirm']:
            raise CommandError('Wymagane --confirm. Upewnij się, że konto romek należy do Ciebie.')
        User = get_user_model()
        try:
            user = User.objects.get(username='romek')
        except User.DoesNotExist:
            raise CommandError('Nie ma konta romek. Utwórz je przez normalną rejestrację, a potem ponów polecenie.')
        if not user.is_active:
            raise CommandError('Konto romek jest nieaktywne; najpierw wyjaśnij przyczynę blokady.')
        user.is_staff = True
        user.is_superuser = True
        user.save(update_fields=['is_staff', 'is_superuser'])
        self.stdout.write(self.style.SUCCESS('Konto romek ma pełne uprawnienia właściciela.'))
