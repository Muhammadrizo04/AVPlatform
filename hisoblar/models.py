from django.conf import settings
from django.db import models

from .katalog import AMALLAR


class RolKod(models.TextChoices):
    """Standart (migratsiya yaratadigan) rollar kodi. Rollarning o'zi — `Rol` jadvalida."""

    ADMIN = "admin", "Administrator"
    HISOBCHI = "hisobchi", "Hisobchi"
    HR = "hr", "HR"
    RAHBAR = "rahbar", "Rahbar"
    REVIZOR = "revizor", "Revizor"


class Rol(models.Model):
    """Panel roli: amallar katalogidan (`hisoblar.katalog.AMALLAR`) tanlangan kalitlar to'plami.

    `tizim=True` (Administrator) — doim barcha huquqlar; tahrirlanmaydi, o'chirilmaydi."""

    ADMIN = RolKod.ADMIN.value
    HISOBCHI = RolKod.HISOBCHI.value
    HR = RolKod.HR.value
    RAHBAR = RolKod.RAHBAR.value
    REVIZOR = RolKod.REVIZOR.value

    kod = models.SlugField(max_length=50, unique=True)
    nomi = models.CharField(max_length=100, unique=True)
    tizim = models.BooleanField(default=False)
    huquqlar = models.JSONField(default=list, blank=True)
    yaratildi = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["pk"]
        verbose_name = "rol"
        verbose_name_plural = "rollar"

    def __str__(self):
        return self.nomi

    def amallar(self) -> set[str]:
        if self.tizim:
            return set(AMALLAR)
        return {k for k in (self.huquqlar or []) if k in AMALLAR}


class Profil(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="profil")
    # Eng kam huquq standart: rol aniq berilmaguncha panelga kirib bo'lmaydi. Ustun nomi va qiymatlari ("admin", ...)
    # avvalgidek — FK rol kodiga.
    rol = models.ForeignKey(
        Rol, to_field="kod", db_column="rol", on_delete=models.PROTECT, default=RolKod.REVIZOR.value,
        related_name="profillar",
    )
    # Belgi yangi filiallarni ham qamraydi. Belgi yo'q va ro'yxat bo'sh = hech qaysi filial ko'rinmaydi.
    hamma_filial = models.BooleanField(default=False)
    filiallar = models.ManyToManyField("onec.Filial", blank=True, related_name="profillar")

    def __str__(self):
        return f"{self.user} ({self.rol.nomi})"

    def get_rol_display(self) -> str:
        """Shablonlar (`profil.get_rol_display`) avvalgidek ishlasin."""
        return self.rol.nomi
