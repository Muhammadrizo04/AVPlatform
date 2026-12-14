from django.conf import settings
from django.db import models
from django.utils import timezone


class ExcelImport(models.Model):
    """Excel reyestr importi: qoralama (ko'rib chiqish) va natija."""

    class Holat(models.TextChoices):
        QORALAMA = "qoralama", "Qoralama"
        BAJARILDI = "bajarildi", "Bajarildi"
        BEKOR = "bekor", "Bekor qilingan"

    filial = models.ForeignKey("onec.Filial", on_delete=models.PROTECT, related_name="+")
    fayl_nomi = models.CharField(max_length=255)
    kim = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="+")
    yaratildi = models.DateTimeField(default=timezone.now)
    holat = models.CharField(max_length=20, choices=Holat.choices, default=Holat.QORALAMA)
    qatorlar = models.JSONField(default=list)  # [ExcelQator.json()]
    # {excel_ism: {"xodim": int|None, "ishonch": "aniq"|"taxminiy"|"topilmadi"|"tanlandi"}}
    javobgarlar = models.JSONField(default=dict)
    natija = models.JSONField(default=dict, blank=True)
    bajarildi = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-yaratildi", "-id"]

    def __str__(self):
        return f"Excel import #{self.pk}: {self.fayl_nomi}"
