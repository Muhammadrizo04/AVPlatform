import itertools
import uuid
from decimal import Decimal

import pytest

_kod = itertools.count(1)


@pytest.fixture
def av_yarat(db):
    """Fabrika: av_yarat(filial, inv, nomi, soni) -> AV; shu filialda `soni` qoldiq va bitta boshlang'ich
    taqsimot qatori (bo'limsiz, МОЛ'siz, ishlatilmoqda)."""
    from onec.models import AV, AVQoldiq
    from vositalar.models import Holat, Taqsimot

    def yarat(filial, inv, nomi, soni="1"):
        soni = Decimal(str(soni))
        av = AV.objects.create(
            ref_1c=uuid.uuid4(), kod=str(next(_kod)), nomi=nomi, inv_raqam=inv, filial_rekvizit=filial
        )
        AVQoldiq.objects.create(av=av, filial=filial, soni=soni, summa=Decimal("100"))
        if soni > 0:
            Taqsimot.objects.create(av=av, filial=filial, holat=Holat.ISHLATILMOQDA, soni=soni)
        return av

    return yarat


@pytest.fixture
def xodim_yarat(db):
    """Fabrika: xodim_yarat(ism, filial=None, **bayroq) -> onec.Xodim (bayroq: ishdan_bushagan, neaktiv, ...)."""
    from onec.models import Xodim

    def yarat(ism, filial=None, **bayroq):
        return Xodim.objects.create(ref_1c=uuid.uuid4(), ism=ism, filial=filial, **bayroq)

    return yarat
