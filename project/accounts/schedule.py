"""Wspólna walidacja harmonogramu, również dla panelu administracyjnego."""
from datetime import datetime, timedelta, time
from django.core.exceptions import ValidationError
from django.utils import timezone
from .models import FilmExtra, Seans

DEFAULT_RUNTIME = 120
DEFAULT_BREAK = 20
OPENING = time(10, 0)
LAST_START = time(22, 0)

def runtime_minutes(film):
    try:
        value = film.extra.runtime
    except FilmExtra.DoesNotExist:
        value = None
    return value if value and value > 0 else DEFAULT_RUNTIME

def bounds(date, start, runtime, break_minutes=DEFAULT_BREAK):
    beginning = datetime.combine(date, start)
    return beginning, beginning + timedelta(minutes=runtime + break_minutes)

def overlaps(first, second):
    return first[0] < second[1] and second[0] < first[1]

def conflicts_for(show, *, break_minutes=DEFAULT_BREAK):
    if not show.sala_id or not show.film_id or not show.date or not show.time:
        return []
    current = bounds(show.date, show.time, runtime_minutes(show.film), break_minutes)
    # Sąsiedni dzień jest ważny dla seansów kończących się po północy.
    candidates = (Seans.objects.filter(sala_id=show.sala_id,
        date__range=(show.date-timedelta(days=1), show.date+timedelta(days=1)))
        .exclude(pk=show.pk).select_related('film__extra').order_by('date','time','pk'))
    return [other for other in candidates if overlaps(current, bounds(other.date, other.time, runtime_minutes(other.film), break_minutes))]

def validate_show(show, *, break_minutes=DEFAULT_BREAK):
    if not show.sala_id or not show.film_id or not show.date or not show.time:
        return
    if show.time < OPENING or show.time > LAST_START:
        raise ValidationError({'time': 'Początek seansu musi przypadać między 10:00 a 22:00.'})
    collisions = conflicts_for(show, break_minutes=break_minutes)
    if collisions:
        raise ValidationError({'time': 'Sala jest zajęta przez inny seans (uwzględniono czas filmu i przerwę techniczną). Konflikt: ' + ', '.join(str(s.pk) for s in collisions[:5])})

def conflicts_in_range(start_date, end_date, *, break_minutes=DEFAULT_BREAK):
    shows = list(Seans.objects.filter(sala__isnull=False, date__range=(start_date-timedelta(days=1),end_date+timedelta(days=1))).select_related('film__extra','sala').order_by('sala_id','date','time','pk'))
    by_room = {}
    for show in shows:
        by_room.setdefault(show.sala_id, []).append(show)
    result = []
    for room_shows in by_room.values():
        for i, first in enumerate(room_shows):
            first_interval = bounds(first.date,first.time,runtime_minutes(first.film),break_minutes)
            for second in room_shows[i+1:]:
                if overlaps(first_interval,bounds(second.date,second.time,runtime_minutes(second.film),break_minutes)) and start_date <= second.date <= end_date:
                    result.append({'first':first,'second':second,'sala':first.sala,'date':second.date,'time':second.time,'total':2})
    return result
