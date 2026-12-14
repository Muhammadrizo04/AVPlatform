"""Sozlamalar → «Rollar»: rol yaratish, tahrirlash (huquqlar matritsasi), nusxa olish, o'chirish.

Faqat Administrator roli yoki superuser (`admin_kerak`). Administrator (`tizim=True`) roli tahrirlanmaydi va
o'chirilmaydi — u doim barcha huquqlarga ega. Har o'zgarish `jurnal` ga yoziladi (`obyekt_turi="hisoblar.rol"`).
"""
from django import forms
from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.db.models import Count
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from hisoblar.huquqlar import AMALLAR, BOLIMLAR, USTUNLAR, admin_kerak, korish_kaliti, tozala
from hisoblar.models import Rol
from jurnal.yoz import yoz

MAX_PK = 2**62


class RolForma(forms.Form):
    nomi = forms.CharField(label="Rol nomi", max_length=100)
    huquq = forms.MultipleChoiceField(choices=[(k, a.nomi) for k, a in AMALLAR.items()], required=False)

    def __init__(self, *args, rol=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.rol = rol

    def clean_nomi(self):
        nomi = " ".join(self.cleaned_data["nomi"].split())
        if not nomi:
            raise ValidationError("Nom kiriting.")
        qs = Rol.objects.filter(nomi__iexact=nomi)
        if self.rol is not None:
            qs = qs.exclude(pk=self.rol.pk)
        if qs.exists():
            raise ValidationError("Bu nomli rol bor.")
        return nomi

    def clean_huquq(self):
        return tozala(self.cleaned_data["huquq"])


def _ol(pk) -> Rol:
    if pk > MAX_PK:
        raise Http404
    rol = Rol.objects.filter(pk=pk).first()
    if rol is None:
        raise Http404
    return rol


def _yangi_kod(nomi: str) -> str:
    """Nomdan slug (o'zbek apostroflari tushib qoladi); bo'sh bo'lsa «rol»; band bo'lsa -2, -3, ..."""
    asos = slugify(nomi.replace("'", "").replace("ʻ", "").replace("’", ""))[:40].strip("-") or "rol"
    kod, n = asos, 1
    while Rol.objects.filter(kod=kod).exists():
        n += 1
        kod = f"{asos}-{n}"
    return kod


def _nomlar(kalitlar) -> str:
    """Amallar ko'rinish nomlari katalog tartibida, vergul bilan."""
    toplam = set(kalitlar)
    return ", ".join(a.nomi for k, a in AMALLAR.items() if k in toplam)


def _huquq_farqi_yoz(kim, rol, eski: set, yangi: set) -> None:
    olingan, qoshilgan = eski - yangi, yangi - eski
    if olingan or qoshilgan:
        yoz(kim, rol, "huquq", _nomlar(olingan), _nomlar(qoshilgan))


def _matritsa(tanlangan: set) -> dict:
    """Shablon uchun: bo'lim qatorlari (ustun kataklari) va alohida belgilar."""
    qatorlar = []
    for bolim, nomi in BOLIMLAR:
        kataklar = []
        for ustun, _ in USTUNLAR:
            amal = next((a for a in AMALLAR.values() if a.bolim == bolim and a.ustun == ustun), None)
            if amal is None:
                kataklar.append(None)
                continue
            kerak = korish_kaliti(bolim) if ustun != "korish" else None
            kataklar.append({"amal": amal, "belgi": amal.kalit in tanlangan, "kerak": kerak})
        qatorlar.append({"kalit": bolim, "nomi": nomi, "kataklar": kataklar,
                         "izoh": "AV ro'yxatini ko'rish kerak" if bolim == "taqsimot" else ""})
    belgilar = [{"amal": a, "belgi": a.kalit in tanlangan} for a in AMALLAR.values() if a.ustun == "belgi"]
    return {"qatorlar": qatorlar, "belgilar": belgilar, "ustunlar": USTUNLAR}


@admin_kerak
def rollar(request):
    royxat = list(Rol.objects.annotate(foydalanuvchi_soni=Count("profillar")).order_by("-tizim", "nomi"))
    for r in royxat:
        r.huquq_soni = len(r.amallar())
    return render(request, "panel/sozlamalar/rollar.html", {"rollar": royxat})


@admin_kerak
def rol_yangi(request):
    forma = RolForma(request.POST or None)
    if request.method == "POST" and forma.is_valid():
        with transaction.atomic():
            d = forma.cleaned_data
            rol = Rol.objects.create(kod=_yangi_kod(d["nomi"]), nomi=d["nomi"], huquqlar=d["huquq"])
            yoz(request.user, rol, "nomi", "", rol.nomi)
            _huquq_farqi_yoz(request.user, rol, set(), set(d["huquq"]))
        messages.success(request, f"«{rol.nomi}» roli yaratildi.")
        return redirect("panel:rol_tahrir", rol.pk)
    tanlangan = set(tozala(request.POST.getlist("huquq"))) if request.method == "POST" else set()
    return render(request, "panel/sozlamalar/rol.html", {"forma": forma, "rol": None, **_matritsa(tanlangan)})


@admin_kerak
def rol_tahrir(request, pk):
    rol = _ol(pk)
    if rol.tizim:
        if request.method == "POST":
            raise PermissionDenied
        return render(request, "panel/sozlamalar/rol.html", {
            "forma": RolForma(initial={"nomi": rol.nomi}, rol=rol), "rol": rol, **_matritsa(rol.amallar()),
        })
    forma = RolForma(request.POST or None, initial={"nomi": rol.nomi}, rol=rol)
    if request.method == "POST" and forma.is_valid():
        d = forma.cleaned_data
        with transaction.atomic():
            rol = Rol.objects.select_for_update().get(pk=rol.pk)
            eski_nomi, eski = rol.nomi, rol.amallar()
            rol.nomi, rol.huquqlar = d["nomi"], d["huquq"]
            rol.save(update_fields=["nomi", "huquqlar"])
            if eski_nomi != rol.nomi:
                yoz(request.user, rol, "nomi", eski_nomi, rol.nomi)
            _huquq_farqi_yoz(request.user, rol, eski, set(d["huquq"]))
        messages.success(request, f"«{rol.nomi}» roli saqlandi.")
        return redirect("panel:rollar")
    tanlangan = set(tozala(request.POST.getlist("huquq"))) if request.method == "POST" else rol.amallar()
    return render(request, "panel/sozlamalar/rol.html", {"forma": forma, "rol": rol, **_matritsa(tanlangan)})


@require_POST
@admin_kerak
def rol_nusxa(request, pk):
    manba = _ol(pk)
    asos = f"{manba.nomi} (nusxa)"[:90]
    nomi, n = asos, 1
    while Rol.objects.filter(nomi__iexact=nomi).exists():
        n += 1
        nomi = f"{manba.nomi} (nusxa {n})"[:100]
    huquqlar = [k for k in AMALLAR if k in manba.amallar()]
    with transaction.atomic():
        rol = Rol.objects.create(kod=_yangi_kod(nomi), nomi=nomi, huquqlar=huquqlar)
        yoz(request.user, rol, "nomi", "", rol.nomi)
        _huquq_farqi_yoz(request.user, rol, set(), set(huquqlar))
    messages.success(request, f"«{rol.nomi}» yaratildi — kerakli huquqlarni o'zgartiring.")
    return redirect("panel:rol_tahrir", rol.pk)


@require_POST
@admin_kerak
def rol_ochir(request, pk):
    rol = _ol(pk)
    if rol.tizim:
        raise PermissionDenied
    with transaction.atomic():
        rol = Rol.objects.select_for_update().get(pk=rol.pk)
        soni = rol.profillar.count()
        if soni:
            messages.error(request, f"«{rol.nomi}» o'chirilmadi: {soni} ta foydalanuvchi bu rolda.")
            return redirect("panel:rollar")
        yoz(request.user, rol, "nomi", rol.nomi, "")
        _huquq_farqi_yoz(request.user, rol, rol.amallar(), set())
        nomi = rol.nomi
        rol.delete()
    messages.success(request, f"«{nomi}» roli o'chirildi.")
    return redirect("panel:rollar")
