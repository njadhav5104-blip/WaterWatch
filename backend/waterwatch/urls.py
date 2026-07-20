"""WaterWatch URL configuration — wires together the API and the frontend pages."""

from django.contrib import admin
from django.urls import include, path

from api import pages

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("api.urls")),

    # Frontend (server-rendered templates)
    path("", pages.dashboard_page, name="home"),
    path("login/", pages.login_page, name="login-page"),
    path("register/", pages.register_page, name="register-page"),
    path("logout/", pages.logout_view, name="logout-page"),
    path("dashboard/", pages.dashboard_page, name="dashboard-page"),
    path("log/", pages.log_form_page, name="log-form-page"),
    path("monthly/", pages.monthly_dashboard_page, name="monthly-page"),
    path("tips/", pages.tips_page, name="tips-page"),
]
