from django.urls import path, include

from pricing import auth as app_auth

urlpatterns = [
    path("login/", app_auth.login_view, name="login"),
    path("logout/", app_auth.logout_view, name="logout"),
    path("", include("pricing.urls")),
]
