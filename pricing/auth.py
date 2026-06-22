import os
import hmac
import functools

from django.conf import settings
from django.shortcuts import redirect, render


def _creds():
    return (os.environ.get("APP_USERNAME", "admin"),
            os.environ.get("APP_PASSWORD", "frido@2026"))


def check_credentials(username, password):
    user, pwd = _creds()
    if not user or not pwd:
        return False
    return (hmac.compare_digest(str(username or ""), user) and
            hmac.compare_digest(str(password or ""), pwd))


def login_required(view):
    """Redirect to the login page unless the session is authenticated."""
    @functools.wraps(view)
    def wrapped(request, *args, **kwargs):
        if request.session.get("authed"):
            return view(request, *args, **kwargs)
        return redirect("%s?next=%s" % (settings.LOGIN_URL, request.path))
    return wrapped


def login_view(request):
    nxt = request.POST.get("next") or request.GET.get("next") or "/"
    if request.session.get("authed"):
        return redirect(nxt)
    error = False
    if request.method == "POST":
        if check_credentials(request.POST.get("username"), request.POST.get("password")):
            request.session["authed"] = True
            request.session["user"] = (request.POST.get("username") or "").strip()
            request.session.set_expiry(60 * 60 * 8)  # 8 hours
            return redirect(nxt)
        error = True
    return render(request, "registration/login.html",
                  {"form_error": error, "next": request.GET.get("next", "")})


def logout_view(request):
    request.session.flush()
    return redirect(settings.LOGIN_URL)
