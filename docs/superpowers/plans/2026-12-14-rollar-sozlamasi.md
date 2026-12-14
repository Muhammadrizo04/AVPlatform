# Rollar sozlamasi — amalga oshirish rejasi

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Rollar bazada; administrator panelda rol yaratadi/tahrirlaydi/nusxalaydi/o'chiradi va bo'lim × (Ko'rish,
O'zgartirish, Qo'shish, O'chirish) matritsasi hamda alohida belgilar bilan huquq beradi.

**Architecture:** Kodda amallar katalogi (`hisoblar/huquqlar.py`: kalit → bo'lim, ustun, nom); `hisoblar.Rol` modeli
shu kalitlar to'plamini saqlaydi; `Profil.rol` — `Rol` ga FK (`to_field="kod"`, `db_column="rol"` — ustun qiymatlari
o'zgarmaydi). `huquqi_bor` / `amal_kerak` imzosi o'zgarmaydi, manba bazaga o'tadi. Eski `korish`, `mol_akt` kalitlari
bo'lim kalitlariga bo'linadi; migratsiya hozirgi huquqlarni aynan saqlaydi.

**Tech Stack:** Django 5.2, PostgreSQL (serverda 14), pytest, CoreUI shablonlar, HTMX/oddiy JS.

**Spec:** `docs/superpowers/specs/2026-12-14-rollar-sozlamasi-design.md`

## Global Constraints
- Python 3.12; PostgreSQL 14 bilan mos (`nulls_distinct` yo'q).
- Interfeys o'zbek (lotin); shablonlarda «МОЛ» yozilmaydi (test `panel/tests/test_bosh.py` qo'riqlaydi) — «Javobgar».
- Har huquq tekshiruvi serverda (`amal_kerak`, `huquqi_bor`), sahifa, Excel, PDF, HTMX bo'laklarida ham.
- Migratsiyadan keyin har rol har view'da avvalgi natijani oladi.
- Administrator (`tizim=True`) — doim barcha huquqlar; tahrirlanmaydi, o'chirilmaydi. Foydalanuvchi va rollarni
  boshqarish faqat Administrator roli yoki superuser.
- Rol kodlari: `admin`, `hisobchi`, `hr`, `rahbar`, `revizor`; ko'rinish nomlari: Administrator, Hisobchi, HR, Rahbar, Revizor.
- Testlar: `venv\Scripts\python.exe -m pytest -q`; commit oxirida `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.

## Review Focus
1. Server 14 dagi migratsiya: `CharField` → `ForeignKey(to_field="kod", db_column="rol")` mavjud satrlarni yo'qotmasin;
   bazada spravochnikda yo'q rol qiymati bo'lsa — migratsiya `revizor` ga tushirsin (Task 1 testi).
2. Bitta foydalanuvchi bir sahifada `huquqi_bor` ni o'nlab marta chaqiradi — qo'shimcha SQL bo'lmasin
   (Task 1: `django_assert_num_queries` testi).
3. Rol tahrirlanayotganda boshqa foydalanuvchining keyingi so'rovi yangi huquqni olsin (kesh faqat so'rov ichida) —
   Task 3 testi.
4. Administrator o'zini qulflashi: oxirgi faol Administrator rolini almashtirish/faolsizlantirish rad (Task 3 testi).
5. `sozlama` huquqli, lekin Administrator bo'lmagan rol URL bilan `/sozlamalar/rollar/` va foydalanuvchilarga kira
   olmasin (Task 3 testi).

---

### Task 1: Rol modeli, amallar katalogi, migratsiya, `huquqi_bor` bazadan

**Files:**
- Modify: `hisoblar/models.py`, `hisoblar/huquqlar.py`, `conftest.py`, test fayllaridagi `Profil.objects.create(rol=...)`
  (7 joy, `grep -rn "Profil.objects.create" --include=*.py`)
- Create: `hisoblar/migrations/0003_rol.py`, `0004_rollar_malumot.py`, `0005_profil_rol_fk.py`
- Test: `hisoblar/tests/test_rollar_model.py`, `hisoblar/tests/test_huquqlar.py` (yangilanadi)

**Interfaces:**
- Produces:
  - `hisoblar.models.Rol(models.Model)`: `kod` (SlugField 50, unique), `nomi` (CharField 100, unique),
    `tizim` (bool), `huquqlar` (JSONField list[str]), `yaratildi`; klass konstantalari
    `ADMIN="admin"`, `HISOBCHI="hisobchi"`, `HR="hr"`, `RAHBAR="rahbar"`, `REVIZOR="revizor"` (eski `Rol.ADMIN`
    ishlatgan kod va testlar o'zgarmasin); `amallar() -> set[str]` (tizim → katalogdagi hammasi).
  - `Profil.rol = ForeignKey(Rol, to_field="kod", db_column="rol", on_delete=PROTECT, default="revizor")`.
  - `hisoblar.huquqlar`: `AMALLAR: dict[str, Amal]` (`Amal(kalit, bolim, ustun, nomi, izoh)`; ustun ∈
    `korish|ozgartirish|qoshish|ochirish|belgi`), `BOLIMLAR: list[tuple[kalit, nomi]]` (spec jadvali tartibida),
    `korish_kaliti(bolim) -> str | None`, `tozala(kalitlar) -> list[str]` (noma'lumlar va «Ko'rish»siz bog'liqlarni
    olib tashlaydi; Taqsimot → `av_korish`), `huquqi_bor(user, amal)`, `rol_of(user) -> str | None` (kod),
    `admin_mi(user) -> bool` (superuser yoki `tizim` rol).
  - Kalitlar (spec jadvali): bosh_sahifa, av_korish, av_tahrir, taqsimot, bolim_korish, bolim_tahrir,
    bolim_qoshish, bolim_ochirish, javobgar_korish, akt_korish, akt_yaratish, akt_bekor, akt_tasdiqlash,
    chiqim_korish, chiqim_tasdiqlash, reviziya_korish, reviziya_boshqarish, reviziya_ochish, reviziya_bekor,
    reviziya_otkazish, hisobot, import, sozlama, sinxron, tozalash, pul_korish, yorliq.

- [ ] **Step 1: Failing testlar** — `test_rollar_model.py`:
  - `test_standart_rollar_huquqlari`: migratsiyadan keyin har rol `amallar()` quyidagiga teng (eski `HUQUQLAR` +
    meros qoidasi spec §Migratsiya):
    - hisobchi: av_korish, bolim_korish, javobgar_korish, akt_korish, av_tahrir, taqsimot, bolim_tahrir,
      bolim_qoshish, bolim_ochirish, akt_yaratish, akt_tasdiqlash, akt_bekor, yorliq, hisobot, pul_korish,
      chiqim_korish, chiqim_tasdiqlash, reviziya_korish, reviziya_boshqarish, reviziya_ochish, reviziya_bekor,
      reviziya_otkazish, import;
    - hr: 4 ta *_korish (av/bolim/javobgar/akt), bosh_sahifa, akt_yaratish, akt_tasdiqlash, akt_bekor, hisobot,
      chiqim_korish, chiqim_tasdiqlash, reviziya_korish;
    - rahbar: 4 ta *_korish, bosh_sahifa, hisobot, pul_korish, reviziya_korish;
    - revizor: reviziya_korish, reviziya_boshqarish, reviziya_ochish, reviziya_bekor, reviziya_otkazish;
    - admin: `tizim=True`, `amallar() == set(AMALLAR)`.
  - `test_tozala_korishsiz_bogliqlarni_oladi`: `tozala(["bolim_tahrir", "taqsimot", "pul_korish", "yoq"])
    == ["pul_korish"]`; `tozala(["av_korish", "taqsimot", "import"]) == ["av_korish", "taqsimot", "import"]`.
  - `test_huquqi_bor_sorovsiz`: user'ni `select_related("profil__rol")` bilan olgach 20 marta `huquqi_bor` —
    `django_assert_num_queries(0)`.
  - `test_profil_rol_ustuni_saqlanadi`: `Profil.objects.get(...).rol_id == "hisobchi"`.
  - `test_huquqlar.py`: eski kalitlar ro'yxati yangi katalogga; rahbar/revizor/hr testlari yuqoridagi to'plamlarga.
- [ ] **Step 2:** `venv\Scripts\python.exe -m pytest -q hisoblar` — FAIL.
- [ ] **Step 3: Model va migratsiyalar.** 0003 — `Rol` jadvali. 0004 (RunPython) — 5 rol, huquqlar migratsiya ichida
  muzlatilgan ro'yxat bilan (Step 1 to'plamlari), admin `tizim=True` va bo'sh ro'yxat; `Profil.rol` da 5 koddan
  boshqa qiymat bo'lsa → `revizor`. 0005 — `AlterField` → FK (`to_field="kod"`, `db_column="rol"`). Reverse
  migratsiya ham ishlasin (FK → CharField).
- [ ] **Step 4: `huquqlar.py`.** `HUQUQLAR` o'rniga `AMALLAR`/`BOLIMLAR`; `huquqi_bor`: kirmagan/faolsiz → False;
  superuser → `amal in AMALLAR`; aks holda `amal in` rol to'plami, to'plam `user._rol_amallari` da keshlanadi
  (profil va rol bo'lmasa — bo'sh). `conftest.foydalanuvchi`: `Profil.objects.create(user=..., rol_id=rol, ...)`;
  boshqa test joylari ham `rol_id=`.
- [ ] **Step 5:** `pytest -q hisoblar` — PASS. Butun to'plam hali yiqilishi mumkin (eski kalitlar) — Task 2 tuzatadi;
  bu task'da faqat `hisoblar` va `conftest` yashil bo'lsin.
- [ ] **Step 6: Commit** `feat(rollar): Rol modeli, amallar katalogi va migratsiya`.

### Task 2: Kod va shablonlarni yangi kalitlarga o'tkazish

**Files:** `vositalar/views.py`, `mol/views.py`, `chiqimlar/views.py`, `reviziya/views.py`, `reviziya/forms.py`,
`reviziya/ruxsat.py`, `panel/views.py`, `panel/vazifalar.py`, `panel/context_processors.py`,
`panel/templates/panel/base.html`, `hisoblar/views.py`, `mol/templates/mol/*.html`,
`vositalar/templates/vositalar/{kartochka,_taqsimot}.html`, `reviziya/templates/reviziya/sahifa.html`,
mavjud testlar (`reviziya/tests/test_mantiq.py`, `vositalar/tests/test_bolimlar.py`, `vositalar/tests/test_kartochka.py`).
Test: `hisoblar/tests/test_view_huquqlari.py`.

**Interfaces:**
- Consumes: Task 1 `AMALLAR`, `huquqi_bor`, `admin_mi`.
- Produces: `amal_kerak` qaytargan funksiyada `huquq_amali` atributi (test uchun); `hisoblar.huquqlar.
  kirish_sahifasi(user) -> str | None` (URL nomi: `panel:bosh` | bo'lim ro'yxati | `reviziya:mobil` | None);
  `korish_bor(user) -> bool` (birorta bo'lim ko'rish huquqi).

- [ ] **Step 1: Failing test** `test_view_huquqlari.py`: jadval `{ "modul.funksiya": "kalit" }` — spec jadvali
  bo'yicha HAR `amal_kerak` li view (vositalar.views.royxat→av_korish, kartochka→av_korish, rasm_fayl→av_korish,
  bolimlar→bolim_korish, bolim_nofaol→bolim_ochirish, ommaviy/taqsimot_amal→taqsimot, rasm_yukla/rasm_asosiy→
  av_tahrir, royxat_excel→hisobot; mol.views xodimlar/xodim/ketganlar→javobgar_korish, akt_royxat/akt/akt_pdf→
  akt_korish, akt_yangi→akt_yaratish, akt_tasdiqla→akt_tasdiqlash, akt_bekor→akt_bekor; chiqimlar royxat/tarix→
  chiqim_korish, tasdiqlash→chiqim_tasdiqlash, qaytar→taqsimot; reviziya yangi/komissiya_xodimlar/komissiya_qator→
  reviziya_ochish, bekor_view→reviziya_bekor, revizorlar_view/yakunla_view/ochiqqa_view→reviziya_boshqarish, qolganlari
  o'zgarmaydi; panel _bosh→bosh_sahifa; sozlamalar o'zgarmaydi) — `getattr(view, "huquq_amali")` tekshiriladi.
  `bolim_saqla` alohida test: rol bolim_tahrir bilan yangi bo'lim yaratishga 403, bolim_qoshish bilan — 302/200;
  mavjudini tahrirlash aksincha.
  Kirish testlari: hisobchi → AV ro'yxati, revizor → `/reviziya/m/`, rahbar → bosh sahifa; faqat `hisobot`li rol
  → hisobotlar; hech qaysi bo'lim va reviziya_otkazishsiz rol kira olmaydi (`KIRISH_YOQ`).
  Revizor tanlovi: reviziya_otkazishli yangi rol foydalanuvchisi revizorlar ro'yxatida, rahbar — yo'q.
- [ ] **Step 2:** `pytest -q hisoblar/tests/test_view_huquqlari.py` — FAIL.
- [ ] **Step 3:** Dekoratorlar va `huquqi_bor` chaqiruvlarini almashtirish (spec «Amallar katalogi» bandlari);
  `bolim_saqla` ichida pk bor/yo'qqa qarab tekshiruv; `akt_huquqi` → akt_yaratish, `tasdiqlash_mumkin` →
  akt_tasdiqlash; menyu bayroqlari: `korish_huquqi` o'rniga bo'lim bayroqlari (`av_huquqi`, `bolim_huquqi`,
  `javobgar_huquqi`, `akt_huquqi_menyu`) — har menyu bandi o'z bayrog'i bilan; `panel.bosh` → `kirish_sahifasi`;
  `KirishView` → `korish_bor or reviziya_otkazish`; `reviziya/forms.py` revizorlar — rollari reviziya_otkazishni
  o'z ichiga olgan faol foydalanuvchilar (admin rol + superuser ham); `reviziya/ruxsat._admin` → `admin_mi`;
  `panel/vazifalar.py` mol_akt → akt_tasdiqlash, korish → reviziya_boshqarish yoki korish_bor (hozirgi semantika).
- [ ] **Step 4:** `pytest -q` (butun to'plam) — PASS; eski testlardagi `"korish"`/`"mol_akt"` kalitlari yangilanadi,
  kutilgan natijalar o'zgarmaydi.
- [ ] **Step 5: Commit** `refactor(rollar): sahifalar bo'lim huquqlariga o'tdi`.

### Task 3: «Rollar» sahifalari va foydalanuvchi formasi

**Files:**
- Create: `panel/rollar.py`, `panel/templates/panel/sozlamalar/rollar.html`, `panel/templates/panel/sozlamalar/rol.html`
- Modify: `panel/urls.py`, `panel/sozlamalar.py` (foydalanuvchi formasi: rol tanlovi `Rol.objects`; foydalanuvchilar
  view'lari `admin_mi` talab qiladi), sozlamalar menyusi shabloni (`panel/templates/panel/base.html` yoki sozlamalar
  navigatsiyasi)
- Test: `panel/tests/test_rollar.py`

**Interfaces:**
- Consumes: `AMALLAR`, `BOLIMLAR`, `tozala`, `admin_mi`, `Rol`, `jurnal` yozuvchisi (`panel/sozlamalar._farq_yoz`/`yoz`).
- Produces: URL'lar `panel:rollar` (`sozlamalar/rollar/`), `panel:rol_yangi` (`.../yangi/`), `panel:rol_tahrir`
  (`.../<int:pk>/`), `panel:rol_nusxa` (POST `.../<int:pk>/nusxa/`), `panel:rol_ochir` (POST `.../<int:pk>/ochir/`).

- [ ] **Step 1: Failing testlar** `test_rollar.py`:
  - admin ro'yxatni ko'radi (5 rol, foydalanuvchilar soni); `sozlama`li yangi rol (admin emas) — 403 rollarga ham,
    `panel:foydalanuvchilar` ga ham.
  - yangi rol: POST `nomi="Omborchi"`, `huquq=["av_korish","taqsimot","bolim_tahrir"]` → saqlangan
    `["av_korish","taqsimot"]` (bolim_tahrir — bolim_korishsiz olib tashlandi); `kod` avtomatik, takror nomga xato.
  - tahrir: huquq olinsa foydalanuvchining **keyingi** so'rovi 403 (kesh so'rovdan oshmaydi).
  - Administrator: tahrir POST rad (403 yoki xabar), o'chirish rad.
  - nusxa: «Hisobchi (nusxa)», huquqlari teng, redirect tahrirga; ikkinchi nusxa «Hisobchi (nusxa 2)».
  - o'chirish: foydalanuvchisi bor — rad va xabar «1 ta foydalanuvchi bu rolda»; bo'sh rol o'chadi.
  - jurnal: yaratish, huquq qo'shish/olish, o'chirish — `Jurnal` yozuvlari (`obyekt_turi="hisoblar.rol"`), eski/yangi
    matnlarda amallarning ko'rinish nomlari.
  - foydalanuvchi formasi: yangi rol tanlanadi va saqlanadi; oxirgi faol administratorni boshqa rolga o'tkazish yoki
    faolsizlantirish — forma xatosi.
- [ ] **Step 2:** `pytest -q panel/tests/test_rollar.py` — FAIL.
- [ ] **Step 3:** View'lar (`@amal_kerak("sozlama")` + `admin_mi` tekshiruvi → aks holda 403) va shablonlar:
  ro'yxat jadvali (Nomi, Foydalanuvchilar, Huquqlar soni, Tahrirlash / Nusxa / O'chirish — `data-tasdiq`);
  rol sahifasi — nom maydoni, `BOLIMLAR` bo'yicha matritsa (ustunlar: Ko'rish, O'zgartirish, Qo'shish, O'chirish;
  katak faqat katalogda amal bo'lsa; checkbox `name="huquq" value=<kalit>`, `title` = amal izohi), «Alohida huquqlar»
  kartasi (`ustun="belgi"`), Administrator uchun hammasi `checked disabled` va izoh; kichik inline JS: «Ko'rish»
  olinsa qatordagi qolganlar olinadi, boshqasi belgilansa «Ko'rish» belgilanadi. Sozlamalar menyusiga «Rollar»
  (faqat `admin_mi`).
- [ ] **Step 4:** `pytest -q` — PASS; brauzerda (`preview_start` «av-sinov») rol yaratish → foydalanuvchiga berish →
  o'sha foydalanuvchi bilan menyu va 403 ni tekshirish.
- [ ] **Step 5: Commit** `feat(rollar): Rollar sahifasi — yaratish, tahrir, nusxa, o'chirish`.

### Task 4: Hujjatlar

**Files:** `docs/admin-qollanma.md` (yangi bo'lim «Rollar»), `CLAUDE.md` (Qoidalar: rollar bazada, Administrator
qoidasi, huquq kalitlari katalogi `hisoblar/huquqlar.py`), `PRODUCT.md` ga tegilmaydi.

- [ ] **Step 1:** Qo'llanma: rol yaratish, matritsa ma'nosi, nusxa, o'chirish shartlari, Administrator cheklovi,
  serverda `migrate` kerakligi.
- [ ] **Step 2:** `pytest -q` — PASS (shablon matni testlari).
- [ ] **Step 3: Commit** `docs(rollar): qo'llanma va CLAUDE.md`, keyin `git push origin main`.
