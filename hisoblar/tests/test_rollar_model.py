"""Rollar bazada: standart rollar migratsiyadan keyin avvalgi huquqlarni aynan saqlaydi."""
import importlib

import pytest
from django.apps import apps as global_apps
from django.contrib.auth import get_user_model

from hisoblar.huquqlar import AMALLAR, BOLIMLAR, admin_mi, huquqi_bor, korish_kaliti, rol_of, tozala
from hisoblar.models import Profil, Rol

KORISH4 = {"av_korish", "bolim_korish", "javobgar_korish", "akt_korish"}

KUTILGAN = {
    "hisobchi": KORISH4 | {
        "av_tahrir", "taqsimot", "bolim_tahrir", "bolim_qoshish", "bolim_ochirish",
        "akt_yaratish", "akt_tasdiqlash", "akt_bekor", "yorliq", "hisobot", "pul_korish",
        "chiqim_korish", "chiqim_tasdiqlash", "reviziya_korish", "reviziya_boshqarish", "reviziya_ochish",
        "reviziya_bekor", "reviziya_otkazish", "import", "kirim_korish", "kirim_joylash",
    },
    "hr": KORISH4 | {
        "bosh_sahifa", "akt_yaratish", "akt_tasdiqlash", "akt_bekor", "hisobot",
        "chiqim_korish", "chiqim_tasdiqlash", "reviziya_korish", "kirim_korish",
    },
    "rahbar": KORISH4 | {"bosh_sahifa", "hisobot", "pul_korish", "reviziya_korish"},
    "revizor": {"reviziya_korish", "reviziya_boshqarish", "reviziya_ochish", "reviziya_bekor", "reviziya_otkazish"},
}


def test_katalog_kalitlari():
    assert set(AMALLAR) == {
        "bosh_sahifa", "av_korish", "av_tahrir", "taqsimot", "bolim_korish", "bolim_tahrir", "bolim_qoshish",
        "bolim_ochirish", "javobgar_korish", "akt_korish", "akt_yaratish", "akt_bekor", "akt_tasdiqlash",
        "chiqim_korish", "chiqim_tasdiqlash", "kirim_korish", "kirim_joylash", "reviziya_korish",
        "reviziya_boshqarish", "reviziya_ochish", "reviziya_bekor", "reviziya_otkazish", "hisobot", "import",
        "sozlama", "sinxron", "tozalash", "pul_korish", "yorliq",
    }
    bolimlar = [k for k, _ in BOLIMLAR]
    assert bolimlar.index("kirim") == bolimlar.index("chiqim") + 1
    assert AMALLAR["kirim_korish"].bolim == "kirim" and AMALLAR["kirim_korish"].ustun == "korish"
    assert AMALLAR["kirim_joylash"].bolim == "kirim" and AMALLAR["kirim_joylash"].ustun == "ozgartirish"
    for amal in AMALLAR.values():
        assert amal.ustun in {"korish", "ozgartirish", "qoshish", "ochirish", "belgi"}
        assert amal.ustun == "belgi" or amal.bolim in bolimlar, amal.kalit
    assert korish_kaliti("taqsimot") == "av_korish"
    assert korish_kaliti("bolim") == "bolim_korish"
    assert korish_kaliti("import") is None


@pytest.mark.django_db
def test_standart_rollar_huquqlari():
    for kod, kutilgan in KUTILGAN.items():
        rol = Rol.objects.get(kod=kod)
        assert not rol.tizim
        assert rol.amallar() == kutilgan, kod
    admin = Rol.objects.get(kod="admin")
    assert admin.tizim and admin.nomi == "Administrator"
    assert admin.amallar() == set(AMALLAR)
    assert dict(Rol.objects.values_list("kod", "nomi")) == {
        "admin": "Administrator", "hisobchi": "Hisobchi", "hr": "HR", "rahbar": "Rahbar", "revizor": "Revizor",
    }


def test_tozala_korishsiz_bogliqlarni_oladi():
    assert tozala(["bolim_tahrir", "taqsimot", "pul_korish", "yoq"]) == ["pul_korish"]
    assert tozala(["av_korish", "taqsimot", "import"]) == ["av_korish", "taqsimot", "import"]
    assert tozala(["kirim_joylash"]) == []
    assert tozala(["kirim_korish", "kirim_joylash", "kirim_korish"]) == ["kirim_korish", "kirim_joylash"]


def test_huquqi_bor_sorovsiz(foydalanuvchi, django_assert_num_queries):
    u = foydalanuvchi(Rol.HISOBCHI)
    u = get_user_model().objects.select_related("profil__rol").get(pk=u.pk)
    with django_assert_num_queries(0):
        for _ in range(20):
            huquqi_bor(u, "av_korish")
            huquqi_bor(u, "sozlama")
    assert huquqi_bor(u, "av_korish") and not huquqi_bor(u, "sozlama")


def test_profil_rol_ustuni_saqlanadi(foydalanuvchi):
    u = foydalanuvchi(Rol.HISOBCHI)
    assert Profil.objects.get(user=u).rol_id == "hisobchi"
    assert rol_of(u) == "hisobchi"


def test_admin_mi(foydalanuvchi, db):
    assert admin_mi(foydalanuvchi(Rol.ADMIN))
    assert not admin_mi(foydalanuvchi(Rol.HISOBCHI))
    su = get_user_model().objects.create_superuser("su", password="x-parol-123")
    assert admin_mi(su)


def test_yangi_rol_huquqi_va_tizim_roli(foydalanuvchi):
    rol = Rol.objects.create(kod="omborchi", nomi="Omborchi", huquqlar=["av_korish", "yoq_kalit"])
    u = foydalanuvchi("omborchi")
    assert huquqi_bor(u, "av_korish") and not huquqi_bor(u, "taqsimot")
    assert rol.amallar() == {"av_korish"}  # katalogda yo'q kalit hisobga olinmaydi


@pytest.mark.django_db
def test_migratsiya_notanish_rolni_revizorga_tushiradi():
    """0004 dagi funksiya: spravochnikda yo'q rol qiymati `revizor` ga tushadi."""
    migr = importlib.import_module("hisoblar.migrations.0004_rollar_malumot")
    assert migr.notanish_rol(["admin", "hisobchi", "hr", "rahbar", "revizor"], "boshqa") == "revizor"
    assert migr.notanish_rol(["admin", "hisobchi"], "hisobchi") == "hisobchi"
    # Funksiya takror chaqirilsa ham (conftest) rollar ikki marta yaratilmaydi
    migr.standart_rollarni_yoz(global_apps, None)
    assert Rol.objects.count() == 5
