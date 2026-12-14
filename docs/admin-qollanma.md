# Asosiy vositalar platformasi — administrator qo'llanmasi

Manzil: <https://av.dsyuksak.uz:8092/> · Qo'llanma administrator roli uchun yozilgan, lekin har bo'limda boshqa rollar
nimani ko'rishi ham aytilgan.

## 1. Platforma nima uchun kerak

1C «КСБ» buxgalteriya hisobini yuritadi: AV (asosiy vosita) qaysi filialda, nechta dona va qancha turadi. Lekin 1C
quyidagilarga javob bermaydi: AV aynan qaysi xonada turibdi, kim javob beradi, ishlayaptimi yoki buzilganmi, oxirgi
marta kim sanagan. Platforma shu bo'shliqni to'ldiradi.

Uchta asosiy qoida bor. Ularni tushunsangiz, qolgan hamma narsa tushunarli bo'ladi.

| Qoida | Ma'nosi |
|---|---|
| **1C — manba** | Nomi, inv. raqami, filiali, soni va summasi 1C'dan keladi. Ular platformada tahrirlanmaydi. Xato bo'lsa, 1C'da tuzatiladi. |
| **Platforma 1C'ga yozmaydi** | Platforma 1C ma'lumotini faqat o'qiydi. Platformada nima qilsangiz ham, 1C o'zgarmaydi. |
| **Taqsimot = 1C qoldig'i** | AV'ning filialdagi donalari bo'limlar va javobgarlar bo'yicha taqsimlanadi. Taqsimot yig'indisi doim 1C qoldig'iga teng bo'lishi kerak. Farq — e'tibor talab qiladigan muammo. |

### Asosiy atamalar

- **AV** — asosiy vosita: kompyuter, stol, mashina va hokazo.
- **Filial** — 1C'dagi filial. Ro'yxati 1C'dan keladi.
- **Bo'lim** — filial ichidagi joy: bino, qavat, xona, ombor. Platformada yaratiladi.
- **Javobgar shaxs** — AV uchun javob beradigan xodim (1C'dagi МОЛ). Xodimlar 1C'dan keladi.
- **Taqsimot qatori** — «shu AV'ning N donasi shu bo'limda, shu javobgarda, shu holatda» degan bitta yozuv.
- **Guruh AV** — bitta 1C yozuvi, lekin bir nechta dona (masalan, 20 ta stul).
- **Holat** — Ishlatilmoqda, Zaxirada, Ta'mirda, Nosoz, Hisobdan chiqarishga, Topilmadi.
- **Bayroq** — tizim avtomatik topadigan muammo belgisi (10-bo'lim).

## 2. Rollar va huquqlar

Rol foydalanuvchiga «Sozlamalar → Foydalanuvchilar»da beriladi. Rollarning o'zi va ularning huquqlari «Sozlamalar →
Rollar»da sozlanadi (13.2-bo'lim): yangi rol yaratish, nusxa olish, huquqlarini o'zgartirish mumkin. Huquq har so'rovda
serverda tekshiriladi, ya'ni menyuda yashirilgan sahifani havola bilan ham ochib bo'lmaydi. Filial cheklovi rolda emas,
foydalanuvchining o'zida; u Excel, PDF va rasmlarga ham amal qiladi.

Quyidagi jadval — standart (dastlabki) 5 rol. Ularni ham «Rollar»da o'zgartirish mumkin (Administratordan tashqari).

| Imkoniyat | Admin | Hisobchi | HR | Rahbar | Revizor |
|---|:-:|:-:|:-:|:-:|:-:|
| Bosh sahifa | ✔ | — | ✔ | ✔ | — |
| AV ro'yxati, kartochka, hisobotlar | ✔ | ✔ | ✔ | ✔ | — |
| Summa va qiymatni ko'rish | ✔ | ✔ | — | ✔ | — |
| Taqsimot, bo'limlar, AV tahriri | ✔ | ✔ | — | — | — |
| QR-yorliq chop etish | ✔ | ✔ | — | — | — |
| Topshirish aktlari | ✔ | ✔ | ✔ | — | — |
| 1C chiqimlarini ko'rish | ✔ | ✔ | ✔ | — | — |
| 1C chiqimlarini tasdiqlash | ✔ | ✔ | — | — | — |
| 1C kirimlarini ko'rish | ✔ | ✔ | ✔ | — | — |
| 1C kirimlarini joylash | ✔ | ✔ | — | — | — |
| Reviziyani ko'rish | ✔ | ✔ | ✔ | ✔ | ✔ |
| Reviziyani ochish va o'tkazish | ✔ | ✔ | — | — | ✔ |
| 1C ma'lumotlarini tozalash | ✔ | — | — | — | — |
| Sozlamalar, 1C sinxron | ✔ | — | — | — | — |
| Foydalanuvchilar va rollar | ✔ | — | — | — | — |

Hisobchi kirganda bosh sahifa emas, AV ro'yxati ochiladi. Revizor kirganda telefon uchun mo'ljallangan «Mening
reviziyalarim» sahifasi ochiladi.

## 3. Kirish va xavfsizlik

- Login va parol bilan kiriladi. **5 marta noto'g'ri urinishdan keyin** kirish **15 daqiqaga bloklanadi**.
- **8 soat harakatsizlikdan** keyin sessiya tugaydi va qayta kirish kerak bo'ladi.
- Ishni tugatganda o'ng yuqoridagi «Chiqish» tugmasini bosing, ayniqsa umumiy kompyuterda.

Yuqori panelda uchta narsa doim ko'rinadi:

- **Bugungi sana va soat.** Oxirgi sinxron vaqti «Sozlamalar → 1C ulanish»da. 1C bilan aloqa uzilsa, sahifa tepasida
  «1C bilan aloqa yo'q» ogohlantirishi chiqadi.
- **Qo'ng'iroqcha — Kutayotgan ishlar**: tasdiq kutayotgan 1C chiqimlari, 1C'da bekor qilingan chiqimlar, tasdiq
  kutayotgan aktlar va siz revizor bo'lgan ochiq reviziyalar. Qizil belgi hali o'qilmagan ishlar sonini ko'rsatadi.
- **Foydalanuvchi va rol.**

## 4. Bosh sahifa

**Nima uchun:** bir qarashda butun kompaniyaning holatini ko'rish uchun.

- Yuqorida to'rtta kartochka: AV soni, qoldiq qiymat, javobgar biriktirilmagan qatorlar, tasdiq kutayotgan 1C chiqimlari.
- Grafiklar: filiallar bo'yicha AV soni, filiallar bo'yicha qiymat, holatlar, AV turlari bo'yicha qiymat.
- **«Bajarilishi kerak»** — bayroqlar soni. Birini bossangiz, shu muammodagi AV'lar ro'yxati ochiladi.
- **AV summasi dinamikasi** — filiallar kesimida har oy oxiridagi summa 1C harakatlaridan tiklanadi. Davrni va filiallarni
  tanlash mumkin; 8 tadan ko'p filial tanlansa, kichiklari «Boshqa N ta filial» chizig'iga yig'iladi.
- **Filiallar kesimi** — har filial bo'yicha soni, boshlang'ich va qoldiq qiymat.

Har kuni ertalab shu sahifadan boshlang: «Bajarilishi kerak» bo'sh bo'lishiga intiling.

## 5. AV ro'yxati

**Nima uchun:** kerakli AV'ni topish va bir nechta AV ustida birdaniga ish qilish uchun.

**Qidiruv va filtrlar:** inv. raqami yoki nomi bo'yicha qidiruv, filial, bo'lim, tur, holat, javobgar, bayroq, «Faqat
ko'p donalilar», «Arxivdagilar». Natija yozishingiz bilan yangilanadi. Tepada umumiy ko'rsatkichlar turadi: AV soni,
javobgarsiz va bo'limsiz qatorlar, 1C bilan mos kelmaganlar.

**Excel:** joriy filtr bo'yicha ro'yxat Excel'ga yuklanadi.

**Ommaviy amallar:** qatorlarni belgilasangiz, pastda amallar paneli chiqadi.

- **Bo'limga ko'chirish** va **Holatni o'zgartirish** — faqat 1 donali va bitta taqsimot qatorli AV'lar uchun. Guruh
  AV'larni kartochkadan, soni bilan o'zgartiring.
- **QR-yorliq chop etish** — hamma AV uchun.

**Arxiv:** barcha filiallarda 1C qoldig'i nolga tushgan AV arxivga o'tadi. U faol ro'yxatlardan chiqadi, tarixi saqlanadi.

## 6. AV kartochkasi

**Nima uchun:** bitta AV haqidagi hamma narsa shu yerda: qayerda, kimda, qanday holatda va nima bo'lgan.

- **Sarlavha:** rasm, nom, inv. raqam, tur, filial, bo'lim, javobgar, holat.
- **Uchta ko'rsatkich:** 1C qoldig'i, Platforma taqsimoti, Farq. Farq 0 bo'lsa, «mos» yoziladi.
- **Joylashuv va javobgar:** taqsimot qatorlari. Har qatorda amallar bor:
  - **Ko'chirish** — tanlangan sonni boshqa bo'limga o'tkazadi.
  - **Holat** — tanlangan son uchun holatni o'zgartiradi.
  - **Moslash** — taqsimot 1C qoldig'idan ortiq bo'lganda chiqadi: ortiqchani qaysi qatordan ayirishni tanlaysiz.
- **Javobgar shaxs bu yerda to'g'ridan-to'g'ri o'zgartirilmaydi** — faqat topshirish akti orqali (8-bo'lim).
- **Tarix:** 1C harakatlari, ko'chirishlar, aktlar, reviziya va o'zgarishlar bitta vaqt chizig'ida. Kim, qachon, nima
  qilgani ko'rinadi.
- **Buxgalteriya:** 1C summasi, dona narxi, qoldiq qiymat, eskirish foizi, muddat tugashi.
- **Platforma ma'lumotlari:** ishga tushgan sana, xizmat muddati, izoh va AV turi uchun qo'shimcha maydonlar.
- **Rasmlar:** jpg yoki png, 15 MB gacha. Birini «Asosiy» qilish mumkin.
- **1C rekvizitlari:** 1C'dan kelgan qo'shimcha ma'lumot, faqat o'qish uchun.

**Amortizatsiya** chiziqli hisoblanadi: ishga tushgan sanadan bugungacha to'liq oylar soni xizmat muddatiga bo'linadi.
Sana yoki xizmat muddati kiritilmagan bo'lsa, «hisoblanmadi» deb yoziladi. Muddatni har AV'ga emas, «AV turlari»da bir
marta kiritish qulay (13.3).

## 7. Bo'limlar

**Nima uchun:** filial ichidagi joylarni belgilash uchun. Ular AV'ni joylashtirish va reviziyani xonama-xona o'tkazish
uchun asos bo'ladi.

1. Filialni tanlang.
2. «Yangi bo'lim qo'shish» formasida nom yozing va «Qayerda joylashgan»ni tanlang. Bo'limlar ichma-ich bo'lishi mumkin:
   «Bosh bino / 2-qavat / Buxgalteriya».
3. Bo'limni bossangiz, unda turgan AV'lar ochiladi. Shu yerdan nomini o'zgartirish yoki boshqa joyga ko'chirish mumkin.
4. Kerak bo'lmagan bo'limni nofaol qiling. Ichida AV bo'lsa, nofaol qilib bo'lmaydi.

## 8. Javobgar shaxslar va topshirish aktlari

**Nima uchun:** har dona AV uchun kim javob berishi hujjat bilan belgilanishi kerak. Shu sababli javobgar faqat akt
orqali almashadi.

**Javobgar shaxslar sahifasi:** xodimlar ro'yxati, filiali, holati, AV soni va qiymati. Xodimni bossangiz, undagi AV'lar
ochiladi. Filial filtri shu filial xodimlarini va shu filialdagi AV'ni ushlab turgan boshqa filial xodimlarini ko'rsatadi;
AV soni, qiymati va tepadagi ko'rsatkichlar ham faqat shu filial bo'yicha chiqadi.
**«Ketgan xodimlardagi AV'lar»** — ishdan bo'shagan, nofaol, 1C'da o'chirilgan yoki topilmagan xodimlarda qolgan AV'lar.
Bu ro'yxat bo'sh bo'lishi kerak.

**Akt oqimi:**

1. «Yangi akt» ni bosing.
2. Topshiruvchini tanlang. Birinchi marta biriktirish uchun «Javobgar shaxsi yo'q qatorlar»ni tanlang.
3. Qatorlarni qidirib belgilang. Guruh AV'da topshiriladigan sonni yozing.
4. Ekran pastidagi panelda qabul qiluvchini tanlang va **«Qoralama aktni yaratish»** ni bosing. Panel qator ko'p bo'lsa ham doim
   ko'rinib turadi. Hozircha hech narsa o'zgarmaydi.
5. Aktni PDF qilib chop eting va imzolating.
6. **«Tasdiqlash»** ni bosing. Faqat shunda javobgar almashadi.

Holatlar: **Qoralama → Tasdiqlangan** yoki **Bekor qilingan**. Tasdiqlangan aktni o'zgartirib bo'lmaydi. Xato bo'lsa,
teskari yo'nalishda yangi akt tuziladi. Tasdiqlashda qabul qiluvchi faol bo'lishi va topshiruvchida kerakli son borligi
tekshiriladi: bitta shart buzilsa, hech narsa o'zgarmaydi.

## 9. 1C chiqimlari

**Nima uchun:** 1C'da AV sotilsa, boshqa filialga o'tkazilsa yoki hisobdan chiqarilsa, platforma buni o'zi qabul qilib
qo'ymaydi. Hisobchi yoki admin tasdiqlamaguncha, donalar joyida turadi. Shunday qilib, hech bir AV hech kim bilmagan
holda yo'qolmaydi.

**Oqim:**

1. Sinxron 1C'dagi chiqim hujjatini olib keladi va u «Kutilmoqda» holatida ro'yxatga tushadi. Tizim turini taxmin qiladi:
   3 kun ichida boshqa filialga kirim bo'lsa — o'tkazish, СписаниеОС bo'lsa — hisobdan chiqarish, qolgan holatda — sotish.
2. Chiqimni oching, turini tekshiring. O'tkazishda qabul qiluvchi filialni tanlang.
3. Har taqsimot qatoridan nechta dona ketganini yozing. Yig'indi hujjatdagi songa teng bo'lishi shart.
4. O'tkazishda ixtiyoriy ravishda yangi bo'lim va holatni tanlash mumkin.
5. Tasdiqlang. Qatorlar kamayadi, hammasi AV tarixiga yoziladi.

**Holatlar:** Kutilmoqda, Tasdiqlangan, 1C'da bekor qilindi, Bekor qilingan.

- Foydalanuvchi chiqimni rad eta olmaydi: chiqim 1C'da bor ekan, uni tasdiqlash kerak. Noto'g'ri bo'lsa, 1C'da tuzating.
- Xato tasdiqlangan bo'lsa, **«Tasdiqni bekor qilish»** donalarni joyiga qaytaradi va chiqim qayta tasdiqlashni kutadi.
- Hujjat tasdiqdan keyin 1C'da soni o'zgarsa, chiqimda «1C'da soni o'zgargan» belgisi chiqadi va u «Kutayotgan ishlar»ga
  tushadi. **«Tasdiqni bekor qilish»** donalarni joyiga qaytaradi, chiqim yangi son bilan qayta tasdiqlashni kutadi.
- Hujjat tasdiqdan keyin 1C'da bekor qilinsa, u «1C'da bekor qilindi» holatiga o'tadi va **«Tasdiqni qaytarish»** AV'ni
  avvalgi bo'lim va javobgariga qo'yadi.

**Amallar tarixi** — kim, qachon, qaysi chiqim ustida nima qilganini ko'rsatadi.

## 10. Bayroqlar va 1C ma'lumotlarini tozalash

**Nima uchun:** tizim muammolarni o'zi topadi, odam ularni qidirib o'tirmaydi. «1C ma'lumotlarini tozalash» sahifasi
faqat admin uchun: muammolar guruhlab ko'rsatiladi, to'liq ro'yxat Excel'ga yuklanadi va tuzatish uchun hisobchiga beriladi.

| Bayroq | Nimani bildiradi | Qayerda tuzatiladi |
|---|---|---|
| Inv. raqam bo'sh | AV'ga inventar raqam berilmagan | 1C |
| Inv. raqam takror | Bir filialda bir xil raqam | 1C |
| Filial rekviziti bo'sh | AV kartochkasida filial ko'rsatilmagan | 1C |
| Taqsimot 1C bilan mos emas | Taqsimot yig'indisi 1C qoldig'iga teng emas | Platforma, AV kartochkasi |
| 1C chiqimi kutilmoqda | Tasdiqlanmagan chiqim bor | Platforma, 1C chiqimlari |
| Bo'limga joylash kerak | Bo'limsiz taqsimot qatori bor | Platforma, Ko'chirish |
| Javobgarsiz | Javobgarsiz taqsimot qatori bor | Platforma, topshirish akti |
| Ketgan xodimda | Javobgar ishdan ketgan | Platforma, topshirish akti |
| Yorlig'i chop etilmagan | QR-yorliq hali chop etilmagan | Platforma, yorliqlar |
| Yorliqni almashtirish kerak | Inv. raqam yoki filial o'zgargan | Platforma, yorliqlar |
| Xizmat muddati tugagan / 6 oyda tugaydi | Amortizatsiya bo'yicha | Ma'lumot uchun |

## 11. QR-yorliqlar

**Nima uchun:** AV'ga yopishtirilgan QR reviziyada uni bir zumda tanib olishga xizmat qiladi.

1. AV ro'yxatidan tanlang yoki kartochkada «QR-yorliq chop etish»ni bosing. Tayyor ro'yxatlar ham bor: «Yorlig'i chop
   etilmaganlar» va «Yorliqni almashtirish kerak bo'lganlar».
2. Yorliq o'lchamini va nusxalar sonini tekshiring. Guruh AV'da nusxa soni standart bo'yicha donalar soniga teng.
3. «PDF yaratish» ni bosing va chop eting. Har yorliq PDF'ning bitta sahifasi, sahifa tanlangan o'lchamda bo'ladi.

QR ichida `DS|<filial kodi>|<inv raqam>` matni yoziladi. Inv. raqami yoki filiali yo'q AV'ni chop etib bo'lmaydi.
Inv. raqam yoki filial 1C'da o'zgarsa, eski yorliq yaroqsiz bo'ladi va AV «Yorliqni almashtirish kerak» ro'yxatiga tushadi.

## 12. Reviziya (inventarizatsiya)

**Nima uchun:** hujjatdagi ma'lumotni joydagi haqiqat bilan solishtirish uchun. Revizor oddiy telefon brauzerida
xonama-xona yuradi va AV'larni belgilaydi.

**1. Ochish.** «Reviziyalar → Yangi reviziya». Filial, ixtiyoriy bo'lim (ichki bo'limlari bilan), revizorlar, izoh va
komissiyani tanlang. Komissiyaga birinchi qo'shilgan xodim rais bo'ladi. Ochilgan paytda kutilgan AV'lar «surati»
olinadi. Bir joyda qamrovi kesishgan ikkinchi ochiq reviziya ochilmaydi. Revizor ro'yxatda bo'lishi uchun foydalanuvchiga
«Revizor» rolini bering.

**2. Sanash (telefonda).** Revizor reviziyani ochib, xonani tanlaydi va QR'ni kamera bilan o'qiydi yoki inv. raqam / nom
bo'yicha qidiradi. Qayta skan qilinsa, soni bittaga oshadi. Kamera faqat HTTPS'da ishlaydi. Bir xonada kutilganlar
hammasi joyida bo'lsa, tez belgilash mumkin: har AV kutilgan holati bilan belgilanadi, «Topilmadi» holatidagilar esa faqat
skanerlab belgilanadi. Xona tugagach, «xona tugadi» belgilanadi. Revizor javobgarsiz AV'ni xodimga
biriktirsa, qoralama akt tuziladi: u tasdiqlangach javobgar almashadi. Aktga faqat shu xonadagi donalar tushadi. Yakunlashda
AV ko'chsa yoki holati o'zgarsa, akt qatori ham unga ergashadi va akt tasdiqlanaveradi.

**3. Vedomost (kompyuterda).** Reviziya sahifasi jonli yangilanadi: Belgilangan / kutilgan, Bo'limlar kesimi (Tugadi,
Sanalmoqda, Boshlanmagan) va guruhlar: topildi, holati boshqa, boshqa joyda, kam / topilmadi, ortiqcha. Vedomostdan
ham AV'ni belgilash, belgini olish yoki qidirib qo'shish mumkin.

**4. Yakunlash.** Kutilgan narsasi bor xonada bironta qayd ham, «xona tugadi» belgisi ham bo'lmasa, reviziyani yakunlab
bo'lmaydi: bunday xonalar sahifa tepasida ko'rsatiladi. Xona chindan bo'sh bo'lsa, «xona tugadi» ni belgilang.
«Yakunlash» bosilganda sanash yopiladi va farqlar **avtomatik** AV'larga yoziladi:

| Natija | Nima bo'ladi |
|---|---|
| Boshqa joyda | AV topilgan xonaga ko'chiriladi |
| Holati boshqa | Holat o'zgartiriladi |
| Kam / topilmadi | Yetishmagan son «Topilmadi» holatiga o'tadi |
| Ortiqcha | Faqat qayd qilinadi: soni 1C'dan keladi, kirim 1C'da qilinadi |

Biror farqni yozib bo'lmasa, sababi vedomostda qator yonida ko'rsatiladi va uni AV kartochkasida qo'lda tuzatish kerak.
Reviziya ochilgandan keyin AV ko'chirilgan, holati yoki soni o'zgargan bo'lsa, uning farqi ham yozilmaydi, chunki farq
eskirgan: kamomad soxta chiqishi mumkin. Javobgar shaxs akti bunga kirmaydi. «Bo'limsiz» joyga ko'chish yozilmaydi, chunki
xona noma'lum.

**5. Qaytarish va bekor qilish.** **Ochiqqa qaytarish** yozilgan farqlarni teskari amal bilan qaytaradi. Yakunlashdan
keyin shu AV bilan boshqa amal bo'lgan bo'lsa, rad etiladi va reviziya yakunlangan holida qoladi. Qamrovi kesishgan ochiq
reviziya yoki shu joylarni keyinroq tekshirgan yakunlangan reviziya bo'lsa ham rad etiladi. **Bekor qilish** — faqat
ochiq reviziya uchun.

**6. Hujjatlar.** Vedomost Excel'ga yuklanadi, **Dalolatnoma** PDF'da komissiya imzolari bilan chiqadi. Kamomad summasi
reviziya ochilgan paytdagi narxda hisoblanadi, shuning uchun qayta chop etilganda o'zgarmaydi.

Holatlar: Ochiq, Yakunlangan, Bekor qilingan. Reviziya natijasi AV tarixida ko'rinadi.

## 13. Sozlamalar (faqat admin)

«Foydalanuvchilar» va «Rollar» bo'limlarini faqat **Administrator** roli ko'radi. Boshqa rolga «Sozlamalar» huquqi
berilsa ham, u bu ikki bo'limga kira olmaydi — o'ziga administrator huquqini berib ololmasligi uchun.

### 13.1. Foydalanuvchilar

**Yangi foydalanuvchi:** login, ism, rol, filiallar va parol. Filiallar ro'yxatidan kerakli filiallarni belgilang yoki
**«Hamma filial»** tugmasini bosing: u 1C'dan keyin qo'shiladigan yangi filiallarni ham ochadi. **Hech biri tanlanmasa,
foydalanuvchi hech qaysi filialni ko'rmaydi.** Ro'yxatda bunday foydalanuvchining filiali qizil «yo'q» bo'lib chiqadi.

Parol juda oddiy, faqat raqamlardan iborat yoki loginga o'xshash bo'lmasligi va kamida 8 belgi bo'lishi kerak.

**Tahrirlash:** rol, filiallar, «Faol» belgisi. Yangi parol maydoni bo'sh qolsa, parol o'zgarmaydi. Parol qiymati
jurnalga yozilmaydi. Xodim ketganda foydalanuvchini o'chirmang, «Faol» belgisini oling: tarix saqlanadi. O'zingizni
faolsizlantira olmaysiz va o'z admin rolingizni olib tashlay olmaysiz. **Oxirgi faol administratorni** boshqa rolga
o'tkazib yoki faolsizlantirib bo'lmaydi — avval boshqa foydalanuvchiga Administrator rolini bering.

### 13.2. Rollar

Ro'yxatda har rolning nomi, unda nechta foydalanuvchi borligi va nechta huquq belgilangani ko'rinadi.

**Yangi rol:** «Yangi rol» → nom → huquqlarni belgilang → «Saqlash». Tayyor rolga o'xshash rol kerak bo'lsa,
ro'yxatda **«Nusxa»** ni bosing: «<nom> (nusxa)» nomi bilan bir xil huquqli rol yaratiladi va darhol tahrirga ochiladi.

**Huquqlar matritsasi.** Qatorlar — panel bo'limlari (Bosh sahifa, AV ro'yxati, Taqsimot, Bo'limlar, Javobgar
shaxslar, Topshirish aktlari, 1C chiqimlari, 1C kirimlari, Reviziyalar, Hisobotlar, Excel import, Sozlamalar,
Sinxron, Tizim). Ustunlar:

- **Ko'rish** — bo'lim menyuda chiqadi va ochiladi (ro'yxat, sahifa, PDF).
- **O'zgartirish** — mavjud yozuvni o'zgartirish (masalan, AV rasmlari, bo'lim nomi, chiqimni tasdiqlash, kirimni
  joylash, reviziyani yakunlash).
- **Qo'shish** — yangi yozuv (yangi bo'lim, yangi akt, yangi reviziya, Excel import).
- **O'chirish** — bo'limni nofaol qilish, aktni yoki reviziyani bekor qilish.

Bo'limda yo'q amal uchun katak chiqmaydi. Katak ustiga sichqonchani olib borsangiz, nima ochilishi yoziladi.
Bo'limning boshqa huquqlari **«Ko'rish»siz saqlanmaydi**: «Ko'rish» olinsa, qatordagi boshqalar ham olinadi
(Taqsimot uchun — «AV ro'yxati»ni ko'rish). **Alohida huquqlar**: summalarni ko'rish, akt tasdiqlash, reviziya
o'tkazish (telefon), yorliq chop etish.

O'zgarish foydalanuvchining **keyingi** sahifa ochishidan kuchga kiradi (qayta kirish shart emas). Rol yaratish,
nomi va huquqlari o'zgarishi, o'chirilishi «O'zgarishlar jurnali»ga yoziladi.

Kirgandan keyin ochiladigan sahifa: Bosh sahifa huquqi bo'lsa — Bosh sahifa; aks holda AV ro'yxati, Topshirish
aktlari, Javobgarlar yoki Bo'limlardan birinchisi; ular yo'q, lekin «Reviziya o'tkazish» bo'lsa — telefon sahifasi;
keyin Reviziyalar, Hisobotlar, 1C chiqimlari, 1C kirimlari, Excel import. Birorta ham bo'lim ochiq bo'lmagan rol
bilan tizimga kirib bo'lmaydi.

**O'chirish:** faqat foydalanuvchisi yo'q rol o'chadi (aks holda «N ta foydalanuvchi bu rolda» xabari chiqadi —
avval ularni boshqa rolga o'tkazing).

**Administrator** — tizim roli: doim barcha huquqlarga ega (keyin qo'shiladigan bo'limlarga ham), tahrirlanmaydi va
o'chirilmaydi; uning sahifasi faqat ko'rish uchun.

Yangilanishdan keyin serverda `python manage.py migrate` bajarilishi shart: u standart 5 rolni avvalgi huquqlari
bilan bazaga yozadi.

### 13.3. AV turlari

Turlar 1C'dan keladi. «Sozlash»da ikkita narsa kiritiladi:

- **Xizmat muddati, oy** — shu turdagi AV'larning amortizatsiyasi uchun.
- **Qo'shimcha maydonlar** — kartochkada chiqadigan maydonlar: kalit, nom, tip (matn, son, sana, tanlov, xotira),
  majburiylik, tanlov qiymatlari. Masalan, kompyuterlar uchun protsessor va xotira.

Maydonlar faqat aynan shu turga tegishli. 1C'da kompyuterlar bir nechta turda bo'lsa, maydonlarni bir turda saqlang,
keyin shu sahifadagi **«Maydonlarni boshqa turlarga nusxalash»** bo'limida kerakli turlarni belgilang. Turda bor
maydonlar, xizmat muddati va kartochkalardagi qiymatlar o'zgarmaydi, faqat yetishmagan maydonlar qo'shiladi.

Maydonlar kodda emas, bazada saqlanadi, shuning uchun `git pull` ularni serverga olib bormaydi. Tayyor kompyuter
maydonlari `deploy/turi_maydonlari.json` da: serverda `venv\Scripts\python.exe manage.py turi_maydonlarini_yukla`
ularni qo'shadi, bor maydonlarga tegmaydi.

### 13.4. Umumiy

- **Kompaniya nomi** — hujjatlarda chiqadi.
- **Reviziyani faqat uni ochgan kishi va biriktirilgan revizorlar o'zgartira oladi** — yoqilsa, boshqa hisobchi va
  revizorlar begona reviziyani faqat ko'radi. Administrator bu cheklovga bo'ysunmaydi.

### 13.5. Yorliq o'lchamlari

Printerdagi yorliq qog'oziga mos o'lchamlar: nomi, eni (20–120 mm), bo'yi (15–120 mm), Faol, Standart. Chop etishda
standart o'lcham oldindan tanlangan bo'ladi.

### 13.6. 1C ulanish

Manzil, login, oxirgi muvaffaqiyatli sinxron va ketma-ket xatolar soni ko'rinadi. Manzil va parol serverdagi `.env`
faylida saqlanadi, sahifada parol ko'rsatilmaydi. **«Hozir sinxronlash»** navbatdagi soatni kutmasdan yangilaydi: 1C'da
biror narsa o'zgartirilgan bo'lsa va natijani darhol ko'rish kerak bo'lsa bosing.

### 13.7. Sinxron jurnali

Har sinxron: boshlangan va tugagan vaqti, natijasi, to'liq yoki oddiyligi va xato matni.

- **Har soatda** oddiy sinxron: ma'lumotnomalar va oxirgi 45 kundagi harakatlar.
- **Har kecha 03:02 da** to'liq sinxron: barcha harakatlar.
- Har sinxron bitta tranzaksiyada ishlaydi. 1C javob bermasa yoki xato bersa, hech narsa o'zgarmaydi: eski ma'lumot
  qoladi, jurnalga xato yoziladi.
- Bir vaqtda faqat bitta sinxron ishlaydi. Band bo'lsa, «Sinxron hozir ishlayapti» xabari chiqadi.
- 1C javobi shubhali bo'lsa, sinxron hech narsa yozmay xato bilan tugaydi: qoldiq qatorlari 20% dan ko'p kamaygan yoki
  taqsimoti bor filial javobda yo'q. Bu bo'lim va javobgar shaxs ma'lumotini yo'qotishdan himoya qiladi. Avval 1C'ni
  tekshiring. O'zgarish haqiqiy bo'lsa (masalan, filial yopilgan), serverda bir marta
  `venv\Scripts\python.exe manage.py sinxron --toliq --majburiy` ni bajaring.
- 1C qoldig'i 0 bo'lgan AV soatlik sinxronda o'chirilmaydi: chiqim hujjati 45 kundan eski sanada bo'lishi mumkin. Kechasi
  to'liq sinxron hujjatni topsa, chiqim tasdiq kutadi; hujjat bo'lmasa, AV shunda taqsimotdan chiqadi. Shu vaqtgacha u
  «Taqsimot 1C bilan mos emas» bo'lishi mumkin.

**Sinxron nima qiladi:** 1C'da AV ko'paysa, yangi donalar bo'limsiz va javobgarsiz qatorga tushadi («Bo'limga joylash
kerak»). Kamaysa, avval shu qatordan ayiriladi, yetmasa AV «Taqsimot 1C bilan mos emas»ga tushadi. Xodim ketsa, u
javobgar bo'lgan qatorlar «Ketgan xodimda»ga o'tadi. Inv. raqam o'zgarsa, «Yorliqni almashtirish kerak» bo'ladi.

### 13.8. O'zgarishlar jurnali

Platformadagi har o'zgarish: qachon, kim, qaysi obyekt, qaysi maydon, eski va yangi qiymat. Biror narsa kutilmaganda
o'zgargan bo'lsa, birinchi shu yerga qarang.

## 14. Hisobotlar

Hammasi Excel'ga yuklanadi va chop etiladi. Qaydnomalarda **summali** va **summasiz** chop etish bor.

- **Kesim** — AV soni, boshlang'ich va qoldiq qiymat: filial, bo'lim yoki AV turi bo'yicha.
- **Javobgar qaydnomasi** — xodimdagi AV'lar. «Hammasi» chop etilsa, har xodim alohida varaqdan, o'z imzo qatori bilan
  chiqadi.
- **Bo'lim qaydnomasi** — filial yoki bo'limdagi AV'lar. Bo'lim tanlansa, ichki bo'limlari ham kiradi.
- **Xizmat muddati** — muddati tugagan va 6 oyda tugaydigan AV'lar. Ro'yxat chiqishi uchun xizmat muddatlari kiritilgan
  bo'lishi kerak (13.3).
- **Xususiyat bo'yicha qidiruv** — kartochkaga kiritilgan qo'shimcha maydonlar bo'yicha: masalan, 16 GB RAMli noutbuklar
  nechta, qaysi filialda va kimda. Tanlovlar yonida dona soni chiqadi. «16 GB» tanlansa, «16 GB (8 + 8)» ham kiradi,
  Storage'da esa shu hajm bor barcha AV'lar chiqadi. Kartochkada to'ldirilmagan AV'lar sanalmaydi, ularning soni alohida
  ko'rsatiladi. Ro'yxat Excel'ga yuklanadi.

## 15. Administratorning ish tartibi

**Har kuni**

1. «Sozlamalar → 1C ulanish»da oxirgi sinxron vaqti yangi ekanini tekshiring.
2. Qo'ng'iroqchadagi kutayotgan ishlarni ko'ring.
3. Bosh sahifadagi «Bajarilishi kerak» sonlarini ko'ring.

**Har hafta**

1. «1C ma'lumotlarini tozalash»dan Excel olib, hisobchiga bering.
2. «Ketgan xodimlardagi AV'lar» ro'yxatini tekshiring.
3. Sinxron jurnalida xatolar yo'qligini ko'ring.

**Yangi xodim kelganda:** foydalanuvchi yarating, rol bering va filiallarini belgilang.

**Xodim ketganda:** foydalanuvchining «Faol» belgisini oling, undagi AV'larni akt bilan boshqa xodimga topshiring.

## 16. Muammolar va yechimlar

| Holat | Sabab | Nima qilish kerak |
|---|---|---|
| «1C bilan aloqa yo'q» | Server 1C'ga ulana olmayapti | «Sinxron jurnali»dagi xato matnini ko'ring, 1C ishlayotganini tekshiring. Platforma eski ma'lumot bilan ishlashda davom etadi |
| Jurnalda «qoldiq qatorlari keskin kamaydi» yoki «taqsimoti bor filial yo'q» | 1C javobi chala yoki 1C'da katta o'zgarish bo'lgan | 1C'ni tekshiring. O'zgarish haqiqiy bo'lsa, serverda `manage.py sinxron --toliq --majburiy` ni bajaring |
| Foydalanuvchi kira olmayapti | 5 marta noto'g'ri parol | 15 daqiqa kuting yoki yangi parol bering. «Faol» belgisini ham tekshiring |
| AV'da «Farq» bor | Taqsimot va 1C qoldig'i teng emas | Kartochkada «Moslash»dan foydalaning yoki kutayotgan 1C chiqimini tasdiqlang |
| Foydalanuvchi AV'ni ko'rmayapti | Filial cheklovi | Foydalanuvchi filiallarini tekshiring |
| HR'da summalar yo'q | Bu to'g'ri | HR'da `pul_korish` huquqi yo'q |
| Amortizatsiya hisoblanmadi | Sana yoki muddat yo'q | Ishga tushgan sana va AV turi muddatini kiriting |
| Xizmat muddati hisoboti bo'sh | Muddatlar kiritilmagan | «AV turlari»da xizmat muddatini kiriting |
| AV nomi yoki summasi xato | Bu 1C ma'lumoti | 1C'da tuzating, keyingi sinxronda o'zgaradi |
| Revizor telefonida kamera ochilmayapti | HTTPS yoki brauzer ruxsati yo'q | https manzildan oching, kameraga ruxsat bering yoki inv. raqam bilan qidiring |
| Revizor yangi reviziyada ro'yxatda yo'q | Rol berilmagan | «Foydalanuvchilar»da «Revizor» rolini bering |

## 17. Zaxira

Har kecha 02:30 da ma'lumotlar bazasi va rasmlar serverda zaxiralanadi, zaxiralar 14 kun saqlanadi. Server va tiklash
tartibi: [ishga-tushirish-windows.md](ishga-tushirish-windows.md).

## 18. Excel import

**Nima uchun:** eski Excel reyestrlardagi bo'lim/xona, javobgar (МОЛ) va holatni AV'larga birdaniga yozish uchun.
Import yangi AV yaratmaydi va 1C ma'lumotini o'zgartirmaydi.

**Kim foydalanadi:** admin va hisobchi — faqat o'z filiallarida. Boshqa filialning importini ochib bo'lmaydi.

**Qadamlar**
1. Panel → «Excel import». Filialni tanlang va `.xlsx` faylni yuklang (ko'pi bilan 5 MB; fayl diskka saqlanmaydi).
   «Asosiy reyestr» varag'ida «Inventar raqami», «Asosiy vosita», «Miqdori», «Joylashgan bo'lim/xona»,
   «Javobgar shaxs F.I.Sh.» va «Holati» ustunlari bo'lishi shart («Izoh» ixtiyoriy); biri yo'q bo'lsa fayl rad etiladi.
2. Ko'rib chiqish sahifasida xulosa chiqadi: yoziladi, o'zgarmaydi, soni mos emas, topilmadi. Muammoli qatorlar
   birinchi turadi («Faqat muammolilar» filtri bor). Excel'dagi yangi bo'limlar ham shu yerda ko'rinadi.
   Yoziladigan har AV yonida hozirgi taqsimoti («Joriy: bo'lim · javobgar · holat (soni)») chiqadi; import mavjud javobgarni
   olib tashlasa yoki «topilmadi», «ta'mirda», «zaxirada», «hisobdan chiqarishga» holatini o'zgartirsa —
   «Javobgar/holat o'zgaradi» belgisi va xulosada ularning soni.
3. Javobgarlarni tanlang: har bir Excel'dagi ism uchun taklif qilingan xodim (aniq / taxminiy / topilmadi) ko'rsatiladi.
   Xodimni ro'yxatdan o'zgartiring yoki bo'sh qoldiring. «Saqlash» tanlovni saqlaydi.
4. «Import qilish»ni bosing. Natija (yozildi, o'zgarmadi, o'tkazib yuborilganlar sababi bilan) shu sahifada qoladi.
   Qoralamani «Bekor qilish» bilan tashlab yuborish mumkin; bajarilgan importni bekor qilib bo'lmaydi.

**Nima yoziladi:** AV'ning bo'limi/xonasi, javobgari (МОЛ) va holati; Excel izohi — faqat kartochkaning izohi bo'sh
bo'lsa. Excel'dagi yangi bo'limlar filialda avtomatik yaratiladi (nofaol bo'lim qayta yoqiladi).

**Nima yozilmaydi:** 1C maydonlari (nomi, inv. raqam, soni, qiymat). Excel'dagi «Lavozimi», «Hujjat raqami» va
«Qabul qilingan sana» ustunlari ham olinmaydi.

**Qoidalar**
- Inv. raqam faqat tanlangan filial ichida qidiriladi. Inv. raqam takrorlansa, qator nom bo'yicha aniqlanadi; aniqlanmasa yozilmaydi.
- Excel'dagi soni 1C qoldig'iga teng bo'lmagan AV o'tkazib yuboriladi (Taqsimot yig'indisi 1C qoldig'iga teng turishi shart).
  «Miqdori» son sifatida o'qilmasa (matn, 3 kasrdan ko'p) — AV «Soni o'qilmadi» sababi bilan o'tkaziladi.
- Nofaol bo'lim faqat uning barcha yuqori bo'limlari faol bo'lsa qayta yoqiladi; aks holda shu nomli yangi bo'lim
  yaratiladi. 255 belgidan uzun bo'lim nomi qisqartiriladi.
  1C qoldig'i qoralama tuzilgandan keyin o'zgargan bo'lsa ham, yozish paytida qayta tekshiriladi.
- Filialda topilmagan qatorlar ro'yxat qilib ko'rsatiladi; ular yozilmaydi.
- Filialda ochiq reviziya bo'lsa yoki 1C sinxron ishlayotgan bo'lsa, import rad etiladi: reviziyani yakunlang yoki
  sinxron tugashini kuting va qayta bosing.
- Ishdan ketgan xodimni javobgar qilib bo'lmaydi: tanlovda ham, yozish paytida ham tekshiriladi.
- Importni qayta bajarish xavfsiz: faqat farq qilgan joylar o'zgaradi, ikki marta bosish qayta yozmaydi.
- Har o'zgarish AV tarixida «Excel import #N» sababi bilan qoladi.

**Amaliy eslatma:** eski Excel fayllardagi javobgar ismlarining ko'pi 1C xodimlar ro'yxatida yo'q. Ularni qo'lda
tanlang yoki bo'sh qoldiring. Bo'sh qolgan AV'lar javobgarsiz qoladi — keyin ularga javobgarni topshirish akti orqali
biriktiring (8-bo'lim).
