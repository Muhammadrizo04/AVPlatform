"""Amallar katalogi: kod biladigan har huquq kaliti — bo'lim, ustun (matritsa katagi) va ko'rinish nomi.

Rol (`hisoblar.Rol`) shu kalitlardan to'plam saqlaydi; tekshiruv `hisoblar.huquqlar.huquqi_bor` orqali.
Modelga bog'liq emas (models.py ham, huquqlar.py ham shu yerdan oladi).
"""
from dataclasses import dataclass

USTUNLAR = (
    ("korish", "Ko'rish"),
    ("ozgartirish", "O'zgartirish"),
    ("qoshish", "Qo'shish"),
    ("ochirish", "O'chirish"),
)

# Matritsa qatorlari — panel menyusi tartibida.
BOLIMLAR: list[tuple[str, str]] = [
    ("bosh", "Bosh sahifa"),
    ("av", "AV ro'yxati"),
    ("taqsimot", "Taqsimot"),
    ("bolim", "Bo'limlar"),
    ("javobgar", "Javobgar shaxslar"),
    ("akt", "Topshirish aktlari"),
    ("chiqim", "1C chiqimlari"),
    ("kirim", "1C kirimlari"),
    ("reviziya", "Reviziyalar"),
    ("hisobot", "Hisobotlar"),
    ("import", "Excel import"),
    ("sozlama", "Sozlamalar"),
    ("sinxron", "Sinxron"),
    ("tizim", "Tizim"),
]

# «Ko'rish» katagi boshqa bo'limdan olinadigan bo'limlar (Taqsimot — AV kartochkasi ichida).
_KORISH_BOSHQA = {"taqsimot": "av_korish"}


@dataclass(frozen=True)
class Amal:
    kalit: str
    bolim: str  # BOLIMLAR kaliti; alohida belgilarda "belgi"
    ustun: str  # korish | ozgartirish | qoshish | ochirish | belgi
    nomi: str
    izoh: str = ""


_RO_YXAT = [
    Amal("bosh_sahifa", "bosh", "korish", "Bosh sahifani ko'rish", "Umumiy ko'rsatkichlar sahifasi"),
    Amal("av_korish", "av", "korish", "AV ro'yxatini ko'rish", "AV ro'yxati, kartochka va rasmlar"),
    Amal("av_tahrir", "av", "ozgartirish", "AV rasmlarini o'zgartirish", "Rasm yuklash va asosiy rasmni tanlash"),
    Amal("taqsimot", "taqsimot", "ozgartirish", "Taqsimotni o'zgartirish",
         "Joy va holatni o'zgartirish, ommaviy amallar, chiqimni qaytarish (AV ro'yxatini ko'rish kerak)"),
    Amal("bolim_korish", "bolim", "korish", "Bo'limlarni ko'rish", "Bo'limlar ro'yxati"),
    Amal("bolim_tahrir", "bolim", "ozgartirish", "Bo'limni o'zgartirish", "Mavjud bo'lim nomi va ma'lumotlari"),
    Amal("bolim_qoshish", "bolim", "qoshish", "Bo'lim qo'shish", "Yangi bo'lim yaratish"),
    Amal("bolim_ochirish", "bolim", "ochirish", "Bo'limni o'chirish", "Bo'limni nofaol qilish"),
    Amal("javobgar_korish", "javobgar", "korish", "Javobgar shaxslarni ko'rish",
         "Javobgarlar ro'yxati, xodim sahifasi, ketganlar"),
    Amal("akt_korish", "akt", "korish", "Topshirish aktlarini ko'rish", "Aktlar ro'yxati, akt va PDF"),
    Amal("akt_yaratish", "akt", "qoshish", "Akt yaratish", "Yangi topshirish akti"),
    Amal("akt_bekor", "akt", "ochirish", "Aktni bekor qilish", "Qoralama aktni bekor qilish"),
    Amal("chiqim_korish", "chiqim", "korish", "1C chiqimlarini ko'rish", "Chiqimlar ro'yxati va tarixi"),
    Amal("chiqim_tasdiqlash", "chiqim", "ozgartirish", "1C chiqimlarini tasdiqlash", "Chiqimni tasdiqlash (taqsimotdan chiqarish)"),
    Amal("kirim_korish", "kirim", "korish", "1C kirimlarini ko'rish", "Kirimlar ro'yxati"),
    Amal("kirim_joylash", "kirim", "ozgartirish", "1C kirimlarini joylash",
         "Kirimga bo'lim va javobgar berish («Joylash»)"),
    Amal("reviziya_korish", "reviziya", "korish", "Reviziyalarni ko'rish", "Reviziyalar ro'yxati, sahifa, PDF"),
    Amal("reviziya_boshqarish", "reviziya", "ozgartirish", "Reviziyani boshqarish",
         "Yakunlash, revizorlar, ochiqqa qaytarish"),
    Amal("reviziya_ochish", "reviziya", "qoshish", "Reviziya ochish", "Yangi reviziya va komissiya"),
    Amal("reviziya_bekor", "reviziya", "ochirish", "Reviziyani bekor qilish", "Reviziyani bekor qilish"),
    Amal("hisobot", "hisobot", "korish", "Hisobotlarni ko'rish", "Hisobotlar va AV ro'yxati Excel"),
    Amal("import", "import", "qoshish", "Excel import", "Excel fayldan bo'lim, javobgar va holatni yuklash"),
    Amal("sozlama", "sozlama", "korish", "Sozlamalar",
         "Umumiy sozlamalar, yorliq o'lchamlari, AV turlari, ulanish, jurnallar"),
    Amal("sinxron", "sinxron", "ozgartirish", "Hozir sinxronlash", "1C bilan sinxronni qo'lda boshlash"),
    Amal("tozalash", "tizim", "korish", "Tizim (tozalash)", "«Tizim» bo'limi"),
    # Alohida belgilar
    Amal("pul_korish", "belgi", "belgi", "Summalarni ko'rish",
         "Summa, qiymat, dona narxi va amortizatsiya: sahifa, Excel, PDF va tarixda"),
    Amal("akt_tasdiqlash", "belgi", "belgi", "Akt tasdiqlash", "Qoralama topshirish aktini tasdiqlash"),
    Amal("reviziya_otkazish", "belgi", "belgi", "Reviziya o'tkazish (mobil)", "/reviziya/m/ mobil sahifalari"),
    Amal("yorliq", "belgi", "belgi", "Yorliq chop etish", "QR yorliqlarni chop etish"),
]

AMALLAR: dict[str, Amal] = {a.kalit: a for a in _RO_YXAT}


def korish_kaliti(bolim: str) -> str | None:
    """Bo'limning «Ko'rish» kaliti (bog'liqlik uchun); bo'limda «Ko'rish» katagi bo'lmasa None."""
    if bolim in _KORISH_BOSHQA:
        return _KORISH_BOSHQA[bolim]
    for a in _RO_YXAT:
        if a.bolim == bolim and a.ustun == "korish":
            return a.kalit
    return None


def tozala(kalitlar) -> list[str]:
    """Noma'lum va takror kalitlarni, shuningdek «Ko'rish»isiz qolgan bog'liq huquqlarni olib tashlaydi."""
    tanlangan = list(dict.fromkeys(k for k in kalitlar if k in AMALLAR))
    toplam = set(tanlangan)
    natija = []
    for k in tanlangan:
        amal = AMALLAR[k]
        if amal.ustun not in ("korish", "belgi"):
            kerak = korish_kaliti(amal.bolim)
            if kerak is not None and kerak not in toplam:
                continue
        natija.append(k)
    return natija
