# Excel reyestr importi — amalga oshirish rejasi

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Panelda «Excel import» bo'limi: filial tanlab Excel reyestrni yuklash, ko'rib chiqish, so'ng taqsimotga
(bo'lim, МОЛ, holat) va kartochka izohiga yozish.

**Architecture:** Yangi `importlar` ilovasi. `oqish.py` Excel'ni qatorlarga aylantiradi, `moslash.py` qatorlarni
filial ichidagi 1C AV'lari, bo'limlar va xodimlar bilan moslaydi (bazaga yozmaydi), `yozish.py` bitta tranzaksiyada
taqsimotni maqsadga keltiradi. `ExcelImport` modeli qoralama va natijani saqlaydi. View'lar faqat shularni chaqiradi.

**Tech Stack:** Django 5.2, PostgreSQL (server 14), Python 3.12, openpyxl 3.1.5 (allaqachon `requirements.txt` da),
pytest-django, CoreUI shablonlari (`panel/base.html`).

**Spec:** `docs/superpowers/specs/2026-12-14-excel-import-design.md`

## Global Constraints

- Interfeys matnlari o'zbek (lotin); kod identifikatorlari o'zbekcha.
- 1C maydonlari (nomi, inv. raqam, soni, qiymat) o'zgartirilmaydi; yangi AV yaratilmaydi.
- Invariant: har (AV, filial) uchun Σ `Taqsimot.soni` = `AVQoldiq.soni`.
- Huquq `import` = {admin, hisobchi}; filial `ruxsat_filial_idlar` bilan har view'da tekshiriladi.
- Sinxron qulfi `pg_try_advisory_xact_lock(7310001)`; band bo'lsa yozilmaydi.
- Filialda ochiq reviziya (`Reviziya.holat == "ochiq"`) bo'lsa import rad etiladi.
- Fayl: faqat `.xlsx`, ≤ 5 MB, diskka saqlanmaydi.
- `TaqsimotHarakat.Sabab.EXCEL_IMPORT = "excel_import"`, yorlig'i «Excel import»; `hujjat_izoh` = `f"Excel import #{id}: {fayl_nomi}"`[:255].
- PostgreSQL 14: `nulls_distinct` ishlatilmaydi. Python 3.12.
- Testlar: `venv\Scripts\python.exe -m pytest -q`.

## Review Focus

1. Koppon kabi fayl: inv takrori **bir filial ichida** — har qator nom bo'yicha to'g'ri AV ga tushishi, noaniq bo'lsa yozilmasligi (Task 3 `test_takror_inv_nom_boyicha`, `test_takror_inv_aniqlanmadi`).
2. Bir AV ikki filialga bo'lingan (0.5 + 0.5) — faqat tanlangan filial qismi o'zgaradi (Task 4 `test_boshqa_filial_tegilmaydi`).
3. Qoralama yaratilgandan keyin 1C sinxroni qoldiqni o'zgartirdi — yozishda qayta tekshiriladi, mos kelmagan AV o'tkazib yuboriladi (Task 4 `test_qoldiq_keyin_ozgardi`).
4. Ruxsati yo'q filial qoralamasini URL orqali ochish/bajarish — 404 (Task 5 `test_begona_filial_404`).
5. Ikkinchi marta bajarish (ikki marta bosish) — qayta yozmaydi (Task 5 `test_ikki_marta_bajarish`).

---

### Task 1: `importlar` ilovasi, model, huquq, menyu

**Files:**
- Create: `importlar/__init__.py`, `importlar/apps.py`, `importlar/models.py`, `importlar/migrations/0001_initial.py` (makemigrations), `importlar/urls.py` (bo'sh `urlpatterns`, `app_name = "importlar"`), `importlar/tests/__init__.py`, `importlar/tests/test_models.py`
- Modify: `config/settings.py` (INSTALLED_APPS ga `"importlar"` — `"hisobotlar"` dan keyin), `config/urls.py` (`path("import/", include("importlar.urls"))`), `hisoblar/huquqlar.py` (`"import": {Rol.ADMIN, Rol.HISOBCHI}`), `vositalar/models.py` (`Sabab.EXCEL_IMPORT`), `vositalar/migrations/` (makemigrations — faqat choices), `panel/context_processors.py` (`"import_huquqi"`), `panel/templates/panel/base.html` (menyu bandi — «Tizim» sarlavhasidan oldin, `{% if import_huquqi %}`, ikonka `cil-cloud-upload`, matn «Excel import», `active` — `ns == 'importlar'`), `hisoblar/tests/test_huquqlar.py`

**Interfaces:**
- Produces:
  ```python
  class ExcelImport(models.Model):
      class Holat(models.TextChoices): QORALAMA="qoralama","Qoralama"; BAJARILDI="bajarildi","Bajarildi"; BEKOR="bekor","Bekor qilingan"
      filial = FK("onec.Filial", PROTECT, related_name="+")
      fayl_nomi = CharField(255)
      kim = FK(AUTH_USER_MODEL, PROTECT, related_name="+")
      yaratildi = DateTimeField(default=timezone.now)
      holat = CharField(20, choices, default=QORALAMA)
      qatorlar = JSONField(default=list)     # [ExcelQator.json()]
      javobgarlar = JSONField(default=dict)  # {excel_ism: {"xodim": int|None, "ishonch": "aniq"|"taxminiy"|"topilmadi"|"tanlandi"}}
      natija = JSONField(default=dict, blank=True)
      bajarildi = DateTimeField(null=True, blank=True)
      class Meta: ordering = ["-yaratildi", "-id"]
  ```

- [ ] **Step 1:** Testlar: `test_hisobchi_amallari` va `test_admin_hamma_amal` ga `huquqi_bor(user, "import")` True; `test_hr_amallari`, `test_rahbar_...`, `test_revizor_...` da False. `importlar/tests/test_models.py::test_yaratish` — `ExcelImport.objects.create(filial=..., fayl_nomi="a.xlsx", kim=...)` → `holat == "qoralama"`, `qatorlar == []`.
- [ ] **Step 2:** `venv\Scripts\python.exe -m pytest -q hisoblar/tests/test_huquqlar.py importlar` → FAIL.
- [ ] **Step 3:** Yuqoridagi fayllarni yozing; `venv\Scripts\python.exe manage.py makemigrations importlar vositalar`.
- [ ] **Step 4:** Shu testlar PASS; `venv\Scripts\python.exe manage.py check` → 0 issues.
- [ ] **Step 5:** Commit `feat(import): importlar ilovasi, ExcelImport modeli, import huquqi va menyu`.

### Task 2: Excel'ni o'qish (`oqish.py`)

**Files:**
- Create: `importlar/oqish.py`, `importlar/tests/yordam.py` (test uchun `xlsx_yasa(qatorlar, *, sarlavha_qatori=4, ortiqcha_ustun=False, varaq="Asosiy reyestr") -> bytes` — 1-2 qator sarlavha, keyin spec'dagi 12 ustun nomi), `importlar/tests/test_oqish.py`

**Interfaces:**
- Produces:
  ```python
  @dataclass
  class ExcelQator:
      qator_no: int; inv: str; nomi: str; soni: Decimal | None
      bolim: str; javobgar: str; holat: str; izoh: str
      def json(self) -> dict            # soni -> str | None
      @classmethod
      def jsondan(cls, d: dict) -> "ExcelQator"
  class OqishXato(Exception): ...
  def oqi(fayl) -> list[ExcelQator]     # fayl: fayl-obyekt yoki bytes
  ```
- Ustunlar sarlavha matni bo'yicha (birinchi 4 harf, apostroflar e'tiborsiz): `Inventar`→inv, `Asosiy vosita`→nomi, `Miqdori`→soni, `Joylashgan`→bolim, `Javobgar`→javobgar, `Holati`→holat, `Izoh`→izoh. Sarlavha qatori — birinchi 10 qatordan `T/r` va `Inventar raqami` bor qator. `qator_no` — Excel qator raqami (1-dan).

- [ ] **Step 1:** Testlar `test_oqish.py`:
  - `test_oddiy_fayl` — 2 qator → `[ExcelQator(qator_no=5, inv="INV_100836", nomi="Telefon", soni=Decimal("1"), bolim="Ofis", javobgar="Arslonov Sardorjon", holat="Soz holatda", izoh=""), ...]`.
  - `test_ortiqcha_ustunlar` — oxirida 2 ta `None` sarlavhali ustun bo'lsa ham bir xil natija.
  - `test_bosh_qatorlar_tashlanadi` — inv ham nom ham bo'sh qator natijada yo'q; inv bo'sh, nom bor qator — `inv == ""` bilan qoladi.
  - `test_soni_kasr_va_bosh` — `0.5` → `Decimal("0.5")`, bo'sh → `None`; inv/nom/ism bo'shliqlari `strip()` qilingan.
  - `test_varaq_yoq` → `OqishXato` matnida «Asosiy reyestr»; `test_ustun_yoq` (Inventar ustunisiz) → `OqishXato`; `test_buzuq_fayl` (`b"abc"`) → `OqishXato` («Excel fayl o'qilmadi»).
  - `test_json_qaytadi` — `ExcelQator.jsondan(q.json()) == q`.
- [ ] **Step 2:** `pytest -q importlar/tests/test_oqish.py` → FAIL.
- [ ] **Step 3:** `oqi` ni yozing (`openpyxl.load_workbook(BytesIO, read_only=True, data_only=True)`; har qanday openpyxl/zip xatosi → `OqishXato`).
- [ ] **Step 4:** PASS.
- [ ] **Step 5:** Commit `feat(import): Excel reyestrni o'qish`.

### Task 3: Moslash (`moslash.py`) — bazaga yozmaydi

**Files:**
- Create: `importlar/moslash.py`, `importlar/tests/test_moslash.py`, `importlar/tests/conftest.py` (fabrika `av_yarat(filial, inv, nomi, soni)` — `AV` + `AVQoldiq` + boshlang'ich `Taqsimot(soni)`, `xodim_yarat(ism, filial=None, **bayroq)`)

**Interfaces:**
- Consumes: `ExcelQator`, `ExcelImport` (Task 1-2).
- Produces:
  ```python
  def norm(matn: str) -> str                       # strip, bo'shliqlar bitta, ‘’ʻʼ`´ -> ', casefold
  def holat_aniqla(matn: str) -> tuple[str, bool]  # (Holat qiymati, ogohlantirish)
  def xodim_taklif(ism: str, filial) -> tuple[int | None, str]   # (xodim_id, "aniq"|"taxminiy"|"topilmadi")
  def javobgarlar_taklifi(qatorlar: list[ExcelQator], filial) -> dict  # ExcelImport.javobgarlar shakli
  @dataclass
  class AVNatija:
      av_id: int; inv: str; nomi_1c: str; nomi_excel: str
      qoldiq: Decimal; excel_soni: Decimal | None
      maqsad: dict[tuple[str, int | None, str], Decimal]   # (norm bo'lim nomi yoki "", mol_id, holat) -> soni
      natija: str        # "yoziladi" | "ozgarmaydi" | "soni_mos_emas"
      qator_nolar: list[int]; ogohlantirishlar: list[str]
  @dataclass
  class Korib:
      avlar: list[AVNatija]
      topilmadi: list[tuple[int, str, str, str]]   # (qator_no, inv, nomi, sabab)
      bolimlar: dict[str, int | None]              # norm nom -> mavjud Bolim.pk yoki None (yangi)
      bolim_nomlari: dict[str, str]                # norm nom -> ko'rsatiladigan nom (birinchi yozilishi, bosh harf katta)
  def tahlil(imp: ExcelImport) -> Korib
  ```
- Algoritmlar spec'ning «Qoidalar» bo'limidagidek (AV moslash: inv + `AVQoldiq(filial).soni > 0`; takror → nom: aniq tenglik, aks holda `difflib.SequenceMatcher` ≥ 0.6 va keyingisidan ≥ 0.1 farq; xodim: so'zlar to'plami / familiya + ism prefiksi / difflib ≥ 0.85, `ketgan` emas, shu filial ustun). Xodim ismini tozalash: qavs ichi, raqam, `+`, `-` olib tashlanadi. `"ozgarmaydi"` — joriy taqsimot (bolim nomi norm, mol_id, holat → soni) `maqsad` ga teng. Bolim kaliti: mavjud bo'lim `norm(nomi)`; bo'lim `nomi` bo'yicha (har daraja, nofaol ham) — bir xil norm nomli bir nechta bo'lsa faolini, keyin eng kichik pk.

- [ ] **Step 1:** Testlar `test_moslash.py`:
  - `test_norm` — `norm("  Do‘kon  Ofis ") == "do'kon ofis"`.
  - `test_holat_aniqla` — «Soz holatda»/«Soz xolatda»/«» → `("ishlatilmoqda", False)`; «nosoz xolatda»/«Nosoz» → `("nosoz", False)`; «Ta'mirda emas?» → `("ishlatilmoqda", True)`.
  - `test_xodim_aniq` — Xodim `" Abdurahimov Muhsinjon (prixodchi)"` ↔ «Abdurahimov Muhsinjon» → `(id, "aniq")`; teskari tartib «Muhsinjon Abdurahimov» ham `"aniq"`.
  - `test_xodim_taxminiy` — Xodim «Arslonov Sardorjon» ↔ «Arslonov Sardor» → `"taxminiy"`.
  - `test_xodim_ketgan_taklif_qilinmaydi` — yagona mos xodim `ishdan_bushagan=True` → `(None, "topilmadi")`.
  - `test_xodim_filial_ustun` — ikki bir xil ismli xodim, biri shu filialda → o'sha.
  - `test_av_inv_boyicha` — F filialda `INV_1` (soni 1), Excel qator `INV_1` → `AVNatija.natija == "yoziladi"`, `maqsad == {("ofis", None, "ishlatilmoqda"): 1}`.
  - `test_boshqa_filial_avi_topilmaydi` — `INV_1` faqat G filialda → `topilmadi` da, sabab «Bu filialda inv. raqam yo'q».
  - `test_takror_inv_nom_boyicha` — F da `INV_2` ikki AV («Kuler aparat», «xp-300N (CHEK PRINTER)»), Excel'da ikki qator mos nomlar bilan → har biri o'z AV siga.
  - `test_takror_inv_aniqlanmadi` — nomlar o'xshamasa → `topilmadi`, sabab «Takror inv — nomi bo'yicha aniqlanmadi».
  - `test_soni_mos_emas` — qoldiq 2, Excel 1 → `"soni_mos_emas"`.
  - `test_bosh_soni_yagona_qator` — Excel soni `None`, qoldiq 3 → maqsad soni 3, `"yoziladi"`.
  - `test_bir_av_ikki_xona` — qoldiq 3, Excel ikki qator (Ofis 1, Ombor 2) → maqsad ikki kalit.
  - `test_ozgarmaydi` — taqsimot allaqachon maqsadga teng → `"ozgarmaydi"`.
  - `test_bolimlar` — mavjud «Ofis» + Excel «ofis», «Yangi xona» → `bolimlar == {"ofis": pk, "yangi xona": None}`, `bolim_nomlari["yangi xona"] == "Yangi xona"`.
  - `test_javobgar_tanlovi_ustun` — `imp.javobgarlar["X"] = {"xodim": boshqa_id, "ishonch": "tanlandi"}` → maqsad kalitida `boshqa_id`.
- [ ] **Step 2:** FAIL.
- [ ] **Step 3:** `moslash.py` ni yozing.
- [ ] **Step 4:** PASS.
- [ ] **Step 5:** Commit `feat(import): Excel qatorlarini AV, bo'lim va xodimlar bilan moslash`.

### Task 4: Yozish (`yozish.py`)

**Files:**
- Create: `importlar/yozish.py`, `importlar/tests/test_yozish.py`

**Interfaces:**
- Consumes: `tahlil`, `Korib`, `AVNatija` (Task 3); `vositalar.bolimlar.bolim_saqla`, `bolim_faollashtir`; `jurnal.yoz.yoz`; `vositalar.amallar._harakat`-ga o'xshash yozuv (to'g'ridan-to'g'ri `TaqsimotHarakat.objects.create`).
- Produces:
  ```python
  class ImportXato(Exception): ...
  def bajar(imp: ExcelImport, kim) -> dict
  # natija: {"yozildi": int, "ozgarmadi": int, "soni_mos_emas": int, "topilmadi": int,
  #          "yangi_bolimlar": list[str], "otkazildi": [[qator_no, inv, nomi, sabab], ...]}
  ```
- Tartib: `transaction.atomic` → `ExcelImport` ni `select_for_update`, `holat != qoralama` → `ImportXato("Bu import allaqachon bajarilgan yoki bekor qilingan.")` → `pg_try_advisory_xact_lock(7310001)` false → `ImportXato("1C sinxron ishlayapti, birozdan keyin qayta urinib ko'ring.")` → ochiq reviziya → `ImportXato("Filialda ochiq reviziya bor: <RV nomi>. Avval uni yakunlang.")` → `tahlil(imp)` (yangi qoldiq bilan) → kerakli yangi bo'limlar `bolim_saqla(None, filial, nom, ota=None, kim=kim)`, nofaollari `bolim_faollashtir` → har `"yoziladi"` AV: qatorlarni pk tartibida `select_for_update`, quyidagi algoritm, oxirida Σ tekshiruvi (`!= qoldiq` → `ImportXato`) → izoh qoidasi → `imp.holat = bajarildi`, `natija`, `bajarildi = now`.
- Taqsimotni maqsadga keltirish (joriy `{joy: soni}` → maqsad `{joy: soni}`, `joy = (bolim_id, mol_id, holat)`):
  ```
  ortiqcha = {j: joriy[j] - maqsad.get(j, 0) for j in joriy if joriy[j] > maqsad.get(j, 0)}
  kam      = {j: maqsad[j] - joriy.get(j, 0) for j in maqsad if maqsad[j] > joriy.get(j, 0)}
  har (eski in ortiqcha, yangi in kam) juftini kiritilish tartibida ochko'z yoping: m = min(...);
    TaqsimotHarakat(av, filial, eski_*, yangi_*, soni=m, kim, sabab=EXCEL_IMPORT, hujjat_izoh)
  so'ng qatorlarni yangilang: soni 0 bo'lganlarini o'chiring, yangilarini yarating, Jurnal: yoz(kim, qator, "soni", eski, yangi).
  ```
  (Unikal cheklov tufayli avval kamaytirish/o'chirish, keyin oshirish/yaratish.)

- [ ] **Step 1:** Testlar `test_yozish.py`:
  - `test_oddiy_yozish` — bo'limsiz/МОЛ'siz 1 dona → bajar → Taqsimot `bolim.nomi == "Ofis"`, `mol == xodim`, `holat == "ishlatilmoqda"`; 1 ta `TaqsimotHarakat(sabab="excel_import")`, `hujjat_izoh.startswith("Excel import #")`; `imp.holat == "bajarildi"`, `natija["yozildi"] == 1`, `natija["yangi_bolimlar"] == ["Ofis"]`.
  - `test_invariant_ikki_xona` — qoldiq 3 → Ofis 1 + Ombor 2; Σ = 3.
  - `test_takror_import_ozgarmaydi` — ikkinchi qoralama bilan bajar → `natija["ozgarmadi"] == 1`, yangi harakat yo'q.
  - `test_soni_mos_emas_tegilmaydi` — taqsimot o'zgarmaydi, `otkazildi` da.
  - `test_boshqa_filial_tegilmaydi` — AV F da 0.5, G da 0.5; F import → G qatori o'zgarmagan.
  - `test_qoldiq_keyin_ozgardi` — qoralamadan keyin `AVQoldiq.soni` 1→2 (va taqsimot moslangan) → AV `soni_mos_emas`, yozilmaydi.
  - `test_ochiq_reviziya_rad` — F da `Reviziya(holat="ochiq")` → `ImportXato`, hech narsa o'zgarmaydi, `imp.holat == "qoralama"`.
  - `test_sinxron_band` — boshqa ulanishda `pg_advisory_lock(7310001)` ushlab turiladi (`transaction=True` test, `connections` orqali ikkinchi kursor) → `ImportXato` matnida «sinxron».
  - `test_izoh_qoidasi` — kartochka izohi bo'sh → Excel izohi yoziladi (+ Jurnal); bo'sh emas → o'zgarmaydi.
  - `test_nofaol_bolim_faollashadi` — «Ofis» nofaol bo'lsa faollashadi va ishlatiladi, yangisi yaratilmaydi.
  - `test_bajarilgan_qayta_bajarilmaydi` — ikkinchi `bajar(imp)` → `ImportXato`.
- [ ] **Step 2:** FAIL.
- [ ] **Step 3:** `yozish.py` ni yozing.
- [ ] **Step 4:** PASS; to'liq `pytest -q` ham yashil.
- [ ] **Step 5:** Commit `feat(import): taqsimotni Excel bo'yicha bitta tranzaksiyada yozish`.

### Task 5: View'lar va shablonlar

**Files:**
- Create: `importlar/views.py`, `importlar/forms.py`, `importlar/templates/importlar/yuklash.html`, `importlar/templates/importlar/korib.html`, `importlar/tests/test_views.py`
- Modify: `importlar/urls.py`

**Interfaces:**
- Consumes: `oqi`, `OqishXato`, `javobgarlar_taklifi`, `tahlil`, `bajar`, `ImportXato`.
- Produces (URL nomlari): `importlar:yuklash` (`""`, GET/POST), `importlar:korib` (`"<int:pk>/"`, GET; POST — javobgar tanlovlarini saqlash), `importlar:bajar` (`"<int:pk>/bajar/"`, POST), `importlar:bekor` (`"<int:pk>/bekor/"`, POST). Hammasi `@amal_kerak("import")`.
- Forma `YuklashForma`: `filial` (`ModelChoiceField`, queryset — ruxsat berilgan va `qoldiqlar__soni__gt=0` bor filiallar, `distinct`), `fayl` (`FileField`; `.xlsx` va ≤ 5 MB tekshiruvi, xato matnlari: «Faqat .xlsx fayl yuklang.», «Fayl 5 MB dan katta.»).
- Qoralama obyektlari `ExcelImport.objects.filter(filial_id__in=ruxsat)` (None = hamma) orqali olinadi; topilmasa 404.
- `korib.html`: xulosa kartalari (jami / yoziladi / o'zgarmaydi / soni mos emas / topilmadi), «Javobgarlar» jadvali (`<select name="xodim_<index>">` — ism tartibi `sorted(javobgarlar)`; optgroup «Shu filial» va «Boshqa filiallar», ketganlar yo'q; «— bo'sh —»; ishonch belgisi badge), «Yangi bo'limlar» ro'yxati, qatorlar jadvali (muammolilar birinchi: topilmadi, soni_mos_emas, ogohlantirishli; keyin qolganlari), «Import qilish» (faqat qoralamada) va «Bekor qilish» tugmalari. Bajarilganda — `natija` ko'rsatiladi.
- `yuklash.html`: forma + oxirgi 20 import jadvali (sana, filial, fayl, kim, holat, yozildi soni, havola).

- [ ] **Step 1:** Testlar `test_views.py`:
  - `test_hr_403` — hr `GET importlar:yuklash` → 403.
  - `test_yuklash_qoralama_yaratadi` — hisobchi POST (filial + `xlsx_yasa(...)`) → 302 `korib`, `ExcelImport` 1 ta, `javobgarlar` to'ldirilgan.
  - `test_notogri_fayl` — `.csv` nomi → forma xatosi «Faqat .xlsx fayl yuklang.»; buzuq `.xlsx` → `OqishXato` matni sahifada, qoralama yaratilmaydi.
  - `test_ruxsatsiz_filial_tanlanmaydi` — filiali cheklangan hisobchi boshqa filialni POST qilsa → forma xatosi.
  - `test_begona_filial_404` — G filial qoralamasini F ga cheklangan foydalanuvchi `korib`/`bajar` → 404.
  - `test_korib_sahifa` — 200, «Yangi bo'limlar», Excel ismi va taklif xodim nomi ko'rinadi.
  - `test_javobgar_tanlovi_saqlanadi` — POST `xodim_0=<id>` → `javobgarlar[ism] == {"xodim": id, "ishonch": "tanlandi"}`; `xodim_0=""` → `{"xodim": None, "ishonch": "tanlandi"}`; ketgan xodim id → rad.
  - `test_bajar` — POST → 302 `korib`, taqsimot yozilgan, sahifada «Bajarildi».
  - `test_ikki_marta_bajarish` — ikkinchi POST → xabar «allaqachon bajarilgan», harakatlar soni o'zgarmaydi.
  - `test_bekor` — qoralama → `bekor`; bajarilgan importni bekor qilib bo'lmaydi.
  - `test_menyu_bandi` — hisobchi bosh/AV ro'yxati sahifasida «Excel import» havolasi bor, hr da yo'q.
- [ ] **Step 2:** FAIL.
- [ ] **Step 3:** View, forma, shablonlarni yozing (mavjud sahifalar uslubida: `{% extends "panel/base.html" %}`, `messages`).
- [ ] **Step 4:** PASS; to'liq `pytest -q` yashil.
- [ ] **Step 5:** Commit `feat(import): Excel import sahifalari — yuklash, ko'rib chiqish, bajarish`.

### Task 6: Haqiqiy fayllar bilan sinov, hujjatlar, push

**Files:**
- Modify: `docs/admin-qollanma.md` («Excel import» bo'limi: qadamlar, qoidalar — soni mos kelmasa yozilmaydi, ochiq reviziya, izoh), `CLAUDE.md` (qisqa qoida: «Excel import — `importlar`, huquq `import`, sabab `excel_import`, faqat platforma maydonlari»), `README.md` (agar ilovalar ro'yxati bo'lsa)

- [ ] **Step 1:** Lokal dev-server (`preview_start`) da hisobchi bilan kirib, `C:\Users\kerio_old\Downloads\Telegram Desktop` dagi 3 faylni (Compasite → «17.Composite do'kon», Koppon → «01.Dom Stroy (Qo'qon)», Markaz → «Марказий Омбор») yuklab, ko'rib chiqish sahifasini tekshiring: moslangan foiz, topilmadi ro'yxati, javobgar taklifi sifati. Lokal bazada Compasite'ni bajarib, AV kartochkasida bo'lim/МОЛ ko'rinishini tekshiring; skrinshot.
- [ ] **Step 2:** Topilgan moslash kamchiliklari bo'lsa — Task 3 ga test qo'shib tuzating.
- [ ] **Step 3:** Hujjatlarni yangilang; `pytest -q` yashil; `manage.py check`.
- [ ] **Step 4:** Commit `docs(import): qo'llanma va qoidalar`; `git push origin main`.
- [ ] **Step 5:** Foydalanuvchiga serverda `git pull` + `migrate` + xizmatni qayta ishga tushirish PowerShell blokini bering (`docs/ishga-tushirish-windows.md` dagi tartib bo'yicha).
