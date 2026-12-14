from decimal import Decimal

import pytest

from importlar.models import ExcelImport
from importlar.moslash import holat_aniqla, javobgarlar_taklifi, norm, tahlil, xodim_taklif
from importlar.oqish import ExcelQator
from vositalar.models import Bolim, Holat, Taqsimot

pytestmark = pytest.mark.django_db
SON = Decimal


@pytest.fixture
def filial(filial_yarat):
    return filial_yarat("F")


@pytest.fixture
def imp_yarat(foydalanuvchi):
    """Fabrika: imp_yarat(filial, qatorlar, javobgarlar=None); qator — dict (ExcelQator maydonlari qisman)."""

    def yarat(filial, qatorlar, javobgarlar=None):
        q = [
            ExcelQator(**{
                "qator_no": i, "inv": "", "nomi": "", "soni": None, "bolim": "", "javobgar": "",
                "holat": "", "izoh": "", **d,
            }).json()
            for i, d in enumerate(qatorlar, 5)
        ]
        return ExcelImport.objects.create(
            filial=filial, fayl_nomi="a.xlsx", kim=foydalanuvchi("hisobchi"), qatorlar=q,
            javobgarlar=javobgarlar or {},
        )

    return yarat


def test_norm():
    assert norm("  Do‘kon  Ofis ") == "do'kon ofis"
    assert norm("Oʻquv`xona´") == "o'quv'xona'"
    assert norm("") == ""


def test_holat_aniqla():
    for matn in ("Soz holatda", "Soz xolatda", ""):
        assert holat_aniqla(matn) == ("ishlatilmoqda", False)
    for matn in ("nosoz xolatda", "Nosoz"):
        assert holat_aniqla(matn) == ("nosoz", False)
    assert holat_aniqla("Ta'mirda emas?") == ("ishlatilmoqda", True)


def test_xodim_aniq(filial, xodim_yarat):
    x = xodim_yarat(" Abdurahimov Muhsinjon (prixodchi)", filial)
    assert xodim_taklif("Abdurahimov Muhsinjon", filial) == (x.pk, "aniq")
    assert xodim_taklif("Muhsinjon Abdurahimov", filial) == (x.pk, "aniq")


def test_xodim_telefon_va_apostrof(filial, xodim_yarat):
    x = xodim_yarat("Qo‘chqorov Ali +998 90-123-45-67", filial)
    assert xodim_taklif("Qo'chqorov Ali", filial) == (x.pk, "aniq")


def test_xodim_taxminiy(filial, xodim_yarat):
    x = xodim_yarat("Arslonov Sardorjon", filial)
    assert xodim_taklif("Arslonov Sardor", filial) == (x.pk, "taxminiy")


def test_xodim_ism_qoshimchasi_farqli(filial, xodim_yarat):
    # 1C: «Arslonov Sardorbek(Menejer)», Excel: «Arslonov Sardorjon» — familiya teng, ism o'zagi (Sardor) teng.
    x = xodim_yarat("Arslonov Sardorbek(Menejer)", filial)
    assert xodim_taklif("Arslonov Sardorjon", filial) == (x.pk, "taxminiy")


def test_xodim_faqat_ism_shu_filialda(filial, xodim_yarat):
    # 1C'da familiyasiz: «Jaxongir ( FLOOR Menejeri )»; Excel: «Komilov Johongirjon» (x/h, a/o farqi).
    x = xodim_yarat("Jaxongir ( FLOOR Menejeri )", filial)
    assert xodim_taklif("Komilov Johongirjon", filial) == (x.pk, "taxminiy")


def test_xodim_faqat_ism_boshqa_filialda_taklif_qilinmaydi(filial, filial_yarat, xodim_yarat):
    xodim_yarat("Jaxongir ( FLOOR Menejeri )", filial_yarat("G"))
    assert xodim_taklif("Komilov Johongirjon", filial) == (None, "topilmadi")


def test_xodim_faqat_ism_ikkita_bolsa_topilmadi(filial, xodim_yarat):
    xodim_yarat("Jaxongir (menejer)", filial)
    xodim_yarat("Jahongir (kassir)", filial)
    assert xodim_taklif("Komilov Johongirjon", filial) == (None, "topilmadi")


def test_xodim_boshqa_familiya_ayni_ism_mos_emas(filial, xodim_yarat):
    xodim_yarat("Karimov Sardorbek", filial)
    assert xodim_taklif("Arslonov Sardorjon", filial) == (None, "topilmadi")


def test_xodim_boshqa_familiya_oxshash_ism_mos_emas(filial, xodim_yarat):
    xodim_yarat("Axmedov Abdulhamidjon(stoyanshik)", filial)
    assert xodim_taklif("Xamidov Abdulxamidjon", filial) == (None, "topilmadi")


def test_xodim_ayni_familiya_boshqa_ism_mos_emas(filial, xodim_yarat):
    xodim_yarat("Mamajonov Bahodirjon (Bosh direktor)", filial)
    xodim_yarat("Tumanov Sherzod (YukYig'uvchi)", filial)
    assert xodim_taklif("Mamajonov Ahadjon", filial) == (None, "topilmadi")
    assert xodim_taklif("Tumanov Sherxon", filial) == (None, "topilmadi")


def test_xodim_imlo_farqlari_taxminiy(filial, xodim_yarat):
    a = xodim_yarat("Ma'murov Azimjon", filial)
    b = xodim_yarat("Maqsudjon Abduraxmonov", filial)
    c = xodim_yarat("Hamdamov Abdurahmon (Smm)", filial)
    assert xodim_taklif("Mamurov Azimjon", filial) == (a.pk, "taxminiy")
    assert xodim_taklif("Abduraxmonov Maqsadjon", filial) == (b.pk, "taxminiy")
    assert xodim_taklif("Xamdamov Abdulraxmon", filial) == (c.pk, "taxminiy")


def test_xodim_bir_necha_kishi_taklif_qilinmaydi(filial, xodim_yarat):
    xodim_yarat("Rahmonov Muslimbek (nasiyachi)", filial)
    xodim_yarat("Farhodjon 99 932 07 01", filial)
    assert xodim_taklif("Rahmonov Muslimbek, Saydaliyev Azamjon", filial) == (None, "topilmadi")
    assert xodim_taklif("Ergashev Ergashali, Oripov Farxodjon", filial) == (None, "topilmadi")


def test_xodim_topilmadi(filial, xodim_yarat):
    xodim_yarat("Karimov Bobur", filial)
    assert xodim_taklif("Toshmatov Sardor", filial) == (None, "topilmadi")


def test_xodim_ketgan_taklif_qilinmaydi(filial, xodim_yarat):
    xodim_yarat("Arslonov Sardorjon", filial, ishdan_bushagan=True)
    assert xodim_taklif("Arslonov Sardorjon", filial) == (None, "topilmadi")


def test_xodim_filial_ustun(filial, filial_yarat, xodim_yarat):
    xodim_yarat("Karimov Bobur", filial_yarat("G"))
    shu = xodim_yarat("Karimov Bobur", filial)
    xodim_yarat("Karimov Bobur", None)
    assert xodim_taklif("Karimov Bobur", filial) == (shu.pk, "aniq")


def test_xodim_noaniq_topilmadi(filial, xodim_yarat):
    xodim_yarat("Karimov Bobur", filial)
    xodim_yarat("Karimov Bobur", filial)
    assert xodim_taklif("Karimov Bobur", filial) == (None, "topilmadi")


def test_javobgarlar_taklifi(filial, xodim_yarat):
    x = xodim_yarat("Arslonov Sardorjon", filial)
    qatorlar = [
        ExcelQator(5, "I1", "a", None, "", "Arslonov Sardor", "", ""),
        ExcelQator(6, "I2", "b", None, "", "Arslonov Sardor", "", ""),
        ExcelQator(7, "I3", "c", None, "", "", "", ""),
        ExcelQator(8, "I4", "d", None, "", "Noma'lum Odam", "", ""),
    ]
    assert javobgarlar_taklifi(qatorlar, filial) == {
        "Arslonov Sardor": {"xodim": x.pk, "ishonch": "taxminiy"},
        "Noma'lum Odam": {"xodim": None, "ishonch": "topilmadi"},
    }


def test_av_inv_boyicha(filial, av_yarat, imp_yarat):
    av = av_yarat(filial, "INV_1", "Stol", 1)
    korib = tahlil(imp_yarat(filial, [{"inv": " INV_1 ", "nomi": "Stol", "soni": SON(1), "bolim": "Ofis"}]))
    assert korib.topilmadi == []
    [n] = korib.avlar
    assert (n.av_id, n.inv, n.nomi_1c, n.nomi_excel) == (av.pk, "INV_1", "Stol", "Stol")
    assert (n.qoldiq, n.excel_soni, n.qator_nolar) == (SON(1), SON(1), [5])
    assert n.natija == "yoziladi"
    assert n.maqsad == {("ofis", None, "ishlatilmoqda"): 1}


def test_inv_yoq(filial, imp_yarat):
    korib = tahlil(imp_yarat(filial, [{"nomi": "Stol"}]))
    assert korib.topilmadi == [(5, "", "Stol", "Inv. raqam yo'q")]


def test_boshqa_filial_avi_topilmaydi(filial, filial_yarat, av_yarat, imp_yarat):
    av_yarat(filial_yarat("G"), "INV_1", "Stol", 1)
    av_yarat(filial, "INV_0", "Arxiv", 0)  # qoldig'i 0 — nomzod emas
    korib = tahlil(imp_yarat(filial, [
        {"inv": "INV_1", "nomi": "Stol", "soni": SON(1)},
        {"inv": "INV_0", "nomi": "Arxiv", "soni": SON(1)},
    ]))
    assert korib.avlar == []
    assert korib.topilmadi == [
        (5, "INV_1", "Stol", "Bu filialda inv. raqam yo'q"),
        (6, "INV_0", "Arxiv", "Bu filialda inv. raqam yo'q"),
    ]


def test_takror_inv_nom_boyicha(filial, av_yarat, imp_yarat):
    kuler = av_yarat(filial, "INV_2", "Kuler aparat", 1)
    printer = av_yarat(filial, "INV_2", "xp-300N (CHEK PRINTER)", 1)
    korib = tahlil(imp_yarat(filial, [
        {"inv": "INV_2", "nomi": "XP-300N chek printer", "soni": SON(1), "bolim": "Kassa"},
        {"inv": "INV_2", "nomi": "kuler aparat", "soni": SON(1), "bolim": "Ofis"},
    ]))
    assert korib.topilmadi == []
    natija = {n.av_id: n for n in korib.avlar}
    assert natija[printer.pk].qator_nolar == [5]
    assert natija[printer.pk].maqsad == {("kassa", None, "ishlatilmoqda"): 1}
    assert natija[kuler.pk].qator_nolar == [6]
    assert natija[kuler.pk].maqsad == {("ofis", None, "ishlatilmoqda"): 1}
    assert all(n.natija == "yoziladi" for n in korib.avlar)


def test_takror_inv_aniqlanmadi(filial, av_yarat, imp_yarat):
    av_yarat(filial, "INV_2", "Kuler aparat", 1)
    av_yarat(filial, "INV_2", "Kuler apparat", 1)
    av_yarat(filial, "INV_3", "Stul qora", 1)
    av_yarat(filial, "INV_3", "Monitor Samsung", 1)
    korib = tahlil(imp_yarat(filial, [
        {"inv": "INV_2", "nomi": "Kuler", "soni": SON(1)},
        {"inv": "INV_3", "nomi": "Printer HP", "soni": SON(1)},
    ]))
    assert korib.avlar == []
    sabab = "Takror inv — nomi bo'yicha aniqlanmadi"
    assert korib.topilmadi == [(5, "INV_2", "Kuler", sabab), (6, "INV_3", "Printer HP", sabab)]


BOSHQA_AV = "Inv. raqam 1C'da boshqa AV'ga tegishli: "


def test_excelda_takror_inv_nom_boyicha_ajratiladi(filial, av_yarat, imp_yarat):
    # Koppon: INV_100821 — Excel'da kamera (soni bo'sh) va «Kuler aparat» (2); 1C'da faqat «Kuller aparat» (2).
    kuler = av_yarat(filial, "INV_100821", "Kuller aparat", 2)
    korib = tahlil(imp_yarat(filial, [
        {"inv": "INV_100821", "nomi": "1 DS-2CD2047G2-L(2.8mm)(C)(O-STD) Ko'cha uchun kuzatuv kamera", "soni": None},
        {"inv": "INV_100821", "nomi": "Kuler aparat", "soni": SON(2), "bolim": "Vitrina"},
    ]))
    [n] = korib.avlar
    assert n.av_id == kuler.pk and n.natija == "yoziladi" and n.qator_nolar == [6]
    assert n.maqsad == {("vitrina", None, "ishlatilmoqda"): 2}
    assert korib.topilmadi == [
        (5, "INV_100821", "1 DS-2CD2047G2-L(2.8mm)(C)(O-STD) Ko'cha uchun kuzatuv kamera", BOSHQA_AV + "Kuller aparat"),
    ]


def test_excelda_takror_inv_oxshash_nomlar(filial, av_yarat, imp_yarat):
    # «DOSKA katta» va «DOSKA kichkina» bir-biriga o'xshash, lekin 1C nomi aynan «DOSKA kichkina».
    av_yarat(filial, "INV_100028", "DOSKA kichkina", 1)
    korib = tahlil(imp_yarat(filial, [
        {"inv": "INV_100028", "nomi": "DOSKA katta", "soni": None},
        {"inv": "INV_100028", "nomi": "DOSKA kichkina", "soni": SON(1), "bolim": "Ofis"},
    ]))
    [n] = korib.avlar
    assert n.natija == "yoziladi" and n.qator_nolar == [6]
    assert [t[0] for t in korib.topilmadi] == [5]


def test_excelda_takror_inv_soni_mos_bolsa_tegilmaydi(filial, av_yarat, imp_yarat):
    # Bir AV ikki xonada (nomlari biroz farqli) — soni mos, hech biri chiqarib tashlanmaydi.
    av_yarat(filial, "INV_5", "Stul 1", 2)
    korib = tahlil(imp_yarat(filial, [
        {"inv": "INV_5", "nomi": "Stul 1", "soni": SON(1), "bolim": "Ofis"},
        {"inv": "INV_5", "nomi": "Stul 2", "soni": SON(1), "bolim": "Ombor"},
    ]))
    [n] = korib.avlar
    assert n.natija == "yoziladi" and n.qator_nolar == [5, 6] and korib.topilmadi == []


def test_excelda_takror_inv_ajratsa_ham_soni_mos_emas(filial, av_yarat, imp_yarat):
    # Nom bo'yicha ajratilgandan keyin ham soni mos kelmasa — avvalgidek soni_mos_emas, hech kim chiqarilmaydi.
    av_yarat(filial, "INV_6", "Kuler aparat", 3)
    korib = tahlil(imp_yarat(filial, [
        {"inv": "INV_6", "nomi": "Kamera", "soni": None},
        {"inv": "INV_6", "nomi": "Kuler aparat", "soni": SON(2)},
    ]))
    [n] = korib.avlar
    assert n.natija == "soni_mos_emas" and n.qator_nolar == [5, 6] and korib.topilmadi == []


def test_soni_mos_emas(filial, av_yarat, imp_yarat):
    av_yarat(filial, "INV_1", "Stol", 2)
    [n] = tahlil(imp_yarat(filial, [{"inv": "INV_1", "nomi": "Stol", "soni": SON(1)}])).avlar
    assert n.natija == "soni_mos_emas"
    assert n.ogohlantirishlar == ["Soni mos emas: Excel 1, 1C 2"]


def test_bosh_soni_yagona_qator(filial, av_yarat, imp_yarat):
    av_yarat(filial, "INV_1", "Stul", 3)
    [n] = tahlil(imp_yarat(filial, [{"inv": "INV_1", "nomi": "Stul", "bolim": "Ofis"}])).avlar
    assert n.natija == "yoziladi"
    assert n.excel_soni == 3
    assert n.maqsad == {("ofis", None, "ishlatilmoqda"): 3}


def test_bosh_soni_bir_necha_qator(filial, av_yarat, imp_yarat):
    av_yarat(filial, "INV_1", "Stul", 3)
    [n] = tahlil(imp_yarat(filial, [
        {"inv": "INV_1", "nomi": "Stul", "bolim": "Ofis"},
        {"inv": "INV_1", "nomi": "Stul", "soni": SON(1), "bolim": "Ombor"},
    ])).avlar
    assert n.natija == "soni_mos_emas"
    assert n.excel_soni is None
    assert n.ogohlantirishlar == ["Soni ko'rsatilmagan"]


def test_bir_av_ikki_xona(filial, av_yarat, imp_yarat, xodim_yarat):
    x = xodim_yarat("Karimov Bobur", filial)
    av_yarat(filial, "INV_1", "Stul", 3)
    [n] = tahlil(imp_yarat(filial, [
        {"inv": "INV_1", "nomi": "Stul", "soni": SON(1), "bolim": "Ofis", "javobgar": "Karimov Bobur"},
        {"inv": "INV_1", "nomi": "Stul", "soni": SON(2), "bolim": "Ombor", "holat": "Nosoz"},
    ])).avlar
    assert n.natija == "yoziladi"
    assert n.excel_soni == 3
    assert n.qator_nolar == [5, 6]
    assert n.maqsad == {("ofis", x.pk, "ishlatilmoqda"): 1, ("ombor", None, "nosoz"): 2}


def test_nomalum_holat_ogohlantirish(filial, av_yarat, imp_yarat):
    av_yarat(filial, "INV_1", "Stul", 1)
    [n] = tahlil(imp_yarat(filial, [{"inv": "INV_1", "nomi": "Stul", "holat": "Yo'qolgan"}])).avlar
    assert n.maqsad == {("", None, "ishlatilmoqda"): 1}
    assert n.ogohlantirishlar == ["Noma'lum holat: «Yo'qolgan», ishlatilmoqda deb olindi"]


def test_ozgarmaydi(filial, av_yarat, imp_yarat, xodim_yarat):
    x = xodim_yarat("Karimov Bobur", filial)
    ofis = Bolim.objects.create(filial=filial, nomi="Ofis")
    av = av_yarat(filial, "INV_1", "Stul", 1)
    Taqsimot.objects.filter(av=av).update(bolim=ofis, mol=x, holat=Holat.NOSOZ)
    imp = imp_yarat(filial, [{
        "inv": "INV_1", "nomi": "Stul", "soni": SON(1), "bolim": "ofis", "javobgar": "Karimov Bobur",
        "holat": "nosoz xolatda",
    }])
    [n] = tahlil(imp).avlar
    assert n.natija == "ozgarmaydi"


def test_ozgarmaydi_emas_boshqa_bolim_ayni_nom(filial, av_yarat, imp_yarat):
    """Joriy bo'lim nomi mos, lekin Excel nomi boshqa (faol) bo'limga moslanadi — bu o'zgarish."""
    nofaol = Bolim.objects.create(filial=filial, nomi="Ofis", faol=False)
    Bolim.objects.create(filial=filial, nomi="ofis")
    av = av_yarat(filial, "INV_1", "Stul", 1)
    Taqsimot.objects.filter(av=av).update(bolim=nofaol)
    [n] = tahlil(imp_yarat(filial, [{"inv": "INV_1", "nomi": "Stul", "bolim": "Ofis"}])).avlar
    assert n.natija == "yoziladi"


def test_bolimlar(filial, filial_yarat, av_yarat, imp_yarat):
    ofis = Bolim.objects.create(filial=filial, nomi="Ofis")
    Bolim.objects.create(filial=filial_yarat("G"), nomi="Yangi xona")  # boshqa filial — hisobga olinmaydi
    av_yarat(filial, "INV_1", "Stul", 1)
    av_yarat(filial, "INV_2", "Stol", 1)
    av_yarat(filial, "INV_3", "Shkaf", 1)
    av_yarat(filial, "INV_4", "Kreslo", 5)
    korib = tahlil(imp_yarat(filial, [
        {"inv": "INV_1", "nomi": "Stul", "bolim": "ofis"},
        {"inv": "INV_2", "nomi": "Stol", "bolim": "yangi  xona"},
        {"inv": "INV_3", "nomi": "Shkaf", "bolim": "Yangi xona"},
        {"inv": "INV_4", "nomi": "Kreslo", "soni": SON(1), "bolim": "Soni mos emas xonasi"},
        {"inv": "INV_9", "nomi": "Yo'q", "bolim": "Topilmagan xona"},
    ]))
    assert korib.bolimlar == {"ofis": ofis.pk, "yangi xona": None}
    assert korib.bolim_nomlari == {"ofis": "Ofis", "yangi xona": "Yangi xona"}


def test_bolim_tanlovi_faol_keyin_kichik_pk(filial, av_yarat, imp_yarat):
    Bolim.objects.create(filial=filial, nomi="Ofis", faol=False)
    ota = Bolim.objects.create(filial=filial, nomi="Bosh bino")
    birinchi = Bolim.objects.create(filial=filial, nomi="OFIS", ota=ota)
    Bolim.objects.create(filial=filial, nomi="ofis")
    av_yarat(filial, "INV_1", "Stul", 1)
    korib = tahlil(imp_yarat(filial, [{"inv": "INV_1", "nomi": "Stul", "bolim": "Ofis"}]))
    assert korib.bolimlar == {"ofis": birinchi.pk}


def test_javobgar_tanlovi_ustun(filial, av_yarat, imp_yarat, xodim_yarat):
    xodim_yarat("Karimov Bobur", filial)
    boshqa = xodim_yarat("Toshmatov Ali", filial)
    av_yarat(filial, "INV_1", "Stul", 1)
    imp = imp_yarat(
        filial, [{"inv": "INV_1", "nomi": "Stul", "javobgar": "Karimov Bobur"}],
        javobgarlar={"Karimov Bobur": {"xodim": boshqa.pk, "ishonch": "tanlandi"}},
    )
    [n] = tahlil(imp).avlar
    assert n.maqsad == {("", boshqa.pk, "ishlatilmoqda"): 1}


def test_javobgar_bosh_qoldirilgan(filial, av_yarat, imp_yarat, xodim_yarat):
    xodim_yarat("Karimov Bobur", filial)
    av_yarat(filial, "INV_1", "Stul", 1)
    imp = imp_yarat(
        filial, [{"inv": "INV_1", "nomi": "Stul", "javobgar": "Karimov Bobur"}],
        javobgarlar={"Karimov Bobur": {"xodim": None, "ishonch": "tanlandi"}},
    )
    [n] = tahlil(imp).avlar
    assert n.maqsad == {("", None, "ishlatilmoqda"): 1}
    assert n.natija == "ozgarmaydi"


# --- O'qilmagan soni (M2) ---

def test_soni_oqilmadi_yagona_qator_qoldiqni_olmaydi(filial, av_yarat, imp_yarat):
    av_yarat(filial, "INV_1", "Stul", 3)
    [n] = tahlil(imp_yarat(filial, [{"inv": "INV_1", "nomi": "Stul", "soni_xato": "ikkita"}])).avlar
    assert n.natija == "soni_mos_emas"
    assert n.excel_soni is None
    assert n.ogohlantirishlar == ["Soni o'qilmadi: ikkita"]


def test_soni_oqilmadi_bir_necha_qator(filial, av_yarat, imp_yarat):
    av_yarat(filial, "INV_1", "Stul", 3)
    [n] = tahlil(imp_yarat(filial, [
        {"inv": "INV_1", "nomi": "Stul", "soni": SON(2)},
        {"inv": "INV_1", "nomi": "Stul", "soni_xato": "0.1234"},
    ])).avlar
    assert n.natija == "soni_mos_emas"
    assert n.ogohlantirishlar == ["Soni o'qilmadi: 0.1234"]


# --- Nofaol bo'lim va uzun nom (I2) ---

def test_nofaol_bolim_ota_nofaol_yangi_ildiz(filial, av_yarat, imp_yarat):
    ota = Bolim.objects.create(filial=filial, nomi="Bino", faol=False)
    Bolim.objects.create(filial=filial, nomi="Ofis", ota=ota, faol=False)
    av_yarat(filial, "INV_1", "Stul", 1)
    korib = tahlil(imp_yarat(filial, [{"inv": "INV_1", "nomi": "Stul", "bolim": "Ofis"}]))
    assert korib.bolimlar == {"ofis": None}


def test_nofaol_bolim_ota_faol_moslanadi(filial, av_yarat, imp_yarat):
    ota = Bolim.objects.create(filial=filial, nomi="Bino")
    ofis = Bolim.objects.create(filial=filial, nomi="Ofis", ota=ota, faol=False)
    av_yarat(filial, "INV_1", "Stul", 1)
    korib = tahlil(imp_yarat(filial, [{"inv": "INV_1", "nomi": "Stul", "bolim": "Ofis"}]))
    assert korib.bolimlar == {"ofis": ofis.pk}


def test_nofaol_bobo_nofaol_yangi_ildiz(filial, av_yarat, imp_yarat):
    bobo = Bolim.objects.create(filial=filial, nomi="Bino", faol=False)
    ota = Bolim.objects.create(filial=filial, nomi="Qavat", ota=bobo)
    Bolim.objects.create(filial=filial, nomi="Ofis", ota=ota, faol=False)
    av_yarat(filial, "INV_1", "Stul", 1)
    korib = tahlil(imp_yarat(filial, [{"inv": "INV_1", "nomi": "Stul", "bolim": "Ofis"}]))
    assert korib.bolimlar == {"ofis": None}


def test_uzun_bolim_nomi_qirqiladi(filial, av_yarat, imp_yarat):
    av_yarat(filial, "INV_1", "Stul", 1)
    nom = "Xona " + "a" * 300
    korib = tahlil(imp_yarat(filial, [{"inv": "INV_1", "nomi": "Stul", "bolim": nom}]))
    [(kalit, pk)] = korib.bolimlar.items()
    assert pk is None and kalit == norm(nom[:255])
    assert korib.bolim_nomlari[kalit] == nom[:255]
    assert list(korib.avlar[0].maqsad) == [(kalit, None, "ishlatilmoqda")]


# --- Joriy holat va ogohlantirishlar (I3) ---

def test_joriy_taqsimot_va_mol_holat_ogohlantirishi(filial, av_yarat, imp_yarat, xodim_yarat):
    x = xodim_yarat("Aliyev Vali", filial)
    ofis = Bolim.objects.create(filial=filial, nomi="Ofis")
    av = av_yarat(filial, "INV_1", "Stul", 3)
    Taqsimot.objects.filter(av=av).update(bolim=ofis, mol=x, holat=Holat.TOPILMADI, soni=2)
    Taqsimot.objects.create(av=av, filial=filial, holat=Holat.NOSOZ, soni=1)
    [n] = tahlil(imp_yarat(filial, [{"inv": "INV_1", "nomi": "Stul", "soni": SON(3), "bolim": "Ombor"}])).avlar
    assert n.natija == "yoziladi"
    assert n.joriy == [("Ofis", "Aliyev Vali", "topilmadi", SON(2)), ("", "", "nosoz", SON(1))]
    assert n.mol_holat_ozgaradi
    assert n.ogohlantirishlar == [
        "Joriy javobgar olib tashlanadi: Aliyev Vali (2)",
        "Joriy holat o'zgaradi: topilmadi (2)",
    ]


def test_boshqa_molga_otkazish_ogohlantiradi(filial, av_yarat, imp_yarat, xodim_yarat):
    x = xodim_yarat("Aliyev Vali", filial)
    xodim_yarat("Karimov Bobur", filial)
    av = av_yarat(filial, "INV_1", "Stul", 1)
    Taqsimot.objects.filter(av=av).update(mol=x)
    [n] = tahlil(imp_yarat(filial, [{"inv": "INV_1", "nomi": "Stul", "javobgar": "Karimov Bobur"}])).avlar
    assert n.natija == "yoziladi" and n.mol_holat_ozgaradi
    assert n.ogohlantirishlar == ["Joriy javobgar olib tashlanadi: Aliyev Vali (1)"]


def test_oddiy_ozgarish_ogohlantirmaydi(filial, av_yarat, imp_yarat, xodim_yarat):
    x = xodim_yarat("Aliyev Vali", filial)
    av = av_yarat(filial, "INV_1", "Stul", 2)
    Taqsimot.objects.filter(av=av).update(mol=x, holat=Holat.NOSOZ)
    [n] = tahlil(imp_yarat(filial, [
        {"inv": "INV_1", "nomi": "Stul", "soni": SON(2), "bolim": "Ofis", "javobgar": "Aliyev Vali", "holat": "Soz"},
    ])).avlar
    assert n.natija == "yoziladi"
    assert n.joriy == [("", "Aliyev Vali", "nosoz", SON(2))]
    assert not n.mol_holat_ozgaradi and n.ogohlantirishlar == []
