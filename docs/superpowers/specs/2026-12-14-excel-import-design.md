# Excel reyestr importi — dizayn

Sana: 2026-12-14. Holat: foydalanuvchi tasdiqlagan (yo'l (a) — to'g'ridan-to'g'ri yozish).

## Maqsad va sabab

Platformagacha AV hisobi filiallar bo'yicha Excel reyestrlarda yuritilgan (14 fayl, ~1950 qator:
«Asosiy vositalar <Filial> <Oy>.xlsx»). AV'larning o'zi (nomi, inv. raqam, soni, qiymat) platformaga 1C'dan
allaqachon kelgan va Excel bilan qator-ma-qator mos (masalan Composite 51=51, Yuksak 263=263). Lekin platforma
maydonlari — **bo'lim/xona, МОЛ (javobgar), holat** — deyarli bo'sh (2060 taqsimot qatoridan 8 tasida МОЛ,
11 tasida bo'lim). Import shu ma'lumotni Excel'dan oladi, toki platformadan to'liq foydalanish boshlansin.

**Maqsadlar**
- Admin/hisobchi bitta Excel faylni yuklab, **filialni tanlab**, shu filial AV'larining bo'lim, МОЛ, holat va
  izohini platformaga yozadi.
- Yozishdan oldin ko'rib chiqish: nima mos keldi, nima topilmadi, qaysi javobgar kimga moslandi.
- Qayta import xavfsiz: o'sha faylni yana yuklasa, faqat farqlar o'zgaradi.

**Maqsad emas**
- Yangi AV yaratish yoki 1C maydonlarini (nomi, inv. raqam, soni, qiymat) o'zgartirish — ular 1C'dan.
- МОЛ topshirish aktlari (MA-…) yaratish — foydalanuvchi qarori: to'g'ridan-to'g'ri yoziladi, imzolangan
  qog'oz javobgar varaqlari hujjat hisoblanadi.
- «Javobgar shaxslar», «Mundarija», «Imlo tuzatishlari» varaqlari — o'qilmaydi (hammasi «Asosiy reyestr» dan
  hosil qilingan).

**Anti-maqsadlar (texnik ishlasa ham xato hisoblanadi)**
- Σ Taqsimot.soni ≠ AVQoldiq.soni bo'lib qolishi (invariant buziladi).
- Inv. raqam takrori tufayli boshqa filial yoki boshqa narsaga ma'lumot yozilishi.
- Ruxsati yo'q filialga import.
- Platformada qo'lda kiritilgan izohning jimgina o'chib ketishi.

## Excel formati (tahlil natijasi)

- Varaq **«Asosiy reyestr»**. 1-2 qator — sarlavha («Tashkilot: … Sana: …»), keyin `T/r` bilan boshlanadigan
  ustunlar qatori. Ustunlar: `T/r`, `Inventar raqami`, `Asosiy vosita / nomoddiy aktiv nomi`, `O‘lchov birligi`,
  `Miqdori`, `Qabul qilingan sana`, `Hujjat raqami`, `Joylashgan bo‘lim/xona`, `Javobgar shaxs F.I.Sh.`,
  `Lavozimi`, `Holati`, `Izoh`. Koppon faylida oxirida 2 ta bo'sh ustun bor — ustunlar **sarlavha nomi bo'yicha**
  topiladi, tartib bo'yicha emas.
- Inv. raqam formatlari: `INV_100836`, `D0_…`, `15_101428`, `Y1_101501` — 1C `AV.inv_raqam` bilan bir xil.
- **Inv. raqam global unikal emas**: 401 raqam bir necha faylda (turli narsalar), Koppon ichida 25 takror,
  1C'da 576 takror. Shuning uchun moslash faqat tanlangan filial ichida.
- `Miqdori` ba'zan bo'sh yoki kasr (0.5 — bitta AV ikki filialga bo'lingan).
- `Holati`: «Soz holatda», «Soz xolatda», «Nosoz holatda», «nosoz xolatda», «Nosoz», bo'sh.
- `Joylashgan bo‘lim/xona`: erkin matn, katta-kichik harf aralash («Ofis», «ofis», «Yuksak Ofis»), bo'sh ham bor.
- Javobgar ismi «Familiya Ism» shaklida; 1C `Xodim.ism` tartibsiz (`" Abdurahimov Muhsinjon (prixodchi)"`,
  telefon raqami qo'shilgan, tartibi teskari).

## Yondashuvlar

1. **Panelda ikki bosqichli import (tanlangan).** Yuklash → ko'rib chiqish (bazaga yozilmaydi) → tasdiqlash.
   Natija va qoralama bazada saqlanadi (import tarixi). Ko'rinadigan, qayta ishlatiladigan, xatolar oldindan ko'rinadi.
2. **`manage.py` buyrug'i.** Tez yoziladi, lekin hisobchi o'zi ishlata olmaydi, javobgarlarni qo'lda moslash
   noqulay. Rad etildi: foydalanuvchi panel bo'limini so'radi.
3. **Bir bosqichli import (darhol yozish).** Oddiyroq, lekin noto'g'ri filial yoki noto'g'ri МОЛ moslash
   ko'rilmasdan yoziladi. Rad etildi.

МОЛ bo'yicha: (a) to'g'ridan-to'g'ri yozish — tanlangan; (b) har javobgarga qoralama akt — rad etildi
(100 dan ortiq akt, imzolangan qog'oz varaqlar bor).

## Foydalanuvchi oqimi

Menyu: **«Excel import»** (huquq `import`: admin, hisobchi). Sahifa `/import/`.

1. **Yuklash sahifasi**: filial tanlovi (faqat `ruxsat_filial_idlar` dagi filiallar, 1C qoldig'i bor
   filiallar), `.xlsx` fayl (≤ 5 MB). Pastda — oldingi importlar ro'yxati (sana, filial, fayl, kim, holat, natija).
2. **Ko'rib chiqish sahifasi** (`ExcelImport` qoralamasi):
   - Xulosa: jami qator, mos keldi, topilmadi, soni farq qiladi, o'zgarmaydi (allaqachon shunday).
   - **Javobgarlar jadvali**: har unikal Excel ismi → taklif qilingan xodim (ochiluvchi ro'yxat: avval shu
     filial xodimlari, keyin boshqalar; ketgan xodimlar ro'yxatda yo'q; «— bo'sh qoldirish —»). Ishonch belgisi:
     «aniq» / «taxminiy» / «topilmadi».
   - **Bo'limlar**: mavjudga moslangan va **yangi yaratiladigan** bo'lim nomlari.
   - **Qatorlar jadvali** (filtr: hammasi / muammoli): Excel qator №, inv, nomi (Excel va 1C), soni (Excel/1C),
     bo'lim, javobgar, holat, natija («yoziladi», «o'zgarmaydi», «topilmadi», «soni mos emas», «takror inv —
     nomi bo'yicha tanlandi»).
   - Tugmalar: «Import qilish», «Bekor qilish».
3. **Tasdiqlash**: javobgar tanlovlari saqlanadi, hammasi bitta tranzaksiyada yoziladi, natija sahifasi
   (nechta AV o'zgardi, nechta bo'lim yaratildi, o'tkazib yuborilganlar ro'yxati).

## Qoidalar

**Faylni o'qish**: `openpyxl` (`read_only`, `data_only`). «Asosiy reyestr» varag'i yo'q yoki `Inventar raqami`
ustuni topilmasa — tushunarli xato. Bo'sh qatorlar (inv ham, nom ham yo'q) tashlanadi. Inv. raqamsiz qator —
«topilmadi (inv yo'q)».

**AV moslash** (tanlangan filial F ichida):
- Nomzodlar: `AV.inv_raqam == inv` (bo'sh joylar olib tashlangan) va `AVQoldiq(av, F).soni > 0`.
- 1 nomzod → mos. 0 → «topilmadi». >1 → normallashtirilgan nom bo'yicha: aniq teng bo'lsa o'sha; aks holda
  `difflib` o'xshashligi eng yuqori va ≥ 0.6 bo'lgan, boshqalardan aniq ajralgan (farq ≥ 0.1) — aks holda
  «aniqlanmadi (takror inv)».
- Bir AV ga bir necha Excel qatori tushsa (masalan, bir AV ikki xonada) — hammasi shu AV ning taqsimotiga
  aylanadi. Takror inv bilan har Excel qatori nom bo'yicha alohida moslanadi; ikki qator bitta AV ni «olsa» va
  nomi farq qilsa — ikkalasi ham shu AV ga yig'iladi (soni tekshiruvi buni ushlaydi).

**Soni**: AV bo'yicha Excel qatorlari yig'indisi (bo'sh `Miqdori` → AV ning shu filialdagi butun qoldig'i,
agar u AV uchun yagona qator bo'lsa; aks holda «soni yo'q»). Yig'indi `AVQoldiq.soni` ga teng bo'lmasa —
**AV o'tkazib yuboriladi** («soni mos emas: Excel X, 1C Y»), invariant buzilmaydi.

**Holat**: matn normallashtiriladi (`x`→`h`, kichik harf): «nosoz» bor → `nosoz`; «soz» bor yoki bo'sh →
`ishlatilmoqda`; boshqa matn → `ishlatilmoqda` + ogohlantirish.

**Bo'lim**: nom normallashtiriladi (bo'shliqlar, `‘ ’ ʻ ʼ` → `'`, kichik harf). Shu filialdagi bo'limlar
(har qanday daraja, `nomi` bo'yicha; nofaol ham — nofaol bo'lsa faollashtiriladi) bilan solishtiriladi.
Topilmasa yangi ildiz bo'lim yaratiladi (`bolimlar.bolim_saqla`), nomi — Excel'dagi birinchi uchragan yozilishi,
birinchi harfi katta. Bo'sh → bo'limsiz.

**Javobgar (МОЛ)**: ism normallashtiriladi — qavs ichidagisi, raqamlar, `+`, `-` olib tashlanadi, apostroflar
birxillashtiriladi, kichik harf, so'zlar to'plami. Nomzodlar — `ketgan` bo'lmagan xodimlar.
- «aniq»: so'zlar to'plami teng (tartib ahamiyatsiz) va yagona nomzod (shu filial xodimi ustun).
- «taxminiy»: familiya teng va ism prefiksi mos (`Sardor` ~ `Sardorjon`) yoki `difflib` ≥ 0.85 — yagona eng yaxshi.
- aks holda «topilmadi» → bo'sh (foydalanuvchi tanlashi mumkin). Bo'sh Excel ismi → МОЛ'siz.
Foydalanuvchining ko'rib chiqishdagi tanlovi avtomatik taklifdan ustun.

**Izoh**: Excel `Izoh` bo'sh bo'lmasa va AV kartochkasining `izoh` i bo'sh bo'lsa — yoziladi; kartochkada boshqa
izoh bor bo'lsa — o'zgartirilmaydi, ko'rib chiqishda «izoh saqlab qolindi» belgisi. `Lavozimi`, `Hujjat raqami`,
`Qabul qilingan sana`, `O‘lchov birligi` — o'qiladi, lekin yozilmaydi (platformada mos maydon yo'q).

**Yozish (tasdiqlash)**:
- Bitta `transaction.atomic`. Avval `pg_try_advisory_xact_lock(7310001)` (sinxron qulfi) — band bo'lsa
  «1C sinxron ishlayapti, birozdan keyin qayta urinib ko'ring», hech narsa yozilmaydi.
- Filialda **ochiq reviziya** bo'lsa — import rad etiladi (reviziya farqlarini buzmaslik uchun).
- Qoralama yaratilgandan keyin 1C qoldig'i o'zgargan AV'lar qayta tekshiriladi (soni yana mos bo'lishi shart).
- Har AV uchun: shu (AV, F) taqsimot qatorlari pk tartibida `select_for_update`. Joriy taqsimot (bolim, mol,
  holat → soni) va maqsad taqsimot teng bo'lsa — o'zgarmaydi. Aks holda joriy qatorlar maqsadga keltiriladi:
  avval mos «joy»lar saqlanadi, qolgan miqdor ochko'z usulda eski joydan yangi joyga ko'chiriladi; har ko'chirish
  uchun `TaqsimotHarakat(sabab="excel_import", hujjat_izoh="Excel import #<id>: <fayl nomi>")` va `jurnal.yoz`.
  Oxirida Σ = `AVQoldiq.soni` tekshiriladi (xato → butun import bekor).
- Yangi bo'limlar shu tranzaksiyada yaratiladi.
- `ExcelImport.holat = bajarildi`, natija (sonlar va o'tkazib yuborilganlar) saqlanadi. Bajarilgan importni
  qayta tasdiqlab bo'lmaydi; qayta import — yangi yuklash.

**Huquq va xavfsizlik**: yangi `HUQUQLAR["import"] = {admin, hisobchi}`. Har view'da filial
`ruxsat_filial_idlar` bilan tekshiriladi; boshqa foydalanuvchining qoralamasi — ruxsat bo'lsa ko'riladi, lekin
filial ruxsati baribir shart. Faqat `.xlsx`, ≤ 5 MB; fayl diskka saqlanmaydi — o'qilgan qatorlar
`ExcelImport.qatorlar` (JSON) ga yoziladi.

## Ma'lumotlar modeli

Yangi ilova **`importlar`**:

```
ExcelImport
  filial      FK onec.Filial (PROTECT)
  fayl_nomi   char(255)
  kim         FK user (PROTECT)
  yaratildi   datetime
  holat       qoralama | bajarildi | bekor
  qatorlar    JSON  — Excel'dan o'qilgan normallashtirilgan qatorlar (№, inv, nomi, soni, bolim, javobgar, holat, izoh)
  javobgarlar JSON  — {excel_ism: xodim_id | null} (foydalanuvchi tanlovi)
  natija      JSON  — bajarilgandan keyingi hisobot
  bajarildi   datetime null
```

`TaqsimotHarakat.Sabab` ga `EXCEL_IMPORT = "excel_import", "Excel import"` qo'shiladi (migratsiya — faqat choices).

## Quruvchiga qoldirilganlar

- Shablonlar mavjud panel uslubida (CoreUI, `panel/base.html`), sahifalash — ko'rib chiqish jadvali uchun
  muammoli qatorlar birinchi.
- Moslash va yozish mantig'i view'lardan alohida modulda (`importlar/oqish.py`, `moslash.py`, `yozish.py`),
  testlar — haqiqiy 14 fayldan olingan kichik namunaviy `.xlsx` (sintetik, maxfiy ma'lumotsiz) bilan.
- Haqiqiy fayllar bilan quruq sinov lokal bazada (`manage.py` buyrug'i shart emas — ko'rib chiqish sahifasi yetarli).
