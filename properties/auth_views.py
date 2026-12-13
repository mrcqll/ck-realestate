from django.contrib.auth import login
from django.contrib.auth.forms import AuthenticationForm
from django.core.exceptions import ValidationError
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

GENERIC_ERROR = "Unable to sign in with those credentials."
DASHBOARD_PERMISSION = "properties.view_property"


def can_use_dashboard(user):
    """Same rule the dashboard enforces: staff who can view properties."""
    return user.is_staff and user.has_perm(DASHBOARD_PERMISSION)


class RealtorLoginForm(AuthenticationForm):
    error_messages = {"invalid_login": GENERIC_ERROR, "inactive": GENERIC_ERROR}

    def confirm_login_allowed(self, user):
        super().confirm_login_allowed(user)
        if not can_use_dashboard(user):
            raise ValidationError(GENERIC_ERROR, code="invalid_login")


def realtor_login(request):
    if request.user.is_authenticated and can_use_dashboard(request.user):
        return redirect("realtor_dashboard")

    form = RealtorLoginForm(request, data=request.POST if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        login(request, form.get_user())
        next_url = request.POST.get("next", "")
        if url_has_allowed_host_and_scheme(
            next_url, allowed_hosts={request.get_host()}, require_https=request.is_secure()
        ):
            return redirect(next_url)
        return redirect("realtor_dashboard")

    return render(request, "properties/login.html", {
        "form": form,
        "next": request.GET.get("next", ""),
    })
