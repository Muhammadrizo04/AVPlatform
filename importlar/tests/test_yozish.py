from decimal import Decimal

import pytest

from importlar.models import ExcelImport
from importlar.oqish import ExcelQator
from importlar.yozish import ImportXato, bajar
from jurnal.models import Jurnal
from onec.models import AVQoldiq
from vositalar.models import AVKartochka, Bolim, Holat, Taqsimot, TaqsimotHarakat

pytestmark = pytest.mark.django_db
SON = Decimal


@pytest.fixture
def filial(filial_yarat):
    return filial_yarat("F")


@pytest.fixture
def kim(foydalanuvchi):
    return foydalanuvchi("hisobchi")


@pytest.fixture
def imp_yarat(kim):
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
            filial=filial, fayl_nomi="reyestr.xlsx", kim=kim, qatorlar=q, javobgarlar=javobgarlar or {},
        )

    return yarat


def _joylar(av, filial):
    return {
        (t.bolim.nomi if t.bolim else "", t.mol_id, t.holat): t.soni
        for t in Taqsimot.objects.filter(av=av, filial=filial).select_related("bolim")
    }


def test_oddiy_yozish(filial, kim, av_yarat, xodim_yarat, imp_yarat):
    av = av_yarat(filial, "INV-1", "Stol", "1")
    x = xodim_yarat("Aliyev Vali", filial)
    imp = imp_yarat(filial, [
        {"inv": "INV-1", "nomi": "Stol", "soni": "1", "bolim": "ofis", "javobgar": "Aliyev Vali", "holat": "Soz"},
    ])
    natija = bajar(imp, kim)

    t = Taqsimot.objects.get(av=av, filial=filial)
    assert t.bolim.nomi == "Ofis" and t.mol == x and t.holat == Holat.ISHLATILMOQDA and t.soni == 1
    h = TaqsimotHarakat.objects.get(av=av)
    assert h.sabab == "excel_import" and h.hujjat_izoh.startswith("Excel import #")
    assert h.hujjat_izoh == f"Excel import #{imp.pk}: reyestr.xlsx"
    assert (h.eski_bolim_id, h.eski_mol_id, h.eski_holat) == (None, None, Holat.ISHLATILMOQDA)
    assert (h.yangi_bolim_id, h.yangi_mol_id, h.yangi_holat) == (t.bolim_id, x.pk, Holat.ISHLATILMOQDA)
    assert h.kim == kim and h.soni == 1
    imp.refresh_from_db()
    assert imp.holat == "bajarildi" and imp.bajarildi is not None
    assert natija["yozildi"] == 1 and natija["yangi_bolimlar"] == ["Ofis"]
    assert imp.natija == natija
    assert natija["ozgarmadi"] == 0 and natija["otkazildi"] == []
    assert Jurnal.objects.filter(obyekt_turi="vositalar.taqsimot", maydon="soni").count() == 2


def test_invariant_ikki_xona(filial, kim, av_yarat, imp_yarat):
    av = av_yarat(filial, "INV-1", "Stul", "3")
    imp = imp_yarat(filial, [
        {"inv": "INV-1", "nomi": "Stul", "soni": "1", "bolim": "Ofis"},
        {"inv": "INV-1", "nomi": "Stul", "soni": "2", "bolim": "Ombor", "holat": "nosoz"},
    ])
    natija = bajar(imp, kim)
    assert _joylar(av, filial) == {("Ofis", None, "ishlatilmoqda"): 1, ("Ombor", None, "nosoz"): 2}
    assert sum(_joylar(av, filial).values()) == AVQoldiq.objects.get(av=av, filial=filial).soni == 3
    assert natija["yozildi"] == 1 and sorted(natija["yangi_bolimlar"]) == ["Ofis", "Ombor"]
    assert TaqsimotHarakat.objects.filter(av=av).count() == 2


def test_qayta_taqsimlash_mavjud_joydan(filial, kim, av_yarat, imp_yarat):
    """Joriy Ofis 2 + Ombor 1 -> maqsad Ofis 1 + Ombor 2: faqat 1 dona ko'chadi."""
    av = av_yarat(filial, "INV-1", "Stul", "3")
    ofis = Bolim.objects.create(filial=filial, nomi="Ofis")
    ombor = Bolim.objects.create(filial=filial, nomi="Ombor")
    Taqsimot.objects.filter(av=av).update(bolim=ofis, soni=2)
    Taqsimot.objects.create(av=av, filial=filial, bolim=ombor, holat=Holat.ISHLATILMOQDA, soni=1)
    imp = imp_yarat(filial, [
        {"inv": "INV-1", "nomi": "Stul", "soni": "1", "bolim": "Ofis"},
        {"inv": "INV-1", "nomi": "Stul", "soni": "2", "bolim": "Ombor"},
    ])
    natija = bajar(imp, kim)
    assert _joylar(av, filial) == {("Ofis", None, "ishlatilmoqda"): 1, ("Ombor", None, "ishlatilmoqda"): 2}
    h = TaqsimotHarakat.objects.get(av=av)
    assert (h.eski_bolim_id, h.yangi_bolim_id, h.soni) == (ofis.pk, ombor.pk, 1)
    assert natija["yangi_bolimlar"] == []


def test_takror_import_ozgarmaydi(filial, kim, av_yarat, imp_yarat):
    av_yarat(filial, "INV-1", "Stol", "1")
    qatorlar = [{"inv": "INV-1", "nomi": "Stol", "soni": "1", "bolim": "Ofis"}]
    bajar(imp_yarat(filial, qatorlar), kim)
    oldin = TaqsimotHarakat.objects.count()
    natija = bajar(imp_yarat(filial, qatorlar), kim)
    assert natija["ozgarmadi"] == 1 and natija["yozildi"] == 0 and natija["yangi_bolimlar"] == []
    assert TaqsimotHarakat.objects.count() == oldin
    assert Bolim.objects.filter(filial=filial).count() == 1


def test_soni_mos_emas_tegilmaydi(filial, kim, av_yarat, imp_yarat):
    av = av_yarat(filial, "INV-1", "Stol", "2")
    imp = imp_yarat(filial, [
        {"inv": "INV-1", "nomi": "Stol", "soni": "1", "bolim": "Ofis"},
        {"inv": "INV-404", "nomi": "Yo'q"},
    ])
    natija = bajar(imp, kim)
    assert _joylar(av, filial) == {("", None, "ishlatilmoqda"): 2}
    assert not TaqsimotHarakat.objects.exists()
    assert not Bolim.objects.exists()
    assert natija["soni_mos_emas"] == 1 and natija["topilmadi"] == 1 and natija["yozildi"] == 0
    assert [5, "INV-1", "Stol", "Soni mos emas: Excel 1, 1C 2"] in natija["otkazildi"]
    assert [6, "INV-404", "Yo'q", "Bu filialda inv. raqam yo'q"] in natija["otkazildi"]


def test_boshqa_filial_tegilmaydi(filial, filial_yarat, kim, av_yarat, imp_yarat):
    g = filial_yarat("G")
    av = av_yarat(filial, "INV-1", "Stol", "0.5")
    AVQoldiq.objects.create(av=av, filial=g, soni=SON("0.5"), summa=SON("50"))
    g_qator = Taqsimot.objects.create(av=av, filial=g, holat=Holat.ISHLATILMOQDA, soni=SON("0.5"))
    imp = imp_yarat(filial, [{"inv": "INV-1", "nomi": "Stol", "soni": "0.5", "bolim": "Ofis"}])
    natija = bajar(imp, kim)
    assert natija["yozildi"] == 1
    assert _joylar(av, filial) == {("Ofis", None, "ishlatilmoqda"): SON("0.5")}
    g_qator.refresh_from_db()
    assert (g_qator.bolim_id, g_qator.mol_id, g_qator.soni) == (None, None, SON("0.5"))
    assert not TaqsimotHarakat.objects.filter(filial=g).exists()
    assert Bolim.objects.get().filial == filial


def test_qoldiq_keyin_ozgardi(filial, kim, av_yarat, imp_yarat):
    av = av_yarat(filial, "INV-1", "Stol", "1")
    imp = imp_yarat(filial, [{"inv": "INV-1", "nomi": "Stol", "soni": "1", "bolim": "Ofis"}])
    # Qoralamadan keyin 1C sinxroni qoldiqni 2 ga oshirdi (taqsimot ham moslangan)
    AVQoldiq.objects.filter(av=av, filial=filial).update(soni=2)
    Taqsimot.objects.filter(av=av, filial=filial).update(soni=2)
    natija = bajar(imp, kim)
    assert natija["soni_mos_emas"] == 1 and natija["yozildi"] == 0
    assert natija["otkazildi"] == [[5, "INV-1", "Stol", "Soni mos emas: Excel 1, 1C 2"]]
    assert _joylar(av, filial) == {("", None, "ishlatilmoqda"): 2}
    assert not Bolim.objects.exists() and not TaqsimotHarakat.objects.exists()


def test_ochiq_reviziya_rad(filial, kim, av_yarat, imp_yarat):
    from reviziya.models import Reviziya

    av = av_yarat(filial, "INV-1", "Stol", "1")
    rv = Reviziya.objects.create(raqam=7, filial=filial, holat="ochiq", ochdi=kim)
    imp = imp_yarat(filial, [{"inv": "INV-1", "nomi": "Stol", "soni": "1", "bolim": "Ofis"}])
    with pytest.raises(ImportXato) as xato:
        bajar(imp, kim)
    assert str(xato.value) == f"Filialda ochiq reviziya bor: {rv.nomi}. Avval uni yakunlang."
    assert "RV-000007" in str(xato.value)
    imp.refresh_from_db()
    assert imp.holat == "qoralama" and imp.natija == {}
    assert _joylar(av, filial) == {("", None, "ishlatilmoqda"): 1}
    assert not Bolim.objects.exists() and not TaqsimotHarakat.objects.exists()


def test_yakunlangan_reviziya_xalaqit_bermaydi(filial, kim, av_yarat, imp_yarat):
    from reviziya.models import Reviziya

    av_yarat(filial, "INV-1", "Stol", "1")
    Reviziya.objects.create(raqam=8, filial=filial, holat="yakunlangan", ochdi=kim)
    imp = imp_yarat(filial, [{"inv": "INV-1", "nomi": "Stol", "soni": "1", "bolim": "Ofis"}])
    assert bajar(imp, kim)["yozildi"] == 1


@pytest.mark.django_db(transaction=True)
def test_sinxron_band(filial, kim, av_yarat, imp_yarat):
    import psycopg
    from django.db import connection

    av = av_yarat(filial, "INV-1", "Stol", "1")
    imp = imp_yarat(filial, [{"inv": "INV-1", "nomi": "Stol", "soni": "1", "bolim": "Ofis"}])
    s = connection.settings_dict
    with psycopg.connect(
        dbname=s["NAME"], user=s["USER"], password=s["PASSWORD"],
        host=s["HOST"] or None, port=s["PORT"] or None, autocommit=True,
    ) as boshqa:
        boshqa.execute("SELECT pg_advisory_lock(%s)", [7310001])
        try:
            with pytest.raises(ImportXato) as xato:
                bajar(imp, kim)
        finally:
            boshqa.execute("SELECT pg_advisory_unlock(%s)", [7310001])
    assert "sinxron" in str(xato.value)
    imp.refresh_from_db()
    assert imp.holat == "qoralama"
    assert _joylar(av, filial) == {("", None, "ishlatilmoqda"): 1}
    assert not Bolim.objects.exists()
    # Qulf bo'shagach import bajariladi
    assert bajar(imp, kim)["yozildi"] == 1


def test_izoh_qoidasi(filial, kim, av_yarat, imp_yarat):
    bosh = av_yarat(filial, "INV-1", "Stol", "1")
    tola = av_yarat(filial, "INV-2", "Stul", "1")
    ozgarmas = av_yarat(filial, "INV-3", "Shkaf", "1")
    AVKartochka.objects.create(av=tola, izoh="Qo'lda yozilgan")
    imp = imp_yarat(filial, [
        {"inv": "INV-1", "nomi": "Stol", "soni": "1", "bolim": "Ofis", "izoh": ""},
        {"inv": "INV-1", "nomi": "Stol", "soni": "0", "bolim": "Ofis", "izoh": "Yangi izoh"},
        {"inv": "INV-2", "nomi": "Stul", "soni": "1", "bolim": "Ofis", "izoh": "Excel izohi"},
        {"inv": "INV-3", "nomi": "Shkaf", "soni": "1", "izoh": "Shkaf izohi"},  # taqsimot o'zgarmaydi
    ])
    natija = bajar(imp, kim)
    assert natija["yozildi"] == 2 and natija["ozgarmadi"] == 1 and natija["izoh_yozildi"] == 2
    assert AVKartochka.objects.get(av=bosh).izoh == "Yangi izoh"
    assert AVKartochka.objects.get(av=tola).izoh == "Qo'lda yozilgan"
    assert AVKartochka.objects.get(av=ozgarmas).izoh == "Shkaf izohi"
    j = Jurnal.objects.filter(obyekt_turi="vositalar.avkartochka", maydon="izoh")
    assert sorted(j.values_list("eski", "yangi")) == [("", "Shkaf izohi"), ("", "Yangi izoh")]


def test_nofaol_bolim_faollashadi(filial, kim, av_yarat, imp_yarat):
    av = av_yarat(filial, "INV-1", "Stol", "1")
    ofis = Bolim.objects.create(filial=filial, nomi="Ofis", faol=False)
    imp = imp_yarat(filial, [{"inv": "INV-1", "nomi": "Stol", "soni": "1", "bolim": "ofis"}])
    natija = bajar(imp, kim)
    ofis.refresh_from_db()
    assert ofis.faol
    assert Bolim.objects.count() == 1 and natija["yangi_bolimlar"] == []
    assert Taqsimot.objects.get(av=av, filial=filial).bolim == ofis


def test_ketgan_javobgar_otkaziladi(filial, kim, av_yarat, xodim_yarat, imp_yarat):
    av = av_yarat(filial, "INV-1", "Stol", "1")
    av2 = av_yarat(filial, "INV-2", "Stul", "1")
    x = xodim_yarat("Aliyev Vali", filial)
    imp = imp_yarat(filial, [
        {"inv": "INV-1", "nomi": "Stol", "soni": "1", "bolim": "Ofis", "javobgar": "Aliyev Vali"},
        {"inv": "INV-2", "nomi": "Stul", "soni": "1", "bolim": "Ombor"},
    ], javobgarlar={"Aliyev Vali": {"xodim": x.pk, "ishonch": "aniq"}})
    x.ishdan_bushagan = True  # qoralamadan keyin ishdan ketdi
    x.save()
    natija = bajar(imp, kim)
    assert natija["yozildi"] == 1
    assert natija["otkazildi"] == [[5, "INV-1", "Stol", "Javobgar ishdan ketgan: Aliyev Vali"]]
    assert _joylar(av, filial) == {("", None, "ishlatilmoqda"): 1}
    assert _joylar(av2, filial) == {("Ombor", None, "ishlatilmoqda"): 1}
    assert natija["yangi_bolimlar"] == ["Ombor"]  # «Ofis» faqat o'tkazilgan AV uchun kerak edi
    assert not Bolim.objects.filter(nomi="Ofis").exists()


def test_bajarilgan_qayta_bajarilmaydi(filial, kim, av_yarat, imp_yarat):
    av_yarat(filial, "INV-1", "Stol", "1")
    imp = imp_yarat(filial, [{"inv": "INV-1", "nomi": "Stol", "soni": "1", "bolim": "Ofis"}])
    bajar(imp, kim)
    with pytest.raises(ImportXato) as xato:
        bajar(imp, kim)
    assert str(xato.value) == "Bu import allaqachon bajarilgan yoki bekor qilingan."
    # Eskirgan nusxa (holat hali «qoralama») bilan ham — bazadan qayta o'qiladi
    eski = ExcelImport.objects.get(pk=imp.pk)
    eski.holat = "qoralama"
    with pytest.raises(ImportXato):
        bajar(eski, kim)
    assert TaqsimotHarakat.objects.count() == 1


def test_buzilgan_invariant_tuzatiladi(filial, kim, av_yarat, imp_yarat):
    """Taqsimot Σ 1C qoldig'idan farq qilsa ham natija maqsadga teng bo'ladi (ortiqcha/kam qoldiqlar)."""
    av = av_yarat(filial, "INV-1", "Stol", "2")
    Taqsimot.objects.filter(av=av).update(soni=3)  # Σ 3 != qoldiq 2
    imp = imp_yarat(filial, [{"inv": "INV-1", "nomi": "Stol", "soni": "2", "bolim": "Ofis"}])
    bajar(imp, kim)
    assert _joylar(av, filial) == {("Ofis", None, "ishlatilmoqda"): 2}
    assert sorted((h.soni, h.yangi_holat) for h in TaqsimotHarakat.objects.filter(av=av)) == [
        (1, ""), (2, "ishlatilmoqda"),
    ]


def test_oraliqda_maqsadga_kelgan_ozgarmadi(filial, kim, av_yarat, imp_yarat, monkeypatch):
    """`tahlil` dan keyin, qatorlar qulflanguncha boshqa amal taqsimotni aynan maqsadga keltirgan bo'lsa: AV
    «ozgarmadi», harakat yozilmaydi va unga kerak bo'lgan nofaol bo'lim faollashtirilmaydi."""
    from importlar import yozish

    av = av_yarat(filial, "INV-1", "Stol", "1")
    ofis = Bolim.objects.create(filial=filial, nomi="Ofis", faol=False)
    imp = imp_yarat(filial, [{"inv": "INV-1", "nomi": "Stol", "soni": "1", "bolim": "Ofis"}])
    asl = yozish.tahlil

    def tahlil_va_boshqa_amal(i):
        korib = asl(i)
        assert korib.avlar[0].natija == "yoziladi"
        Taqsimot.objects.filter(av=av, filial=filial).update(bolim=ofis)
        return korib

    monkeypatch.setattr(yozish, "tahlil", tahlil_va_boshqa_amal)
    natija = bajar(imp, kim)
    assert natija["ozgarmadi"] == 1 and natija["yozildi"] == 0 and natija["yangi_bolimlar"] == []
    assert not TaqsimotHarakat.objects.exists()
    ofis.refresh_from_db()
    assert not ofis.faol


def test_qatorlar_bitta_sorovda_pk_tartibida_qulflanadi(filial, kim, av_yarat, imp_yarat):
    """Deadlock bo'lmasligi uchun: yoziladigan AV'larning taqsimot qatorlari bitta `FOR UPDATE` so'rovida,
    pk tartibida qulflanadi (mol/chiqim/reviziya yozuvchilari bilan bir xil tartib)."""
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    av_yarat(filial, "INV-1", "Stol", "1")
    av_yarat(filial, "INV-2", "Stul", "1")
    imp = imp_yarat(filial, [
        {"inv": "INV-2", "nomi": "Stul", "soni": "1", "bolim": "Ofis"},
        {"inv": "INV-1", "nomi": "Stol", "soni": "1", "bolim": "Ombor"},
    ])
    with CaptureQueriesContext(connection) as sorovlar:
        assert bajar(imp, kim)["yozildi"] == 2
    qulf = [
        q["sql"] for q in sorovlar.captured_queries
        if "FOR UPDATE" in q["sql"] and 'FROM "vositalar_taqsimot"' in q["sql"]
    ]
    assert len(qulf) == 1
    assert 'ORDER BY "vositalar_taqsimot"."id" ASC' in qulf[0]


def test_reviziya_qulfi_tekshiruvdan_oldin(filial, kim, av_yarat, imp_yarat):
    """Ochiq reviziya tekshiruvi `reviziya_och` bilan bir xil qulf (7310003) ostida — poyga bo'lmaydi."""
    from django.db import connection
    from django.test.utils import CaptureQueriesContext

    av_yarat(filial, "INV-1", "Stol", "1")
    imp = imp_yarat(filial, [{"inv": "INV-1", "nomi": "Stol", "soni": "1", "bolim": "Ofis"}])
    with CaptureQueriesContext(connection) as sorovlar:
        bajar(imp, kim)
    sqllar = [q["sql"] for q in sorovlar.captured_queries]
    qulf = next(i for i, s in enumerate(sqllar) if "pg_advisory_xact_lock(7310003)" in s)
    sinxron = next(i for i, s in enumerate(sqllar) if "pg_try_advisory_xact_lock(7310001)" in s)
    reviziya = next(i for i, s in enumerate(sqllar) if 'FROM "reviziya_reviziya"' in s)
    assert sinxron < qulf < reviziya


def test_nofaol_ota_ostidagi_nofaol_bolim_yangi_ildiz(filial, kim, av_yarat, imp_yarat):
    ota = Bolim.objects.create(filial=filial, nomi="Bino", faol=False)
    eski = Bolim.objects.create(filial=filial, nomi="Ofis", ota=ota, faol=False)
    av = av_yarat(filial, "INV-1", "Stol", "1")
    natija = bajar(imp_yarat(filial, [{"inv": "INV-1", "nomi": "Stol", "soni": "1", "bolim": "ofis"}]), kim)
    eski.refresh_from_db()
    assert not eski.faol
    t = Taqsimot.objects.get(av=av, filial=filial)
    assert t.bolim != eski and t.bolim.ota is None and t.bolim.faol and t.bolim.nomi == "Ofis"
    assert natija["yozildi"] == 1 and natija["yangi_bolimlar"] == ["Ofis"]


def test_uzun_bolim_nomi_qirqilib_yaratiladi(filial, kim, av_yarat, imp_yarat):
    av = av_yarat(filial, "INV-1", "Stol", "1")
    nom = "Xona " + "b" * 300
    natija = bajar(imp_yarat(filial, [{"inv": "INV-1", "nomi": "Stol", "soni": "1", "bolim": nom}]), kim)
    t = Taqsimot.objects.get(av=av, filial=filial)
    assert t.bolim.nomi == nom[:255] and natija["yozildi"] == 1
    # Qayta import shu bo'limga moslanadi — yangi bo'lim yaratilmaydi
    natija2 = bajar(imp_yarat(filial, [{"inv": "INV-1", "nomi": "Stol", "soni": "1", "bolim": nom}]), kim)
    assert natija2["ozgarmadi"] == 1 and Bolim.objects.count() == 1


def test_bolim_yaratish_xatosi_nom_bilan(filial, kim, av_yarat, imp_yarat, monkeypatch):
    from vositalar.amallar import AmalXato

    def xato(*a, **k):
        raise AmalXato("Ota bo'lim faol emas.")

    monkeypatch.setattr("importlar.yozish.bolim_saqla", xato)
    av_yarat(filial, "INV-1", "Stol", "1")
    imp = imp_yarat(filial, [{"inv": "INV-1", "nomi": "Stol", "soni": "1", "bolim": "ofis"}])
    with pytest.raises(ImportXato) as e:
        bajar(imp, kim)
    assert str(e.value) == "Bo'lim «Ofis»: Ota bo'lim faol emas."
    imp.refresh_from_db()
    assert imp.holat == ExcelImport.Holat.QORALAMA


def test_bolim_faollashtirish_xatosi_nom_bilan(filial, kim, av_yarat, imp_yarat, monkeypatch):
    from vositalar.amallar import AmalXato

    def xato(*a, **k):
        raise AmalXato("Avval ota bo'limni faollashtiring.")

    monkeypatch.setattr("importlar.yozish.bolim_faollashtir", xato)
    Bolim.objects.create(filial=filial, nomi="Ofis", faol=False)
    av_yarat(filial, "INV-1", "Stol", "1")
    imp = imp_yarat(filial, [{"inv": "INV-1", "nomi": "Stol", "soni": "1", "bolim": "ofis"}])
    with pytest.raises(ImportXato, match="^Bo'lim «Ofis»: Avval ota bo'limni faollashtiring.$"):
        bajar(imp, kim)


def test_soni_oqilmadi_otkaziladi(filial, kim, av_yarat, imp_yarat):
    av = av_yarat(filial, "INV-1", "Stol", "1")
    natija = bajar(imp_yarat(filial, [
        {"inv": "INV-1", "nomi": "Stol", "soni_xato": "bir", "bolim": "ofis"},
    ]), kim)
    assert natija["yozildi"] == 0 and natija["soni_mos_emas"] == 1
    assert natija["otkazildi"] == [[5, "INV-1", "Stol", "Soni o'qilmadi: bir"]]
    assert Taqsimot.objects.get(av=av, filial=filial).bolim is None
