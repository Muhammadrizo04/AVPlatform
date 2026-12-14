"""Xodim manbasi almashganda (1C «Корхона ходимлари» -> «Клиентлар», КонтрагентТури = Ходим) bog'lanishlarni ko'chirish.

Sinxron xodimni `ref_1c` bo'yicha taniydi: manba almashgach eski yozuvlar `onec_da_yoq=True` bo'ladi, yangilari
yaratiladi. Bu modul eski yozuvga bog'langan **amaldagi** narsalarni ism bo'yicha topilgan yangi yozuvga o'tkazadi:
taqsimotdagi javobgar, qoralama topshirish aktlari, ochiq reviziyalar (kutilgan holat va komissiya), qoralama Excel
importlardagi tanlovlar, komissiya lavozimi. Tarix (tasdiqlangan aktlar, `TaqsimotHarakat`, yopilgan reviziyalar)
o'zgarmaydi — u o'sha paytdagi yozuvni ko'rsatib qoladi.

Moslash `importlar.moslash` qoidasi bilan (so'zlar to'plami, qavs ichi hisobga olinmaydi, avval shu filial; ketmagan
xodimlar orasida topilmasa — 1C'da neaktiv/o'chirilganlar orasida ham, ular panelda «Ketgan xodimda» bo'lib chiqadi):
«aniq» — o'zi qo'llanadi, «taxminiy» — faqat `taxminiy=True` bilan, qo'lda juftlar (`qolda`) — har doim.
"""
from collections import defaultdict
from dataclasses import dataclass

from django.db import connection, transaction
from django.db.models import Q

from importlar.models import ExcelImport
from importlar.moslash import _nomzodlar, _taklif
from jurnal.models import Jurnal
from mol.models import MolAkt
from reviziya.models import Reviziya, ReviziyaKutilgan, XodimLavozimi
from reviziya.servis import RV_RAQAM_QULFI
from vositalar.models import Taqsimot

from .models import Xodim

SINXRON_QULFI = 7310001
KIM_NOMI = "Xodim ko'chirish"


class KochirishXato(Exception):
    pass


@dataclass
class Moslik:
    eski: Xodim
    yangi: Xodim | None
    ishonch: str  # aniq | taxminiy | qolda | topilmadi
    bog_soni: int  # ko'chiriladigan bog'lanishlar soni


def _bog_lanishlar() -> dict[int, int]:
    """Eski (1C'da yo'q) xodim pk -> amaldagi bog'lanishlar soni."""
    son = defaultdict(int)
    for mol_id in Taqsimot.objects.filter(mol__onec_da_yoq=True).values_list("mol_id", flat=True):
        son[mol_id] += 1
    for t, q in MolAkt.objects.filter(holat=MolAkt.Holat.QORALAMA).values_list("topshiruvchi_id", "qabul_qiluvchi_id"):
        for pk in (t, q):
            if pk:
                son[pk] += 1
    ochiq = Reviziya.objects.filter(holat=Reviziya.Holat.OCHIQ)
    for mol_id in ReviziyaKutilgan.objects.filter(reviziya__in=ochiq, mol__isnull=False).values_list("mol_id", flat=True):
        son[mol_id] += 1
    for komissiya in ochiq.values_list("komissiya", flat=True):
        for a in komissiya or []:
            if a.get("xodim_id"):
                son[a["xodim_id"]] += 1
    for javobgarlar in ExcelImport.objects.filter(holat=ExcelImport.Holat.QORALAMA).values_list("javobgarlar", flat=True):
        for v in (javobgarlar or {}).values():
            if v.get("xodim"):
                son[v["xodim"]] += 1
    for pk in XodimLavozimi.objects.values_list("xodim_id", flat=True):
        son[pk] += 1
    eskilar = set(Xodim.objects.filter(pk__in=list(son), onec_da_yoq=True).values_list("pk", flat=True))
    return {pk: n for pk, n in son.items() if pk in eskilar}


def mosliklar(qolda: dict[int, int] | None = None) -> list[Moslik]:
    """Bog'lanishi bor har eski xodimga yangi xodim taklifi (bazaga yozmaydi)."""
    qolda = qolda or {}
    bog = _bog_lanishlar()
    for eski_pk in qolda:
        bog.setdefault(eski_pk, 0)
    eskilar = Xodim.objects.filter(pk__in=list(bog)).select_related("filial").order_by("ism", "pk")
    yangilar = {x.pk: x for x in Xodim.objects.filter(pk__in=list(qolda.values()))}
    nomzodlar, hammasi = _nomzodlar(), None
    natija = []
    for eski in eskilar:
        if eski.pk in qolda:
            yangi = yangilar.get(qolda[eski.pk])
            if yangi is None or yangi.onec_da_yoq:
                raise KochirishXato(f"#{qolda[eski.pk]} — 1C'dagi amaldagi xodim emas")
            natija.append(Moslik(eski, yangi, "qolda", bog[eski.pk]))
            continue
        pk, ishonch = _taklif(eski.ism, eski.filial_id, nomzodlar)
        if pk is None:  # 1C'da ketgan (neaktiv / o'chirilgan) bo'lsa ham — o'sha odamning yangi yozuvi
            if hammasi is None:
                hammasi = _nomzodlar(ketganlar=True)
            pk, ishonch = _taklif(eski.ism, eski.filial_id, hammasi)
        yangi = Xodim.objects.select_related("filial").get(pk=pk) if pk else None
        natija.append(Moslik(eski, yangi, ishonch if yangi else "topilmadi", bog[eski.pk]))
    return natija


def kochir(mosliklar_: list[Moslik], taxminiy: bool = False) -> dict:
    """Qo'llanadigan mosliklar bo'yicha bog'lanishlarni bitta tranzaksiyada ko'chiradi. Natija — sanoqlar."""
    juft = {
        m.eski.pk: m.yangi.pk for m in mosliklar_
        if m.yangi is not None and (m.ishonch in ("aniq", "qolda") or (taxminiy and m.ishonch == "taxminiy"))
    }
    natija = {"xodim": len(juft), "taqsimot": 0, "birlashdi": 0, "akt": 0, "reviziya": 0, "import": 0, "lavozim": 0}
    if not juft:
        return natija
    with transaction.atomic():
        with connection.cursor() as kursor:
            kursor.execute("SELECT pg_try_advisory_xact_lock(%s)", [SINXRON_QULFI])
            if not kursor.fetchone()[0]:
                raise KochirishXato("1C sinxron ishlayapti, birozdan keyin qayta urinib ko'ring.")
            kursor.execute("SELECT pg_advisory_xact_lock(%s)", [RV_RAQAM_QULFI])
        _taqsimot(juft, natija)
        _aktlar(juft, natija)
        _reviziyalar(juft, natija)
        _importlar(juft, natija)
        _lavozimlar(juft, natija)
        ismlar = dict(Xodim.objects.filter(pk__in=list(juft) + list(juft.values())).values_list("pk", "ism"))
        Jurnal.objects.bulk_create([
            Jurnal(kim_nomi=KIM_NOMI, obyekt_turi="onec.xodim", obyekt_id=str(e), maydon="ko'chirildi",
                   eski=f"{ismlar[e]} (#{e})", yangi=f"{ismlar[y]} (#{y})")
            for e, y in juft.items()
        ])
    return natija


def _taqsimot(juft, natija):
    # Bir AV/filial'ning hamma qatorlari pk tartibida qulflanadi; bir xil kalitga tushganlar birlashadi
    qatorlar = list(
        Taqsimot.objects.select_for_update()
        .filter(av_id__in=Taqsimot.objects.filter(mol_id__in=list(juft)).values("av_id"))
        .order_by("pk")
    )
    kalit_qator = {}
    for q in qatorlar:
        if q.mol_id not in juft:
            kalit_qator[(q.av_id, q.filial_id, q.bolim_id, q.mol_id, q.holat)] = q
    for q in qatorlar:
        if q.mol_id not in juft:
            continue
        kalit = (q.av_id, q.filial_id, q.bolim_id, juft[q.mol_id], q.holat)
        bor = kalit_qator.get(kalit)
        if bor is not None:
            bor.soni += q.soni
            bor.save(update_fields=["soni"])
            q.delete()
            natija["birlashdi"] += 1
        else:
            q.mol_id = juft[q.mol_id]
            q.save(update_fields=["mol"])
            kalit_qator[kalit] = q
        natija["taqsimot"] += 1


def _aktlar(juft, natija):
    for akt in MolAkt.objects.select_for_update().filter(
        Q(topshiruvchi_id__in=list(juft)) | Q(qabul_qiluvchi_id__in=list(juft)), holat=MolAkt.Holat.QORALAMA
    ).order_by("pk"):
        akt.topshiruvchi_id = juft.get(akt.topshiruvchi_id, akt.topshiruvchi_id)
        akt.qabul_qiluvchi_id = juft.get(akt.qabul_qiluvchi_id, akt.qabul_qiluvchi_id)
        akt.save(update_fields=["topshiruvchi", "qabul_qiluvchi"])
        natija["akt"] += 1


def _reviziyalar(juft, natija):
    for rv in Reviziya.objects.select_for_update().filter(holat=Reviziya.Holat.OCHIQ).order_by("pk"):
        ozgardi = ReviziyaKutilgan.objects.filter(reviziya=rv, mol_id__in=list(juft)).count()
        for e, y in juft.items():
            ReviziyaKutilgan.objects.filter(reviziya=rv, mol_id=e).update(mol_id=y)
        komissiya = rv.komissiya or []
        for a in komissiya:
            if a.get("xodim_id") in juft:
                a["xodim_id"] = juft[a["xodim_id"]]
                ozgardi += 1
        if ozgardi:
            rv.save(update_fields=["komissiya"])
            natija["reviziya"] += 1


def _importlar(juft, natija):
    for imp in ExcelImport.objects.select_for_update().filter(holat=ExcelImport.Holat.QORALAMA).order_by("pk"):
        ozgardi = False
        for v in (imp.javobgarlar or {}).values():
            if v.get("xodim") in juft:
                v["xodim"] = juft[v["xodim"]]
                ozgardi = True
        if ozgardi:
            imp.save(update_fields=["javobgarlar"])
            natija["import"] += 1


def _lavozimlar(juft, natija):
    bor = set(XodimLavozimi.objects.filter(xodim_id__in=list(juft.values())).values_list("xodim_id", flat=True))
    for lv in XodimLavozimi.objects.filter(xodim_id__in=list(juft)):
        y = juft[lv.xodim_id]
        if y not in bor:
            XodimLavozimi.objects.create(xodim_id=y, lavozim=lv.lavozim)
            bor.add(y)
            natija["lavozim"] += 1
