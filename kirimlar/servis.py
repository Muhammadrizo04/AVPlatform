"""«1C kirimlari»: 1C'dagi kirim harakatlari (Поступление ОС va h.k.) hujjat × AV × filial bo'yicha.

Kirim taqsimotga sinxronda o'zi tushadi (bo'limsiz qatorga, `vositalar.moslash`). Bu yerda tasdiqlash yo'q —
faqat «joylash»: kelgan narsaga bo'lim, javobgar va holat berish. Holat taqsimotdan hisoblanadi (alohida jadval yo'q,
`Harakat1C` har sinxronda qayta yoziladi): shu filialda AV'ning bo'limsiz qismi bo'lsa — «Joylanmagan».
"""
from django.db.models import Exists, Max, OuterRef, Sum

from onec.models import Harakat1C
from vositalar.models import Taqsimot

JOYLANMAGAN, JOYLANGAN = "joylanmagan", "joylangan"
HOLATLAR = [(JOYLANMAGAN, "Joylanmagan"), (JOYLANGAN, "Joylangan")]

# 1C hujjat turi (metadata nomi) -> ko'rinish nomi; ro'yxatda bo'lmagani o'zicha chiqadi
TUR_NOMLARI = {
    "ПоступлениеОС": "Поступление ОС",
    "ОприходованиеОС": "Оприходование ОС",
    "ВводНачальныхОстатковОС": "Ввод начальных остатков",
    "ПеремещениеОС": "Перемещение ОС",
    "КомплектацияОС": "Комплектация ОС",
}


def tur_nomi(tur: str) -> str:
    return TUR_NOMLARI.get(tur, tur)


def kirimlar_qs():
    """Soni bor kirimlar (Переоценка kabi faqat summa o'zgaradiganlar tushmaydi), har (hujjat, AV, filial) — bitta qator.
    Maydonlar: hujjat_ref, hujjat_turi, hujjat_raqami, av_id, av__nomi, av__inv_raqam, filial_id, filial__nomi, sana,
    soni, summa, izoh, masul, kontragent, joylanmagan."""
    bolimsiz = Taqsimot.objects.filter(av_id=OuterRef("av_id"), filial_id=OuterRef("filial_id"), bolim__isnull=True)
    return (
        Harakat1C.objects.filter(vid=Harakat1C.Vid.KIRIM, soni__gt=0, filial__isnull=False)
        .values("hujjat_ref", "hujjat_turi", "hujjat_raqami", "av_id", "av__nomi", "av__inv_raqam", "filial_id",
                "filial__nomi")
        .annotate(
            sana=Max("sana"), soni=Sum("soni"), summa=Sum("summa"), izoh=Max("izoh"), masul=Max("masul"),
            kontragent=Max("kontragent"), joylanmagan=Exists(bolimsiz),
        )
    )


def bolimsiz_qatorlar(av_id, filial_id):
    """Joylash manbasi: shu filialdagi bo'limsiz taqsimot qatorlari (kattasi birinchi)."""
    return list(
        Taqsimot.objects.filter(av_id=av_id, filial_id=filial_id, bolim__isnull=True)
        .select_related("mol").order_by("-soni", "pk")
    )
