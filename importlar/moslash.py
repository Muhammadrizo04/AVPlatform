"""Excel qatorlarini tanlangan filial AV'lari, bo'limlari va xodimlari bilan moslash. Bazaga yozmaydi."""
import re
from collections import defaultdict
from dataclasses import dataclass, field
from decimal import Decimal
from difflib import SequenceMatcher

from django.db.models import Sum

from onec.models import AV, AVQoldiq, Xodim
from vositalar.models import Bolim, Holat, Taqsimot

from .oqish import ExcelQator

APOSTROF = str.maketrans({c: "'" for c in "‘’ʻʼ`´"})
NOM_CHEGARA, NOM_FARQ = 0.6, 0.1  # takror inv: nom o'xshashligi
ISM_CHEGARA = 0.85  # xodim ismi o'xshashligi
BOLIM_NOMI_UZUNLIGI = 255  # Bolim.nomi max_length
ODDIY_HOLATLAR = {Holat.ISHLATILMOQDA.value, Holat.NOSOZ.value}  # Excel faqat shularni beradi

INV_YOQ = "Inv. raqam yo'q"
FILIALDA_YOQ = "Bu filialda inv. raqam yo'q"
TAKROR_ANIQLANMADI = "Takror inv — nomi bo'yicha aniqlanmadi"


def norm(matn: str) -> str:
    """Bo'shliqlar bitta, apostroflar `'`, kichik harf."""
    return " ".join((matn or "").translate(APOSTROF).split()).casefold()


def holat_aniqla(matn: str) -> tuple[str, bool]:
    """Excel «Holati» -> (Holat qiymati, ogohlantirish kerakmi)."""
    t = norm(matn).replace("x", "h")
    if "nosoz" in t:
        return Holat.NOSOZ.value, False
    if not t or "soz" in t:
        return Holat.ISHLATILMOQDA.value, False
    return Holat.ISHLATILMOQDA.value, True


# --- Javobgar (МОЛ) ---

def _ism_sozlari(ism: str) -> list[str]:
    """Qavs ichi, raqamlar, `+`, `-` olib tashlanadi; normallashtirilgan so'zlar (tartib saqlanadi)."""
    toza = re.sub(r"\([^)]*\)", " ", ism or "")
    toza = re.sub(r"[\d+\-]", " ", toza)
    return norm(toza).split()


def _nomzodlar() -> list[tuple[int, int | None, frozenset, str]]:
    """Ketmagan xodimlar: (pk, filial_id, so'zlar to'plami, saralangan so'zlar matni)."""
    natija = []
    qs = Xodim.objects.filter(ishdan_bushagan=False, neaktiv=False, ochirilgan=False, onec_da_yoq=False)
    for pk, ism, filial_id in qs.values_list("pk", "ism", "filial_id").order_by("pk"):
        sozlar = _ism_sozlari(ism)
        if sozlar:
            natija.append((pk, filial_id, frozenset(sozlar), " ".join(sorted(sozlar))))
    return natija


def _prefiks_mos(a: list[str], b: frozenset) -> bool:
    """Familiya teng va ism prefiksi mos (`Sardor` ~ `Sardorjon`), Excel tartibi har ikki yo'nalishda."""
    if len(a) < 2:
        return False
    for fam, ism in ((a[0], a[1]), (a[1], a[0])):
        if fam in b and any(
            w != fam and min(len(w), len(ism)) >= 3 and (w.startswith(ism) or ism.startswith(w)) for w in b
        ):
            return True
    return False


def _taklif(ism: str, filial_id, nomzodlar) -> tuple[int | None, str]:
    sozlar = _ism_sozlari(ism)
    if not sozlar:
        return None, "topilmadi"
    toplam = frozenset(sozlar)

    aniq = [n for n in nomzodlar if n[2] == toplam]
    shu_filial = [n for n in aniq if n[1] == filial_id]
    aniq = shu_filial or aniq
    if len(aniq) == 1:
        return aniq[0][0], "aniq"
    if aniq:
        return None, "topilmadi"  # bir xil ismli bir necha xodim

    matn = " ".join(sorted(sozlar))
    baholar = []
    for pk, x_filial, x_sozlar, x_matn in nomzodlar:
        baho = 1.0 if _prefiks_mos(sozlar, x_sozlar) else SequenceMatcher(None, matn, x_matn).ratio()
        if baho >= ISM_CHEGARA:
            baholar.append(((baho, x_filial == filial_id), pk))
    baholar.sort(reverse=True)
    if baholar and (len(baholar) == 1 or baholar[0][0] > baholar[1][0]):
        return baholar[0][1], "taxminiy"
    return None, "topilmadi"


def xodim_taklif(ism: str, filial) -> tuple[int | None, str]:
    """Excel javobgar ismiga xodim taklifi: (xodim_id, "aniq"|"taxminiy"|"topilmadi")."""
    return _taklif(ism, filial.pk, _nomzodlar())


def javobgarlar_taklifi(qatorlar: list[ExcelQator], filial) -> dict:
    """Har unikal bo'sh bo'lmagan Excel ismiga taklif — `ExcelImport.javobgarlar` shaklida."""
    ismlar = list(dict.fromkeys(q.javobgar for q in qatorlar if q.javobgar.strip()))
    if not ismlar:
        return {}
    nomzodlar = _nomzodlar()
    natija = {}
    for ism in ismlar:
        xodim, ishonch = _taklif(ism, filial.pk, nomzodlar)
        natija[ism] = {"xodim": xodim, "ishonch": ishonch}
    return natija


# --- AV ---

@dataclass
class AVNatija:
    av_id: int
    inv: str
    nomi_1c: str
    nomi_excel: str
    qoldiq: Decimal
    excel_soni: Decimal | None
    maqsad: dict[tuple[str, int | None, str], Decimal]  # (norm bo'lim nomi yoki "", mol_id, holat) -> soni
    natija: str  # "yoziladi" | "ozgarmaydi" | "soni_mos_emas"
    qator_nolar: list[int] = field(default_factory=list)
    ogohlantirishlar: list[str] = field(default_factory=list)
    # joriy taqsimot ko'rinishi: (bo'lim nomi yoki "", МОЛ ismi yoki "", holat nomi, soni), pk tartibida
    joriy: list[tuple[str, str, str, Decimal]] = field(default_factory=list)
    mol_holat_ozgaradi: bool = False  # yozish mavjud МОЛ'ni olib tashlaydi yoki maxsus holatni o'zgartiradi


@dataclass
class Korib:
    avlar: list[AVNatija]
    topilmadi: list[tuple[int, str, str, str]]  # (qator_no, inv, nomi, sabab)
    bolimlar: dict[str, int | None]  # norm nom -> mavjud Bolim.pk yoki None (yangi)
    bolim_nomlari: dict[str, str]  # norm nom -> ko'rsatiladigan nom


def _inv(matn: str) -> str:
    return "".join((matn or "").split())


def _son(d: Decimal) -> str:
    s = format(d, "f")
    return s.rstrip("0").rstrip(".") if "." in s else s


def _av_tanla(q: ExcelQator, nomzodlar: list) -> tuple[AV | None, str]:
    """Inv bo'yicha nomzodlardan bittasi; takror bo'lsa nom bo'yicha. (AV, "") yoki (None, sabab)."""
    if not nomzodlar:
        return None, FILIALDA_YOQ
    if len(nomzodlar) == 1:
        return nomzodlar[0], ""
    nom = norm(q.nomi)
    teng = [av for av in nomzodlar if norm(av.nomi) == nom]
    if len(teng) == 1:
        return teng[0], ""
    if not teng:
        baholar = sorted(
            ((SequenceMatcher(None, nom, norm(av.nomi)).ratio(), av) for av in nomzodlar),
            key=lambda x: x[0], reverse=True,
        )
        if baholar[0][0] >= NOM_CHEGARA and baholar[0][0] - baholar[1][0] >= NOM_FARQ:
            return baholar[0][1], ""
    return None, TAKROR_ANIQLANMADI


def _bolim_korinish(matn: str) -> str:
    """Excel bo'lim nomi: bo'shliqlar bitta, `Bolim.nomi` uzunligigacha qirqilgan."""
    return " ".join((matn or "").split())[:BOLIM_NOMI_UZUNLIGI].rstrip()


def _bolim_kalit(matn: str) -> str:
    return norm(_bolim_korinish(matn))


def _excel_soni(qatorlar: list[ExcelQator], qoldiq: Decimal) -> Decimal | None:
    """Qatorlar soni yig'indisi; yagona qatorda bo'sh soni -> butun qoldiq; aks holda bo'sh yoki o'qilmagan
    bo'lsa None."""
    if any(q.soni_xato for q in qatorlar):
        return None
    if len(qatorlar) == 1 and qatorlar[0].soni is None:
        return qoldiq
    if any(q.soni is None for q in qatorlar):
        return None
    return sum((q.soni for q in qatorlar), Decimal(0))


def _holat_nomi(holat: str) -> str:
    try:
        return Holat(holat).label.lower()
    except ValueError:
        return holat


def _xavfli_ozgarishlar(joriy_qatorlar: list, maqsad: dict, mol_ism: dict) -> list[str]:
    """Yozish mavjud МОЛ'dan donalarni olib qo'ysa yoki Excel bera olmaydigan holatni (topilmadi, ta'mirda, ...)
    o'zgartirsa — ogohlantirishlar."""
    joriy_mol, joriy_holat = defaultdict(Decimal), defaultdict(Decimal)
    for _b, m, h, s in joriy_qatorlar:
        if m is not None:
            joriy_mol[m] += s
        if h not in ODDIY_HOLATLAR:
            joriy_holat[h] += s
    maqsad_mol, maqsad_holat = defaultdict(Decimal), defaultdict(Decimal)
    for (_nom, m, h), s in maqsad.items():
        maqsad_mol[m] += s
        maqsad_holat[h] += s
    natija = []
    for m, s in joriy_mol.items():
        if maqsad_mol[m] < s:
            natija.append(f"Joriy javobgar olib tashlanadi: {mol_ism.get(m, '?')} ({_son(s - maqsad_mol[m])})")
    for h, s in joriy_holat.items():
        if maqsad_holat[h] < s:
            natija.append(f"Joriy holat o'zgaradi: {_holat_nomi(h)} ({_son(s - maqsad_holat[h])})")
    return natija


def tahlil(imp) -> Korib:
    """`ExcelImport` qoralamasini filial ma'lumotlari bilan moslaydi (bazaga yozmaydi)."""
    filial = imp.filial
    qatorlar = [ExcelQator.jsondan(d) for d in imp.qatorlar]

    # Filialdagi bo'limlar: norm nom -> pk (avval faol, keyin eng kichik pk). Nofaol bo'lim faqat barcha
    # ota-bobolari faol bo'lsa moslanadi (yozishda faollashtiriladi); aks holda bu nom yangi ildiz bo'lim bo'ladi.
    bolimlar_db = list(Bolim.objects.filter(filial=filial).order_by("-faol", "pk").values_list(
        "pk", "nomi", "faol", "ota_id"
    ))
    bolim_ota = {pk: (ota_id, faol) for pk, _nomi, faol, ota_id in bolimlar_db}

    def otalar_faol(pk) -> bool:
        korilgan = {pk}
        ota_id = bolim_ota[pk][0]
        while ota_id is not None and ota_id not in korilgan:
            korilgan.add(ota_id)
            ota_id, faol = bolim_ota.get(ota_id, (None, False))
            if not faol:
                return False
        return True

    bolim_nomi, bolim_asl, bolim_pk = {}, {}, {}
    for pk, nomi, faol, _ota_id in bolimlar_db:
        bolim_nomi[pk] = norm(nomi)
        bolim_asl[pk] = nomi
        if faol or otalar_faol(pk):
            bolim_pk.setdefault(norm(nomi), pk)

    # Filialda qoldig'i bor AV'lar, inv bo'yicha
    qoldiq = {
        r["av_id"]: r["s"]
        for r in AVQoldiq.objects.filter(filial=filial).values("av_id").annotate(s=Sum("soni")).filter(s__gt=0)
    }
    inv_boyicha = defaultdict(list)
    for av in AV.objects.filter(pk__in=list(qoldiq)).only("pk", "nomi", "inv_raqam").order_by("pk"):
        inv_boyicha[_inv(av.inv_raqam)].append(av)

    topilmadi, guruh, avlar_map = [], defaultdict(list), {}
    for q in qatorlar:
        inv = _inv(q.inv)
        if not inv:
            topilmadi.append((q.qator_no, q.inv, q.nomi, INV_YOQ))
            continue
        av, sabab = _av_tanla(q, inv_boyicha.get(inv, []))
        if av is None:
            topilmadi.append((q.qator_no, q.inv, q.nomi, sabab))
            continue
        guruh[av.pk].append(q)
        avlar_map[av.pk] = av

    # Javobgarlar: foydalanuvchi tanlovi/saqlangan taklif, bo'lmasa avtomatik taklif
    nomzodlar = None
    mol = {}
    for ism in {q.javobgar for qs in guruh.values() for q in qs if q.javobgar.strip()}:
        if ism in imp.javobgarlar:
            mol[ism] = imp.javobgarlar[ism].get("xodim")
        else:
            if nomzodlar is None:
                nomzodlar = _nomzodlar()
            mol[ism] = _taklif(ism, filial.pk, nomzodlar)[0]

    # Joriy taqsimot: bo'lim kaliti — norm nom, agar shu nom aynan shu bo'limga moslansa; aks holda "#pk"
    joriy = defaultdict(lambda: defaultdict(Decimal))
    joriy_qatorlar = defaultdict(list)  # av_id -> [(bolim_id, mol_id, holat, soni)] pk tartibida
    for av_id, bolim_id, mol_id, holat, soni in Taqsimot.objects.filter(
        filial=filial, av_id__in=list(guruh)
    ).order_by("pk").values_list("av_id", "bolim_id", "mol_id", "holat", "soni"):
        joriy_qatorlar[av_id].append((bolim_id, mol_id, holat, soni))
        if bolim_id is None:
            kalit = ""
        elif bolim_pk.get(bolim_nomi.get(bolim_id)) == bolim_id:
            kalit = bolim_nomi[bolim_id]
        else:
            kalit = f"#{bolim_id}"
        joriy[av_id][(kalit, mol_id, holat)] += soni
    joriy_mol_ism = {
        pk: (ism or "").strip()
        for pk, ism in Xodim.objects.filter(
            pk__in={m for qs in joriy_qatorlar.values() for _b, m, _h, _s in qs if m is not None}
        ).values_list("pk", "ism")
    }

    avlar, bolimlar, bolim_nomlari = [], {}, {}
    for av_id, qs in sorted(guruh.items(), key=lambda x: x[1][0].qator_no):
        av, jami = avlar_map[av_id], qoldiq[av_id]
        ogoh = []
        maqsad = defaultdict(Decimal)
        excel_soni = _excel_soni(qs, jami)
        for q in qs:
            holat, nomalum = holat_aniqla(q.holat)
            if nomalum:
                ogoh.append(f"Noma'lum holat: «{q.holat}», ishlatilmoqda deb olindi")
            soni = jami if q.soni is None and not q.soni_xato and len(qs) == 1 else q.soni
            if soni:
                maqsad[(_bolim_kalit(q.bolim), mol.get(q.javobgar), holat)] += soni

        xato_matnlar = [q.soni_xato for q in qs if q.soni_xato]
        if xato_matnlar:
            natija = "soni_mos_emas"
            ogoh.append("Soni o'qilmadi: " + ", ".join(xato_matnlar))
        elif excel_soni is None:
            natija = "soni_mos_emas"
            ogoh.append("Soni ko'rsatilmagan")
        elif excel_soni != jami or any(q.soni is not None and q.soni < 0 for q in qs):
            natija = "soni_mos_emas"
            ogoh.append(f"Soni mos emas: Excel {_son(excel_soni)}, 1C {_son(jami)}")
        elif dict(maqsad) == dict(joriy.get(av_id, {})):
            natija = "ozgarmaydi"
        else:
            natija = "yoziladi"

        if natija != "soni_mos_emas":
            for q in qs:
                nom = _bolim_kalit(q.bolim)
                if nom and nom not in bolimlar:
                    bolimlar[nom] = bolim_pk.get(nom)
                    korinish = _bolim_korinish(q.bolim)
                    bolim_nomlari[nom] = korinish[:1].upper() + korinish[1:]

        joriy_korinish = [
            (bolim_asl.get(b, "") if b is not None else "", joriy_mol_ism.get(m, "") if m is not None else "",
             _holat_nomi(h), s)
            for b, m, h, s in joriy_qatorlar[av_id]
        ]
        xavf = _xavfli_ozgarishlar(joriy_qatorlar[av_id], maqsad, joriy_mol_ism) if natija == "yoziladi" else []
        ogoh.extend(xavf)

        avlar.append(AVNatija(
            av_id=av_id, inv=av.inv_raqam, nomi_1c=av.nomi, nomi_excel=qs[0].nomi, qoldiq=jami,
            excel_soni=excel_soni, maqsad=dict(maqsad), natija=natija,
            qator_nolar=[q.qator_no for q in qs], ogohlantirishlar=ogoh,
            joriy=joriy_korinish, mol_holat_ozgaradi=bool(xavf),
        ))

    return Korib(avlar=avlar, topilmadi=topilmadi, bolimlar=bolimlar, bolim_nomlari=bolim_nomlari)
