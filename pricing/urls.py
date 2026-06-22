from django.urls import path
from . import views

app_name = "pricing"

urlpatterns = [
    path("", views.index, name="index"),
    path("api/products/", views.products_api, name="products_api"),
    path("upload-cogs/", views.upload_cogs, name="upload_cogs"),
]
