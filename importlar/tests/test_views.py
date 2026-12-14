from decimal import Decimal

import pytest
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from django.urls import reverse

from importlar.models import ExcelImport
from vositalar.models import Taqsimot, TaqsimotHarakat

from .yordam import xlsx_yasa

pytestmark = pytest.mark.django_db


def _qator(inv, nomi, soni=1, bolim="Ofis", javobgar="Aliyev Vali", holat="Soz", izoh=""):
    return [1, inv, nomi, "dona", soni, None, None, bolim, javobgar, "Hisobchi", holat, izoh]


def _fayl(qatorlar=None, nomi="reyestr.xlsx", mazmun=None):
    if mazmun is None:
        mazmun = xlsx_yasa(qatorlar or [_qator("INV-1", "Stol")])
    return SimpleUploadedFile(nomi, mazmun, content_type="application/octet-stream")


def _kirgan(user) -> Client:
    c = Client()
    c.force_login(user)
    return c


@pytest.fixture
def filial(filial_yarat):
    return filial_yarat("F", "Filial F")


@pytest.fixture
def hisobchi(foydalanuvchi):
    return foydalanuvchi("hisobchi")


@pytest.fixture
def client(hisobchi):
    return _kirgan(hisobchi)


@pytest.fixture
def qoralama(client, filial, av_yarat, xodim_yarat):
    """Yuklash orqali yaratilgan qoralama: Stol (INV-1), javobgar «Aliyev Vali» -> xodim taklifi."""
    av = av_yarat(filial, "INV-1", "Stol", "1")
    x = xodim_yarat("Aliyev Vali", filial)
    javob = client.post(reverse("importlar:yuklash"), {"filial": filial.pk, "fayl": _fayl()})
    assert javob.status_code == 302, javob.content.decode()[:2000]
    imp = ExcelImport.objects.get()
    return imp, av, x


def test_hr_403(client_rol):
    assert client_rol("hr").get(reverse("importlar:yuklash")).status_code == 403


def test_yuklash_sahifa(client, filial, av_yarat, filial_yarat):
    av_yarat(filial, "INV-1", "Stol", "1")
    filial_yarat("BOSH", "Qoldiqsiz filial")
    javob = client.get(reverse("importlar:yuklash"))
    assert javob.status_code == 200
    matn = javob.content.decode()
    assert "Filial F" in matn and "Qoldiqsiz filial" not in matn


def test_yuklash_qoralama_yaratadi(client, filial, av_yarat, xodim_yarat):
    av_yarat(filial, "INV-1", "Stol", "1")
    x = xodim_yarat("Aliyev Vali", filial)
    javob = client.post(reverse("importlar:yuklash"), {"filial": filial.pk, "fayl": _fayl()})
    imp = ExcelImport.objects.get()
    assert javob.status_code == 302 and javob.url == reverse("importlar:korib", args=[imp.pk])
    assert imp.fayl_nomi == "reyestr.xlsx" and imp.filial == filial and imp.holat == "qoralama"
    assert len(imp.qatorlar) == 1
    assert imp.javobgarlar == {"Aliyev Vali": {"xodim": x.pk, "ishonch": "aniq"}}


def test_notogri_fayl(client, filial, av_yarat):
    av_yarat(filial, "INV-1", "Stol", "1")
    javob = client.post(reverse("importlar:yuklash"), {"filial": filial.pk, "fayl": _fayl(nomi="reyestr.csv")})
    assert javob.status_code == 200
    assert "Faqat .xlsx fayl yuklang." in javob.content.decode()

    javob = client.post(
        reverse("importlar:yuklash"), {"filial": filial.pk, "fayl": _fayl(mazmun=b"buzuq fayl, xlsx emas")}
    )
    assert javob.status_code == 200
    assert "Excel fayl o&#x27;qilmadi" in javob.content.decode()

    javob = client.post(
        reverse("importlar:yuklash"),
        {"filial": filial.pk, "fayl": _fayl(mazmun=xlsx_yasa([_qator("INV-1", "Stol")], varaq="Boshqa nom"))},
    )
    assert "varag&#x27;i topilmadi" in javob.content.decode()
    assert ExcelImport.objects.count() == 0


def test_katta_fayl(client, filial, av_yarat):
    av_yarat(filial, "INV-1", "Stol", "1")
    katta = _fayl(mazmun=b"0" * (5 * 1024 * 1024 + 1))
    javob = client.post(reverse("importlar:yuklash"), {"filial": filial.pk, "fayl": katta})
    assert "Fayl 5 MB dan katta." in javob.content.decode()
    assert ExcelImport.objects.count() == 0


def test_ruxsatsiz_filial_tanlanmaydi(foydalanuvchi, filial, filial_yarat, av_yarat):
    g = filial_yarat("G", "Filial G")
    av_yarat(filial, "INV-1", "Stol", "1")
    av_yarat(g, "INV-1", "Stol", "1")
    c = _kirgan(foydalanuvchi("hisobchi", filiallar=[filial]))
    javob = c.get(reverse("importlar:yuklash"))
    assert "Filial F" in javob.content.decode() and "Filial G" not in javob.content.decode()
    javob = c.post(reverse("importlar:yuklash"), {"filial": g.pk, "fayl": _fayl()})
    assert javob.status_code == 200
    assert "filial" in javob.context["forma"].errors
    assert ExcelImport.objects.count() == 0


def test_begona_filial_404(foydalanuvchi, filial, filial_yarat, hisobchi):
    g = filial_yarat("G", "Filial G")
    imp = ExcelImport.objects.create(filial=g, fayl_nomi="g.xlsx", kim=hisobchi, qatorlar=[], javobgarlar={})
    c = _kirgan(foydalanuvchi("hisobchi", filiallar=[filial]))
    assert c.get(reverse("importlar:korib", args=[imp.pk])).status_code == 404
    assert c.post(reverse("importlar:korib", args=[imp.pk]), {}).status_code == 404
    assert c.post(reverse("importlar:bajar", args=[imp.pk])).status_code == 404
    assert c.post(reverse("importlar:bekor", args=[imp.pk])).status_code == 404
    imp.refresh_from_db()
    assert imp.holat == "qoralama"
    # Ro'yxatda ham ko'rinmaydi
    assert "g.xlsx" not in c.get(reverse("importlar:yuklash")).content.decode()


def test_korib_sahifa(client, qoralama):
    imp, av, x = qoralama
    javob = client.get(reverse("importlar:korib", args=[imp.pk]))
    assert javob.status_code == 200
    matn = javob.content.decode()
    assert "Yangi bo'limlar" in matn and "Ofis" in matn
    assert "Aliyev Vali" in matn  # Excel ismi va taklif xodim
    assert f'<option value="{x.pk}" selected>' in matn
    assert 'name="xodim_0"' in matn
    assert "Import qilish" in matn and "Bekor qilish" in matn


def test_korib_qatorlar_muammolilar_birinchi(client, filial, av_yarat):
    av_yarat(filial, "INV-1", "Stol", "1")
    av_yarat(filial, "INV-2", "Stul", "2")
    javob = client.post(reverse("importlar:yuklash"), {"filial": filial.pk, "fayl": _fayl([
        _qator("INV-1", "Stol"),
        _qator("INV-2", "Stul", soni=5),
        _qator("INV-9", "Shkaf"),
    ])})
    imp = ExcelImport.objects.get()
    qatorlar = client.get(javob.url).context["qatorlar"]
    assert [q["natija"] for q in qatorlar] == ["topilmadi", "soni_mos_emas", "yoziladi"]
    muammoli = client.get(javob.url + "?filtr=muammoli").context["qatorlar"]
    assert [q["natija"] for q in muammoli] == ["topilmadi", "soni_mos_emas"]
    assert imp.holat == "qoralama"


def test_korib_karta_filtrlari(client, filial, av_yarat):
    av_yarat(filial, "INV-1", "Stol", "1")
    av_yarat(filial, "INV-2", "Stul", "2")
    javob = client.post(reverse("importlar:yuklash"), {"filial": filial.pk, "fayl": _fayl([
        _qator("INV-1", "Stol"),
        _qator("INV-2", "Stul", soni=5),
        _qator("INV-9", "Shkaf"),
    ])})
    url = javob.url
    for filtr, kutilgan in [
        ("yoziladi", ["yoziladi"]), ("soni_mos_emas", ["soni_mos_emas"]), ("topilmadi", ["topilmadi"]),
        ("ozgarmaydi", []), ("ozgaradi", []), ("<boshqa>", ["topilmadi", "soni_mos_emas", "yoziladi"]),
    ]:
        k = client.get(url + "?filtr=" + filtr).context
        assert [q["natija"] for q in k["qatorlar"]] == kutilgan, filtr
    matn = client.get(url).content.decode()
    for filtr in ("yoziladi", "ozgarmaydi", "soni_mos_emas", "topilmadi", "ozgaradi"):
        assert f'href="?filtr={filtr}#qatorlar"' in matn  # kartalar bosiladigan filtr


def test_korib_filtr_tanlov_saqlashda_saqlanadi(client, qoralama):
    imp, av, x = qoralama
    url = reverse("importlar:korib", args=[imp.pk])
    javob = client.post(url, {"xodim_0": str(x.pk), "filtr": "topilmadi"})
    assert javob.url == url + "?filtr=topilmadi"
    assert '<input type="hidden" name="filtr" value="topilmadi">' in client.get(url + "?filtr=topilmadi").content.decode()


def test_korib_xodim_skripti_sahifada(client, qoralama):
    # Skript sahifaning o'zida: serverda collectstatic qilinmasa ham ro'yxatlar to'ladi.
    imp, av, x = qoralama
    matn = client.get(reverse("importlar:korib", args=[imp.pk])).content.decode()
    assert "xodim_variantlari.js" not in matn
    assert 'getElementById("xodim-variantlari")' in matn


def test_korib_javobgar_filtrlari(client, qoralama):
    imp, av, x = qoralama
    matn = client.get(reverse("importlar:korib", args=[imp.pk])).content.decode()
    assert 'data-javobgar-qidiruv' in matn
    for kalit in ("", "aniq", "taxminiy", "topilmadi", "bosh"):
        assert f'data-ishonch-filtr="{kalit}"' in matn
    assert 'data-ishonch="aniq"' in matn and 'data-ism="aliyev vali"' in matn


def test_javobgar_tanlovi_saqlanadi(client, qoralama, xodim_yarat, filial):
    imp, av, x = qoralama
    boshqa = xodim_yarat("Karimov Ali", filial)
    url = reverse("importlar:korib", args=[imp.pk])

    javob = client.post(url, {"xodim_0": str(boshqa.pk)})
    assert javob.status_code == 302
    imp.refresh_from_db()
    assert imp.javobgarlar["Aliyev Vali"] == {"xodim": boshqa.pk, "ishonch": "tanlandi"}

    client.post(url, {"xodim_0": ""})
    imp.refresh_from_db()
    assert imp.javobgarlar["Aliyev Vali"] == {"xodim": None, "ishonch": "tanlandi"}

    ketgan = xodim_yarat("Ketgan Odam", filial, ishdan_bushagan=True)
    javob = client.post(url, {"xodim_0": str(ketgan.pk)}, follow=True)
    imp.refresh_from_db()
    assert imp.javobgarlar["Aliyev Vali"] == {"xodim": None, "ishonch": "tanlandi"}
    assert "Javobgar tanlovi noto" in javob.content.decode()

    client.post(url, {"xodim_0": "abc"})
    imp.refresh_from_db()
    assert imp.javobgarlar["Aliyev Vali"] == {"xodim": None, "ishonch": "tanlandi"}


def test_ozgarmagan_tanlov_ishonchni_saqlaydi(client, qoralama):
    imp, av, x = qoralama
    client.post(reverse("importlar:korib", args=[imp.pk]), {"xodim_0": str(x.pk)})
    imp.refresh_from_db()
    assert imp.javobgarlar["Aliyev Vali"] == {"xodim": x.pk, "ishonch": "aniq"}


def test_korib_ketgan_xodim_royxatda_yoq(client, qoralama, xodim_yarat, filial_yarat):
    imp, av, x = qoralama
    xodim_yarat("Ketgan Odam", None, neaktiv=True)
    xodim_yarat("Boshqa Filialdagi", filial_yarat("H", "Filial H"))
    matn = client.get(reverse("importlar:korib", args=[imp.pk])).content.decode()
    assert "Ketgan Odam" not in matn
    assert 'label="Shu filial"' in matn and 'label="Boshqa filiallar"' in matn
    assert "Boshqa Filialdagi" in matn


def test_bajar(client, qoralama, filial):
    imp, av, x = qoralama
    javob = client.post(reverse("importlar:bajar", args=[imp.pk]))
    assert javob.status_code == 302 and javob.url == reverse("importlar:korib", args=[imp.pk])
    t = Taqsimot.objects.get(av=av, filial=filial)
    assert t.bolim.nomi == "Ofis" and t.mol == x and t.soni == Decimal("1")
    imp.refresh_from_db()
    assert imp.holat == "bajarildi"
    matn = client.get(javob.url).content.decode()
    assert "Bajarildi" in matn and "Import qilish" not in matn


def test_bajar_tanlovni_ham_saqlaydi(client, qoralama, filial, xodim_yarat):
    imp, av, x = qoralama
    boshqa = xodim_yarat("Karimov Ali", filial)
    client.post(reverse("importlar:bajar", args=[imp.pk]), {"xodim_0": str(boshqa.pk)})
    imp.refresh_from_db()
    assert imp.holat == "bajarildi"
    assert Taqsimot.objects.get(av=av, filial=filial).mol == boshqa


def test_ikki_marta_bajarish(client, qoralama):
    imp, av, x = qoralama
    url = reverse("importlar:bajar", args=[imp.pk])
    client.post(url)
    soni = TaqsimotHarakat.objects.count()
    assert soni > 0
    javob = client.post(url, {"xodim_0": ""}, follow=True)
    assert "allaqachon bajarilgan" in javob.content.decode()
    assert TaqsimotHarakat.objects.count() == soni
    imp.refresh_from_db()
    assert imp.javobgarlar["Aliyev Vali"]["xodim"] == x.pk


def test_bekor(client, qoralama, filial, hisobchi):
    imp, av, x = qoralama
    javob = client.post(reverse("importlar:bekor", args=[imp.pk]))
    assert javob.status_code == 302
    imp.refresh_from_db()
    assert imp.holat == "bekor"
    assert client.post(reverse("importlar:bajar", args=[imp.pk])).status_code == 302
    imp.refresh_from_db()
    assert imp.holat == "bekor" and TaqsimotHarakat.objects.count() == 0

    imp2 = ExcelImport.objects.create(
        filial=filial, fayl_nomi="b.xlsx", kim=hisobchi, holat="bajarildi", natija={"yozildi": 1},
    )
    javob = client.post(reverse("importlar:bekor", args=[imp2.pk]), follow=True)
    imp2.refresh_from_db()
    assert imp2.holat == "bajarildi"
    assert "bekor qilib bo&#x27;lmaydi" in javob.content.decode()


def test_get_bajar_bekor_405(client, qoralama):
    imp, av, x = qoralama
    assert client.get(reverse("importlar:bajar", args=[imp.pk])).status_code == 405
    assert client.get(reverse("importlar:bekor", args=[imp.pk])).status_code == 405


def test_menyu_bandi(client_rol):
    javob = client_rol("hisobchi").get(reverse("vositalar:royxat"))
    assert javob.status_code == 200
    assert reverse("importlar:yuklash") in javob.content.decode() and "Excel import" in javob.content.decode()
    javob = client_rol("hr").get(reverse("vositalar:royxat"))
    assert javob.status_code == 200
    assert "Excel import" not in javob.content.decode()
    javob = client_rol("admin").get(reverse("panel:bosh"))
    assert "Excel import" in javob.content.decode()


def test_xodim_royxati_bir_marta(client, qoralama, xodim_yarat, filial):
    """Variantlar `<template>` da bir marta; har select faqat tanlangan variant bilan (JS to'ldiradi)."""
    imp, av, x = qoralama
    boshqa = xodim_yarat("Karimov Ali", filial)
    matn = client.get(reverse("importlar:korib", args=[imp.pk])).content.decode()
    assert matn.count('<template id="xodim-variantlari">') == 1
    assert matn.count(f'<option value="{boshqa.pk}"') == 1  # faqat shablonda
    assert matn.count(f'<option value="{x.pk}"') == 2  # shablonda + tanlangan select'da
    assert f'<option value="{x.pk}" selected>Aliyev Vali</option>' in matn
    assert "data-xodim-variantlari" in matn


def test_xodim_royxati_nom_escape(client, qoralama, xodim_yarat, filial):
    imp, av, x = qoralama
    xodim_yarat("<b>Xavfli</b> Ism", filial)
    matn = client.get(reverse("importlar:korib", args=[imp.pk])).content.decode()
    assert "<b>Xavfli</b>" not in matn and "&lt;b&gt;Xavfli&lt;/b&gt; Ism" in matn


def test_korib_hajmi_44_ism_277_xodim(client, filial, hisobchi):
    import uuid

    from onec.models import Xodim

    Xodim.objects.bulk_create([
        Xodim(ref_1c=uuid.uuid4(), ism=f"Familiyev{i} Ismjon{i} Otaxonovich", filial=filial) for i in range(277)
    ])
    xodimlar = list(Xodim.objects.values_list("pk", flat=True))
    ismlar = [f"Familiyev{i} Ismjon{i}" for i in range(44)]
    qatorlar = [
        {"qator_no": i + 5, "inv": f"INV-{i}", "nomi": "Stol", "soni": "1", "bolim": "Ofis", "javobgar": ism,
         "holat": "Soz", "izoh": ""}
        for i, ism in enumerate(ismlar)
    ]
    imp = ExcelImport.objects.create(
        filial=filial, fayl_nomi="katta.xlsx", kim=hisobchi, qatorlar=qatorlar,
        javobgarlar={ism: {"xodim": xodimlar[i], "ishonch": "aniq"} for i, ism in enumerate(ismlar)},
    )
    javob = client.get(reverse("importlar:korib", args=[imp.pk]))
    hajm = len(javob.content)
    print(f"korib hajmi (44 ism x 277 xodim): {hajm} bayt")
    assert hajm < 150_000


def test_korib_joriy_taqsimot_va_ogohlantirish(client, filial, av_yarat, xodim_yarat):
    from vositalar.models import Bolim, Holat
    x = xodim_yarat("Karimov Bobur", filial)
    ofis = Bolim.objects.create(filial=filial, nomi="Eski xona")
    av = av_yarat(filial, "INV-1", "Stol", "2")
    Taqsimot.objects.filter(av=av).update(bolim=ofis, mol=x, holat="topilmadi")
    av_yarat(filial, "INV-2", "Stul", "1")
    javob = client.post(reverse("importlar:yuklash"), {"filial": filial.pk, "fayl": _fayl([
        _qator("INV-1", "Stol", soni=2, javobgar=""),
        _qator("INV-2", "Stul", javobgar=""),
    ])})
    sahifa = client.get(javob.url)
    matn = sahifa.content.decode()
    assert "Joriy: Eski xona · Karimov Bobur · topilmadi (2)" in matn
    assert "Joriy: — · — · ishlatilmoqda (1)" in matn
    assert "Joriy javobgar olib tashlanadi: Karimov Bobur (2)" in matn
    assert "Joriy holat o&#x27;zgaradi: topilmadi (2)" in matn
    assert sahifa.context["xulosa"]["mol_holat_ozgaradi"] == 1
    assert "Javobgar/holat o'zgaradi</span>" in matn
    qatorlar = {r["inv"]: r for r in sahifa.context["qatorlar"]}
    assert qatorlar["INV-1"]["mol_holat_ozgaradi"] and not qatorlar["INV-2"]["mol_holat_ozgaradi"]


def test_korib_soni_oqilmadi_matni(client, filial, av_yarat):
    av_yarat(filial, "INV-1", "Stol", "1")
    javob = client.post(reverse("importlar:yuklash"), {"filial": filial.pk, "fayl": _fayl([
        _qator("INV-1", "Stol", soni="bitta"),
    ])})
    matn = client.get(javob.url).content.decode()
    assert "Soni o&#x27;qilmadi: bitta" in matn
    assert "«bitta»</span> / 1" in matn


def test_tanlov_saqlash_filtrni_saqlaydi(client, qoralama):
    imp, av, x = qoralama
    url = reverse("importlar:korib", args=[imp.pk])
    javob = client.post(url, {"xodim_0": str(x.pk), "filtr": "muammoli"})
    assert javob.status_code == 302 and javob.url == url + "?filtr=muammoli"
    javob = client.post(url + "?filtr=muammoli", {"xodim_0": str(x.pk)})
    assert javob.url == url + "?filtr=muammoli"
    javob = client.post(url, {"xodim_0": str(x.pk)})
    assert javob.url == url
    javob = client.post(url, {"xodim_0": str(x.pk), "filtr": "<boshqa>"})
    assert javob.url == url
    matn = client.get(url + "?filtr=muammoli").content.decode()
    assert '<input type="hidden" name="filtr" value="muammoli">' in matn
    assert 'name="filtr"' not in client.get(url).content.decode()
