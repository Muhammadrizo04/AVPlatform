import uuid
from decimal import Decimal

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from importlar.models import ExcelImport
from jurnal.models import Jurnal
from mol.models import MolAkt
from onec.models import AV, AVQoldiq, Xodim
from onec.xodim_kochirish import kochir, mosliklar
from reviziya.models import Reviziya, ReviziyaKutilgan, XodimLavozimi
from vositalar.models import Holat, Taqsimot, TaqsimotHarakat


@pytest.fixture
def filial(filial_yarat):
    return filial_yarat("05", "05.Yuksak")


def xodim(ism, filial, eski=False):
    """eski=True — «Корхона ходимлари» dan qolgan (1C'da endi yo'q) yozuv."""
    return Xodim.objects.create(ref_1c=uuid.uuid4(), ism=ism, filial=filial, onec_da_yoq=eski)


def av(filial, *qatorlar):
    """qatorlar: (mol, soni) — bo'limsiz, ishlatilmoqda."""
    a = AV.objects.create(ref_1c=uuid.uuid4(), kod=str(uuid.uuid4())[:8], nomi="Stol", inv_raqam="INV_1")
    AVQoldiq.objects.create(av=a, filial=filial, soni=sum(Decimal(s) for _m, s in qatorlar), summa=Decimal(100))
    for mol, soni in qatorlar:
        Taqsimot.objects.create(av=a, filial=filial, mol=mol, holat=Holat.ISHLATILMOQDA, soni=Decimal(soni))
    return a


def test_aniq_moslik_taqsimotni_kochiradi(filial):
    eski = xodim("Arslonov Sardorbek", filial, eski=True)
    yangi = xodim("Arslonov Sardorbek(Menejer)", filial)
    a = av(filial, (eski, "2"))
    [m] = mosliklar()
    assert (m.eski, m.yangi, m.ishonch, m.bog_soni) == (eski, yangi, "aniq", 1)
    natija = kochir([m])
    assert natija["taqsimot"] == 1
    assert list(Taqsimot.objects.filter(av=a).values_list("mol_id", "soni")) == [(yangi.pk, Decimal("2"))]
    assert not TaqsimotHarakat.objects.exists()  # bir odam — harakat emas
    j = Jurnal.objects.get()
    assert j.obyekt_id == str(eski.pk) and "Arslonov Sardorbek(Menejer)" in j.yangi


def test_bog_lanishsiz_va_faol_xodimlar_royxatda_yoq(filial):
    xodim("Bo'sh Eski", filial, eski=True)
    faol = xodim("Faol Odam", filial)
    av(filial, (faol, "1"))
    assert mosliklar() == []


def test_shu_filial_afzal_va_topilmadi(filial, filial_yarat):
    boshqa = filial_yarat("06", "06.Florr")
    e1 = xodim("Valiyev Ali", filial, eski=True)
    xodim("Valiyev Ali", boshqa)
    shu = xodim("Valiyev Ali", filial)
    e2 = xodim("Noma'lum Kishi", filial, eski=True)
    av(filial, (e1, "1"), (e2, "1"))
    natija = {m.eski.pk: m for m in mosliklar()}
    assert natija[e1.pk].yangi == shu and natija[e1.pk].ishonch == "aniq"
    assert natija[e2.pk].yangi is None and natija[e2.pk].ishonch == "topilmadi"


def test_taxminiy_faqat_bayroq_bilan(filial):
    eski = xodim("Komilov Johongirjon", filial, eski=True)
    yangi = xodim("Komilov Jahongir", filial)
    a = av(filial, (eski, "1"))
    [m] = mosliklar()
    assert m.ishonch == "taxminiy"
    assert kochir([m])["xodim"] == 0
    assert Taqsimot.objects.get(av=a).mol == eski
    kochir([m], taxminiy=True)
    assert Taqsimot.objects.get(av=a).mol == yangi


def test_qolda_juft(filial):
    eski = xodim("Jaxongir", filial, eski=True)
    yangi = xodim("Tursunov Bobur", filial)
    a = av(filial, (eski, "1"))
    [m] = mosliklar({eski.pk: yangi.pk})
    assert m.ishonch == "qolda"
    kochir([m])
    assert Taqsimot.objects.get(av=a).mol == yangi


def test_bir_xil_kalit_birlashadi(filial):
    # Ikki eski yozuv (dublikat) bitta yangi odamga tushadi va yangi odamda allaqachon qator bor
    e1 = xodim("Aliyev Vali", filial, eski=True)
    e2 = xodim("Aliyev  Vali", filial, eski=True)
    yangi = xodim("Aliyev Vali", filial)
    a = av(filial, (e1, "1"), (e2, "2"), (yangi, "3"))
    natija = kochir(mosliklar())
    assert natija["birlashdi"] == 2
    assert list(Taqsimot.objects.filter(av=a).values_list("mol_id", "soni")) == [(yangi.pk, Decimal("6"))]
    assert AVQoldiq.objects.get(av=a).soni == Decimal("6")


def test_qoralama_akt_reviziya_import_lavozim(filial, foydalanuvchi):
    eski = xodim("Aliyev Vali", filial, eski=True)
    yangi = xodim("Aliyev Vali", filial)
    boshqa = xodim("Karimov Ali", filial)
    user = foydalanuvchi("admin")
    qoralama = MolAkt.objects.create(raqam=1, topshiruvchi=eski, qabul_qiluvchi=boshqa, tuzdi=user)
    tasdiq = MolAkt.objects.create(raqam=2, topshiruvchi=boshqa, qabul_qiluvchi=eski, tuzdi=user,
                                   holat=MolAkt.Holat.TASDIQLANGAN)
    a = av(filial, (boshqa, "1"))
    rv = Reviziya.objects.create(raqam=1, filial=filial, ochdi=user,
                                 komissiya=[{"xodim_id": eski.pk, "ism": "Aliyev Vali", "lavozim": "", "rol": "azo"}])
    ReviziyaKutilgan.objects.create(reviziya=rv, av=a, mol=eski, holat=Holat.ISHLATILMOQDA, soni=1, taqsimot_id=0)
    imp = ExcelImport.objects.create(filial=filial, fayl_nomi="a.xlsx", kim=user,
                                     javobgarlar={"Aliyev": {"xodim": eski.pk, "ishonch": "tanlandi"}})
    XodimLavozimi.objects.create(xodim=eski, lavozim="Omborchi")

    [m] = mosliklar()
    assert m.bog_soni == 5
    natija = kochir([m])
    assert (natija["akt"], natija["reviziya"], natija["import"], natija["lavozim"]) == (1, 1, 1, 1)
    qoralama.refresh_from_db(); tasdiq.refresh_from_db(); rv.refresh_from_db(); imp.refresh_from_db()
    assert qoralama.topshiruvchi == yangi
    assert tasdiq.qabul_qiluvchi == eski  # tarix o'zgarmaydi
    assert rv.komissiya[0]["xodim_id"] == yangi.pk
    assert ReviziyaKutilgan.objects.get().mol == yangi
    assert imp.javobgarlar["Aliyev"]["xodim"] == yangi.pk
    assert XodimLavozimi.objects.get(xodim=yangi).lavozim == "Omborchi"


def test_buyruq_hisobot_va_yozish(filial, capsys):
    eski = xodim("Aliyev Vali", filial, eski=True)
    yangi = xodim("Aliyev Vali", filial)
    a = av(filial, (eski, "1"))
    call_command("xodim_kochir")
    chiqish = capsys.readouterr().out
    assert "== aniq (1)" in chiqish and "Hisobot" in chiqish
    assert Taqsimot.objects.get(av=a).mol == eski
    call_command("xodim_kochir", "--yoz")
    assert Taqsimot.objects.get(av=a).mol == yangi
    with pytest.raises(CommandError):
        call_command("xodim_kochir", "--juft", "1-2")


def test_1c_da_ketgan_bolsa_ham_yangi_yozuvga(filial):
    # «Клиентлар» da o'chirish belgisi bor — baribir o'sha odamning yangi yozuviga (panelda «ketgan» bo'lib chiqadi)
    eski = xodim("Akbarov Burxonjon (kassir)", filial, eski=True)
    yangi = Xodim.objects.create(ref_1c=uuid.uuid4(), ism="Akbarov Burxonjon (Prixod)", filial=filial, ochirilgan=True)
    av(filial, (eski, "1"))
    [m] = mosliklar()
    assert (m.yangi, m.ishonch) == (yangi, "aniq")


def test_harfsiz_parcha_ismga_xalaqit_bermaydi(filial):
    eski = xodim("Meliqo'ziyev Ibroximjon (savdo agenti)", filial, eski=True)
    yangi = xodim("Meliqo'ziyev Ibroximjon (savdo agenti)¶", filial)
    av(filial, (eski, "1"))
    [m] = mosliklar()
    assert (m.yangi, m.ishonch) == (yangi, "aniq")
