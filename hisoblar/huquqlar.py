"""Rol va filial bo'yicha huquqlar. Tekshiruv har so'rovda server tomonida."""
from functools import wraps

from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import PermissionDenied
from django.db.models import QuerySet

from .katalog import AMALLAR, BOLIMLAR, USTUNLAR, Amal, korish_kaliti, tozala  # noqa: F401
from .models import Rol, RolKod  # noqa: F401


def _profil(user):
    return getattr(user, "profil", None)


def rol_of(user) -> str | None:
    """Foydalanuvchi rolining kodi (kirmagan yoki profilsiz — None)."""
    if not getattr(user, "is_authenticated", False):
        return None
    profil = _profil(user)
    return profil.rol_id if profil else None


def _rol_amallari(user) -> set[str]:
    """Rol to'plami bir user obyekti (bir so'rov) ichida keshlanadi: qayta-qayta so'ralmaydi."""
    amallar = getattr(user, "_rol_amallari", None)
    if amallar is None:
        profil = _profil(user)
        amallar = profil.rol.amallar() if profil is not None else set()
        user._rol_amallari = amallar
    return amallar


def huquqi_bor(user, amal: str) -> bool:
    if not getattr(user, "is_authenticated", False) or not user.is_active:
        return False
    if user.is_superuser:
        return amal in AMALLAR
    return amal in _rol_amallari(user)


def admin_mi(user) -> bool:
    """Superuser yoki tizim (Administrator) rolidagi faol foydalanuvchi: foydalanuvchi va rollarni boshqaradi."""
    if not getattr(user, "is_authenticated", False) or not user.is_active:
        return False
    if user.is_superuser:
        return True
    profil = _profil(user)
    return bool(profil is not None and profil.rol.tizim)


def ruxsat_filial_idlar(user) -> set[int] | None:
    """Ruxsat berilgan filial pk'lari; None = hamma filial."""
    if user.is_superuser:
        return None
    profil = getattr(user, "profil", None)
    if profil is None:
        return set()
    if profil.hamma_filial:
        return None
    # Bir so'rov (bir user obyekti) ichida qayta-qayta so'ralmasin.
    idlar = getattr(user, "_ruxsat_filial_idlar", None)
    if idlar is None:
        idlar = set(profil.filiallar.values_list("pk", flat=True))
        user._ruxsat_filial_idlar = idlar
    return set(idlar)


def filial_bilan_chekla(qs: QuerySet, user, maydon: str = "filial") -> QuerySet:
    idlar = ruxsat_filial_idlar(user)
    if idlar is None:
        return qs
    return qs.filter(**{f"{maydon}__in": idlar})


def amal_kerak(amal: str):
    """Dekorator: kirmagan -> kirish sahifasiga; huquq yo'q -> 403."""

    def dekorator(view):
        @wraps(view)
        def ichki(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if not huquqi_bor(request.user, amal):
                raise PermissionDenied
            return view(request, *args, **kwargs)

        return ichki

    return dekorator
