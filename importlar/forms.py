from django import forms

from hisoblar.huquqlar import ruxsat_filial_idlar
from onec.models import Filial

MAKS_HAJM = 5 * 1024 * 1024


class YuklashForma(forms.Form):
    filial = forms.ModelChoiceField(queryset=Filial.objects.none(), label="Filial", empty_label="— tanlang —")
    fayl = forms.FileField(label="Excel reyestr (.xlsx, 5 MB gacha)")

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        qs = Filial.objects.filter(qoldiqlar__soni__gt=0).distinct().order_by("nomi")
        idlar = ruxsat_filial_idlar(user)
        if idlar is not None:
            qs = qs.filter(pk__in=idlar)
        self.fields["filial"].queryset = qs
        self.fields["fayl"].widget.attrs["accept"] = ".xlsx"

    def clean_fayl(self):
        fayl = self.cleaned_data["fayl"]
        if not fayl.name.lower().endswith(".xlsx"):
            raise forms.ValidationError("Faqat .xlsx fayl yuklang.")
        if fayl.size > MAKS_HAJM:
            raise forms.ValidationError("Fayl 5 MB dan katta.")
        return fayl
