"""Excel import qoralamasini bitta tranzaksiyada taqsimotga (bo'lim, МОЛ, holat) va kartochka izohiga yozish.

Tartib: import qatori qulflanadi -> sinxron qulfi (`pg_try_advisory_xact_lock(7310001)`) -> reviziya qulfi
(`pg_advisory_xact_lock(7310003)`, `reviziya_och` bilan bir xil) va ochiq reviziya tekshiruvi -> `tahlil` yangi
qoldiq bilan qayta -> yoziladigan AV'larning barcha taqsimot qatorlari BITTA so'rovda pk tartibida
`select_for_update` (`mol.servis`, `chiqimlar.servis`, `reviziya.qollash` bilan bir xil tartib — deadlock
bo'lmaydi) -> qulflangan qatorlar maqsad bilan solishtiriladi -> kerakli bo'limlar -> taqsimot maqsadga
keltiriladi -> izoh -> natija.
Xato (`ImportXato`) butun tranzaksiyani bekor qiladi — hech narsa yozilmaydi.
"""
from collections import defaultdict
from decimal import Decimal

from django.db import connection, transaction
from django.db.models import Sum
from django.utils import timezone

from jurnal.yoz import yoz
from onec.models import AVQoldiq, Xodim
from reviziya.models import Reviziya
from reviziya.servis import RV_RAQAM_QULFI
from vositalar.amallar import AmalXato
from vositalar.bolimlar import bolim_faollashtir, bolim_saqla
from vositalar.models import AVKartochka, Bolim, Taqsimot, TaqsimotHarakat

from .models import ExcelImport
from .moslash import tahlil
from .oqish import ExcelQator

SINXRON_QULFI = 7310001
NOL = Decimal("0")
BOSH_JOY = (None, None, "")  # TaqsimotHarakat: «1C'dan kelgan» / «olib tashlandi» tomoni


class ImportXato(Exception):
    """Importni bajarib bo'lmaydi; matni foydalanuvchiga ko'rsatiladi."""


def bajar(imp: ExcelImport, kim) -> dict:
    """Qoralamani bajaradi va natijani qaytaradi (`ExcelImport.natija` ga ham yoziladi)."""
    with transaction.atomic():
        imp_db = ExcelImport.objects.select_for_update().select_related("filial").get(pk=imp.pk)
        if imp_db.holat != ExcelImport.Holat.QORALAMA:
            raise ImportXato("Bu import allaqachon bajarilgan yoki bekor qilingan.")
        with connection.cursor() as kursor:
            kursor.execute("SELECT pg_try_advisory_xact_lock(%s)", [SINXRON_QULFI])
            if not kursor.fetchone()[0]:
                raise ImportXato("1C sinxron ishlayapti, birozdan keyin qayta urinib ko'ring.")
            # Reviziya ochilishi bilan poyga bo'lmasin: `reviziya_och` shu qulf ostida ochadi
            kursor.execute("SELECT pg_advisory_xact_lock(%s)", [RV_RAQAM_QULFI])
        rv = Reviziya.objects.filter(filial=imp_db.filial, holat=Reviziya.Holat.OCHIQ).order_by("raqam").first()
        if rv is not None:
            raise ImportXato(f"Filialda ochiq reviziya bor: {rv.nomi}. Avval uni yakunlang.")
        try:
            natija = _yoz(imp_db, kim)
        except AmalXato as xato:  # ehtiyot uchun; bo'lim xatolari `_yoz` da nom bilan ImportXato bo'ladi
            raise ImportXato(str(xato)) from None
        imp_db.holat = ExcelImport.Holat.BAJARILDI
        imp_db.natija = natija
        imp_db.bajarildi = timezone.now()
        imp_db.save(update_fields=["holat", "natija", "bajarildi"])
    imp.holat, imp.natija, imp.bajarildi = imp_db.holat, imp_db.natija, imp_db.bajarildi
    return natija


def _yoz(imp: ExcelImport, kim) -> dict:
    filial = imp.filial
    korib = tahlil(imp)
    qator_boyicha = {d["qator_no"]: ExcelQator.jsondan(d) for d in imp.qatorlar}
    hujjat_izoh = f"Excel import #{imp.pk}: {imp.fayl_nomi}"[:255]

    otkazildi = [list(t) for t in korib.topilmadi]
    soni_mos_emas = 0
    yoziladi, ozgarmaydi = [], []
    for avn in korib.avlar:
        if avn.natija == "soni_mos_emas":
            soni_mos_emas += 1
            sabab = next((o for o in reversed(avn.ogohlantirishlar) if o.startswith("Soni")), "Soni mos emas")
            otkazildi.append(_otkaz(avn, sabab))
        elif avn.natija == "ozgarmaydi":
            ozgarmaydi.append(avn)
        else:
            yoziladi.append(avn)

    # Javobgar qoralamadan keyin ishdan ketgan bo'lsa — AV yozilmaydi
    mol_idlar = {k[1] for avn in yoziladi for k in avn.maqsad if k[1] is not None}
    xodimlar = Xodim.objects.in_bulk(mol_idlar)
    qolgan = []
    for avn in yoziladi:
        sabab = None
        for mol_id in sorted({k[1] for k in avn.maqsad if k[1] is not None}):
            x = xodimlar.get(mol_id)
            if x is None:
                sabab = "Javobgar topilmadi"
            elif x.ketgan:
                sabab = f"Javobgar ishdan ketgan: {x.ism.strip()}"
            if sabab:
                break
        if sabab:
            otkazildi.append(_otkaz(avn, sabab))
        else:
            qolgan.append(avn)
    yoziladi = qolgan

    # Yoziladigan AV'larning barcha qatorlari bitta so'rovda, pk tartibida qulflanadi
    qulflangan = defaultdict(list)
    for t in Taqsimot.objects.select_for_update().filter(
        filial=filial, av_id__in=[avn.av_id for avn in yoziladi]
    ).order_by("pk"):
        qulflangan[t.av_id].append(t)

    # Qulflangan qatorlar maqsadga teng bo'lsa (oraliqda boshqa amal keltirgan) — ozgarmadi; bo'lim kerak emas.
    # Yangi bo'lim kerak bo'lgan joy joriy qatorlarda bo'la olmaydi, demak bunday AV albatta yoziladi.
    qolgan = []
    for avn in yoziladi:
        maqsad = _maqsad(avn, korib.bolimlar)
        joriy = {(t.bolim_id, t.mol_id, t.holat): t.soni for t in qulflangan[avn.av_id]}
        if maqsad is not None and maqsad == joriy:
            ozgarmaydi.append(avn)
        else:
            qolgan.append(avn)
    yoziladi = qolgan

    # Bo'limlar: faqat yoziladigan AV'larga kerak bo'lganlari; yangisi yaratiladi, nofaoli faollashtiriladi
    kerakli = list(dict.fromkeys(k[0] for avn in yoziladi for k in avn.maqsad if k[0]))
    bolim_id = {}
    yangi_bolimlar = []
    for nom in kerakli:
        pk = korib.bolimlar.get(nom)
        try:
            if pk is None:
                bolim = bolim_saqla(None, filial, korib.bolim_nomlari[nom], ota=None, kim=kim)
                yangi_bolimlar.append(korib.bolim_nomlari[nom])
            else:
                bolim = Bolim.objects.get(pk=pk, filial=filial)
                if not bolim.faol:
                    bolim_faollashtir(bolim, kim)
        except AmalXato as xato:
            raise ImportXato(f"Bo'lim «{korib.bolim_nomlari[nom]}»: {xato}") from None
        bolim_id[nom] = bolim.pk

    for avn in yoziladi:
        _keltir(avn.av_id, filial.pk, qulflangan[avn.av_id], _maqsad(avn, bolim_id), kim, hujjat_izoh)
    yozildi = len(yoziladi)

    izoh_yozildi = sum(_izoh(avn, qator_boyicha, kim) for avn in yoziladi + ozgarmaydi)
    otkazildi.sort(key=lambda r: r[0])
    return {
        "yozildi": yozildi,
        "ozgarmadi": len(ozgarmaydi),
        "soni_mos_emas": soni_mos_emas,
        "topilmadi": len(korib.topilmadi),
        "yangi_bolimlar": yangi_bolimlar,
        "otkazildi": otkazildi,
        "izoh_yozildi": izoh_yozildi,
    }


def _otkaz(avn, sabab: str) -> list:
    return [avn.qator_nolar[0], avn.inv, avn.nomi_excel, sabab]


def _maqsad(avn, bolim_id: dict) -> dict | None:
    """AV maqsadi {(bolim_id, mol_id, holat): soni}; `bolim_id` — norm nom -> pk. Biror nomning pk'si hali yo'q
    (yangi bo'lim) bo'lsa — None."""
    maqsad = defaultdict(Decimal)
    for (nom, mol_id, holat), soni in avn.maqsad.items():
        pk = bolim_id.get(nom) if nom else None
        if nom and pk is None:
            return None
        maqsad[(pk, mol_id, holat)] += soni
    return dict(maqsad)


def _keltir(av_id, filial_id, qatorlar: list, maqsad: dict, kim, hujjat_izoh: str) -> None:
    """(AV, filial) taqsimotini `maqsad` {(bolim_id, mol_id, holat): soni} ga keltiradi. `qatorlar` — shu juftning
    chaqiruvchi qulflagan barcha qatorlari."""
    joriy = {(t.bolim_id, t.mol_id, t.holat): t for t in qatorlar}
    joriy_soni = {j: t.soni for j, t in joriy.items()}

    ortiqcha = {j: s - maqsad.get(j, NOL) for j, s in joriy_soni.items() if s > maqsad.get(j, NOL)}
    kam = {j: s - joriy_soni.get(j, NOL) for j, s in maqsad.items() if s > joriy_soni.get(j, NOL)}

    # Ochko'z juftlash: eski joydan yangi joyga
    harakatlar = []
    kam_qolgan = dict(kam)
    for eski, ort in ortiqcha.items():
        for yangi in kam_qolgan:
            if ort <= 0:
                break
            m = min(ort, kam_qolgan[yangi])
            if m > 0:
                harakatlar.append((eski, yangi, m))
                ort -= m
                kam_qolgan[yangi] -= m
        if ort > 0:  # taqsimot avval 1C qoldig'idan ko'p bo'lgan — ortiqcha olib tashlanadi
            harakatlar.append((eski, BOSH_JOY, ort))
    for yangi, s in kam_qolgan.items():
        if s > 0:  # taqsimot avval 1C qoldig'idan kam bo'lgan — yetishmagani qo'shiladi
            harakatlar.append((BOSH_JOY, yangi, s))

    for eski, yangi, m in harakatlar:
        TaqsimotHarakat.objects.create(
            av_id=av_id, filial_id=filial_id,
            eski_bolim_id=eski[0], eski_mol_id=eski[1], eski_holat=eski[2],
            yangi_bolim_id=yangi[0], yangi_mol_id=yangi[1], yangi_holat=yangi[2],
            soni=m, kim=kim, sabab=TaqsimotHarakat.Sabab.EXCEL_IMPORT, hujjat_izoh=hujjat_izoh,
        )

    # Unikal cheklov tufayli: avval kamaytirish/o'chirish, keyin oshirish/yaratish
    for j in ortiqcha:
        t, yangi_soni = joriy[j], maqsad.get(j, NOL)
        yoz(kim, t, "soni", t.soni, yangi_soni)
        if yangi_soni > 0:
            t.soni = yangi_soni
            t.save(update_fields=["soni"])
        else:
            Taqsimot.objects.filter(pk=t.pk).delete()
    for j in kam:
        t = joriy.get(j)
        if t is None:
            t = Taqsimot.objects.create(
                av_id=av_id, filial_id=filial_id, bolim_id=j[0], mol_id=j[1], holat=j[2], soni=maqsad[j]
            )
            yoz(kim, t, "soni", NOL, t.soni)
        else:
            yoz(kim, t, "soni", t.soni, maqsad[j])
            t.soni = maqsad[j]
            t.save(update_fields=["soni"])

    jami = Taqsimot.objects.filter(av_id=av_id, filial_id=filial_id).aggregate(s=Sum("soni"))["s"] or NOL
    qoldiq = AVQoldiq.objects.filter(av_id=av_id, filial_id=filial_id).aggregate(s=Sum("soni"))["s"] or NOL
    if jami != qoldiq:
        raise ImportXato("Taqsimot yig'indisi 1C qoldig'iga teng bo'lmay qoldi; import bekor qilindi.")


def _izoh(avn, qator_boyicha: dict, kim) -> bool:
    """Excel izohi (birinchi bo'sh bo'lmagani) kartochka izohi bo'sh bo'lsagina yoziladi."""
    matn = next((qator_boyicha[n].izoh.strip() for n in avn.qator_nolar if qator_boyicha[n].izoh.strip()), "")
    if not matn:
        return False
    AVKartochka.objects.get_or_create(av_id=avn.av_id)
    kartochka = AVKartochka.objects.select_for_update().get(av_id=avn.av_id)
    if kartochka.izoh.strip():
        return False
    eski = kartochka.izoh
    kartochka.izoh = matn
    kartochka.versiya += 1  # ochiq tahrir formasi eskirganini bilsin (optimistik blokirovka)
    kartochka.save(update_fields=["izoh", "versiya"])
    yoz(kim, kartochka, "izoh", eski, matn)
    return True
