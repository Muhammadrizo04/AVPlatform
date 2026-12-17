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


def test_json_soni_xato():
    [q] = oqi(xlsx_yasa([_q("INV_1", "Telefon", "bir")]))
    assert q.json()["soni_xato"] == "bir"
    assert ExcelQator.jsondan(q.json()) == q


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
    assert (r[1].soni_xato, r[3].soni_xato) == ("", "ikkita")


def test_varaq_yoq():
    with pytest.raises(OqishXato, match="Asosiy reyestr"):
        oqi(xlsx_yasa([_q("INV_1", "Telefon")], varaq="Boshqa nom"))


def _sarlavha_fayl(sarlavha) -> bytes:
    from io import BytesIO
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = "Asosiy reyestr"
    for j, m in enumerate(sarlavha, 1):
        ws.cell(4, j, m)
    ws.cell(5, 1, 1)
    ws.cell(5, 2, "INV_1")
    ws.cell(5, 3, "Telefon")
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_ustun_yoq():
    """Sarlavha topiladi (T/r + Inventar raqami), lekin «Javobgar» ustuni yo'q — jim bo'shatish emas, xato."""
    sarlavha = [s for s in SARLAVHALAR if not s.startswith("Javobgar")]
    with pytest.raises(OqishXato, match="^Ustun topilmadi: Javobgar shaxs F.I.Sh.$"):
        oqi(_sarlavha_fayl(sarlavha))


def test_bir_necha_ustun_yoq():
    sarlavha = ["T/r", "Inventar raqami", "Asosiy vosita / nomoddiy aktiv nomi", "Miqdori", "Izoh"]
    with pytest.raises(OqishXato) as xato:
        oqi(_sarlavha_fayl(sarlavha))
    assert str(xato.value) == (
        "Ustun topilmadi: Joylashgan bo'lim/xona, Javobgar shaxs F.I.Sh., Holati"
    )


def test_izoh_ustuni_ixtiyoriy():
    sarlavha = [s for s in SARLAVHALAR if s != "Izoh"]
    [q] = oqi(_sarlavha_fayl(sarlavha))
    assert (q.inv, q.izoh) == ("INV_1", "")


def test_notogri_dimension():
    """read_only openpyxl `<dimension>` ga ishonadi; noto'g'ri bo'lsa ham hamma qatorlar o'qiladi."""
    import re
    import zipfile
    from io import BytesIO
    asl = xlsx_yasa([_q(f"INV_{i}", "Telefon") for i in range(1, 6)])
    chiq = BytesIO()
    with zipfile.ZipFile(BytesIO(asl)) as z, zipfile.ZipFile(chiq, "w") as w:
        for nom in z.namelist():
            data = z.read(nom)
            if nom.startswith("xl/worksheets/sheet"):
                matn = data.decode("utf-8")
                if "<dimension" not in matn:
                    matn = matn.replace("<sheetViews>", '<dimension ref="A1:B2"/><sheetViews>', 1)
                matn = re.sub(r'<dimension ref="[^"]*"', '<dimension ref="A1:B2"', matn)
                data = matn.encode("utf-8")
            w.writestr(nom, data)
    r = oqi(chiq.getvalue())
    assert [q.inv for q in r] == [f"INV_{i}" for i in range(1, 6)]
    assert r[0].javobgar == "Arslonov Sardorjon"


def test_soni_oqilmadi_matn_saqlanadi():
    f = xlsx_yasa([
        _q("INV_1", "Telefon", "ikkita"),
        _q("INV_2", "Stol", None),
        _q("INV_3", "Kreslo", 0.1234),
        _q("INV_4", "Lampa", "NaN"),
        _q("INV_5", "Shkaf", "inf"),
        _q("INV_6", "Divan", "-Infinity"),
        _q("INV_7", "Stul", 1.125),
        _q("INV_8", "Parta", "2.5000"),
    ])
    r = oqi(f)
    assert [(q.soni, q.soni_xato) for q in r] == [
        (None, "ikkita"), (None, ""), (None, "0.1234"), (None, "NaN"), (None, "inf"), (None, "-Infinity"),
        (Decimal("1.125"), ""), (Decimal("2.500"), ""),
    ]


def test_jsondan_eski_shakl():
    """soni_xato kaliti yo'q eski qoralamalar ham o'qiladi."""
    q = ExcelQator.jsondan({
        "qator_no": 5, "inv": "INV_1", "nomi": "Telefon", "soni": "1", "bolim": "", "javobgar": "",
        "holat": "", "izoh": "",
    })
    assert q.soni == Decimal("1") and q.soni_xato == ""
    assert ExcelQator.jsondan(q.json()) == q


def test_buzuq_fayl():
    with pytest.raises(OqishXato, match="Excel fayl o'qilmadi"):
        oqi(b"abc")


def test_fayl_obyekt():
    from io import BytesIO
    assert len(oqi(BytesIO(xlsx_yasa([_q("INV_1", "Telefon")])))) == 1


def test_json_qaytadi():
    for q in oqi(xlsx_yasa([_q("INV_1", "Telefon", 0.5), _q("INV_2", "Stol", None)])):
        assert ExcelQator.jsondan(q.json()) == q
