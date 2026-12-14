"""Excel reyestrni (varaq «Asosiy reyestr») qatorlarga aylantiradi. Bazaga tegmaydi."""
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from io import BytesIO

from openpyxl import load_workbook

VARAQ = "Asosiy reyestr"
# sarlavhaning birinchi 4 harfi (kichik, apostroflarsiz) -> maydon
USTUNLAR = {
    "inve": "inv", "asos": "nomi", "miqd": "soni", "joyl": "bolim",
    "javo": "javobgar", "hola": "holat", "izoh": "izoh",
}
APOSTROFLAR = "'`‘’ʻʼ"


class OqishXato(Exception):
    pass


@dataclass
class ExcelQator:
    qator_no: int
    inv: str
    nomi: str
    soni: Decimal | None
    bolim: str
    javobgar: str
    holat: str
    izoh: str

    def json(self) -> dict:
        d = dict(self.__dict__)
        d["soni"] = None if self.soni is None else str(self.soni)
        return d

    @classmethod
    def jsondan(cls, d: dict) -> "ExcelQator":
        d = dict(d)
        d["soni"] = None if d["soni"] is None else Decimal(d["soni"])
        return cls(**d)


def _kalit(matn) -> str:
    s = "" if matn is None else str(matn).lower()
    return "".join(c for c in s if c not in APOSTROFLAR).strip()


def _matn(v) -> str:
    return "" if v is None else str(v).strip()


def _soni(v) -> Decimal | None:
    if v is None or isinstance(v, bool):
        return None
    try:
        return Decimal(str(v).strip())
    except InvalidOperation:
        return None


def oqi(fayl) -> list[ExcelQator]:
    if isinstance(fayl, (bytes, bytearray)):
        fayl = BytesIO(fayl)
    try:
        wb = load_workbook(fayl, read_only=True, data_only=True)
        try:
            if VARAQ not in wb.sheetnames:
                raise OqishXato(f"«{VARAQ}» varag'i topilmadi")
            qatorlar = list(wb[VARAQ].iter_rows(values_only=True))
        finally:
            wb.close()
    except OqishXato:
        raise
    except Exception as e:
        raise OqishXato("Excel fayl o'qilmadi") from e

    sarlavha_i = None
    for i, q in enumerate(qatorlar[:10]):
        kalitlar = [_kalit(v) for v in q]
        if "t/r" in kalitlar and "inventar raqami" in kalitlar:
            sarlavha_i = i
            break
    if sarlavha_i is None:
        raise OqishXato("Sarlavha qatori (T/r, Inventar raqami) topilmadi")

    ustun = {}
    for j, v in enumerate(qatorlar[sarlavha_i]):
        maydon = USTUNLAR.get(_kalit(v)[:4])
        if maydon and maydon not in ustun:
            ustun[maydon] = j
    if "inv" not in ustun or "nomi" not in ustun:
        raise OqishXato("«Inventar raqami» yoki «Asosiy vosita» ustuni topilmadi")

    def qiymat(q, maydon):
        j = ustun.get(maydon)
        return q[j] if j is not None and j < len(q) else None

    natija = []
    for i in range(sarlavha_i + 1, len(qatorlar)):
        q = qatorlar[i]
        inv, nomi = _matn(qiymat(q, "inv")), _matn(qiymat(q, "nomi"))
        if not inv and not nomi:
            continue
        natija.append(ExcelQator(
            qator_no=i + 1, inv=inv, nomi=nomi, soni=_soni(qiymat(q, "soni")),
            bolim=_matn(qiymat(q, "bolim")), javobgar=_matn(qiymat(q, "javobgar")),
            holat=_matn(qiymat(q, "holat")), izoh=_matn(qiymat(q, "izoh")),
        ))
    return natija
