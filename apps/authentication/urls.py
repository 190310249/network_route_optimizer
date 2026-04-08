"""apps/authentication/urls.py"""

from django.urls import path
from .views import LoginView, LogoutView, ProfileView, RegisterView, TokenRefreshViewExtended

app_name = "auth"

urlpatterns = [
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/token/refresh/", TokenRefreshViewExtended.as_view(), name="token-refresh"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/profile/", ProfileView.as_view(), name="profile"),
]
