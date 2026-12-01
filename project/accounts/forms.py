from typing import ClassVar

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Rezerwacja


class RegisterForm(UserCreationForm):
    username = forms.CharField(help_text="")
    email = forms.EmailField(required=True)
    password1 = forms.CharField(
        widget=forms.PasswordInput,
        help_text=""
    )
    password2 = forms.CharField(
        widget=forms.PasswordInput,
        help_text=""
    )

    class Meta:
        model = User
        fields: ClassVar[tuple[str, ...]] = (
            "username",
            "email",
            "password1",
            "password2",
        )


class RezerwacjaForm(forms.ModelForm):
    class Meta:
        model = Rezerwacja
        fields: ClassVar[tuple[str, ...]] = (
            "seans",
        )