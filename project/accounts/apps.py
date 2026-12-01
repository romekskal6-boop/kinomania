from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "accounts"
    verbose_name = "KinoMania – zarządzanie"

    def ready(self):
        import accounts.signals
        # Polskie etykiety w panelu administracyjnym bez zmian schematu bazy.
        # Modyfikujemy wyłącznie nazwy prezentacyjne modeli.
        from django.apps import apps
        labels = {
            "accounts": {
                "Gatunek": ("gatunek", "gatunki"),
                "Aktor": ("aktor", "aktorzy"),
                "Rezyser": ("reżyser", "reżyserzy"),
                "Film": ("film", "filmy"),
                "Sala": ("sala kinowa", "sale kinowe"),
                "Seans": ("seans", "seanse"),
                "Rezerwacja": ("rezerwacja", "rezerwacje"),
                "Miejsce": ("miejsce", "miejsca"),
                "RezerwowaneMiejsce": ("zarezerwowane miejsce", "zarezerwowane miejsca"),
                "TypBiletu": ("typ biletu", "typy biletów"),
                "FilmExtra": ("dodatek do filmu", "dodatki do filmów"),
                "FilmInteraction": ("ocena i aktywność filmu", "oceny i aktywności filmów"),
                "SeatClaim": ("blokada miejsca", "blokady miejsc"),
                "Payment": ("płatność", "płatności"),
                "BookingRefund": ("zwrot rezerwacji", "zwroty rezerwacji"),
                "ShopProduct": ("produkt sklepu", "produkty sklepu"),
                "OrderItem": ("pozycja zamówienia", "pozycje zamówień"),
                "LoyaltyWallet": ("portfel lojalnościowy", "portfele lojalnościowe"),
                "Voucher": ("voucher", "vouchery"),
                "Promotion": ("promocja", "promocje"),
                "PromotionRedemption": ("wykorzystanie promocji", "wykorzystane promocje"),
                "BookingBenefit": ("korzyść z rezerwacji", "korzyści z rezerwacji"),
                "ContactMessage": ("wiadomość kontaktowa", "wiadomości kontaktowe"),
                "SupportReply": ("odpowiedź obsługi", "odpowiedzi obsługi"),
                "NewsletterSubscription": ("subskrypcja newslettera", "subskrypcje newslettera"),
                "TicketEntry": ("wejście na bilet", "wejścia na bilety"),
                "NotificationPreference": ("ustawienie powiadomień", "ustawienia powiadomień"),
                "UserNotification": ("powiadomienie użytkownika", "powiadomienia użytkowników"),
                "RewardRedemption": ("wymiana punktów", "wymiany punktów"),
                "ReminderDelivery": ("wysyłka przypomnienia", "wysyłki przypomnień"),
            },
            "movies": {
                "Director": ("reżyser", "reżyserzy"),
                "Actor": ("aktor", "aktorzy"),
                "Film": ("film", "filmy"),
                "Screening": ("seans", "seanse"),
                "Premiere": ("premiera", "premiery"),
            },
            "reservations": {
                "Reservation": ("rezerwacja", "rezerwacje"),
            },
        }
        for app_label, model_labels in labels.items():
            for model_name, (singular, plural) in model_labels.items():
                model = apps.get_model(app_label, model_name)
                model._meta.verbose_name = singular
                model._meta.verbose_name_plural = plural