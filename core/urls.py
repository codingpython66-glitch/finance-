from django.urls import path
from . import views

urlpatterns = [
    # Common Pages (Part 1 & 4)
    path("", views.home, name="home"),
    path("register/", views.register_view, name="register"),
    path("login/", views.login_view, name="login"),
    path("forgot-password/", views.forgot_password, name="forgot_password"),
    path("logout/", views.logout_view, name="logout"),
    path("dashboard/", views.dashboard_redirect, name="dashboard_redirect"),
    path("about/", views.about, name="about"),
    path("contact/", views.contact, name="contact"),
    path("faq/", views.faq, name="faq"),
    path("privacy/", views.privacy, name="privacy"),

    # Investor Dashboard (10 Sections)
    path("investor/", views.investor_home, name="investor_home"),
    path("investor/profile/", views.investor_profile, name="investor_profile"),
    path("investor/birth-details/", views.investor_birth_details, name="investor_birth_details"),
    path("investor/birth-chart/", views.investor_birth_chart, name="investor_birth_chart"),
    path("investor/questionnaire/", views.investor_questionnaire, name="investor_questionnaire"),
    path("investor/behavioral/", views.investor_behavioral, name="investor_behavioral"),
    path("investor/performance/", views.investor_performance, name="investor_performance"),
    path("investor/research/", views.investor_research, name="investor_research"),
    path("investor/reports/", views.investor_reports, name="investor_reports"),
    path("investor/reports/download/<str:report_type>/", views.investor_download_report, name="investor_download_report"),
    path("investor/settings/", views.investor_settings, name="investor_settings"),

    # Admin Dashboard (8 Modules)
    path("admin-panel/", views.admin_home, name="admin_home"),
    path("admin-panel/investors/", views.admin_investors, name="admin_investors"),
    path("admin-panel/birth-chart/", views.admin_birth_chart, name="admin_birth_chart"),
    path("admin-panel/financial/", views.admin_financial, name="admin_financial"),
    path("admin-panel/behavioral/", views.admin_behavioral, name="admin_behavioral"),
    path("admin-panel/statistical/", views.admin_statistical, name="admin_statistical"),
    path("admin-panel/ml/", views.admin_ml, name="admin_ml"),
    path("admin-panel/reports/", views.admin_reports, name="admin_reports"),
    path("admin-panel/reports/export/<str:export_type>/", views.admin_export, name="admin_export"),
]
