from django.urls import path

from . import rollar, sozlamalar, views

app_name = "panel"

urlpatterns = [
    path("", views.bosh, name="bosh"),
    path("dinamika/", views.dinamika, name="dinamika"),
    path("ishlar/oqildi/", views.ishlar_oqildi, name="ishlar_oqildi"),
    path("sozlamalar/foydalanuvchilar/", sozlamalar.foydalanuvchilar, name="foydalanuvchilar"),
    path("sozlamalar/foydalanuvchilar/<int:pk>/", sozlamalar.foydalanuvchi_tahrir, name="foydalanuvchi_tahrir"),
    path("sozlamalar/rollar/", rollar.rollar, name="rollar"),
    path("sozlamalar/rollar/yangi/", rollar.rol_yangi, name="rol_yangi"),
    path("sozlamalar/rollar/<int:pk>/", rollar.rol_tahrir, name="rol_tahrir"),
    path("sozlamalar/rollar/<int:pk>/nusxa/", rollar.rol_nusxa, name="rol_nusxa"),
    path("sozlamalar/rollar/<int:pk>/ochir/", rollar.rol_ochir, name="rol_ochir"),
    path("sozlamalar/av-turlari/", sozlamalar.av_turlari, name="av_turlari"),
    path("sozlamalar/av-turlari/<int:pk>/", sozlamalar.av_turi_tahrir, name="av_turi_tahrir"),
    path("sozlamalar/av-turlari/<int:pk>/nusxa/", sozlamalar.av_turi_nusxa, name="av_turi_nusxa"),
    path("sozlamalar/umumiy/", sozlamalar.umumiy, name="umumiy"),
    path("sozlamalar/yorliq-olchamlari/", sozlamalar.yorliq_olchamlari, name="yorliq_olchamlari"),
    path("sozlamalar/yorliq-olchamlari/<int:pk>/", sozlamalar.yorliq_olchami_tahrir, name="yorliq_olchami_tahrir"),
    path("sozlamalar/ulanish/", sozlamalar.ulanish, name="ulanish"),
    path("sozlamalar/ulanish/sinxronla/", sozlamalar.hozir_sinxronla, name="hozir_sinxronla"),
    path("sozlamalar/sinxron-jurnal/", sozlamalar.sinxron_jurnal, name="sinxron_jurnal"),
    path("sozlamalar/jurnal/", sozlamalar.jurnal, name="jurnal"),
]
