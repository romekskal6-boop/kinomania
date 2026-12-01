from django import forms
from django.core.exceptions import ValidationError
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.http import urlencode

from .models import (
    Film,
    Miejsce,
    Rezerwacja,
    RezerwowaneMiejsce,
    Sala,
    Seans,
    TypBiletu,
)


@admin.register(Film)
class FilmAdmin(admin.ModelAdmin):
    list_display = ("title", "premiere_date", "rezyser", "liczba_aktorow", "lista_gatunkow", "zobacz_na_stronie")
    search_fields = ("title", "description", "rezyser__nazwisko", "aktorzy__nazwisko")
    list_filter = ("premiere_date", "gatunki")
    autocomplete_fields = ("rezyser", "aktorzy", "gatunki")
    list_select_related = ("rezyser",)
    list_per_page = 25
    readonly_fields = ("podglad_plakatu", "zobacz_na_stronie", "instrukcja_powiazan")
    fieldsets = (("Informacje o filmie", {"fields": ("title", "description", "premiere_date", "poster", "podglad_plakatu")}), ("Twórcy i klasyfikacja", {"fields": ("instrukcja_powiazan", "rezyser", "aktorzy", "gatunki")}))

    @admin.display(description="Liczba aktorów")
    def liczba_aktorow(self, obj):
        return obj.aktorzy.count()

    @admin.display(description="Gatunki")
    def lista_gatunkow(self, obj):
        return ", ".join(obj.gatunki.values_list("nazwa", flat=True)) or "—"

    @admin.display(description="Widok klienta")
    def zobacz_na_stronie(self, obj):
        if not obj or not obj.pk:
            return "Zapisz film, aby otworzyć podgląd."
        return format_html('<a href="{}" target="_blank" rel="noopener">Otwórz kartę filmu ↗</a>', reverse("film_detail", args=[obj.pk]))

    @admin.display(description="Jak wyświetlają się dane?")
    def instrukcja_powiazan(self, obj):
        return "Wybierz reżysera, aktorów i gatunki z list. Po zapisaniu filmu dane pojawią się na karcie filmu. Nowe osoby i gatunki dodaj w odpowiednich sekcjach administracji, a następnie przypisz je do filmu. Dane wpisane tylko w kartę aktora nie przypisują go automatycznie do żadnego filmu."

    @admin.display(description="Podgląd plakatu")
    def podglad_plakatu(self, obj):
        if obj.pk and obj.poster:
            return format_html('<img src="{}" alt="Plakat" style="max-height:220px;max-width:160px;object-fit:contain;border-radius:8px" />', obj.poster.url)
        return "Brak przesłanego plakatu"


@admin.register(Sala)
class SalaAdmin(admin.ModelAdmin):
    search_fields = ("nazwa",)
    list_per_page = 30
    list_display = (
        "nazwa",
        "liczba_rzedow",
        "miejsca_w_rzedzie",
    )


class SeansScheduleForm(forms.ModelForm):
    class Meta:
        model = Seans
        fields = '__all__'

    def clean(self):
        data = super().clean()
        if any(key not in data for key in ('film','sala','date','time')):
            return data
        from .schedule import validate_show
        show = Seans(pk=self.instance.pk, film=data['film'], sala=data['sala'], date=data['date'], time=data['time'])
        if self.instance.pk and (self.instance.film_id != show.film_id or self.instance.sala_id != show.sala_id or self.instance.date != show.date or self.instance.time != show.time):
            if Rezerwacja.objects.filter(seans_id=self.instance.pk).exists():
                raise ValidationError('Nie można przenieść seansu, do którego istnieją rezerwacje. Najpierw rozwiąż ich obsługę.')
        try:
            validate_show(show)
        except ValidationError as exc:
            self.add_error('time', exc.message_dict.get('time', exc.messages))
        return data

@admin.register(Seans)
class SeansAdmin(admin.ModelAdmin):
    form = SeansScheduleForm
    list_display = ("film", "sala", "date", "time", "cena")
    list_filter = ("date", "sala", "film")
    search_fields = ("film__title", "sala__nazwa")
    list_select_related = ("film", "sala")
    date_hierarchy = "date"
    list_per_page = 30
    ordering = ("-date", "-time")


@admin.register(Rezerwacja)
class RezerwacjaAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "seans",
        "data_rezerwacji",
        "status",
        "ilosc_miejsc",
    )
    list_filter = ("status", "data_rezerwacji")
    search_fields = ("user__username", "seans__film__title")
    list_select_related = ("user", "seans__film")
    list_per_page = 30
    date_hierarchy = "data_rezerwacji"


@admin.register(Miejsce)
class MiejsceAdmin(admin.ModelAdmin):
    list_filter = ("sala",)
    search_fields = ("sala__nazwa",)
    ordering = ("sala_id", "rzad", "numer")
    list_per_page = 50
    list_display = (
        "sala",
        "rzad",
        "numer",
    )


@admin.register(RezerwowaneMiejsce)
class RezerwowaneMiejsceAdmin(admin.ModelAdmin):
    list_select_related = ("rezerwacja", "miejsce")
    list_display = (
        "rezerwacja",
        "miejsce",
    )


@admin.register(TypBiletu)
class TypBiletuAdmin(admin.ModelAdmin):
    list_display = (
        "nazwa",
        "cena",
    )
from .models import FilmExtra, FilmInteraction
admin.site.register(FilmExtra)
admin.site.register(FilmInteraction)
from .models import SeatClaim
admin.site.register(SeatClaim)

from .models import ShopProduct, OrderItem
admin.site.register(ShopProduct)
admin.site.register(OrderItem)

from .models import LoyaltyWallet, Voucher, BookingBenefit
admin.site.register(LoyaltyWallet)
admin.site.register(Voucher)
admin.site.register(BookingBenefit)


# Administracja encjami wymaganymi na egzaminie.
from .models import Aktor, Rezyser, Gatunek

class OsobaAdminMixin:
    readonly_fields = ("podglad_zdjecia",)

    @admin.display(description="Powiązane filmy")
    def powiazane_filmy(self, obj):
        return obj.filmy.count()

    @admin.display(description="Zdjęcie")
    def podglad_zdjecia(self, obj):
        if obj and obj.zdjecie:
            return format_html('<img src="{}" style="max-height:110px;max-width:110px;object-fit:cover;border-radius:8px" alt="Zdjęcie" />', obj.zdjecie.url)
        return "Brak zdjęcia"

@admin.register(Aktor)
class AktorAdmin(OsobaAdminMixin, admin.ModelAdmin):
    ordering = ("nazwisko", "imie")
    list_per_page = 30
    list_display = ("imie", "nazwisko", "powiazane_filmy", "podglad_zdjecia")
    search_fields = ("imie", "nazwisko")

@admin.register(Rezyser)
class RezyserAdmin(OsobaAdminMixin, admin.ModelAdmin):
    ordering = ("nazwisko", "imie")
    list_per_page = 30
    list_display = ("imie", "nazwisko", "powiazane_filmy", "podglad_zdjecia")
    search_fields = ("imie", "nazwisko")

@admin.register(Gatunek)
class GatunekAdmin(admin.ModelAdmin):
    @admin.display(description="Powiązane filmy")
    def powiazane_filmy(self, obj):
        return obj.filmy.count()

    list_display = ("nazwa", "powiazane_filmy")
    ordering = ("nazwa",)
    search_fields = ("nazwa",)



admin.site.site_header = "KinoMania | Panel administracyjny"
admin.site.site_title = "KinoMania Admin"
admin.site.index_title = "Zarządzanie portalem kinowym"


from .models import ContactMessage

@admin.register(ContactMessage)
class ContactMessageAdmin(admin.ModelAdmin):
    list_display = ('topic', 'name', 'email', 'created_at', 'resolved')
    list_filter = ('resolved', 'topic', 'created_at')
    search_fields = ('name', 'email', 'topic', 'message')
    readonly_fields = ('name', 'email', 'topic', 'message', 'created_at')


from .models import NewsletterSubscription

@admin.register(NewsletterSubscription)
class NewsletterSubscriptionAdmin(admin.ModelAdmin):
    list_display = ("email", "subscribed_at", "active")
    list_filter = ("active", "subscribed_at")
    search_fields = ("email",)

# Zachowuję historię zwrotów demonstracyjnych w panelu administratora.
from .models import BookingRefund
admin.site.register(BookingRefund)

from .models import Promotion, PromotionRedemption
@admin.register(Promotion)
class PromotionAdmin(admin.ModelAdmin):
    list_display = ('code','name','discount_type','value','starts_at','ends_at','uses','usage_limit','active')
    list_filter = ('active','discount_type','starts_at','ends_at')
    search_fields = ('code','name')
    readonly_fields = ('uses',)
    def save_model(self, request, obj, form, change):
        obj.full_clean()
        super().save_model(request,obj,form,change)
@admin.register(PromotionRedemption)
class PromotionRedemptionAdmin(admin.ModelAdmin):
    list_display = ('promotion','booking','user','amount','created_at')
    readonly_fields = ('promotion','booking','user','amount','created_at')
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return False
    def has_delete_permission(self, request, obj=None): return False
