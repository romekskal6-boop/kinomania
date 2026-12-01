from django.urls import path
from django.contrib.auth.views import LogoutView

from accounts import views
from .views import register

urlpatterns = [
    path("informacje/<slug:slug>/", views.footer_page, name="footer_page"),
    path("newsletter/", views.newsletter, name="newsletter"),
    path("register/", register, name="register"),
    path("repertuar/", views.repertuar, name="repertuar"),
    path("premiery/", views.premiery, name="premiery"),
    path("seanse/", views.seanse, name="seanse"),
    path("rezerwacje/", views.rezerwacje, name="rezerwacje"),
    path("cennik/", views.cennik, name="cennik"),
    path("o-kinie/", views.kino, name="kino"),
    path("kontakt/", views.kontakt, name="kontakt"),

    path(
        "seans/<int:seans_id>/miejsca/",
        views.wybor_miejsc,
        name="wybor_miejsc",
    ),

    path(
        "rezerwacja/nowa/",
        views.nowa_rezerwacja,
        name="nowa_rezerwacja",
    ),

    path(
        "logout/",
        LogoutView.as_view(),
        name="logout",
    ),
]