from django.urls import path
from .views import (
    RegisterView,
    LoginView,
    ProfileView,
    DashboardView,
    InvestorListView,
    InvestorDetailView,
    InvestmentProfileUpdateView,
    TogglePaymentView,
    ResetPasswordView,
)

urlpatterns = [
    # Auth
    path("auth/register/",  RegisterView.as_view(),  name="register"),
    path("auth/login/",     LoginView.as_view(),      name="login"),
    path("auth/profile/",   ProfileView.as_view(),    name="profile"),

    # Investor dashboard
    path("dashboard/",      DashboardView.as_view(),  name="dashboard"),

    # Admin
    path("admin/investors/",                              InvestorListView.as_view(),          name="investor-list"),
    path("admin/investors/<int:pk>/",                     InvestorDetailView.as_view(),        name="investor-detail"),
    path("admin/investors/<int:pk>/profile/",             InvestmentProfileUpdateView.as_view(), name="investor-profile-update"),
    path("admin/investors/<int:pk>/payments/toggle/",     TogglePaymentView.as_view(),         name="toggle-payment"),
    path("admin/investors/<int:pk>/reset-password/",      ResetPasswordView.as_view(),         name="reset-password"),
]
