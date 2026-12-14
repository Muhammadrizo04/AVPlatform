"""Har `amal_kerak` li view qaysi huquq kalitini talab qiladi (rollar sozlamasi spec «Amallar katalogi»)."""
import html

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import URLPattern, URLResolver, get_resolver, reverse

from conftest import PAROL
from hisoblar.huquqlar import AMALLAR, kirish_sahifasi
from hisoblar.models import Rol
from hisoblar.views import KIRISH_YOQ

# Spec jadvali bo'yicha nomma-nom
KUTILGAN = {
    "vositalar.views.royxat": "av_korish",
    "vositalar.views.kartochka": "av_korish",
    "vositalar.views.rasm_fayl": "av_korish",
    "vositalar.views.bolimlar": "bolim_korish",
    "vositalar.views.bolim_saqla": "bolim_korish",  # ichida: yangi — bolim_qoshish, mavjud — bolim_tahrir
    "vositalar.views.bolim_nofaol": "bolim_ochirish",
    "vositalar.views.ommaviy": "taqsimot",
    "vositalar.views.taqsimot_amal": "taqsimot",
    "vositalar.views.rasm_yukla": "av_tahrir",
    "vositalar.views.rasm_asosiy": "av_tahrir",
    "vositalar.views.royxat_excel": "hisobot",
    "mol.views.xodimlar": "javobgar_korish",
    "mol.views.xodim": "javobgar_korish",
    "mol.views.ketganlar": "javobgar_korish",
    "mol.views.akt_royxat": "akt_korish",
    "mol.views.akt": "akt_korish",
    "mol.views.akt_pdf": "akt_korish",
    "mol.views.akt_yangi": "akt_yaratish",
    "mol.views.akt_tasdiqla": "akt_tasdiqlash",
    "mol.views.akt_bekor": "akt_bekor",
    "chiqimlar.views.royxat": "chiqim_korish",
    "chiqimlar.views.tarix": "chiqim_korish",
    "chiqimlar.views.tasdiqlash": "chiqim_korish",  # ichida: tasdiqlash — chiqim_tasdiqlash
    "chiqimlar.views.qaytar": "taqsimot",
    "kirimlar.views.royxat": "kirim_korish",
    "kirimlar.views.joyla": "kirim_joylash",
    "reviziya.views.royxat": "reviziya_korish",
    "reviziya.views.sahifa": "reviziya_korish",
    "reviziya.views.excel": "reviziya_korish",
    "reviziya.views.pdf": "reviziya_korish",
    "reviziya.views.yangi": "reviziya_ochish",
    "reviziya.views.komissiya_xodimlar": "reviziya_ochish",
    "reviziya.views.komissiya_qator": "reviziya_ochish",
    "reviziya.views.bekor_view": "reviziya_bekor",
    "reviziya.views.revizorlar_view": "reviziya_boshqarish",
    "reviziya.views.yakunla_view": "reviziya_boshqarish",
    "reviziya.views.ochiqqa_view": "reviziya_boshqarish",
    "reviziya.views.qidir_view": "reviziya_otkazish",
    "reviziya.views.qayd_qosh_view": "reviziya_otkazish",
    "reviziya.views.belgini_ol_view": "reviziya_otkazish",
    "reviziya.views.belgila_view": "reviziya_otkazish",
    "panel.views.dinamika": "bosh_sahifa",
    "hisobotlar.views.tozalash": "tozalash",
    "panel.sozlamalar.hozir_sinxronla": "sinxron",
}

# Modul bo'yicha o'zgarmagan qoidalar (nomma-nom ro'yxatda bo'lmaganlar)
MODUL_KALITI = {
    "hisobotlar.views": "hisobot",
    "importlar.views": "import",
    "yorliqlar.views": "yorliq",
    "panel.sozlamalar": "sozlama",
    "panel.rollar": "sozlama",
    "reviziya.mobil": "reviziya_otkazish",
}


def _viewlar(naqshlar=None, natija=None):
    natija = {} if natija is None else natija
    for n in naqshlar if naqshlar is not None else get_resolver().url_patterns:
        if isinstance(n, URLResolver):
            _viewlar(n.url_patterns, natija)
        elif isinstance(n, URLPattern):
            amal = getattr(n.callback, "huquq_amali", None)
            if amal is not None:
                natija[f"{n.callback.__module__}.{n.callback.__name__}"] = amal
    return natija


def test_har_view_kaliti():
    viewlar = _viewlar()
    for nom, kalit in KUTILGAN.items():
        assert viewlar.get(nom) == kalit, nom
    for nom, kalit in viewlar.items():
        assert kalit in AMALLAR, nom
        if nom in KUTILGAN:
            continue
        modul = nom.rsplit(".", 1)[0]
        assert modul in MODUL_KALITI, f"jadvalda yo'q view: {nom} ({kalit})"
        assert kalit == MODUL_KALITI[modul], nom


def test_bosh_ichki_view_bosh_sahifa():
    from panel.views import _bosh

    assert _bosh.huquq_amali == "bosh_sahifa"


@pytest.fixture
def bolim_rol(foydalanuvchi, filial_yarat):
    def yarat(huquqlar):
        rol = Rol.objects.create(kod=f"r{Rol.objects.count()}", nomi=f"Rol {Rol.objects.count()}", huquqlar=huquqlar)
        client = Client()
        client.force_login(foydalanuvchi(rol.kod))
        return client

    return yarat


def test_bolim_saqla_yangi_va_mavjud(bolim_rol, filial_yarat):
    from vositalar.models import Bolim

    filial = filial_yarat("A")
    url = reverse("vositalar:bolim_saqla")
    tahrirchi = bolim_rol(["bolim_korish", "bolim_tahrir"])
    qoshuvchi = bolim_rol(["bolim_korish", "bolim_qoshish"])
    assert tahrirchi.post(url, {"filial": filial.pk, "nomi": "1-qavat"}).status_code == 403
    assert qoshuvchi.post(url, {"filial": filial.pk, "nomi": "1-qavat"}).status_code == 200
    bolim = Bolim.objects.get(filial=filial, nomi="1-qavat")
    assert qoshuvchi.post(url, {"filial": filial.pk, "bolim": bolim.pk, "nomi": "2-qavat"}).status_code == 403
    assert tahrirchi.post(url, {"filial": filial.pk, "bolim": bolim.pk, "nomi": "2-qavat"}).status_code == 200
    bolim.refresh_from_db()
    assert bolim.nomi == "2-qavat"


def _kir(user):
    client = Client()
    return client, client.post(reverse("hisoblar:kirish"), {"username": user.username, "password": PAROL}, follow=True)


@pytest.mark.parametrize("rol, url", [
    ("hisobchi", "vositalar:royxat"), ("revizor", "reviziya:mobil"), ("rahbar", "panel:bosh"), ("hr", "panel:bosh"),
])
def test_kirgach_sahifa(foydalanuvchi, rol, url):
    _, javob = _kir(foydalanuvchi(rol))
    oxirgi = javob.redirect_chain[-1][0] if javob.redirect_chain else reverse("panel:bosh")
    assert oxirgi == reverse(url) and javob.status_code == 200


def test_faqat_hisobotli_rol_hisobotlarga(foydalanuvchi):
    Rol.objects.create(kod="hisobotchi", nomi="Hisobotchi", huquqlar=["hisobot"])
    u = foydalanuvchi("hisobotchi")
    assert kirish_sahifasi(u) == "hisobotlar:kesim"
    _, javob = _kir(u)
    assert javob.redirect_chain[-1][0] == reverse("hisobotlar:kesim") and javob.status_code == 200


def test_huquqsiz_rol_kira_olmaydi(foydalanuvchi):
    Rol.objects.create(kod="bosh", nomi="Bo'sh", huquqlar=["pul_korish", "yorliq"])
    u = foydalanuvchi("bosh")
    assert kirish_sahifasi(u) is None
    client, javob = _kir(u)
    assert KIRISH_YOQ in html.unescape(javob.content.decode())
    assert "_auth_user_id" not in client.session


def test_revizor_tanlovi_huquq_boyicha(foydalanuvchi):
    from reviziya.forms import _revizor_tanlovi

    Rol.objects.create(kod="tekshiruvchi", nomi="Tekshiruvchi", huquqlar=["reviziya_otkazish"])
    yangi = foydalanuvchi("tekshiruvchi")
    rahbar = foydalanuvchi(Rol.RAHBAR)
    admin = foydalanuvchi(Rol.ADMIN)
    hisobchi = foydalanuvchi(Rol.HISOBCHI)
    su = get_user_model().objects.create_superuser("su_rev", password="x-parol-123")
    tanlov = set(_revizor_tanlovi(admin))
    assert {yangi, admin, hisobchi, su} <= tanlov
    assert rahbar not in tanlov


def test_menyu_bolim_bayroqlari(foydalanuvchi):
    Rol.objects.create(kod="aktchi", nomi="Aktchi", huquqlar=["akt_korish"])
    client = Client()
    client.force_login(foydalanuvchi("aktchi"))
    javob = client.get(reverse("mol:akt_royxat"))
    assert javob.status_code == 200
    matn = javob.content.decode()
    assert f'href="{reverse("mol:akt_royxat")}"' in matn
    assert f'href="{reverse("vositalar:royxat")}"' not in matn
    assert f'href="{reverse("mol:xodimlar")}"' not in matn
    assert "Yangi akt" not in matn  # akt_yaratish yo'q
    assert client.get(reverse("vositalar:royxat")).status_code == 403


def test_excel_tugmasi_faqat_hisobot_bilan(foydalanuvchi):
    Rol.objects.create(kod="faqat_av", nomi="Faqat AV", huquqlar=["av_korish"])
    client = Client()
    client.force_login(foydalanuvchi("faqat_av"))
    matn = client.get(reverse("vositalar:royxat")).content.decode()
    assert reverse("vositalar:royxat_excel") not in matn
    client.force_login(foydalanuvchi(Rol.HISOBCHI))
    assert reverse("vositalar:royxat_excel") in client.get(reverse("vositalar:royxat")).content.decode()


def test_faqat_kirimli_rol_kirimlarga(foydalanuvchi):
    Rol.objects.create(kod="kirimchi", nomi="Kirimchi", huquqlar=["kirim_korish"])
    u = foydalanuvchi("kirimchi")
    assert kirish_sahifasi(u) == "kirimlar:royxat"
    _, javob = _kir(u)
    assert javob.redirect_chain[-1][0] == reverse("kirimlar:royxat") and javob.status_code == 200
