import html

import pytest
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.test import Client, RequestFactory
from django.urls import reverse

from conftest import PAROL
from hisoblar.huquqlar import (
    AMALLAR,
    amal_kerak,
    filial_bilan_chekla,
    huquqi_bor,
    ruxsat_filial_idlar,
)
from hisoblar.models import Rol
from onec.models import Filial


def test_admin_hamma_amal(foydalanuvchi):
    admin = foydalanuvchi(Rol.ADMIN)
    for amal in AMALLAR:
        assert huquqi_bor(admin, amal) is True, amal


KORISH4 = {"av_korish", "bolim_korish", "javobgar_korish", "akt_korish"}


def test_hisobchi_amallari(foydalanuvchi):
    u = foydalanuvchi(Rol.HISOBCHI)
    for amal in KORISH4 | {
        "av_tahrir", "taqsimot", "bolim_tahrir", "bolim_qoshish", "bolim_ochirish", "akt_yaratish",
        "akt_tasdiqlash", "akt_bekor", "yorliq", "hisobot", "reviziya_boshqarish", "reviziya_otkazish",
        "reviziya_korish", "import", "kirim_korish", "kirim_joylash",
    }:
        assert huquqi_bor(u, amal) is True, amal
    for amal in ("sozlama", "sinxron", "tozalash", "bosh_sahifa"):
        assert huquqi_bor(u, amal) is False, amal


def test_hr_amallari(foydalanuvchi):
    u = foydalanuvchi(Rol.HR)
    for amal in KORISH4 | {"akt_yaratish", "akt_tasdiqlash", "akt_bekor", "hisobot", "reviziya_korish", "kirim_korish"}:
        assert huquqi_bor(u, amal) is True, amal
    for amal in ("av_tahrir", "taqsimot", "yorliq", "pul_korish", "reviziya_boshqarish", "reviziya_otkazish", "import",
                 "kirim_joylash"):
        assert huquqi_bor(u, amal) is False, amal


def test_rahbar_faqat_korish_va_hisobot(foydalanuvchi):
    u = foydalanuvchi(Rol.RAHBAR)
    for amal in AMALLAR:
        assert huquqi_bor(u, amal) is (amal in KORISH4 | {"bosh_sahifa", "hisobot", "pul_korish", "reviziya_korish"}), amal


def test_revizor_va_notanish_amalda_huquq_yoq(foydalanuvchi):
    u = foydalanuvchi(Rol.REVIZOR)
    for amal in AMALLAR:
        # revizor reviziyani o'z filiallarida to'liq boshqaradi (panel «Reviziyalar»), boshqa panel bo'limlari yopiq
        assert huquqi_bor(u, amal) is (amal in {
            "reviziya_otkazish", "reviziya_boshqarish", "reviziya_ochish", "reviziya_bekor", "reviziya_korish",
        }), amal
    assert huquqi_bor(foydalanuvchi(Rol.ADMIN), "mavjud_emas") is False
    assert huquqi_bor(AnonymousUser(), "av_korish") is False


def test_revizor_kiradi_va_mobilga_tushadi(foydalanuvchi):
    u = foydalanuvchi(Rol.REVIZOR)
    client = Client()
    javob = client.post(reverse("hisoblar:kirish"), {"username": u.username, "password": PAROL}, follow=True)
    assert client.session["_auth_user_id"] == str(u.pk)
    assert javob.redirect_chain[-1][0] == reverse("reviziya:mobil") and javob.status_code == 200
    # panel sahifalari revizor sessiyasida ham yopiq
    assert client.get(reverse("vositalar:royxat")).status_code == 403


def test_huquqsiz_foydalanuvchi_kirolmaydi(db):
    # Profilsiz foydalanuvchida na bo'lim ko'rish huquqi, na `reviziya_otkazish` bor
    u = get_user_model().objects.create_user(username="profilsiz", password=PAROL)
    client = Client()
    javob = client.post(reverse("hisoblar:kirish"), {"username": u.username, "password": PAROL})
    assert javob.status_code == 200
    assert "Panelga kirish huquqi yo'q" in html.unescape(javob.content.decode())
    assert "_auth_user_id" not in client.session


def test_hisobchi_kira_oladi_va_chiqadi(foydalanuvchi):
    u = foydalanuvchi(Rol.HISOBCHI)
    client = Client()
    javob = client.post(reverse("hisoblar:kirish"), {"username": u.username, "password": PAROL})
    assert javob.status_code == 302
    assert client.session["_auth_user_id"] == str(u.pk)
    # hisobchida bosh sahifa yo'q — AV ro'yxatiga o'tadi, menyuda «Bosh sahifa» bandi yo'q
    javob = client.get(reverse("panel:bosh"))
    assert javob.status_code == 302 and javob.url == reverse("vositalar:royxat")
    html = client.get(javob.url).content.decode()
    assert "Bosh sahifa" not in html and f'href="{reverse("panel:bosh")}"' not in html
    javob = client.post(reverse("hisoblar:chiqish"))
    assert javob.status_code == 302
    assert "_auth_user_id" not in client.session


def test_filial_cheklovi(foydalanuvchi, filial_yarat):
    a, b = filial_yarat("A"), filial_yarat("B")
    cheklangan = foydalanuvchi(Rol.HISOBCHI, filiallar=[a])
    assert ruxsat_filial_idlar(cheklangan) == {a.pk}
    assert list(filial_bilan_chekla(Filial.objects.all(), cheklangan, "pk")) == [a]

    hammasi = foydalanuvchi(Rol.HISOBCHI)
    assert ruxsat_filial_idlar(hammasi) is None
    assert set(filial_bilan_chekla(Filial.objects.all(), hammasi, "pk")) == {a, b}


def test_amal_kerak_dekoratori(foydalanuvchi):
    @amal_kerak("sinxron")
    def view(request):
        return HttpResponse("ok")

    def chaqir(user):
        request = RequestFactory().get("/")
        request.user = user
        return view(request)

    assert chaqir(foydalanuvchi(Rol.ADMIN)).status_code == 200
    with pytest.raises(PermissionDenied):
        chaqir(foydalanuvchi(Rol.HISOBCHI))
    javob = chaqir(AnonymousUser())
    assert javob.status_code == 302 and javob.url.startswith(reverse("hisoblar:kirish"))


def test_5_xato_urinishdan_keyin_blok(foydalanuvchi):
    u = foydalanuvchi(Rol.HISOBCHI)
    client = Client()
    url = reverse("hisoblar:kirish")
    for _ in range(5):
        client.post(url, {"username": u.username, "password": "noto'g'ri"})
    javob = client.post(url, {"username": u.username, "password": PAROL})
    assert javob.status_code == 429
    assert "_auth_user_id" not in client.session


def test_bosh_revizor_sessiyasi_bilan_mobilga(client_rol):
    # 2-bosqich (reviziya spec §3.2): revizorning bosh sahifasi — «Mening reviziyalarim»; panel sahifalari 403
    client = client_rol(Rol.REVIZOR)
    javob = client.get(reverse("panel:bosh"))
    assert javob.status_code == 302 and javob.url == reverse("reviziya:mobil")
    assert client.get(reverse("vositalar:royxat")).status_code == 403


def test_bosh_rol_sessiya_davomida_o_zgarsa_403(foydalanuvchi):
    u = foydalanuvchi(Rol.HISOBCHI)
    client = Client()
    client.force_login(u)
    assert client.get(reverse("vositalar:royxat")).status_code == 200
    u.profil.rol_id = Rol.REVIZOR
    u.profil.save()
    assert client.get(reverse("panel:bosh")).url == reverse("reviziya:mobil")
    assert client.get(reverse("vositalar:royxat")).status_code == 403


def test_bir_foydalanuvchi_xatosi_boshqasini_bloklamaydi(foydalanuvchi):
    a, b = foydalanuvchi(Rol.HISOBCHI), foydalanuvchi(Rol.HISOBCHI)
    url = reverse("hisoblar:kirish")
    client_a = Client()
    for _ in range(5):
        client_a.post(url, {"username": a.username, "password": "noto'g'ri"})
    assert client_a.post(url, {"username": a.username, "password": PAROL}).status_code == 429
    client_b = Client()  # xuddi shu IP (127.0.0.1)
    javob = client_b.post(url, {"username": b.username, "password": PAROL})
    assert javob.status_code == 302
    assert client_b.session["_auth_user_id"] == str(b.pk)


def test_muvaffaqiyatli_kirishdan_keyin_xato_hisobi_nollanadi(foydalanuvchi):
    u = foydalanuvchi(Rol.HISOBCHI)
    url = reverse("hisoblar:kirish")
    client = Client()
    for _ in range(4):
        client.post(url, {"username": u.username, "password": "noto'g'ri"})
    assert client.post(url, {"username": u.username, "password": PAROL}).status_code == 302
    client.post(reverse("hisoblar:chiqish"))
    for _ in range(4):
        client.post(url, {"username": u.username, "password": "noto'g'ri"})
    assert client.post(url, {"username": u.username, "password": PAROL}).status_code == 302
