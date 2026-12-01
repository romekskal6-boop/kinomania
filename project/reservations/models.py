from django.contrib.auth.models import User
from django.db import models
from movies.models import Screening
from typing import ClassVar


class Reservation(models.Model):

    STATUS_CHOICES: ClassVar[tuple[tuple[str, str], ...]] = (
        ("ACTIVE", "Active"),
        ("CANCELLED", "Cancelled"),
    )

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE
    )

    screening = models.ForeignKey(
        Screening,
        on_delete=models.CASCADE
    )

    tickets = models.PositiveIntegerField()

    reservation_date = models.DateTimeField(
        auto_now_add=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="ACTIVE"
    )

    def __str__(self):
        return f"{self.user.username}"
