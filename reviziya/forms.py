"""«Yangi reviziya» formasi: filial, ixtiyoriy bo'lim, revizorlar, izoh (komissiya qatorlari — view'da)."""
from django import forms
from django.contrib.auth import get_user_model
from django.db.models import Q

from hisoblar.huquqlar import filial_bilan_chekla, ruxsat_filial_idlar
from hisoblar.models import Rol
from onec.models import Filial
from vositalar.models import Bolim



def revizor_rollari() -> list[str]:
    """Revizor bo'la oladigan rollar kodi: `reviziya_otkazish` huquqi bor rollar va Administrator."""
    return list(
        Rol.objects.filter(Q(tizim=True) | Q(huquqlar__contains=["reviziya_otkazish"])).values_list("kod", flat=True)
    )


class _RevizorMaydoni(forms.ModelMultipleChoiceField):
    def label_from_instance(self, user):
        profil = getattr(user, "profil", None)
        rol = profil.rol.nomi if profil is not None else "Administrator"  # profilsiz superuser
        return f"{user.get_full_name() or user.get_username()} ({rol})"


class _BolimMaydoni(forms.ModelChoiceField):
    def label_from_instance(self, bolim):
        return f"{bolim.filial.nomi} / {bolim.toliq_nomi}"


def _filiali_bor(user, filial) -> bool:
    """Foydalanuvchi profili filialga ruxsat beradimi."""
    idlar = ruxsat_filial_idlar(user)
    return idlar is None or filial.pk in idlar


def _revizor_tanlovi(user):
    """Revizor bo'la oladigan faol foydalanuvchilar — faqat so'rovchining filiallarida ishlay oladiganlar."""
    revizorlar = get_user_model().objects.filter(
        Q(profil__rol__in=revizor_rollari()) | Q(is_superuser=True), is_active=True
    )
    idlar = ruxsat_filial_idlar(user)
    if idlar is not None:
        revizorlar = revizorlar.filter(Q(profil__hamma_filial=True) | Q(profil__filiallar__in=idlar))
    return revizorlar.select_related("profil__rol").distinct().order_by("first_name", "last_name", "username")


def _begonalarni_tekshir(forma, filial) -> None:
    begonalar = [u for u in forma.cleaned_data.get("revizorlar") or [] if not _filiali_bor(u, filial)]
    if begonalar:
        ismlar = ", ".join(u.get_full_name() or u.get_username() for u in begonalar)
        forma.add_error("revizorlar", f"Bu filialga ruxsati yo'q: {ismlar}.")


class YangiReviziyaForma(forms.Form):
    filial = forms.ModelChoiceField(queryset=Filial.objects.none(), empty_label="Filialni tanlang")
    bolim = _BolimMaydoni(queryset=Bolim.objects.none(), required=False, empty_label="Butun filial")
    revizorlar = _RevizorMaydoni(queryset=get_user_model().objects.none(), widget=forms.CheckboxSelectMultiple)
    izoh = forms.CharField(required=False, max_length=2000, widget=forms.Textarea(attrs={"rows": 2}))

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["filial"].queryset = filial_bilan_chekla(Filial.objects.all(), user, "pk").order_by("nomi")
        self.fields["bolim"].queryset = (
            filial_bilan_chekla(Bolim.objects.filter(faol=True), user)
            .select_related("filial", "ota__ota")
            .order_by("filial__nomi", "nomi")
        )
        self.fields["revizorlar"].queryset = _revizor_tanlovi(user)
        self.fields["revizorlar"].error_messages["required"] = "Kamida bitta revizor tanlang."

    def clean(self):
        tozalangan = super().clean()
        filial, bolim = tozalangan.get("filial"), tozalangan.get("bolim")
        if filial is None:
            return tozalangan
        if bolim is not None and bolim.filial_id != filial.pk:
            self.add_error("bolim", "Bo'lim tanlangan filialga tegishli emas.")
        _begonalarni_tekshir(self, filial)
        return tozalangan


class RevizorlarForma(forms.Form):
    """Ochiq reviziya revizorlarini o'zgartirish."""

    revizorlar = _RevizorMaydoni(queryset=get_user_model().objects.none(), widget=forms.CheckboxSelectMultiple)

    def __init__(self, *args, user, filial, **kwargs):
        super().__init__(*args, **kwargs)
        self.filial = filial
        self.fields["revizorlar"].queryset = _revizor_tanlovi(user)
        self.fields["revizorlar"].error_messages["required"] = "Kamida bitta revizor tanlang."

    def clean(self):
        tozalangan = super().clean()
        _begonalarni_tekshir(self, self.filial)
        return tozalangan
