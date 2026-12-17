from django.urls import path

from . import views

app_name = "importlar"

urlpatterns = [
    path("", views.yuklash, name="yuklash"),
    path("<int:pk>/", views.korib, name="korib"),
    path("<int:pk>/bajar/", views.bajar_view, name="bajar"),
    path("<int:pk>/bekor/", views.bekor, name="bekor"),
]
