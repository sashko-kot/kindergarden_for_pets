from django.contrib import admin
from django.urls import include, path

from shelter import views


urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.home, name="home"),
    path("booking/", views.create_booking, name="booking"),
    path("api/v1/catalog/", views.booking_catalog_api, name="booking_catalog_api"),
    path("booking/<int:pk>/", views.booking_detail, name="booking_detail"),
    path("account/", views.account, name="account"),
    path("pets/new/", views.pet_create, name="pet_create"),
    path("pets/<int:pk>/edit/", views.pet_update, name="pet_update"),
    path("accounts/register/", views.register, name="register"),
    path("accounts/", include("django.contrib.auth.urls")),
]
