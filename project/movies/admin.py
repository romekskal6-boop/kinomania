from django.contrib import admin

from .models import Actor, Director, Film, Screening




@admin.register(Director)
class DirectorAdmin(admin.ModelAdmin):
    list_display = ("first_name", "last_name", "birth_date")




@admin.register(Actor)
class ActorAdmin(admin.ModelAdmin):
    list_display = ("first_name", "last_name", "birth_date")




class ScreeningInline(admin.TabularInline):
    model = Screening
    extra = 1




@admin.register(Film)
class FilmAdmin(admin.ModelAdmin):
    list_display = (
        "title",
        "year",
        "genre",
        "director",
    )



    search_fields = (
        "title",
        "genre",
    )



    list_filter = (
        "year",
        "genre",
    )



    inlines = [ScreeningInline]