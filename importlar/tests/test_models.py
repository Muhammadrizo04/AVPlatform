import pytest

from hisoblar.models import Rol
from importlar.models import ExcelImport


@pytest.mark.django_db
def test_yaratish(foydalanuvchi, filial_yarat):
    user = foydalanuvchi(Rol.HISOBCHI)
    filial = filial_yarat("F1")
    imp = ExcelImport.objects.create(filial=filial, fayl_nomi="a.xlsx", kim=user)
    assert imp.holat == "qoralama"
    assert imp.qatorlar == []
    assert imp.javobgarlar == {}
    assert imp.natija == {}
    assert imp.bajarildi is None
