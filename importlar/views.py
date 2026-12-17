"""Excel import sahifalari: yuklash -> ko'rib chiqish (javobgar tanlovi) -> bajarish / bekor qilish."""
from django.contrib import messages
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.html import escape
from django.utils.safestring import mark_safe
from django.views.decorators.http import require_POST

from hisoblar.huquqlar import amal_kerak, ruxsat_filial_idlar
from onec.models import Xodim
from reviziya.models import Reviziya

from .forms import YuklashForma
from .models import ExcelImport
from .moslash import _son, javobgarlar_taklifi, tahlil
from .oqish import ExcelQator, OqishXato, oqi
from .yozish import ImportXato, bajar

OXIRGI_SONI = 20
NATIJA_NOMI = {
    "topilmadi": "Topilmadi",
    "soni_mos_emas": "Soni mos emas",
    "yoziladi": "Yoziladi",
    "ozgarmaydi": "O'zgarmaydi",
}
NATIJA_RANGI = {
    "topilmadi": "bg-danger",
    "soni_mos_emas": "bg-warning text-dark",
    "yoziladi": "bg-primary",
    "ozgarmaydi": "bg-secondary",
}
ISHONCH_NOMI = {"aniq": "aniq", "taxminiy": "taxminiy", "topilmadi": "topilmadi", "tanlandi": "tanlandi"}
ISHONCH_RANGI = {
    "aniq": "bg-success", "taxminiy": "bg-warning text-dark", "topilmadi": "bg-danger", "tanlandi": "bg-info text-dark",
}


def _importlar(user):
    qs = ExcelImport.objects.select_related("filial", "kim")
    idlar = ruxsat_filial_idlar(user)
    if idlar is not None:
        qs = qs.filter(filial_id__in=idlar)
    return qs


def _imp_ol(request, pk) -> ExcelImport:
    return get_object_or_404(_importlar(request.user), pk=pk)


def _faol_xodimlar():
    return Xodim.objects.filter(ishdan_bushagan=False, neaktiv=False, ochirilgan=False, onec_da_yoq=False)


@amal_kerak("import")
def yuklash(request):
    forma = YuklashForma(request.POST or None, request.FILES or None, user=request.user)
    if request.method == "POST" and forma.is_valid():
        fayl, filial = forma.cleaned_data["fayl"], forma.cleaned_data["filial"]
        try:
            qatorlar = oqi(fayl.read())  # xotirada o'qiladi, diskka saqlanmaydi
        except OqishXato as xato:
            forma.add_error("fayl", str(xato))
        else:
            if not qatorlar:
                forma.add_error("fayl", "Faylda AV qatorlari topilmadi.")
            else:
                imp = ExcelImport.objects.create(
                    filial=filial, fayl_nomi=fayl.name[:255], kim=request.user,
                    qatorlar=[q.json() for q in qatorlar], javobgarlar=javobgarlar_taklifi(qatorlar, filial),
                )
                return redirect("importlar:korib", pk=imp.pk)
    return render(request, "importlar/yuklash.html", {
        "forma": forma,
        "importlar": _importlar(request.user)[:OXIRGI_SONI],
    })


def _tanlov_saqla(request, imp: ExcelImport) -> bool:
    """POST dagi `xodim_<i>` (i — `sorted(javobgarlar)` tartibi) tanlovlarini saqlaydi. Xato bo'lsa hech narsa
    saqlanmaydi, xabar qo'yiladi va False qaytadi."""
    ismlar = sorted(imp.javobgarlar)
    tanlov = {}
    for i, ism in enumerate(ismlar):
        kalit = f"xodim_{i}"
        if kalit not in request.POST:
            continue
        qiymat = request.POST[kalit].strip()
        if not qiymat:
            tanlov[ism] = None
        elif qiymat.isdigit():
            tanlov[ism] = int(qiymat)
        else:
            messages.error(request, "Javobgar tanlovi noto'g'ri: xodim topilmadi.")
            return False
    if not tanlov:
        return True
    idlar = {v for v in tanlov.values() if v is not None}
    xodimlar = Xodim.objects.in_bulk(idlar)
    yaroqsiz = [pk for pk in idlar if pk not in xodimlar or xodimlar[pk].ketgan]
    if yaroqsiz:
        messages.error(request, "Javobgar tanlovi noto'g'ri: xodim topilmadi yoki ishdan ketgan. Tanlov saqlanmadi.")
        return False
    yangi = {ism: dict(d) for ism, d in imp.javobgarlar.items()}
    for ism, xodim_id in tanlov.items():
        if yangi[ism].get("xodim") != xodim_id:
            yangi[ism] = {"xodim": xodim_id, "ishonch": "tanlandi"}
    if yangi == imp.javobgarlar:
        return True
    soni = ExcelImport.objects.filter(pk=imp.pk, holat=ExcelImport.Holat.QORALAMA).update(javobgarlar=yangi)
    if not soni:
        messages.error(request, "Bu import qoralama emas — tanlov saqlanmadi.")
        return False
    imp.javobgarlar = yangi
    return True


def _xodim_variantlari(imp: ExcelImport) -> tuple[str, dict[int, str]]:
    """Ketmagan xodimlar: (<optgroup>/<option> HTML — sahifada `<template>` ichida BIR marta chiqadi, shu filial,
    keyin boshqalar; pk -> escape qilingan yorliq — har select'dagi tanlangan variant uchun)."""
    shu, boshqa, yorliqlar = [], [], {}
    for pk, ism, filial_id, filial_nomi in _faol_xodimlar().order_by("ism", "pk").values_list(
        "pk", "ism", "filial_id", "filial__nomi"
    ):
        ism = (ism or "").strip()
        if filial_id == imp.filial_id:
            yorliqlar[pk] = escape(ism)
            shu.append(f'<option value="{pk}">{yorliqlar[pk]}</option>')
        else:
            yorliqlar[pk] = escape(f"{ism} — {filial_nomi}" if filial_nomi else ism)
            boshqa.append(f'<option value="{pk}">{yorliqlar[pk]}</option>')
    html = ""
    if shu:
        html += '<optgroup label="Shu filial">' + "".join(shu) + "</optgroup>"
    if boshqa:
        html += '<optgroup label="Boshqa filiallar">' + "".join(boshqa) + "</optgroup>"
    return html, yorliqlar


def _javobgarlar(imp: ExcelImport, qatorlar: list[ExcelQator], yorliqlar: dict[int, str]) -> list[dict]:
    natija = []
    for i, ism in enumerate(sorted(imp.javobgarlar)):
        d = imp.javobgarlar[ism]
        xodim_id, ishonch = d.get("xodim"), d.get("ishonch") or "topilmadi"
        tanlangan = ""
        if xodim_id in yorliqlar:
            # JS'siz ham joriy qiymat yuboriladi; JS qolgan variantlarni `<template>` dan qo'shadi
            tanlangan = f'<option value="{xodim_id}" selected>{yorliqlar[xodim_id]}</option>'
        natija.append({
            "index": i, "ism": ism, "ishonch_kalit": ishonch, "ishonch": ISHONCH_NOMI.get(ishonch, ishonch),
            "ishonch_rangi": ISHONCH_RANGI.get(ishonch, "bg-secondary"),
            "tanlangan": mark_safe(tanlangan),  # yorliq escape() qilingan
            "ketgan": xodim_id is not None and xodim_id not in yorliqlar,
            "qator_soni": sum(1 for q in qatorlar if q.javobgar == ism),
        })
    return natija


def _joriy_matn(avn) -> str:
    """«Joriy: Ofis · Aliyev · ishlatilmoqda (2); ...» — yoziladigan AV ning hozirgi taqsimoti."""
    if not avn.joriy:
        return "Joriy: taqsimot yo'q"
    return "Joriy: " + "; ".join(
        f"{bolim or '—'} · {mol or '—'} · {holat} ({_son(soni)})" for bolim, mol, holat, soni in avn.joriy
    )


def _qatorlar(qatorlar: list[ExcelQator], korib) -> list[dict]:
    """Excel qatorlari natija bilan; muammolilar birinchi (topilmadi, soni mos emas, ogohlantirishli).
    Yoziladigan AV ning joriy taqsimoti uning birinchi qatorida ko'rsatiladi."""
    holat = {}
    for qator_no, _inv, _nomi, sabab in korib.topilmadi:
        holat[qator_no] = ("topilmadi", None, [sabab])
    for avn in korib.avlar:
        for n in avn.qator_nolar:
            holat[n] = (avn.natija, avn, avn.ogohlantirishlar)
    natija = []
    for q in qatorlar:
        tur, avn, izohlar = holat.get(q.qator_no, ("topilmadi", None, []))
        tartib = {"topilmadi": 0, "soni_mos_emas": 1}.get(tur, 2 if izohlar else 3)
        birinchi = avn is not None and avn.qator_nolar[0] == q.qator_no
        natija.append({
            "tartib": tartib, "qator_no": q.qator_no, "inv": q.inv, "nomi_excel": q.nomi,
            "nomi_1c": avn.nomi_1c if avn else "", "soni_excel": q.soni, "soni_1c": avn.qoldiq if avn else None,
            "bolim": q.bolim, "javobgar": q.javobgar, "holat": q.holat, "natija": tur,
            "natija_nomi": NATIJA_NOMI[tur], "natija_rangi": NATIJA_RANGI[tur], "izohlar": izohlar,
            "av_id": avn.av_id if avn else None, "soni_xato": q.soni_xato,
            "joriy": _joriy_matn(avn) if birinchi and tur == "yoziladi" else "",
            "mol_holat_ozgaradi": bool(avn and avn.mol_holat_ozgaradi),
        })
    natija.sort(key=lambda r: (r["tartib"], r["qator_no"]))
    return natija


# Qatorlar filtri (`?filtr=`): xulosa kartalari va «Muammoli» tugmasi shu kalitlar bilan bosiladi.
QATOR_FILTRLARI = {
    "muammoli": ("Muammoli", lambda r: r["tartib"] < 3),
    "yoziladi": ("Yoziladi", lambda r: r["natija"] == "yoziladi"),
    "ozgarmaydi": ("O'zgarmaydi", lambda r: r["natija"] == "ozgarmaydi"),
    "soni_mos_emas": ("Soni mos emas", lambda r: r["natija"] == "soni_mos_emas"),
    "topilmadi": ("Topilmadi", lambda r: r["natija"] == "topilmadi"),
    "ozgaradi": ("Javobgar/holat o'zgaradi", lambda r: r["mol_holat_ozgaradi"]),
}


@amal_kerak("import")
def korib(request, pk):
    imp = _imp_ol(request, pk)
    if request.method == "POST":
        if imp.holat != ExcelImport.Holat.QORALAMA:
            messages.error(request, "Bu import qoralama emas — tanlov saqlanmadi.")
        elif _tanlov_saqla(request, imp):
            messages.success(request, "Javobgar tanlovi saqlandi.")
        filtr = request.POST.get("filtr") or request.GET.get("filtr")
        if filtr in QATOR_FILTRLARI:
            return redirect(reverse("importlar:korib", args=[imp.pk]) + "?filtr=" + filtr)
        return redirect("importlar:korib", pk=imp.pk)

    kontekst = {"imp": imp}
    if imp.holat == ExcelImport.Holat.QORALAMA:
        qatorlar = [ExcelQator.jsondan(d) for d in imp.qatorlar]
        kr = tahlil(imp)
        hamma = _qatorlar(qatorlar, kr)
        filtr = request.GET.get("filtr")
        if filtr not in QATOR_FILTRLARI:
            filtr = ""
        muammoli = filtr == "muammoli"
        avlar = kr.avlar
        variantlar, yorliqlar = _xodim_variantlari(imp)
        kontekst.update({
            "xulosa": {
                "jami": len(qatorlar),
                "yoziladi": sum(1 for a in avlar if a.natija == "yoziladi"),
                "ozgarmaydi": sum(1 for a in avlar if a.natija == "ozgarmaydi"),
                "soni_mos_emas": sum(1 for a in avlar if a.natija == "soni_mos_emas"),
                "topilmadi": len(kr.topilmadi),
                "mol_holat_ozgaradi": sum(1 for a in avlar if a.mol_holat_ozgaradi),
            },
            "javobgarlar": _javobgarlar(imp, qatorlar, yorliqlar),
            "xodim_variantlari": mark_safe(variantlar),  # nomlar escape() qilingan
            "yangi_bolimlar": sorted(kr.bolim_nomlari[n] for n, b in kr.bolimlar.items() if b is None),
            "mavjud_bolimlar": sorted(kr.bolim_nomlari[n] for n, b in kr.bolimlar.items() if b is not None),
            "qatorlar": [r for r in hamma if QATOR_FILTRLARI[filtr][1](r)] if filtr else hamma,
            "muammoli_soni": sum(1 for r in hamma if r["tartib"] < 3),
            "muammoli": muammoli,
            "filtr": filtr,
            "filtr_nomi": QATOR_FILTRLARI[filtr][0] if filtr else "",
            "ochiq_reviziya": Reviziya.objects.filter(filial=imp.filial, holat=Reviziya.Holat.OCHIQ).first(),
        })
    return render(request, "importlar/korib.html", kontekst)


@require_POST
@amal_kerak("import")
def bajar_view(request, pk):
    imp = _imp_ol(request, pk)
    if imp.holat == ExcelImport.Holat.QORALAMA and not _tanlov_saqla(request, imp):
        return redirect("importlar:korib", pk=imp.pk)
    try:
        natija = bajar(imp, request.user)
    except ImportXato as xato:
        messages.error(request, str(xato))
    else:
        messages.success(
            request,
            f"Import bajarildi: {natija['yozildi']} ta AV yozildi, {natija['ozgarmadi']} ta o'zgarmadi, "
            f"{len(natija['otkazildi'])} ta qator o'tkazib yuborildi.",
        )
    return redirect("importlar:korib", pk=imp.pk)


@require_POST
@amal_kerak("import")
def bekor(request, pk):
    imp = _imp_ol(request, pk)
    soni = ExcelImport.objects.filter(pk=imp.pk, holat=ExcelImport.Holat.QORALAMA).update(
        holat=ExcelImport.Holat.BEKOR
    )
    if soni:
        messages.success(request, "Import bekor qilindi.")
    else:
        messages.error(request, "Faqat qoralamani bekor qilish mumkin: bajarilgan importni bekor qilib bo'lmaydi.")
    return redirect("importlar:korib", pk=imp.pk)
