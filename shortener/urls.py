from django.urls import path

from . import views

app_name = "shortener"

urlpatterns = [
    path("", views.index, name="index"),
    path("<slug:code>/", views.redirect_view, name="redirect"),
]
