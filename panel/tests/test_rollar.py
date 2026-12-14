"""Sozlamalar → «Rollar»: yaratish, tahrir, nusxa, o'chirish; faqat Administrator boshqaradi."""
import html

import pytest
from django.contrib.auth import get_user_model
from django.test import Client
from django.urls import reverse

from hisoblar.models import Rol
from jurnal.models import Jurnal

pytestmark = pytest.mark.django_db
User = get_user_model()


@pytest.fixture
def admin_user(foydalanuvchi):
    return foydalanuvchi("admin")


@pytest.fixture
def client_admin(admin_user):
    c = Client()
    c.force_login(admin_user)
    return c


def _matn(javob) -> str:
    return html.unescape(javob.content.decode())


def test_admin_royxatni_koradi(client_admin, foydalanuvchi):
    foydalanuvchi("hisobchi")
    foydalanuvchi("hisobchi")
    javob = client_admin.get(reverse("panel:rollar"))
    assert javob.status_code == 200
    matn = _matn(javob)
    for nomi in ("Administrator", "Hisobchi", "HR", "Rahbar", "Revizor"):
        assert nomi in matn
    hisobchi = next(r for r in javob.context["rollar"] if r.kod == "hisobchi")
    assert hisobchi.foydalanuvchi_soni == 2
    # Sozlamalar menyusida «Rollar» bandi
    assert f'href="{reverse("panel:rollar")}"' in matn


def test_sozlamali_lekin_admin_emas_rol_kira_olmaydi(foydalanuvchi):
    Rol.objects.create(kod="sozlovchi", nomi="Sozlovchi", huquqlar=["sozlama"])
    u = foydalanuvchi("sozlovchi")
    c = Client()
    c.force_login(u)
    rol = Rol.objects.get(kod="hisobchi")
    for url in (
        reverse("panel:rollar"), reverse("panel:rol_yangi"), reverse("panel:rol_tahrir", args=[rol.pk]),
        reverse("panel:foydalanuvchilar"), reverse("panel:foydalanuvchi_tahrir", args=[u.pk]),
    ):
        assert c.get(url).status_code == 403, url
    assert c.post(reverse("panel:rol_nusxa", args=[rol.pk])).status_code == 403
    assert c.post(reverse("panel:rol_ochir", args=[rol.pk])).status_code == 403
    assert c.post(reverse("panel:rol_tahrir", args=[rol.pk]), {"nomi": "X", "huquq": ["sozlama"]}).status_code == 403
    # boshqa sozlamalar ochiq, menyuda foydalanuvchilar va rollar yo'q
    javob = c.get(reverse("panel:umumiy"))
    assert javob.status_code == 200
    matn = _matn(javob)
    assert f'href="{reverse("panel:rollar")}"' not in matn
    assert f'href="{reverse("panel:foydalanuvchilar")}"' not in matn


def test_yangi_rol_bogliqlik_va_kod(client_admin):
    javob = client_admin.post(reverse("panel:rol_yangi"), {
        "nomi": "Bo'lim boshlig'i", "huquq": ["av_korish", "taqsimot", "bolim_tahrir"],
    })
    rol = Rol.objects.get(nomi="Bo'lim boshlig'i")
    assert javob.status_code == 302 and javob.url == reverse("panel:rol_tahrir", args=[rol.pk])
    assert rol.huquqlar == ["av_korish", "taqsimot"]  # bolim_tahrir — bolim_korishsiz olib tashlandi
    assert rol.kod == "bolim-boshligi" and not rol.tizim
    # takror nom — forma xatosi
    javob = client_admin.post(reverse("panel:rol_yangi"), {"nomi": "bo'lim boshlig'i", "huquq": ["av_korish"]})
    assert javob.status_code == 200 and "Bu nomli rol bor" in _matn(javob)
    assert Rol.objects.filter(nomi__iexact="bo'lim boshlig'i").count() == 1
    # kirill nomi va bo'sh slug — kod baribir yaratiladi va takrorlanmaydi
    client_admin.post(reverse("panel:rol_yangi"), {"nomi": "Омборчи", "huquq": []})
    client_admin.post(reverse("panel:rol_yangi"), {"nomi": "Кассир", "huquq": []})
    kodlar = set(Rol.objects.filter(nomi__in=["Омборчи", "Кассир"]).values_list("kod", flat=True))
    assert len(kodlar) == 2 and all(kodlar)


def test_tahrir_keyingi_sorovda_ishlaydi(client_admin, foydalanuvchi):
    rol = Rol.objects.create(kod="omborchi", nomi="Omborchi", huquqlar=["av_korish", "bolim_korish"])
    u = foydalanuvchi("omborchi")
    c = Client()
    c.force_login(u)
    assert c.get(reverse("vositalar:bolimlar")).status_code == 200
    javob = client_admin.post(reverse("panel:rol_tahrir", args=[rol.pk]), {"nomi": "Omborchi", "huquq": ["av_korish"]})
    assert javob.status_code == 302
    rol.refresh_from_db()
    assert rol.huquqlar == ["av_korish"]
    assert c.get(reverse("vositalar:bolimlar")).status_code == 403
    assert c.get(reverse("vositalar:royxat")).status_code == 200


def test_rol_sahifasi_matritsa(client_admin):
    rol = Rol.objects.get(kod="hr")
    matn = _matn(client_admin.get(reverse("panel:rol_tahrir", args=[rol.pk])))
    for sarlavha in ("Ko'rish", "O'zgartirish", "Qo'shish", "O'chirish", "Alohida huquqlar", "1C kirimlari"):
        assert sarlavha in matn
    assert 'value="kirim_korish" checked' in matn
    assert 'value="kirim_joylash"' in matn and 'value="kirim_joylash" checked' not in matn
    assert "МОЛ" not in matn


def test_administrator_tahrirlanmaydi_va_ochmaydi(client_admin):
    admin = Rol.objects.get(kod="admin")
    javob = client_admin.get(reverse("panel:rol_tahrir", args=[admin.pk]))
    assert javob.status_code == 200
    matn = _matn(javob)
    assert "disabled" in matn and "barcha huquqlar" in matn
    assert client_admin.post(reverse("panel:rol_tahrir", args=[admin.pk]), {"nomi": "Boshliq", "huquq": []}).status_code == 403
    assert client_admin.post(reverse("panel:rol_ochir", args=[admin.pk])).status_code == 403
    admin.refresh_from_db()
    assert admin.nomi == "Administrator" and admin.tizim


def test_nusxa(client_admin):
    manba = Rol.objects.get(kod="hisobchi")
    javob = client_admin.post(reverse("panel:rol_nusxa", args=[manba.pk]))
    nusxa = Rol.objects.get(nomi="Hisobchi (nusxa)")
    assert javob.status_code == 302 and javob.url == reverse("panel:rol_tahrir", args=[nusxa.pk])
    assert nusxa.amallar() == manba.amallar() and not nusxa.tizim and nusxa.kod != manba.kod
    client_admin.post(reverse("panel:rol_nusxa", args=[manba.pk]))
    assert Rol.objects.filter(nomi="Hisobchi (nusxa 2)").exists()
    # Administrator nusxasi — oddiy rol, barcha huquqlar ro'yxat sifatida
    client_admin.post(reverse("panel:rol_nusxa", args=[Rol.objects.get(kod="admin").pk]))
    admin_nusxa = Rol.objects.get(nomi="Administrator (nusxa)")
    assert not admin_nusxa.tizim and admin_nusxa.amallar() == Rol.objects.get(kod="admin").amallar()


def test_ochirish(client_admin, foydalanuvchi):
    band = Rol.objects.create(kod="band", nomi="Band", huquqlar=["av_korish"])
    foydalanuvchi("band")
    javob = client_admin.post(reverse("panel:rol_ochir", args=[band.pk]), follow=True)
    assert "1 ta foydalanuvchi bu rolda" in _matn(javob)
    assert Rol.objects.filter(pk=band.pk).exists()
    bosh = Rol.objects.create(kod="bosh", nomi="Bo'sh", huquqlar=["av_korish"])
    javob = client_admin.post(reverse("panel:rol_ochir", args=[bosh.pk]))
    assert javob.status_code == 302 and not Rol.objects.filter(pk=bosh.pk).exists()


def test_jurnal(client_admin):
    client_admin.post(reverse("panel:rol_yangi"), {"nomi": "Kassir", "huquq": ["av_korish"]})
    rol = Rol.objects.get(nomi="Kassir")
    yozuvlar = Jurnal.objects.filter(obyekt_turi="hisoblar.rol", obyekt_id=str(rol.pk))
    assert yozuvlar.filter(maydon="nomi", eski="", yangi="Kassir").exists()
    assert yozuvlar.filter(maydon="huquq", yangi="AV ro'yxatini ko'rish").exists()
    client_admin.post(reverse("panel:rol_tahrir", args=[rol.pk]), {"nomi": "Kassir", "huquq": ["hisobot"]})
    oxirgi = yozuvlar.filter(maydon="huquq").order_by("-pk").first()
    assert oxirgi.eski == "AV ro'yxatini ko'rish" and oxirgi.yangi == "Hisobotlarni ko'rish"
    client_admin.post(reverse("panel:rol_tahrir", args=[rol.pk]), {"nomi": "Kassa", "huquq": ["hisobot"]})
    assert yozuvlar.filter(maydon="nomi", eski="Kassir", yangi="Kassa").exists()
    client_admin.post(reverse("panel:rol_ochir", args=[rol.pk]))
    assert yozuvlar.filter(maydon="nomi", eski="Kassa", yangi="").exists()


def test_foydalanuvchiga_yangi_rol(client_admin, foydalanuvchi):
    Rol.objects.create(kod="omborchi", nomi="Omborchi", huquqlar=["av_korish"])
    u = foydalanuvchi("hisobchi")
    url = reverse("panel:foydalanuvchi_tahrir", args=[u.pk])
    assert "Omborchi" in _matn(client_admin.get(url))
    javob = client_admin.post(url, {"username": u.username, "rol": "omborchi", "is_active": "on", "hamma_filial": "on"})
    assert javob.status_code == 302
    u.refresh_from_db()
    assert u.profil.rol_id == "omborchi"


def test_oxirgi_administrator_himoyasi(foydalanuvchi):
    a1, a2 = foydalanuvchi("admin"), foydalanuvchi("admin")
    c = Client()
    c.force_login(a1)
    url = reverse("panel:foydalanuvchi_tahrir", args=[a2.pk])
    # a2 ni olib tashlash mumkin — a1 qoladi
    assert c.post(url, {"username": a2.username, "rol": "hisobchi", "is_active": "on", "hamma_filial": "on"}).status_code == 302
    # endi a1 yagona; uni boshqa superuser bo'lmagan admin yo'q — o'zgartirish rad (o'zini ham)
    javob = c.post(reverse("panel:foydalanuvchi_tahrir", args=[a1.pk]),
                   {"username": a1.username, "rol": "hisobchi", "is_active": "on", "hamma_filial": "on"})
    assert javob.status_code == 200
    a1.refresh_from_db()
    assert a1.profil.rol_id == "admin"
    # superuser oxirgi administratorni faolsizlantira olmaydi ham, rolini ham ololmaydi
    su = User.objects.create_superuser("su_x", password="x-parol-123")
    s = Client()
    s.force_login(su)
    url1 = reverse("panel:foydalanuvchi_tahrir", args=[a1.pk])
    javob = s.post(url1, {"username": a1.username, "rol": "admin", "hamma_filial": "on"})
    assert javob.status_code == 200 and "Oxirgi faol administrator" in _matn(javob)
    javob = s.post(url1, {"username": a1.username, "rol": "rahbar", "is_active": "on", "hamma_filial": "on"})
    assert javob.status_code == 200 and "Oxirgi faol administrator" in _matn(javob)
    a1.refresh_from_db()
    assert a1.is_active and a1.profil.rol_id == "admin"
