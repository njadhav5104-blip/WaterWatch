from django.urls import path

from api import views

urlpatterns = [
    path("auth/register/", views.register_view, name="api-register"),
    path("auth/login/", views.login_view, name="api-login"),

    path("logs/", views.add_usage_view, name="api-add-usage"),
    path("logs/daily/", views.daily_report_view, name="api-daily-report"),
    path("logs/monthly/", views.monthly_report_view, name="api-monthly-report"),
    path("logs/<str:log_id>/", views.usage_detail_view, name="api-usage-detail"),

    path("tips/", views.tips_view, name="api-tips"),
]
