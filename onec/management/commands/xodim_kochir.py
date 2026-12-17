from django.core.management.base import BaseCommand, CommandError

from onec.xodim_kochirish import KochirishXato, kochir, mosliklar


class Command(BaseCommand):
    help = (
        "Xodim manbasi «Клиентлар (Ходим)» ga o'tgach: 1C'da yo'q bo'lgan eski xodimlarga bog'langan taqsimot, "
        "qoralama akt, ochiq reviziya, qoralama import va lavozimni ism bo'yicha topilgan yangi xodimga ko'chiradi. "
        "Avval `sinxron` ishga tushirilgan bo'lsin. Bayroqsiz — faqat hisobot."
    )

    def add_arguments(self, parser):
        parser.add_argument("--yoz", action="store_true", help="Ko'chirishni bajarish (bayroqsiz faqat hisobot)")
        parser.add_argument("--taxminiy", action="store_true", help="«taxminiy» mosliklarni ham qo'llash")
        parser.add_argument(
            "--juft", action="append", default=[], metavar="ESKI_ID=YANGI_ID",
            help="Qo'lda moslik (bir necha marta berish mumkin)",
        )

    def handle(self, *args, yoz, taxminiy, juft, **opts):
        qolda = {}
        for j in juft:
            try:
                e, y = (int(s) for s in j.split("="))
            except ValueError:
                raise CommandError(f"--juft noto'g'ri: {j!r} (kerak: ESKI_ID=YANGI_ID)") from None
            qolda[e] = y
        try:
            royxat = mosliklar(qolda)
        except KochirishXato as xato:
            raise CommandError(str(xato)) from None

        guruh = {"aniq": [], "qolda": [], "taxminiy": [], "topilmadi": []}
        for m in royxat:
            guruh[m.ishonch].append(m)
        for nom in ("aniq", "qolda", "taxminiy", "topilmadi"):
            if not guruh[nom]:
                continue
            self.stdout.write(f"\n== {nom} ({len(guruh[nom])})")
            for m in guruh[nom]:
                fil = m.eski.filial.nomi if m.eski.filial else "—"
                yangi = f"{m.yangi.ism} (#{m.yangi.pk}, {m.yangi.filial.nomi if m.yangi.filial else '—'})" if m.yangi else "—"
                self.stdout.write(f"  #{m.eski.pk} {m.eski.ism} [{fil}], bog'lanish {m.bog_soni}  ->  {yangi}")

        qollanadi = len(guruh["aniq"]) + len(guruh["qolda"]) + (len(guruh["taxminiy"]) if taxminiy else 0)
        self.stdout.write(
            f"\nJami eski xodim: {len(royxat)}; qo'llanadi: {qollanadi}"
            + ("" if taxminiy else f" (taxminiy {len(guruh['taxminiy'])} ta — `--taxminiy` yoki `--juft` bilan)")
        )
        if not yoz:
            self.stdout.write("Hisobot. Yozish uchun: --yoz")
            return
        try:
            natija = kochir(royxat, taxminiy=taxminiy)
        except KochirishXato as xato:
            raise CommandError(str(xato)) from None
        self.stdout.write(self.style.SUCCESS(
            "Ko'chirildi: xodim {xodim}, taqsimot qatori {taqsimot} (birlashdi {birlashdi}), akt {akt}, "
            "reviziya {reviziya}, import {import}, lavozim {lavozim}".format(**natija)
        ))
