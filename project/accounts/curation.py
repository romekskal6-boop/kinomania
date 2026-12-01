"""Public catalog curation. Never deletes films, screenings or reservations."""
from django.db.models import Q

EXCLUDED_TITLES = (
    "ஜெயிலர் 2", "Twoje imię.", "Bleach: Fade to Black", "Bleach: Hell Verse",
    "Bleach: Memories Of Nobody", "Bleach: The DiamondDust Rebellion",
    "하이브 치어링 파티", "투모로우바이투게더 월드 투어 ‘액트 : 투모로우'",
    "세븐틴 월드 투어 '뉴_'", "Dziecięcy świat",
)

def public_films(queryset):
    return queryset.exclude(title__in=EXCLUDED_TITLES)
