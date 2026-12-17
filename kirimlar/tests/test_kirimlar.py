import uuid
from datetime import datetime, timezone as dt_tz
from decimal import Decimal

import pytest
from django.test import Client
from django.urls import reverse

from onec.models import AV, AVQoldiq, Harakat1C, Xodim
from vositalar.models import Bolim, Taqsimot, TaqsimotHarakat

pytestmark = pytest.mark.django_db

SANA = datetime(2026, 11, 20, 7, 0, tzinfo=dt_tz.utc)
REF = uuid.uuid4()


@pytest.fixture
def fa(filial_yarat):
    return filial_yarat("A", "05.Yuksak")


@pytest.fixture
def fb(filial_yarat):
    return filial_yarat("B", "06.Florr")


def av_yarat(filial, nomi="Pul aparat", soni="2", bolim=None):
    av = AV.objects.create(ref_1c=uuid.uuid4(), kod=str(uuid.uuid4())[:8], nomi=nomi, inv_raqam="INV_9")
    AVQoldiq.objects.create(av=av, filial=filial, soni=Decimal(soni), summa=Decimal("500"))
    Taqsimot.objects.create(av=av, filial=filial, bolim=bolim, soni=Decimal(soni))
    return av


def kirim(av, filial, soni="2", tur="ПоступлениеОС", ref=REF, **kw):
    return Harakat1C.objects.create(
        sana=SANA, hujjat_turi=tur, hujjat_raqami="D90000028", hujjat_ref=ref, av=av, filial=filial, vid="kirim",
        soni=Decimal(soni), summa=Decimal("500"), **kw,
    )


def kirgan(foydalanuvchi, rol, filiallar=()):
    c = Client()
    c.force_login(foydalanuvchi(rol, filiallar))
    return c


def test_royxat_standart_joylanmagan(foydalanuvchi, fa):
    yangi = av_yarat(fa)
    kirim(yangi, fa, izoh="Pul sanaydigan aparat 2 ta olindi", masul="Javlonbek(Koppon)", kontragent="BOSHQA AV")
    bolim = Bolim.objects.create(filial=fa, nomi="Kassa")
    eski = av_yarat(fa, nomi="Stol", bolim=bolim)
    kirim(eski, fa, ref=uuid.uuid4())
    kirim(eski, fa, soni="0", tur="ПереоценкаОС", ref=uuid.uuid4())  # soni yo'q — chiqmaydi
    c = kirgan(foydalanuvchi, "hisobchi")
    javob = c.get(reverse("kirimlar:royxat"))
    matn = javob.content.decode()
    assert [k["av_id"] for k in javob.context["sahifa"]] == [yangi.pk]
    assert "Поступление ОС D90000028" in matn and "Pul sanaydigan aparat" in matn and "Javlonbek(Koppon)" in matn
    assert "Joylash" in matn
    hammasi = c.get(reverse("kirimlar:royxat"), {"holat": ""}).context["sahifa"]
    assert {k["av_id"] for k in hammasi} == {yangi.pk, eski.pk}
    assert c.get(reverse("kirimlar:royxat"), {"holat": "joylangan"}).context["sahifa"][0]["av_id"] == eski.pk


def test_bir_hujjatda_bir_av_qatorlari_yigiladi(foydalanuvchi, fa):
    av = av_yarat(fa, soni="3")
    kirim(av, fa, soni="1")
    kirim(av, fa, soni="2")
    [k] = kirgan(foydalanuvchi, "hisobchi").get(reverse("kirimlar:royxat")).context["sahifa"]
    assert k["soni"] == Decimal("3")


def test_filial_cheklovi_va_huquq(foydalanuvchi, fa, fb):
    kirim(av_yarat(fa), fa)
    kirim(av_yarat(fb), fb, ref=uuid.uuid4())
    sahifa = kirgan(foydalanuvchi, "hisobchi", [fa]).get(reverse("kirimlar:royxat")).context["sahifa"]
    assert {k["filial_id"] for k in sahifa} == {fa.pk}
    assert kirgan(foydalanuvchi, "rahbar").get(reverse("kirimlar:royxat")).status_code == 403
    hr = kirgan(foydalanuvchi, "hr")
    assert hr.get(reverse("kirimlar:royxat")).status_code == 200
    assert "Joylash</a>" not in hr.get(reverse("kirimlar:royxat")).content.decode()


@pytest.mark.parametrize("params", [{"holat": "x"}, {"filial": "abc"}, {"dan": "32.13"}, {"tartib": "yoq"}, {"q": "%"}])
def test_bad_param_500_yoq(foydalanuvchi, fa, params):
    kirim(av_yarat(fa), fa)
    assert kirgan(foydalanuvchi, "hisobchi").get(reverse("kirimlar:royxat"), params).status_code == 200


def test_joylash(foydalanuvchi, fa):
    av = av_yarat(fa)
    kirim(av, fa)
    bolim = Bolim.objects.create(filial=fa, nomi="Kassa")
    xodim = Xodim.objects.create(ref_1c=uuid.uuid4(), ism="Aliyev Vali", filial=fa)
    c = kirgan(foydalanuvchi, "hisobchi")
    url = reverse("kirimlar:joyla", args=[av.pk, fa.pk]) + f"?hujjat={REF}"
    sahifa = c.get(url)
    assert sahifa.status_code == 200 and "D90000028" in sahifa.content.decode()
    qator = Taqsimot.objects.get(av=av)
    javob = c.post(url, {"qator": qator.pk, "soni": "2", "bolim": bolim.pk, "mol": xodim.pk, "holat": "ishlatilmoqda",
                         "hujjat": str(REF)})
    assert javob.status_code == 302
    t = Taqsimot.objects.get(av=av)
    assert (t.bolim, t.mol, t.soni) == (bolim, xodim, Decimal("2"))
    h = TaqsimotHarakat.objects.get(av=av)
    assert h.sabab == "kirim_joylandi" and "D90000028" in h.hujjat_izoh
    assert c.get(reverse("kirimlar:royxat")).context["sahifa"].object_list == []


def test_joylash_qisman_va_xato(foydalanuvchi, fa, fb):
    av = av_yarat(fa)
    kirim(av, fa)
    bolim = Bolim.objects.create(filial=fa, nomi="Kassa")
    begona = Bolim.objects.create(filial=fb, nomi="Begona")
    c = kirgan(foydalanuvchi, "hisobchi")
    url = reverse("kirimlar:joyla", args=[av.pk, fa.pk])
    qator = Taqsimot.objects.get(av=av)
    assert c.post(url, {"qator": qator.pk, "soni": "2", "bolim": begona.pk}).status_code == 400  # boshqa filial bo'limi
    assert c.post(url, {"qator": qator.pk, "soni": "5", "bolim": bolim.pk}).status_code == 400  # ko'p
    assert c.post(url, {"qator": qator.pk, "soni": "1", "bolim": bolim.pk}).status_code == 302
    assert set(Taqsimot.objects.filter(av=av).values_list("bolim_id", "soni")) == {
        (None, Decimal("1")), (bolim.pk, Decimal("1"))
    }
    assert sum(Taqsimot.objects.filter(av=av).values_list("soni", flat=True)) == Decimal("2")


def test_joylash_huquq_va_filial(foydalanuvchi, fa, fb):
    av = av_yarat(fa)
    url = reverse("kirimlar:joyla", args=[av.pk, fa.pk])
    assert kirgan(foydalanuvchi, "hr").get(url).status_code == 403
    assert kirgan(foydalanuvchi, "hisobchi", [fb]).get(url).status_code == 404


def test_joylash_keyin_tashqi_manzil_yoq(foydalanuvchi, fa):
    av = av_yarat(fa)
    bolim = Bolim.objects.create(filial=fa, nomi="Kassa")
    qator = Taqsimot.objects.get(av=av)
    javob = kirgan(foydalanuvchi, "hisobchi").post(
        reverse("kirimlar:joyla", args=[av.pk, fa.pk]),
        {"qator": qator.pk, "soni": "2", "bolim": bolim.pk, "keyin": "https://yomon.example/"},
    )
    assert javob.status_code == 302 and javob["Location"] == reverse("kirimlar:royxat")


def test_sinxron_izohlarni_yozadi():
    from datetime import datetime as dt

    from onec.sinxron import _harakatlar

    av = AV.objects.create(ref_1c=uuid.uuid4(), kod="1", nomi="Stol")
    ozg = {}
    _harakatlar([{
        "sana": "2026-11-20T12:00:00", "hujjat_turi": "ПоступлениеОС", "hujjat_raqami": "D1",
        "hujjat_ref": str(uuid.uuid4()), "av": str(av.ref_1c), "vid": "kirim", "soni": 1, "summa": 5,
        "izoh": " Monitor olindi ", "masul": "Farzod AKT", "kontragent": "Asosiy Vosita",
    }], dt(2026, 11, 1), dt(2026, 12, 1), {av.ref_1c: av.pk}, {}, {}, ozg)
    h = Harakat1C.objects.get()
    assert (h.izoh, h.masul, h.kontragent) == ("Monitor olindi", "Farzod AKT", "Asosiy Vosita")
