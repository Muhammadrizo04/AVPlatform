from django.urls import path

from . import views

app_name = "kirimlar"

urlpatterns = [
    path("", views.royxat, name="royxat"),
    path("joyla/<int:av>/<int:filial>/", views.joyla, name="joyla"),
]
