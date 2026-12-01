from django.contrib.auth.models import User
from django.db import models



# Modele wymagane przez specyfikację egzaminacyjną.
class Gatunek(models.Model):
    nazwa = models.CharField(max_length=100, unique=True)

    class Meta:
        ordering = ["nazwa"]
        verbose_name_plural = "Gatunki"

    def __str__(self):
        return self.nazwa


class Aktor(models.Model):
    imie = models.CharField(max_length=100)
    nazwisko = models.CharField(max_length=100)
    zdjecie = models.ImageField(upload_to="aktorzy/", blank=True)

    def __str__(self):
        return f"{self.imie} {self.nazwisko}"


class Rezyser(models.Model):
    imie = models.CharField(max_length=100)
    nazwisko = models.CharField(max_length=100)
    zdjecie = models.ImageField(upload_to="rezyserzy/", blank=True)

    def __str__(self):
        return f"{self.imie} {self.nazwisko}"


class Film(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    premiere_date = models.DateField()
    gatunki = models.ManyToManyField("Gatunek", blank=True, related_name="filmy")
    aktorzy = models.ManyToManyField("Aktor", blank=True, related_name="filmy")
    rezyser = models.ForeignKey("Rezyser", on_delete=models.SET_NULL, null=True, blank=True, related_name="filmy")
    poster = models.ImageField(
        upload_to="posters/",
        blank=True,
        null=True,
    )

    def __str__(self):
        return self.title


class Sala(models.Model):
    nazwa = models.CharField(max_length=100)
    liczba_rzedow = models.PositiveIntegerField(default=10)
    miejsca_w_rzedzie = models.PositiveIntegerField(default=12)

    def __str__(self):
        return self.nazwa


class Seans(models.Model):
    film = models.ForeignKey(
        Film,
        on_delete=models.CASCADE,
        related_name="seanse",
    )

    sala = models.ForeignKey(
    Sala,
    on_delete=models.CASCADE,
    related_name="seanse",
    null=True,
    blank=True,
)


    cena = models.DecimalField(max_digits=7, decimal_places=2, default=25)
    date = models.DateField()
    time = models.TimeField()

    def __str__(self):
        return f"{self.film.title} - {self.date} {self.time}"


class Rezerwacja(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
    )

    seans = models.ForeignKey(
        Seans,
        on_delete=models.CASCADE,
    )

    STATUS_CHOICES = [("ACTIVE", "Aktywna"), ("CANCELLED", "Anulowana")]
    status = models.CharField(max_length=12, choices=STATUS_CHOICES, default="ACTIVE")
    ilosc_miejsc = models.PositiveIntegerField(default=1)

    hold_expires_at = models.DateTimeField(null=True, blank=True, db_index=True, verbose_name="Ważność blokady miejsc")

    data_rezerwacji = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return (
            f"{self.user.username} - "
            f"{self.seans.film.title}"
        )


class Miejsce(models.Model):
    sala = models.ForeignKey(
        Sala,
        on_delete=models.CASCADE,
        related_name="miejsca",
    )

    rzad = models.PositiveIntegerField()
    numer = models.PositiveIntegerField()

    def __str__(self):
        litera = chr(64 + self.rzad)
        return f"{litera}{self.numer}"


class RezerwowaneMiejsce(models.Model):
    rezerwacja = models.ForeignKey(
        Rezerwacja,
        on_delete=models.CASCADE,
        related_name="miejsca",
    )

    miejsce = models.ForeignKey(
        Miejsce,
        on_delete=models.CASCADE,
    )

    class Meta:
        unique_together = (
            "rezerwacja",
            "miejsce",
        )

    def __str__(self):
        return str(self.miejsce)


class TypBiletu(models.Model):
    nazwa = models.CharField(max_length=50)

    cena = models.DecimalField(
        max_digits=6,
        decimal_places=2,
    )

    def __str__(self):
        return f"{self.nazwa} ({self.cena} zł)"

class FilmExtra(models.Model):
    film = models.OneToOneField(Film, on_delete=models.CASCADE, related_name="extra")
    tmdb_id = models.PositiveIntegerField(unique=True, null=True, blank=True)
    genre = models.CharField(max_length=160, blank=True)
    runtime = models.PositiveIntegerField(null=True, blank=True)
    backdrop_url = models.URLField(blank=True)
    poster_url = models.URLField(blank=True)
    trailer_key = models.CharField(max_length=30, blank=True)
    cast = models.TextField(blank=True)
    tmdb_rating = models.FloatField(null=True, blank=True)
    def __str__(self): return self.film.title

class FilmInteraction(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="film_interactions")
    film = models.ForeignKey(Film, on_delete=models.CASCADE, related_name="interactions")
    favorite = models.BooleanField(default=False)
    watchlist = models.BooleanField(default=False)
    rating = models.PositiveSmallIntegerField(null=True, blank=True)
    review = models.TextField(blank=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=["user", "film"], name="unique_film_user_interaction"), models.CheckConstraint(condition=models.Q(rating__gte=1, rating__lte=10) | models.Q(rating__isnull=True), name="rating_between_1_and_10")]

class SeatClaim(models.Model):
    seans = models.ForeignKey(Seans, on_delete=models.CASCADE, related_name='seat_claims')
    miejsce = models.ForeignKey(Miejsce, on_delete=models.CASCADE)
    rezerwacja = models.ForeignKey(Rezerwacja, on_delete=models.CASCADE, related_name='seat_claims')
    class Meta:
        constraints=[models.UniqueConstraint(fields=['seans','miejsce'],name='unique_seat_per_screening')]


class Payment(models.Model):
    METHODS = [('card', 'Karta płatnicza'), ('blik', 'BLIK')]
    booking = models.OneToOneField(Rezerwacja, on_delete=models.CASCADE, related_name='payment')
    method = models.CharField(max_length=12, choices=METHODS)
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    paid_at = models.DateTimeField(auto_now_add=True)
    reference = models.CharField(max_length=32, unique=True)

    def __str__(self):
        return f'{self.reference} · {self.amount} PLN'


class BookingRefund(models.Model):
    """Rejestr zwrotu demonstracyjnego; płatność pozostaje w historii."""
    booking = models.OneToOneField(Rezerwacja, on_delete=models.PROTECT, related_name='refund')
    payment = models.OneToOneField(Payment, on_delete=models.PROTECT, related_name='refund')
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    reason = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Zwrot DEMO #{self.booking_id}: {self.amount} PLN'


class ShopProduct(models.Model):
    CATEGORIES = [('bar','Bar kinowy'),('merch','Merch filmowy')]
    category = models.CharField(max_length=12, choices=CATEGORIES)
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    emoji = models.CharField(max_length=12, default='🍿')
    active = models.BooleanField(default=True)
    stock = models.PositiveIntegerField(default=100)
    def __str__(self): return self.name

class OrderItem(models.Model):
    booking = models.ForeignKey(Rezerwacja, on_delete=models.CASCADE, related_name='extras')
    product = models.ForeignKey(ShopProduct, on_delete=models.PROTECT)
    quantity = models.PositiveIntegerField(default=1)
    unit_price = models.DecimalField(max_digits=8, decimal_places=2)


class LoyaltyWallet(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='kinomania_wallet')
    points = models.PositiveIntegerField(default=0)
    def __str__(self): return f'{self.user.username}: {self.points} pkt'

class Voucher(models.Model):
    code = models.CharField(max_length=32, unique=True)
    value = models.DecimalField(max_digits=8, decimal_places=2)
    active = models.BooleanField(default=True)
    used_by = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    used_at = models.DateTimeField(null=True, blank=True)
    def __str__(self): return self.code

class Promotion(models.Model):
    """Kampania rabatowa, niezależna od jednorazowych voucherów."""
    code = models.CharField(max_length=32, unique=True)
    name = models.CharField(max_length=120)
    discount_type = models.CharField(max_length=8, choices=[('PERCENT', 'Procent'), ('AMOUNT', 'Kwota')])
    value = models.DecimalField(max_digits=8, decimal_places=2)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    usage_limit = models.PositiveIntegerField(default=100)
    uses = models.PositiveIntegerField(default=0)
    active = models.BooleanField(default=True)

    def clean(self):
        from django.core.exceptions import ValidationError
        if self.ends_at <= self.starts_at:
            raise ValidationError('Data zakończenia musi być późniejsza od daty rozpoczęcia.')
        if self.value <= 0 or (self.discount_type == 'PERCENT' and self.value > 100):
            raise ValidationError('Rabat musi być dodatni, a procent nie może przekraczać 100.')
        if self.usage_limit < 1:
            raise ValidationError('Limit wykorzystań musi być dodatni.')
        self.code = self.code.strip().upper()

    def __str__(self):
        return f'{self.code} – {self.name}'


class PromotionRedemption(models.Model):
    promotion = models.ForeignKey(Promotion, on_delete=models.PROTECT, related_name='redemptions')
    booking = models.OneToOneField('Rezerwacja', on_delete=models.PROTECT, related_name='promotion_redemption')
    user = models.ForeignKey(User, on_delete=models.PROTECT)
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)


class BookingBenefit(models.Model):
    booking = models.OneToOneField(Rezerwacja, on_delete=models.CASCADE, related_name='benefit')
    ticket_type = models.CharField(max_length=12, choices=[('normal','Normalny'),('student','Studencki'),('vip','VIP'),('family','Rodzinny')], default='normal')
    voucher = models.ForeignKey(Voucher, on_delete=models.SET_NULL, null=True, blank=True)
    points_used = models.PositiveIntegerField(default=0)
    points_earned = models.PositiveIntegerField(default=0)
    discount = models.DecimalField(max_digits=8, decimal_places=2, default=0)


class ContactMessage(models.Model):
    name = models.CharField(max_length=120)
    email = models.EmailField()
    topic = models.CharField(max_length=120)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    resolved = models.BooleanField(default=False)
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='support_tickets')
    status = models.CharField(max_length=16, choices=[('NEW', 'Nowe'), ('IN_PROGRESS', 'W trakcie'), ('ANSWERED', 'Odpowiedziane'), ('CLOSED', 'Zamknięte')], default='NEW', db_index=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.topic} · {self.email}"


class SupportReply(models.Model):
    ticket = models.ForeignKey(ContactMessage, on_delete=models.CASCADE, related_name='replies')
    author = models.ForeignKey(User, on_delete=models.PROTECT, related_name='support_replies')
    body = models.TextField(max_length=5000)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'pk']

    def __str__(self):
        return f'Odpowiedź #{self.pk} do zgłoszenia #{self.ticket_id}'


class NewsletterSubscription(models.Model):
    email = models.EmailField(unique=True)
    subscribed_at = models.DateTimeField(auto_now_add=True)
    active = models.BooleanField(default=True)

    def __str__(self):
        return self.email


class TicketEntry(models.Model):
    """Jednorazowe wejście dla opłaconej rezerwacji (QR reprezentuje rezerwację)."""
    booking = models.OneToOneField(Rezerwacja, on_delete=models.PROTECT, related_name='entry')
    payment = models.ForeignKey(Payment, on_delete=models.PROTECT)
    checked_by = models.ForeignKey(User, on_delete=models.PROTECT, related_name='checked_entries')
    checked_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f'Wejście #{self.booking_id} – {self.checked_at}'


class NotificationPreference(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='notification_preferences')
    purchases = models.BooleanField(default=True)
    refunds = models.BooleanField(default=True)
    support = models.BooleanField(default=True)
    reminders = models.BooleanField(default=True)


class UserNotification(models.Model):
    TYPES = [('purchase', 'Zakup biletu'), ('refund', 'Zwrot'), ('support', 'Obsługa klienta'), ('reminder', 'Przypomnienie o seansie')]
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    kind = models.CharField(max_length=16, choices=TYPES)
    title = models.CharField(max_length=180)
    body = models.CharField(max_length=500, blank=True)
    link = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at', '-pk']


class RewardRedemption(models.Model):
    """Historia wymian punktów na jednorazowe vouchery DEMO."""
    user = models.ForeignKey(User, on_delete=models.PROTECT, related_name='reward_redemptions')
    voucher = models.OneToOneField(Voucher, on_delete=models.PROTECT)
    points_spent = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)


class ReminderDelivery(models.Model):
    """Osobny stan dostarczenia przypomnienia; ponawianie e-maila bez duplikowania notyfikacji."""
    booking = models.OneToOneField(Rezerwacja, on_delete=models.CASCADE, related_name='reminder_delivery')
    notification = models.ForeignKey(UserNotification, on_delete=models.SET_NULL, null=True, blank=True)
    email_sent_at = models.DateTimeField(null=True, blank=True)
    attempts = models.PositiveIntegerField(default=0)
    last_error = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
