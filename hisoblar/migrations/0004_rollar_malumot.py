"""Standart 5 rol — 2026-12-14 dagi koddagi `HUQUQLAR` bilan aynan bir xil imkoniyatlar.

Ro'yxatlar shu yerda muzlatilgan (keyinchalik katalog o'zgarsa ham migratsiya natijasi o'zgarmaydi). Yangi kalitlar
eski kalitdan meros oladi: av/bolim/javobgar/akt_korish <- korish; akt_yaratish/tasdiqlash/bekor <- mol_akt;
bolim_qoshish/ochirish <- bolim_tahrir; chiqim_tasdiqlash <- taqsimot (avval chiqimni tasdiqlash POST'i `taqsimot` bilan
tekshirilardi; HR sahifani faqat ko'rardi); reviziya_ochish/bekor <- reviziya_boshqarish.
"""
from django.db import migrations

_KORISH4 = ["av_korish", "bolim_korish", "javobgar_korish", "akt_korish"]
_AKT = ["akt_yaratish", "akt_tasdiqlash", "akt_bekor"]
_REVIZIYA_BOSHQ = ["reviziya_boshqarish", "reviziya_ochish", "reviziya_bekor"]

STANDART_ROLLAR = [
    # (kod, nomi, tizim, huquqlar)
    ("admin", "Administrator", True, []),
    ("hisobchi", "Hisobchi", False, _KORISH4 + [
        "av_tahrir", "taqsimot", "bolim_tahrir", "bolim_qoshish", "bolim_ochirish", *_AKT, "yorliq", "hisobot",
        "pul_korish", "chiqim_korish", "chiqim_tasdiqlash", "kirim_korish", "kirim_joylash", "reviziya_korish",
        *_REVIZIYA_BOSHQ, "reviziya_otkazish", "import",
    ]),
    ("hr", "HR", False, _KORISH4 + [
        "bosh_sahifa", *_AKT, "hisobot", "chiqim_korish", "kirim_korish", "reviziya_korish",
    ]),
    ("rahbar", "Rahbar", False, _KORISH4 + ["bosh_sahifa", "hisobot", "pul_korish", "reviziya_korish"]),
    ("revizor", "Revizor", False, ["reviziya_korish", *_REVIZIYA_BOSHQ, "reviziya_otkazish"]),
]


def notanish_rol(kodlar, qiymat):
    """Spravochnikda yo'q rol qiymati eng kam huquqli `revizor` ga tushadi."""
    return qiymat if qiymat in kodlar else "revizor"


def standart_rollarni_yoz(apps, schema_editor):
    """Takror chaqirilsa ham xavfsiz (testlarda `transaction=True` tozalagandan keyin tiklash uchun)."""
    Rol = apps.get_model("hisoblar", "Rol")
    for kod, nomi, tizim, huquqlar in STANDART_ROLLAR:
        if not Rol.objects.filter(kod=kod).exists():
            Rol.objects.create(kod=kod, nomi=nomi, tizim=tizim, huquqlar=huquqlar)


def yoz(apps, schema_editor):
    standart_rollarni_yoz(apps, schema_editor)
    Profil = apps.get_model("hisoblar", "Profil")
    kodlar = [k for k, *_ in STANDART_ROLLAR]
    Profil.objects.exclude(rol__in=kodlar).update(rol=notanish_rol(kodlar, None))


class Migration(migrations.Migration):

    dependencies = [
        ("hisoblar", "0003_rol"),
    ]

    operations = [
        migrations.RunPython(yoz, migrations.RunPython.noop),
    ]
