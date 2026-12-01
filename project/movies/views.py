from django.shortcuts import render

from .models import Film, Premiere


def repertuar(request):
    films = Film.objects.all()

    return render(
        request,
        "repertuar.html",
        {
            "films": films
        }
    )


def premiery(request):

    premiery = Premiere.objects.order_by(
        "release_date"
    )

    return render(
        request,
        "movies/premiery.html",
        {
            "premiery": premiery
        }
    )