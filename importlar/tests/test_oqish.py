from decimal import Decimal

import pytest

from importlar.oqish import ExcelQator, OqishXato, oqi
from importlar.tests.yordam import SARLAVHALAR, xlsx_yasa


def _q(inv, nomi, soni=1, bolim="Ofis", javobgar="Arslonov Sardorjon", holat="Soz holatda", izoh=None):
    return [1, inv, nomi, "dona", soni, None, None, bolim, javobgar, "Mudir", holat, izoh]


def test_oddiy_fayl():
    f = xlsx_yasa([_q("INV_100836", "Telefon"), _q("INV_100837", "Stol", 2, izoh="eski")])
    assert oqi(f) == [
        ExcelQator(qator_no=5, inv="INV_100836", nomi="Telefon", soni=Decimal("1"), bolim="Ofis",
                   javobgar="Arslonov Sardorjon", holat="Soz holatda", izoh=""),
        ExcelQator(qator_no=6, inv="INV_100837", nomi="Stol", soni=Decimal("2"), bolim="Ofis",
                   javobgar="Arslonov Sardorjon", holat="Soz holatda", izoh="eski"),
    ]


def test_ortiqcha_ustunlar():
    qatorlar = [_q("INV_1", "Telefon"), _q("INV_2", "Stol")]
    assert oqi(xlsx_yasa(qatorlar, ortiqcha_ustun=True)) == oqi(xlsx_yasa(qatorlar))


def test_sarlavha_boshqa_qatorda():
    r = oqi(xlsx_yasa([_q("INV_1", "Telefon")], sarlavha_qatori=2))
    assert r[0].qator_no == 3 and r[0].inv == "INV_1"


def test_bosh_qatorlar_tashlanadi():
    f = xlsx_yasa([_q(None, None), _q(None, "Nomli"), _q("INV_1", "Telefon")])
    r = oqi(f)
    assert [(x.qator_no, x.inv, x.nomi) for x in r] == [(6, "", "Nomli"), (7, "INV_1", "Telefon")]


def test_soni_kasr_va_bosh():
    f = xlsx_yasa([
        _q("  INV_1 ", " Telefon  ", 0.5, javobgar="  Ali  "),
        _q("INV_2", "Stol", None),
        _q("INV_3", "Kreslo", 1.0),
        _q("INV_4", "Lampa", "ikkita"),
    ])
    r = oqi(f)
    assert r[0].soni == Decimal("0.5")
    assert (r[0].inv, r[0].nomi, r[0].javobgar) == ("INV_1", "Telefon", "Ali")
    assert r[1].soni is None
    assert r[2].soni == Decimal("1")
    assert r[3].soni is None


def test_varaq_yoq():
    with pytest.raises(OqishXato, match="Asosiy reyestr"):
        oqi(xlsx_yasa([_q("INV_1", "Telefon")], varaq="Boshqa nom"))


def test_ustun_yoq():
    from io import BytesIO
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Asosiy reyestr"
    for j, m in enumerate(["T/r", "Nomi"], 1):
        ws.cell(4, j, m)
    buf = BytesIO()
    wb.save(buf)
    with pytest.raises(OqishXato):
        oqi(buf.getvalue())


def test_buzuq_fayl():
    with pytest.raises(OqishXato, match="Excel fayl o'qilmadi"):
        oqi(b"abc")


def test_fayl_obyekt():
    from io import BytesIO
    assert len(oqi(BytesIO(xlsx_yasa([_q("INV_1", "Telefon")])))) == 1


def test_json_qaytadi():
    for q in oqi(xlsx_yasa([_q("INV_1", "Telefon", 0.5), _q("INV_2", "Stol", None)])):
        assert ExcelQator.jsondan(q.json()) == q
