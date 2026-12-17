# Rollar sozlamasi — dizayn

Sana: 2026-12-14. Holat: foydalanuvchi tasdiqlagan yondashuv («O'zim loyihalasam, shunday qilardim»).

## Maqsad va sabab

Hozir 5 ta rol (admin, hisobchi, HR, rahbar, revizor) va ularning huquqlari kodga qotirilgan
(`hisoblar/huquqlar.py`, `HUQUQLAR`). Yangi lavozim uchun rol kerak bo'lsa yoki mavjud rolga bitta sahifani ochish
kerak bo'lsa — dasturchi kerak. Maqsad: administrator panelning o'zida rol yaratadi, tahrirlaydi, nusxalaydi,
o'chiradi va har rol uchun qaysi bo'lim ochiq/yopiqligini va bo'lim ichida ko'rish / o'zgartirish / qo'shish /
o'chirishni belgilaydi.

## Maqsadlar
- Sozlamalar → «Rollar»: ro'yxat (har rolda nechta foydalanuvchi), «Yangi rol», «Nusxa olish», «O'chirish».
- Rol sahifasi — matritsa: qatorlar = panel bo'limlari, ustunlar = Ko'rish / O'zgartirish / Qo'shish / O'chirish;
  bo'limda yo'q amal uchun katak chiqmaydi. Ostida alohida belgilar (summalar, akt tasdiqlash, mobil reviziya,
  yorliq chop etish).
- Mavjud 5 rol bazaga hozirgi huquqlari bilan ko'chadi — migratsiyadan keyin hech kimning imkoniyati o'zgarmaydi.
- Rol o'zgarishlari jurnalga (`jurnal.Jurnal`) yoziladi: kim, qachon, qaysi belgi qo'shildi/olindi.

## Maqsad emas
- Foydalanuvchiga rolsiz alohida huquq berish (huquq faqat rol orqali).
- Bir foydalanuvchiga bir nechta rol.
- Filial cheklovi rolga ko'chmaydi — avvalgidek foydalanuvchida (`Profil.hamma_filial`, `Profil.filiallar`).
- Yozuv darajasidagi huquq (masalan, «faqat o'zi tuzgan aktlar»).

## Anti-maqsadlar (bo'lsa — muvaffaqiyatsizlik)
- Administrator o'zini yoki hammani qulflab qo'yishi.
- Foydalanuvchilarni boshqarish huquqi bor odam o'ziga administrator huquqini berib olishi.
- Tekshiruv faqat menyuda bo'lib, URL'ni qo'lda yozib kirish mumkin bo'lishi. Har tekshiruv serverda, avvalgidek
  `amal_kerak` / `huquqi_bor` orqali — Excel, PDF, HTMX bo'laklarida ham.
- Migratsiyadan keyin biror rolda biror sahifa ochilib yoki yopilib qolishi.

## Cheklovlar
- PostgreSQL 14 serverda (nulls_distinct yo'q), Python 3.12, Django 5.2. Interfeys o'zbek (lotin); shablonlarda «МОЛ»
  emas, «Javobgar».
- Hozirgi tekshiruv joylari (`amal_kerak`, `huquqi_bor`, `panel/context_processors.py` bayroqlari) saqlanadi —
  faqat amal kalitlari va ularning manbasi o'zgaradi.

## Yondashuvlar
1. **Rol bazada, huquqlar — koddagi amallar katalogidan tanlangan kalitlar ro'yxati (tanlangan).** Kod amallar
   katalogini (kalit, bo'lim, ustun, nom) belgilaydi; rol shu kalitlardan to'plam saqlaydi. Tekshiruv joylari
   o'zgarmaydi. Arzon, xavfsiz, test qilinadi.
2. Django'ning `Group`/`Permission` tizimi. Model bo'yicha add/change/delete — bizning «bo'lim» va «belgilar»
   (summalar, mobil reviziya) ga mos emas, ko'p qo'lda permission yaratish kerak bo'ladi.
3. Har view'ga URL bo'yicha avtomatik huquq. Tugma va HTMX bo'lak darajasidagi tekshiruvlarni qamramaydi.

## Dizayn

### Ma'lumot modeli (`hisoblar`)
- Yangi model `Rol`: `kod` (slug, unique, PK emas — lekin FK `to_field`), `nomi` (unique), `tizim` (bool),
  `huquqlar` (JSONField, amal kalitlari ro'yxati), `yaratildi`.
  - 5 ta mavjud rol `kod` = `admin`, `hisobchi`, `hr`, `rahbar`, `revizor` bilan yaratiladi; nomlari hozirgi
    ko'rinish nomlari (Administrator, Hisobchi, HR, Rahbar, Revizor).
  - `tizim=True` — faqat Administrator: doim **barcha** huquqlar (saqlangan ro'yxatdan qat'i nazar), tahrirlanmaydi,
    o'chirilmaydi, nomi o'zgarmaydi.
  - Yangi rol `kod` — nomdan avtomatik (slugify + kerak bo'lsa raqam), keyin o'zgarmaydi.
- `Profil.rol` — `ForeignKey(Rol, to_field="kod", on_delete=PROTECT)`; ustun qiymatlari (`"admin"` va h.k.) shundayligicha
  qoladi. Standart qiymat — `revizor` (avvalgidek «eng kam huquq»).
- Hozirgi `Rol` TextChoices sinfi kod ichida `RolKod` deb qayta nomlanadi (faqat kodlar uchun konstanta).

### Amallar katalogi (`hisoblar/huquqlar.py`)
Har amal: kalit, bo'lim, ustun (`korish` / `ozgartirish` / `qoshish` / `ochirish` / `belgi`), ko'rinish nomi.
Bo'limlar va amallar (yangi kalitlar **qalin**; qolganlari hozirgi kalit):

| Bo'lim | Ko'rish | O'zgartirish | Qo'shish | O'chirish |
|---|---|---|---|---|
| Bosh sahifa | bosh_sahifa | | | |
| AV ro'yxati | **av_korish** (ro'yxat, kartochka, rasm) | av_tahrir (rasmlar) | | |
| Taqsimot | (AV ko'rish talab qilinadi) | taqsimot (joy/holat, ommaviy, chiqimni qaytarish) | | |
| Bo'limlar | **bolim_korish** | bolim_tahrir | **bolim_qoshish** | **bolim_ochirish** (nofaol qilish) |
| Javobgar shaxslar | **javobgar_korish** (ro'yxat, xodim, ketganlar) | | | |
| Topshirish aktlari | **akt_korish** (ro'yxat, akt, PDF) | | **akt_yaratish** | **akt_bekor** |
| 1C chiqimlari | chiqim_korish | **chiqim_tasdiqlash** | | |
| Reviziyalar | reviziya_korish | reviziya_boshqarish (yakunlash, revizorlar, qaytarish) | **reviziya_ochish** (yangi, komissiya) | **reviziya_bekor** |
| Hisobotlar | hisobot (shu jumladan AV ro'yxati Excel) | | | |
| Excel import | | | import | |
| Sozlamalar | sozlama (umumiy, yorliq o'lchamlari, AV turlari, ulanish, jurnallar) | | | |
| Sinxron | | sinxron («Hozir sinxronla») | | |
| Tizim | tozalash | | | |

Alohida belgilar: pul_korish («Summalarni ko'rish»), **akt_tasdiqlash** («Akt tasdiqlash»), reviziya_otkazish
(«Reviziya o'tkazish (mobil)»), yorliq («Yorliq chop etish»).

- Hozirgi `korish` kaliti yo'qoladi: uni ishlatgan joylar bo'lim kalitiga o'tadi (`vositalar` → av_korish /
  bolim_korish, `mol` → javobgar_korish / akt_korish, `panel._bosh` → istalgan bo'lim ko'rish huquqi).
- `mol_akt` uchga bo'linadi: akt_yaratish (akt_yangi), akt_tasdiqlash (akt_tasdiqla), akt_bekor (akt_bekor);
  shablonlardagi `akt_huquqi` — akt_yaratish; `tasdiqlash_mumkin` — akt_tasdiqlash.
- `bolim_saqla` yangi bo'limda bolim_qoshish, mavjudida bolim_tahrir; `bolim_nofaol` — bolim_ochirish.
- `chiqimlar.tasdiqlash` — chiqim_tasdiqlash (hozir chiqim_korish bilan ochiq); `qaytar` — taqsimot (o'zgarmaydi).
- `reviziya.yangi`, `komissiya_xodimlar`, `komissiya_qator` — reviziya_ochish; `bekor_view` — reviziya_bekor;
  qolgan boshqarish view'lari — reviziya_boshqarish (o'zgarmaydi).

### Migratsiya (huquqlar o'zgarmasligi)
Ma'lumot migratsiyasi 5 rolni hozirgi `HUQUQLAR` dan hisoblangan to'plam bilan yaratadi (migratsiya ichida muzlatilgan
nusxa). Yangi kalitlar eski kalitdan meros oladi:
av_korish, bolim_korish, javobgar_korish, akt_korish ← korish; akt_yaratish, akt_tasdiqlash, akt_bekor ← mol_akt;
bolim_qoshish, bolim_ochirish ← bolim_tahrir; chiqim_tasdiqlash ← chiqim_korish; reviziya_ochish, reviziya_bekor ←
reviziya_boshqarish. Natija: har rol har view'da avvalgi javobni oladi (test bilan tekshiriladi: har view × har rol
— migratsiyadan oldingi kutilgan 200/403 jadvali).

### Qoidalar
- **Bog'liqlik:** bo'limning har qanday huquqi shu bo'limning «Ko'rish» isiz saqlanmaydi (saqlashda olib tashlanadi);
  Taqsimot uchun — av_korish. «Ko'rish» katagi yo'q bo'limlar (Excel import, Sinxron) va alohida belgilar
  bog'liqliksiz. Shablonda «Ko'rish» belgisi olinsa, qatordagi boshqalari ham olinadi (JS), server
  baribir tozalaydi.
- **Administrator:** `tizim=True` rol barcha huquqqa ega; foydalanuvchilar va **rollarni boshqarish faqat
  Administrator rolida** (yoki superuser) — `sozlama` huquqi bor boshqa rol ularni ko'rmaydi (o'ziga admin berib
  olishning oldini olish). Oxirgi faol administratorni boshqa rolga o'tkazib/faolsizlantirib bo'lmaydi; o'zingizdan
  admin rolini olib bo'lmaydi (hozirgi qoida saqlanadi).
- **Kirish:** parol to'g'ri bo'lsa ham rolda birorta bo'lim «Ko'rish» huquqi yoki reviziya_otkazish bo'lmasa sessiya
  ochilmaydi (hozirgi qoidaning umumlashmasi).
- **Kirgandan keyingi sahifa:** bosh_sahifa → bosh sahifa; aks holda bo'lim ko'rish huquqlaridan birinchisi
  (AV ro'yxati, Topshirish aktlari, Javobgarlar, Bo'limlar, Reviziyalar, Hisobotlar, 1C chiqimlari, Excel import);
  hech biri yo'q, lekin reviziya_otkazish bor → mobil reviziya (`/reviziya/m/`).
- **Reviziyaga revizor tanlash:** faol foydalanuvchilar, rolida reviziya_otkazish bor (hozir: revizor/admin/hisobchi
  rol nomi bo'yicha).
- **«Faqat o'z reviziyasi» istisnosi:** Administrator roli (`tizim=True`) yoki superuser — hozirgi «admin».
- **O'chirish:** foydalanuvchisi bor rol o'chirilmaydi (xabar: «N ta foydalanuvchi bu rolda»). Administrator
  o'chirilmaydi. O'chirish — butunlay (rol tarixda jurnal yozuvlari bilan qoladi).
- **Nusxa olish:** «<nom> (nusxa)» nomi bilan yangi rol, huquqlari bir xil, darhol tahrir sahifasiga.
- **Jurnal:** `obyekt_turi="hisoblar.rol"`, maydon `huquq`/`nomi`; eski/yangi — qo'shilgan/olingan amallarning
  ko'rinish nomlari. Yaratish va o'chirish ham yoziladi.
- **Tezlik:** `huquqi_bor` bir so'rov ichida rol to'plamini foydalanuvchi obyektida keshlaydi (`profil__rol`
  select_related); har tekshiruvda qo'shimcha so'rov yo'q.

### Interfeys
- Sozlamalar menyusiga «Rollar» (faqat Administrator). Ro'yxat jadvali: Nomi, Foydalanuvchilar soni, Huquqlar soni,
  amallar (Tahrirlash, Nusxa, O'chirish — tasdiq oynasi bilan, mavjud `data-tasdiq`).
- Rol sahifasi: nom maydoni; matritsa jadvali (sticky sarlavha); «Ko'rish» ustuni birinchi; ostida «Alohida
  huquqlar» kartasi; har katak `title` da nima ochilishini tushuntiradi. Administrator uchun matritsa faqat o'qish
  rejimida (hammasi belgilangan, o'chirilgan checkbox) va izoh.
- Foydalanuvchi formasi: rol tanlovi bazadagi rollardan.
- Admin qo'llanmasiga (`docs/admin-qollanma.md`) «Rollar» bo'limi.

## Quruvchiga qoldirilgan
- Matritsa jadvalining aniq ko'rinishi (mavjud CoreUI uslubida).
- `kod` slug generatsiyasining aniq qoidasi.
- Kutayotgan ishlar (qo'ng'iroqcha) va menyu bayroqlarini yangi kalitlarga moslash — bir xil semantika bilan.

## Mening (Claude) qarorlarim — tekshirib chiqing
1. Foydalanuvchi va rollarni boshqarish faqat Administrator rolida (xavfsizlik).
2. Javobgar shaxslar, Hisobotlar, Sozlamalar — bitta «Ko'rish» katagi (ular ichida qo'shish/o'chirish yo'q yoki 1C'dan).
3. Excel import — bitta «Qo'shish» katagi (sahifaga kirish va import qilish birga).
4. AV ro'yxati Excel yuklab olish avvalgidek «Hisobotlar» huquqida.
