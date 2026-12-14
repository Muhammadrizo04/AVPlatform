"""Maxsus (panelda yaratilgan) rollar: tugmalar va amallar ajratilgan kalitlarga mos (final review)."""
import uuid
from datetime import datetime, timezone as dt_tz
from decimal import Decimal

import pytest
from django.test import Client
from django.urls import reverse

from chiqimlar.models import ChiqimHujjat
from hisoblar.models import Rol
from mol.models import MolAkt
from onec.models import AV, AVQoldiq
from reviziya.models import Reviziya
from vositalar.models import Taqsimot

pytestmark = pytest.mark.django_db


@pytest.fixture
def rolli(foydalanuvchi):
    def yarat(*huquqlar):
        rol = Rol.objects.create(kod=f"m{Rol.objects.count()}", nomi=f"Maxsus {Rol.objects.count()}", huquqlar=list(huquqlar))
        c = Client()
        c.force_login(foydalanuvchi(rol.kod))
        return c

    return yarat


@pytest.fixture
def kutilgan_chiqim(filial_yarat):
    fa = filial_yarat("A")
    av = AV.objects.create(ref_1c=uuid.uuid4(), kod="1", nomi="Stol")
    AVQoldiq.objects.create(av=av, filial=fa, soni=Decimal("0"), summa=Decimal("0"))
    t = Taqsimot.objects.create(av=av, filial=fa, soni=Decimal("1"))
    c = ChiqimHujjat.objects.create(
        hujjat_turi="Реализация", hujjat_raqami="17", hujjat_ref=uuid.uuid4(),
        sana=datetime(2026, 9, 10, 12, 0, tzinfo=dt_tz.utc), av=av, filial=fa, soni=Decimal("1"),
        summa=Decimal("100"), taxmin_tur="sotildi", holat="kutilmoqda",
    )
    return t, c


def test_chiqim_korish_sahifani_ochadi_tasdiqlash_alohida(rolli, kutilgan_chiqim):
    t, c = kutilgan_chiqim
    url = reverse("chiqimlar:tasdiqlash", args=[c.pk])
    forma = {"tur": "sotildi", "kutilgan_soni": "1", f"soni_{t.pk}": "1"}
    koruvchi = rolli("chiqim_korish")
    assert koruvchi.get(url).status_code == 200
    assert koruvchi.post(url, forma).status_code == 403
    tasdiqlovchi = rolli("chiqim_korish", "chiqim_tasdiqlash")
    assert tasdiqlovchi.post(url, forma).status_code == 302
    c.refresh_from_db()
    assert c.holat == "tasdiqlangan"


def test_hr_chiqim_tasdiqlash_belgisi_yoq():
    assert "chiqim_tasdiqlash" not in Rol.objects.get(kod="hr").amallar()
    assert "chiqim_tasdiqlash" in Rol.objects.get(kod="hisobchi").amallar()


def test_yangi_reviziya_tugmasi_ochish_bilan(rolli):
    url = reverse("reviziya:royxat")
    yangi = reverse("reviziya:yangi")
    assert yangi in rolli("reviziya_korish", "reviziya_ochish").get(url).content.decode()
    assert yangi not in rolli("reviziya_korish", "reviziya_boshqarish").get(url).content.decode()


def test_reviziya_bekor_tugmasi_bekor_bilan(rolli, foydalanuvchi, filial_yarat):
    rv = Reviziya.objects.create(raqam=7, filial=filial_yarat("A"), ochdi=foydalanuvchi("hisobchi"))
    url = reverse("reviziya:sahifa", args=[rv.pk])
    bekor = reverse("reviziya:bekor", args=[rv.pk])
    yakunla = reverse("reviziya:yakunla", args=[rv.pk])
    matn = rolli("reviziya_korish", "reviziya_bekor").get(url).content.decode()
    assert bekor in matn and yakunla not in matn
    matn = rolli("reviziya_korish", "reviziya_boshqarish").get(url).content.decode()
    assert yakunla in matn and bekor not in matn


def test_akt_bekor_va_tasdiqlash_tugmalari_alohida(rolli, foydalanuvchi):
    from onec.models import Xodim

    x = Xodim.objects.create(ref_1c=uuid.uuid4(), ism="Ali")
    akt = MolAkt.objects.create(raqam=1, qabul_qiluvchi=x, tuzdi=foydalanuvchi("hisobchi"))
    url = reverse("mol:akt", args=[akt.pk])
    bekor, tasdiq = reverse("mol:akt_bekor", args=[akt.pk]), reverse("mol:akt_tasdiqla", args=[akt.pk])
    matn = rolli("akt_korish", "akt_bekor").get(url).content.decode()
    assert bekor in matn and tasdiq not in matn
    matn = rolli("akt_korish", "akt_tasdiqlash").get(url).content.decode()
    assert tasdiq in matn and bekor not in matn
