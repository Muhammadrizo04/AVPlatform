import uuid
from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.db.models import Q
from django.http import Http404
from django.shortcuts import redirect, render
from django.utils.cache import patch_vary_headers
from django.utils.http import url_has_allowed_host_and_scheme

from hisoblar.huquqlar import amal_kerak, filial_bilan_chekla, huquqi_bor, ruxsat_filial_idlar
from hisoblar.parametrlar import son
from mol.sorovlar import faol_xodimlar
from onec.models import AV, Filial, Harakat1C
from panel.sahifalash import sahifala
from panel.saralash import Saralash
from vositalar import amallar
from vositalar.filtrlar import korinadigan_av_idlari
from vositalar.models import Bolim, Holat

from .servis import HOLATLAR, JOYLANGAN, JOYLANMAGAN, bolimsiz_qatorlar, kirimlar_qs, tur_nomi

SAHIFA_HAJMI = 50
USTUNLAR = {
    "sana": "sana", "hujjat": "hujjat_raqami", "av": "av__nomi", "filial": "filial__nomi", "soni": "soni",
    "summa": "summa", "holat": "joylanmagan",
}


def _uuid(qiymat):
    try:
        return uuid.UUID(str(qiymat).strip())
    except ValueError:
        return None


def _sana(qiymat) -> date | None:
    try:
        return date.fromisoformat((qiymat or "").strip())
    except ValueError:
        return None


def _royxat_qs(request):
    qs = filial_bilan_chekla(kirimlar_qs(), request.user)
    holat = request.GET.get("holat")
    if holat is None or holat not in {JOYLANMAGAN, JOYLANGAN, ""}:
        holat = JOYLANMAGAN
    if holat:
        qs = qs.filter(joylanmagan=holat == JOYLANMAGAN)
    tur = request.GET.get("tur")
    if tur:
        qs = qs.filter(hujjat_turi=tur)
    filial = son(request.GET.get("filial"))
    if filial is not None:
        qs = qs.filter(filial_id=filial)
    dan, gacha = _sana(request.GET.get("dan")), _sana(request.GET.get("gacha"))
    if dan:
        qs = qs.filter(sana__date__gte=dan)
    if gacha:
        qs = qs.filter(sana__date__lte=gacha)
    q = (request.GET.get("q") or "").strip()
    if q:
        qs = qs.filter(Q(av__nomi__icontains=q) | Q(av__inv_raqam__icontains=q) | Q(hujjat_raqami__icontains=q))
    return qs, holat


@amal_kerak("kirim_korish")
def royxat(request):
    qs, holat = _royxat_qs(request)
    ustunlar = {k: v for k, v in USTUNLAR.items() if k != "summa" or huquqi_bor(request.user, "pul_korish")}
    saralash = Saralash(request, ustunlar, standart="-sana")
    sahifa = sahifala(request, saralash.queryset(qs, qoshimcha=("hujjat_ref", "av_id", "filial_id")), SAHIFA_HAJMI)
    for k in sahifa:
        k["tur_nomi"] = tur_nomi(k["hujjat_turi"])
    params = request.GET.copy()
    params.pop("page", None)
    turlar = (
        filial_bilan_chekla(Harakat1C.objects.filter(vid=Harakat1C.Vid.KIRIM, soni__gt=0), request.user)
        .order_by().values_list("hujjat_turi", flat=True).distinct()
    )
    javob = render(request, "kirimlar/royxat.html", {
        "sahifa": sahifa, "params": request.GET, "holat": holat, "query": params.urlencode(), "saralash": saralash,
        "korinadigan_av": korinadigan_av_idlari(request.user, {k["av_id"] for k in sahifa}),
        "holatlar": HOLATLAR, "turlar": sorted((t, tur_nomi(t)) for t in set(turlar)),
        "filiallar": filial_bilan_chekla(Filial.objects.all(), request.user, "pk").order_by("nomi"),
        "joylash_huquqi": huquqi_bor(request.user, "kirim_joylash"),
    })
    patch_vary_headers(javob, ["HX-Request"])
    return javob


@amal_kerak("kirim_joylash")
def joyla(request, av, filial):
    """Bo'limsiz qismdan `soni` donaga bo'lim, (ixtiyoriy) javobgar va holat berish. `?hujjat=` — qaysi kirimdan
    kelgani (izoh va standart son uchun), `?keyin=` — qaytish manzili (shu sayt ichida)."""
    idlar = ruxsat_filial_idlar(request.user)
    if idlar is not None and filial not in idlar:
        raise Http404
    filial_obj = Filial.objects.filter(pk=filial).first()
    av_obj = AV.objects.filter(pk=av).first()
    if filial_obj is None or av_obj is None:
        raise Http404
    keyin = request.POST.get("keyin") or request.GET.get("keyin") or ""
    if not url_has_allowed_host_and_scheme(keyin, allowed_hosts={request.get_host()}, require_https=request.is_secure()):
        keyin = ""
    hujjat_ref = request.POST.get("hujjat") or request.GET.get("hujjat") or ""
    kirim = None
    if _uuid(hujjat_ref):
        kirim = next(iter(kirimlar_qs().filter(av_id=av, filial_id=filial, hujjat_ref=_uuid(hujjat_ref)).order_by()[:1]), None)
        if kirim:
            kirim["tur_nomi"] = tur_nomi(kirim["hujjat_turi"])
    qatorlar = bolimsiz_qatorlar(av, filial)
    bolimlar = Bolim.objects.filter(filial_id=filial, faol=True).order_by("nomi")
    xodimlar = faol_xodimlar(request.user).order_by("ism")
    xato = ""
    if request.method == "POST":
        qator = next((t for t in qatorlar if t.pk == son(request.POST.get("qator"))), None)
        bolim = bolimlar.filter(pk=son(request.POST.get("bolim")) or 0).first()
        mol_id = son(request.POST.get("mol"))
        mol = xodimlar.filter(pk=mol_id).first() if mol_id else None
        try:
            if qator is None:
                raise amallar.AmalXato("Joylanadigan qator topilmadi — sahifani yangilang.")
            if mol_id and mol is None:
                raise amallar.AmalXato("Javobgar topilmadi yoki ishdan ketgan.")
            izoh = f"1C kirimi: {tur_nomi(kirim['hujjat_turi'])} {kirim['hujjat_raqami']}" if kirim else "1C kirimi"
            amallar.joyla(
                qator, (request.POST.get("soni") or "").strip() or qator.soni, bolim, mol,
                request.POST.get("holat") or qator.holat, request.user, hujjat_izoh=izoh,
            )
        except amallar.AmalXato as e:
            xato = str(e)
        else:
            messages.success(request, f"«{av_obj.nomi}» joylandi: {bolim.nomi}.")
            return redirect(keyin or "kirimlar:royxat")
    standart_soni = None
    if qatorlar:
        standart_soni = qatorlar[0].soni if kirim is None else min(qatorlar[0].soni, Decimal(kirim["soni"]))
    return render(request, "kirimlar/joyla.html", {
        "av": av_obj, "filial": filial_obj, "kirim": kirim, "qatorlar": qatorlar, "bolimlar": bolimlar,
        "xodimlar": xodimlar, "holatlar": Holat.choices, "xato": xato, "keyin": keyin, "post": request.POST,
        "standart_soni": standart_soni, "hujjat": hujjat_ref,
    }, status=400 if xato else 200)
