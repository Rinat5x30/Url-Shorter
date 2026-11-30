from django.urls import path

from . import views

app_name = "shortener"

urlpatterns = [
    path("", views.index, name="index"),
    path("<slug:code>/", views.redirect_view, name="redirect"),
    path("<slug:code>/qr/", views.qr_view, name="qr"),
    path("<slug:code>/alias/", views.change_code, name="change_code"),
]
