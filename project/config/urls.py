from accounts import tickets_pdf
from accounts import notifications
from accounts import support_center
from accounts import management_reports
from accounts import management_dashboard
from accounts import staff_portal
from accounts import refunds
from accounts import commerce
from accounts import views, features
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from accounts.owner_access import is_owner

# Django Admin również odmawia dostępu innym superużytkownikom.
admin.site.has_permission = lambda request: is_owner(request.user)
from django.contrib.auth import views as auth_views
from django.urls import include, path
from django.views.generic import TemplateView

urlpatterns = [
    path('bilet/<int:booking_id>/pdf/', tickets_pdf.download_ticket_pdf, name='ticket_pdf'),
    path('bilet/<int:booking_id>/drukuj/', tickets_pdf.print_ticket_pdf, name='ticket_print'),
    path('powiadomienia/', notifications.center, name='notification_center'),
    path('powiadomienia/<int:notification_id>/przeczytane/', notifications.mark_read, name='notification_mark_read'),
    path('powiadomienia/wszystkie-przeczytane/', notifications.mark_all_read, name='notification_mark_all_read'),
    path('powiadomienia/ustawienia/', notifications.preferences, name='notification_preferences'),
    path("pomoc/moje-zgloszenia/", support_center.my_tickets, name="support_my_tickets"),
    path("obsluga/zgloszenia/", support_center.staff_tickets, name="support_staff_tickets"),
    path("pomoc/zgloszenie/<int:ticket_id>/", support_center.ticket_detail, name="support_ticket_detail"),
    path("menedzer/", management_dashboard.manager_dashboard, name="manager_dashboard"),
    path("menedzer/eksport/sprzedaz.csv", management_dashboard.export_sales_csv, name="manager_sales_csv"),
    path("menedzer/eksport/repertuar.csv", management_reports.export_schedule_csv, name="manager_schedule_csv"),
    path("menedzer/eksport/oblozenie.csv", management_reports.export_occupancy_csv, name="manager_occupancy_csv"),
    path("menedzer/eksport/transakcje.csv", management_reports.export_transactions_csv, name="manager_transactions_csv"),
    path("menedzer/eksport/zwroty.csv", management_reports.export_refunds_csv, name="manager_refunds_csv"),
    path("menedzer/eksport/asortyment.csv", management_reports.export_inventory_csv, name="manager_inventory_csv"),
    path("obsluga/", staff_portal.dashboard, name="staff_dashboard"),
    path("zamowienie/<int:booking_id>/anuluj/", refunds.cancel_booking, name="cancel_booking"),
    path("obsluga/sprawdz-bilet/", staff_portal.verify_ticket, name="verify_ticket"),
    path("odkryj-kino/", TemplateView.as_view(template_name="experience.html"), name="experience"),
    path("o-nas/", TemplateView.as_view(template_name="o_nas.html"), name="o_nas"),
    path("regulamin/", TemplateView.as_view(template_name="regulamin.html"), name="regulamin"),
    path("kinomania-plus/", TemplateView.as_view(template_name="klub.html"), name="klub"),
    path("promocje/", TemplateView.as_view(template_name="promocje.html"), name="promocje"),
    path("kup-bilet/", views.booking_start, name="booking_start"),
    path("zamowienie/<int:booking_id>/dodatki/", views.booking_extras, name="booking_extras"),
    path("bar-i-merch/", views.shop, name="shop"),
    path("zamowienie/<int:booking_id>/platnosc/", commerce.checkout_v9, name="checkout"),
    path("moje-punkty/", commerce.club_account, name="club_account"),
    path("moje-punkty/wymien/", commerce.redeem_reward, name="redeem_reward"),
    path("bilet/<int:booking_id>/", views.ticket, name="ticket"),
    path("filmy/", features.catalog, name="catalog"),
    path("film/<int:pk>/", features.film_detail, name="film_detail"),
    path("film/<int:pk>/akcja/", features.interact, name="film_interact"),
    path("profil/", features.profile, name="profile"),
    path("", views.home, name="home"),

    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("login/", auth_views.LoginView.as_view(), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("repertuar/", views.repertuar, name="repertuar"),
    path("premiery/", views.premiery, name="premiery"),
    path("seanse/", views.seanse, name="seanse"),
    path("rezerwacje/", views.rezerwacje, name="rezerwacje"),
    path("cennik/", views.cennik, name="cennik"),
    path("o-kinie/", views.kino, name="kino"),
    path("kontakt/", views.kontakt, name="kontakt"),
    path("wybor-miejsc/<int:seans_id>/", views.wybor_miejsc, name="wybor_miejsc"),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

  