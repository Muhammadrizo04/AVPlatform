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


# Panelning asosiy bo'limlari (avvalgi umumiy `korish` kaliti): ulardan biri bo'lsa foydalanuvchi panel ishchisi,
# aks holda reviziya o'tkazuvchi telefon sahifasiga yo'naltiriladi.
ASOSIY_KORISH = (
    ("av_korish", "vositalar:royxat"),
    ("akt_korish", "mol:akt_royxat"),
    ("javobgar_korish", "mol:xodimlar"),
    ("bolim_korish", "vositalar:bolimlar"),
)
# Qolgan bo'limlar — kirgandan keyingi sahifa navbati (mobil reviziyadan keyin).
BOSHQA_KORISH = (
    ("reviziya_korish", "reviziya:royxat"),
    ("hisobot", "hisobotlar:kesim"),
    ("chiqim_korish", "chiqimlar:royxat"),
    ("kirim_korish", "kirimlar:royxat"),
    ("import", "importlar:yuklash"),
    ("sozlama", "panel:umumiy"),
    ("tozalash", "hisobotlar:tozalash"),
)


def asosiy_korish_bor(user) -> bool:
    """AV ro'yxati, aktlar, javobgarlar yoki bo'limlardan birini ko'radimi (avvalgi `korish`)."""
    return any(huquqi_bor(user, k) for k, _ in ASOSIY_KORISH)


def korish_bor(user) -> bool:
    """Birorta bo'limning «Ko'rish» huquqi bormi."""
    return any(huquqi_bor(user, a.kalit) for a in AMALLAR.values() if a.ustun == "korish")


def _url_bor(nom: str) -> bool:
    from django.urls import NoReverseMatch, reverse

    try:
        reverse(nom)
    except NoReverseMatch:
        return False
    return True


def kirish_sahifasi(user) -> str | None:
    """Kirgandan keyingi sahifa (URL nomi): bosh sahifa -> asosiy bo'lim -> mobil reviziya -> boshqa bo'lim.

    None — panelda ochiladigan sahifa yo'q (kirish rad etiladi)."""
    if huquqi_bor(user, "bosh_sahifa"):
        return "panel:bosh"
    for kalit, nom in ASOSIY_KORISH:
        if huquqi_bor(user, kalit):
            return nom
    if huquqi_bor(user, "reviziya_otkazish"):
        return "reviziya:mobil"
    for kalit, nom in BOSHQA_KORISH:
        if huquqi_bor(user, kalit) and _url_bor(nom):
            return nom
    return None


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

        ichki.huquq_amali = amal  # testlar va hujjat uchun: view qaysi kalitni talab qiladi
        return ichki

    return dekorator


def admin_kerak(view):
    """Dekorator: foydalanuvchi va rollarni boshqarish — faqat Administrator roli yoki superuser.

    `sozlama` huquqi bor boshqa rol ham 403 oladi (o'ziga administrator huquqini berib ololmasin)."""

    @wraps(view)
    def ichki(request, *args, **kwargs):
        if not admin_mi(request.user):
            raise PermissionDenied
        return view(request, *args, **kwargs)

    return amal_kerak("sozlama")(ichki)
