from io import BytesIO

from openpyxl import Workbook

SARLAVHALAR = [
    "T/r", "Inventar raqami", "Asosiy vosita / nomoddiy aktiv nomi",
    "O‘lchov birligi", "Miqdori", "Qabul qilingan sana", "Hujjat raqami",
    "Joylashgan bo‘lim/xona", "Javobgar shaxs F.I.Sh.", "Lavozimi", "Holati", "Izoh",
]


def xlsx_yasa(qatorlar, *, sarlavha_qatori=4, ortiqcha_ustun=False, varaq="Asosiy reyestr") -> bytes:
    """`qatorlar` — har biri 12 ustunli ro'yxat (SARLAVHALAR tartibida)."""
    wb = Workbook()
    ws = wb.active
    ws.title = varaq
    ws.cell(1, 1, "ASOSIY VOSITALAR VA NOMODDIY AKTIVLAR REYESTRI")
    if sarlavha_qatori >= 3:
        ws.cell(2, 1, "Tashkilot: Test Sana: 2026-12-14")
    sarlavha = list(SARLAVHALAR) + ([None, None] if ortiqcha_ustun else [])
    for j, matn in enumerate(sarlavha, 1):
        ws.cell(sarlavha_qatori, j, matn)
    for i, q in enumerate(qatorlar, sarlavha_qatori + 1):
        for j, v in enumerate(q, 1):
            ws.cell(i, j, v)
    wb.create_sheet("Boshqa").cell(1, 1, "ahamiyatsiz")
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()
