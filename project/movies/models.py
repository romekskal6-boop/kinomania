from django.db import models


class Director(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    birth_date = models.DateField()

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class Actor(models.Model):
    first_name = models.CharField(max_length=100)
    last_name = models.CharField(max_length=100)
    birth_date = models.DateField()

    def __str__(self):
        return f"{self.first_name} {self.last_name}"


class Film(models.Model):
    title = models.CharField(max_length=200)

    year = models.PositiveIntegerField()

    genre = models.CharField(max_length=100)

    description = models.TextField()

    poster = models.ImageField(
        upload_to="posters/"
    )

    director = models.ForeignKey(
        Director,
        on_delete=models.CASCADE
    )

    actors = models.ManyToManyField(
        Actor
    )

    def __str__(self):
        return self.title


class Screening(models.Model):
    movie = models.ForeignKey(
        Film,
        on_delete=models.CASCADE
    )

    screening_date = models.DateTimeField()

    capacity = models.PositiveIntegerField(
        default=100
    )

    def __str__(self):
        return f"{self.movie.title} - {self.screening_date}"
    from django.db import models


class Premiere(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField()
    release_date = models.DateField()
    poster = models.ImageField(
        upload_to="premieres/",
        blank=True,
        null=True
    )

    def __str__(self):
        return self.title