"""Centralna kontrola dostępu właściciela KinoManii."""

def is_owner(user):
    # Sama nazwa użytkownika nigdy nie wystarcza do nadania uprawnień.
    return bool(user.is_authenticated and user.is_active and user.username == "romek" and user.is_staff and user.is_superuser)
