"""1C'dan sinxron: uchala javobni olib, `onec` nusxa jadvallarini bitta tranzaksiyada yangilaydi.

1C sanalari zonasiz Toshkent vaqti: bazaga joriy zona bilan `make_aware` qilib yoziladi,
1C'ga esa zonasiz mahalliy vaqt yuboriladi.
"""
import logging
import re
import uuid
from datetime import date, datetime, timedelta
from decimal import Decimal

from django.db import connection, transaction
from django.utils import timezone

from chiqimlar.servis import chiqimlarni_yangila
from vositalar.models import Taqsimot
from vositalar.moslash import moslashtir

from .client import OneCClient
from .models import AV, AVQoldiq, AVTuri, Filial, Harakat1C, SinxronJurnal, Tashkilot, Xodim

logger = logging.getLogger(__name__)

QULF_KALITI = 7310001
HARAKAT_OYNASI = timedelta(days=45)
# To'liq sinxronda harakatlar shu sanadan olinadi (strftime 4 xonali yil beradi).
TOLIQ_BOSHI = datetime(1900, 1, 1)
# Harakatlar doim shu sanagacha olinadi: kelajak sanali 1C hujjatlari ham oynaga kiradi.
CHEKSIZ_GACHA = datetime(3999, 12, 31, 23, 59, 59)
# Musbat qoldiq qatorlari bir sinxronda shu ulushdan ko'p kamaysa — javob shubhali (oddiy ishda bir necha foiz).
KESKIN_KAMAYISH = Decimal("0.2")
# Bundan kam qatorli bazada ulush ma'nosiz: faqat butunlay bo'sh javob to'xtatiladi.
KICHIK_BAZA = 20


class SinxronBand(Exception):
    """Boshqa sinxron ishlayapti (advisory lock band)."""


class ShubhaliJavob(Exception):
    """1C javobi shubhali: qo'llansa, faqat platformada turgan bo'lim va МОЛ ma'lumoti yo'qoladi."""


def sinxronla(
    client: OneCClient, toliq: bool = False, hozir: datetime | None = None, majburiy: bool = False
) -> SinxronJurnal:
    """Bitta sinxron urinishi. Natija jurnalga yoziladi; band bo'lsa `SinxronBand` ko'tariladi.
    `majburiy` — javob tekshiruvisiz (`_javobni_tekshir`): 1C'dagi katta o'zgarish haqiqiy ekani aniq bo'lganda."""
    boshlandi = timezone.now()
    hozir = hozir or boshlandi
    # Hali birorta muvaffaqiyatli to'liq sinxron bo'lmasa, to'liq tarix olinadi: aks holda AV'ning birinchi kirimi
    # (ishga_tushgan_sana manbai) 45 kunlik oynadan tashqarida qolib, noto'g'ri sana yoziladi.
    toliq = toliq or not SinxronJurnal.objects.filter(toliq=True, natija=SinxronJurnal.Natija.OK).exists()

    with connection.cursor() as kursor:
        kursor.execute("SELECT pg_try_advisory_lock(%s)", [QULF_KALITI])
        olindi = kursor.fetchone()[0]
    if not olindi:
        SinxronJurnal.objects.create(
            boshlandi=boshlandi, tugadi=timezone.now(), natija=SinxronJurnal.Natija.BAND, toliq=toliq
        )
        raise SinxronBand("Boshqa sinxron ishlayapti")

    try:
        try:
            ozgarishlar = _bajar(client, toliq, hozir, boshlandi, majburiy)
        except Exception as xato:
            # atomic blok allaqachon rollback qilingan; jurnal alohida (autocommit) yoziladi.
            logger.exception("Sinxron xato bilan tugadi")
            return SinxronJurnal.objects.create(
                boshlandi=boshlandi, tugadi=timezone.now(), natija=SinxronJurnal.Natija.XATO,
                xato_matni=_maxfiysiz(f"{type(xato).__name__}: {xato}", client), toliq=toliq,
            )
        return SinxronJurnal.objects.create(
            boshlandi=boshlandi, tugadi=timezone.now(), natija=SinxronJurnal.Natija.OK,
            ozgarishlar=ozgarishlar, toliq=toliq,
        )
    finally:
        with connection.cursor() as kursor:
            kursor.execute("SELECT pg_advisory_unlock(%s)", [QULF_KALITI])


def oxirgi_muvaffaqiyatli() -> SinxronJurnal | None:
    return SinxronJurnal.objects.filter(natija=SinxronJurnal.Natija.OK).order_by("-boshlandi", "-id").first()


def ketma_ket_xatolar() -> int:
    """Oxirgi muvaffaqiyatli sinxrondan keyingi xatolar soni (`band` hisobga olinmaydi)."""
    natijalar = (
        SinxronJurnal.objects.exclude(natija=SinxronJurnal.Natija.BAND)
        .order_by("-boshlandi", "-id")
        .values_list("natija", flat=True)
    )
    son = 0
    for natija in natijalar.iterator():
        if natija != SinxronJurnal.Natija.XATO:
            break
        son += 1
    return son


def _javobni_tekshir(sprav: dict, vos: dict) -> None:
    """Javob bazadagi holatdan keskin farq qilsa — `ShubhaliJavob`, hech narsa yozilmaydi. Qoldiqsiz AV'ning bo'limi
    va МОЛ'i o'chiriladi, 1C keyin to'g'rilansa ham ular qaytmaydi: bo'sh yoki chala javobni qo'llab bo'lmaydi."""
    filial_reflar = {uuid.UUID(f["ref"]) for f in sprav["filiallar"]}
    yoqolgan = (
        Filial.objects.filter(pk__in=Taqsimot.objects.values("filial_id"))
        .exclude(ref_1c__in=filial_reflar)
        .order_by("nomi")
        .values_list("nomi", flat=True)
    )
    if yoqolgan:
        raise ShubhaliJavob(f"1C javobida taqsimoti bor filial yo'q: {', '.join(yoqolgan)}. Hech narsa o'zgarmadi.")
    av_reflar = {uuid.UUID(v["ref"]) for v in vos["vositalar"]}
    yangi = sum(
        1 for q in vos["qoldiqlar"]
        if _son(q.get("soni")) > 0 and q.get("av") and q.get("filial")
        and uuid.UUID(q["av"]) in av_reflar and uuid.UUID(q["filial"]) in filial_reflar
    )
    joriy = AVQoldiq.objects.filter(soni__gt=0).count()
    chegara = joriy * (1 - KESKIN_KAMAYISH) if joriy >= KICHIK_BAZA else min(joriy, 1)
    if yangi < chegara:
        raise ShubhaliJavob(f"1C javobida qoldiq qatorlari keskin kamaydi: {joriy} -> {yangi}. Hech narsa o'zgarmadi.")


def _bajar(client, toliq: bool, hozir: datetime, vaqt: datetime, majburiy: bool = False) -> dict:
    # 1C so'rovlari tranzaksiyadan oldin: tarmoq kutilayotganda baza qulflanmaydi.
    # 1C oralig'i — zonasiz mahalliy vaqt: [dan, CHEKSIZ_GACHA].
    if toliq:
        dan = TOLIQ_BOSHI
    else:
        dan = timezone.localtime(hozir - HARAKAT_OYNASI).replace(tzinfo=None, microsecond=0)

    # Tartib muhim: qoldiq harakatlardan oldin olinadi. Oraliqda kiritilgan chiqim bir soatga soxta dona qo'shadi va
    # keyingi sinxronda o'zi tuzaladi. Teskari tartibda shu holat to'liq sinxronda taqsimotni o'chirib yuborardi.
    sprav = client.spravochniklar()
    vos = client.vositalar()
    harakatlar = client.harakatlar(dan, CHEKSIZ_GACHA)
    if not majburiy:
        _javobni_tekshir(sprav, vos)

    ozgarishlar = {}
    with transaction.atomic():
        tashkilotlar = _upsert(Tashkilot, sprav["tashkilotlar"], _tashkilot, vaqt, ozgarishlar, "tashkilot")
        filiallar = _upsert(Filial, sprav["filiallar"], _filial, vaqt, ozgarishlar, "filial")
        turlar = _upsert(AVTuri, sprav["av_turlari"], _av_turi, vaqt, ozgarishlar, "av_turi")
        _upsert(
            Xodim, [q for q in sprav["xodimlar"] if not _bolib_tolash(q)], lambda q: _xodim(q, filiallar), vaqt,
            ozgarishlar, "xodim",
        )
        avlar = _upsert(
            AV, vos["vositalar"], lambda q: _av(q, turlar, tashkilotlar, filiallar), vaqt, ozgarishlar, "av"
        )
        _qoldiqlar(vos["qoldiqlar"], avlar, tashkilotlar, filiallar, ozgarishlar)
        _harakatlar(harakatlar, dan, CHEKSIZ_GACHA, avlar, tashkilotlar, filiallar, ozgarishlar)
        zona = timezone.get_current_timezone()
        ozgarishlar["chiqim"] = chiqimlarni_yangila(
            timezone.make_aware(dan, zona), timezone.make_aware(CHEKSIZ_GACHA, zona)
        )
        ozgarishlar["moslash"] = moslashtir(toliq=toliq)
    return ozgarishlar


def _upsert(model, qatorlar, maydonlar, vaqt, ozgarishlar, kalit) -> dict:
    """Ref bo'yicha upsert. Kelmaganlar `onec_da_yoq=True` (o'chirilmaydi).

    `sinx_vaqti` — yozuv sinxron tomonidan oxirgi marta yaratilgan/o'zgartirilgan vaqt.
    Qaytaradi: shu javobda kelgan {ref: id}.
    """
    mavjud = {obj.ref_1c: obj for obj in model.objects.all()}
    yangilar, ozgarganlar, kelgan = [], [], {}
    for qator in qatorlar:
        ref = uuid.UUID(qator["ref"])
        qiymatlar = maydonlar(qator)
        obj = mavjud.get(ref)
        if obj is None:
            obj = model(ref_1c=ref, sinx_vaqti=vaqt, **qiymatlar)
            yangilar.append(obj)
        elif obj.onec_da_yoq or any(getattr(obj, k) != v for k, v in qiymatlar.items()):
            for k, v in qiymatlar.items():
                setattr(obj, k, v)
            obj.onec_da_yoq = False
            obj.sinx_vaqti = vaqt
            ozgarganlar.append(obj)
        kelgan[ref] = obj

    yoqolganlar = [obj for ref, obj in mavjud.items() if ref not in kelgan and not obj.onec_da_yoq]
    for obj in yoqolganlar:
        obj.onec_da_yoq = True
        obj.sinx_vaqti = vaqt

    model.objects.bulk_create(yangilar, batch_size=500)
    if ozgarganlar or yoqolganlar:
        maydon_nomlari = [f.attname for f in model._meta.concrete_fields if not f.primary_key]
        model.objects.bulk_update(ozgarganlar + yoqolganlar, maydon_nomlari, batch_size=500)

    ozgarishlar[kalit] = {
        "yaratildi": len(yangilar), "yangilandi": len(ozgarganlar), "yoqoldi": len(yoqolganlar)
    }
    return {ref: obj.pk for ref, obj in kelgan.items()}


def _tashkilot(q) -> dict:
    return {"nomi": _matn(q, "nomi")}


def _filial(q) -> dict:
    return {"kod": _matn(q, "kod"), "nomi": _matn(q, "nomi")}


def _av_turi(q) -> dict:
    return {"nomi": _matn(q, "nomi"), "tip": _matn(q, "tip")}


# «Клиентлар» da bir odamning muddatli to'lov (rassrochka) uchun ikkinchi yozuvi: «... (bo'lib to'lash)»,
# «... BO'LIB TULASH». Bu alohida xodim emas — ro'yxatlarga va ism moslashga kirmaydi.
BOLIB_TOLASH = re.compile(r"bo\W?lib\W*t[ou]\W?la", re.IGNORECASE)


def _bolib_tolash(q) -> bool:
    return bool(BOLIB_TOLASH.search(_matn(q, "ism")))


def _xodim(q, filiallar) -> dict:
    return {
        "ism": _matn(q, "ism"),
        "filial_id": _id(q.get("filial"), filiallar),
        "telefon": _matn(q, "telefon"),
        "ishdan_bushagan": bool(q.get("ishdan_bushagan")),
        "neaktiv": bool(q.get("neaktiv")),
        "ochirilgan": bool(q.get("ochirilgan")),
    }


def _av(q, turlar, tashkilotlar, filiallar) -> dict:
    sana = q.get("chiqarilgan_sana")
    return {
        "kod": _matn(q, "kod"),
        "nomi": _matn(q, "nomi"),
        "toliq_nomi": _matn(q, "toliq_nomi"),
        "inv_raqam": _matn(q, "inv_raqam"),
        "chiqarilgan_sana": date.fromisoformat(sana) if sana else None,
        "turi_id": _id(q.get("turi"), turlar),
        "tashkilot_id": _id(q.get("tashkilot"), tashkilotlar),
        "filial_rekvizit_id": _id(q.get("filial"), filiallar),
        "izoh_1c": _matn(q, "izoh"),
        "ochirilgan": bool(q.get("ochirilgan")),
    }


def _qoldiqlar(qatorlar, avlar, tashkilotlar, filiallar, ozgarishlar) -> None:
    """`AVQoldiq` to'liq almashtiriladi. Filiali bo'sh yoki AV'si noma'lum qator o'tkazib yuboriladi."""
    yangilar, otkazildi = [], 0
    for q in qatorlar:
        av_id = _id(q.get("av"), avlar)
        filial_id = _id(q.get("filial"), filiallar)
        if av_id is None or filial_id is None:
            otkazildi += 1
            continue
        yangilar.append(AVQoldiq(
            av_id=av_id, filial_id=filial_id, tashkilot_id=_id(q.get("tashkilot"), tashkilotlar),
            soni=_son(q.get("soni")), summa=_son(q.get("summa")),
        ))
    AVQoldiq.objects.all().delete()
    AVQoldiq.objects.bulk_create(yangilar, batch_size=500)
    ozgarishlar["qoldiq"] = len(yangilar)
    ozgarishlar["qoldiq_otkazildi"] = otkazildi


def _harakatlar(qatorlar, dan, gacha, avlar, tashkilotlar, filiallar, ozgarishlar) -> None:
    """1C'dan so'ralgan [dan, gacha] oralig'i (zonasiz mahalliy vaqt) aynan o'chirilib qaytadan yoziladi.

    Sanasi/hujjati bo'sh, AV'si noma'lum, `vid`i noma'lum yoki sanasi oraliqdan tashqari
    (1C parametrlarni e'tiborsiz qoldirsa) qator o'tkazib yuboriladi.
    """
    zona = timezone.get_current_timezone()
    yangilar, otkazildi = [], 0
    for q in qatorlar:
        av_id = _id(q.get("av"), avlar)
        sana = datetime.fromisoformat(q["sana"]) if q.get("sana") else None
        if (
            sana is None or not dan <= sana <= gacha
            or not q.get("hujjat_ref") or av_id is None
            or q.get("vid") not in Harakat1C.Vid.values
        ):
            otkazildi += 1
            continue
        yangilar.append(Harakat1C(
            sana=timezone.make_aware(sana, zona),
            hujjat_turi=_matn(q, "hujjat_turi"),
            hujjat_raqami=_matn(q, "hujjat_raqami"),
            hujjat_ref=uuid.UUID(q["hujjat_ref"]),
            av_id=av_id,
            tashkilot_id=_id(q.get("tashkilot"), tashkilotlar),
            filial_id=_id(q.get("filial"), filiallar),
            vid=q["vid"],
            soni=_son(q.get("soni")),
            summa=_son(q.get("summa")),
            izoh=_matn(q, "izoh").strip(),
            masul=_matn(q, "masul").strip()[:255],
            kontragent=_matn(q, "kontragent").strip()[:255],
        ))
    Harakat1C.objects.filter(
        sana__gte=timezone.make_aware(dan, zona), sana__lte=timezone.make_aware(gacha, zona)
    ).delete()
    Harakat1C.objects.bulk_create(yangilar, batch_size=500)
    ozgarishlar["harakat"] = len(yangilar)
    ozgarishlar["harakat_otkazildi"] = otkazildi


def _id(ref, xarita) -> int | None:
    """1C ref -> shu sinxronda kelgan yozuv id'si; bo'sh yoki noma'lum bo'lsa None."""
    if not ref:
        return None
    return xarita.get(uuid.UUID(ref))


def _matn(q, kalit) -> str:
    return q.get(kalit) or ""


def _son(qiymat) -> Decimal:
    return Decimal(str(qiymat or 0))


def _maxfiysiz(matn: str, client) -> str:
    """Xato matnidan 1C login/parolni olib tashlaydi."""
    for maxfiy in (getattr(client, "parol", ""), getattr(client, "login", "")):
        if maxfiy:
            matn = matn.replace(maxfiy, "***")
    return matn
