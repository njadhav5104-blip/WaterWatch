"""
api/pages.py

Thin server-rendered views for the frontend templates. These pages are
mostly static shells — actual data (logs, reports, tips) is fetched
client-side via JavaScript `fetch()` calls to the DRF API, using the
auth token stored in the browser's localStorage after login.
"""

from django.shortcuts import redirect, render


def login_page(request):
    return render(request, "login.html")


def register_page(request):
    return render(request, "register.html")


def logout_view(request):
    # Token/localStorage is cleared client-side; this just returns to login.
    return redirect("login-page")


def dashboard_page(request):
    return render(request, "dashboard.html")


def log_form_page(request):
    return render(request, "log_form.html")


def monthly_dashboard_page(request):
    return render(request, "monthly_dashboard.html")


def tips_page(request):
    return render(request, "tips.html")
