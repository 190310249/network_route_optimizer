"""apps/authentication/views.py"""

import logging

from django.contrib.auth import get_user_model
from drf_spectacular.utils import extend_schema, extend_schema_view
from rest_framework import generics, status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from apps.core.throttles import LoginRateThrottle, RegisterRateThrottle
from .serializers import (
    LogoutSerializer,
    RegisterSerializer,
    TokenResponseSerializer,
    UserProfileSerializer,
)

User = get_user_model()
logger = logging.getLogger(__name__)


# ── Register ──────────────────────────────────────────────────────────────────

@extend_schema(tags=["Auth"])
class RegisterView(generics.CreateAPIView):
    """
    Register a new user account.
    Rate limited to 3 requests/minute to prevent mass registration abuse.
    """

    serializer_class = RegisterSerializer
    permission_classes = [AllowAny]
    throttle_classes = [RegisterRateThrottle]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        # Issue tokens immediately on registration
        refresh = RefreshToken.for_user(user)
        logger.info("New user registered: %s", user.email)

        return Response(
            {
                "message": "Account created successfully.",
                "user": UserProfileSerializer(user).data,
                "tokens": {
                    "access": str(refresh.access_token),
                    "refresh": str(refresh),
                },
            },
            status=status.HTTP_201_CREATED,
        )


# ── Login ─────────────────────────────────────────────────────────────────────

@extend_schema(tags=["Auth"])
class LoginView(TokenObtainPairView):
    """
    Obtain JWT access + refresh tokens.
    Rate limited to 5 requests/minute; account locks after 5 consecutive failures.
    """
    throttle_classes = [LoginRateThrottle]

    def post(self, request, *args, **kwargs):
        email = request.data.get("email")
        user = User.objects.filter(email=email).first()

        if user and user.is_account_locked:
            return Response(
                {"detail": "Account is locked. Try again later."},
                status=status.HTTP_403_FORBIDDEN,
            )

        response = super().post(request, *args, **kwargs)

        if response.status_code != 200:
            if user:
                user.record_failed_login()  
            return response
        if user:
            user.reset_login_attempts()  

            ip = _get_client_ip(request)
            User.objects.filter(pk=user.pk).update(last_login_ip=ip)

        return response
# ── Token Refresh ─────────────────────────────────────────────────────────────

@extend_schema(tags=["Auth"])
class TokenRefreshViewExtended(TokenRefreshView):
    """Refresh an access token using a valid refresh token."""
    pass


# ── Logout ────────────────────────────────────────────────────────────────────

@extend_schema(tags=["Auth"], request=LogoutSerializer)
class LogoutView(APIView):
    """
    Blacklist the provided refresh token (logout).
    The access token will expire naturally per its lifetime setting.
    """

    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = LogoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        try:
            token = RefreshToken(serializer.validated_data["refresh"])
            token.blacklist()
            logger.info("User %s logged out", request.user.email)
            return Response({"message": "Successfully logged out."}, status=status.HTTP_200_OK)
        except TokenError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)


# ── Profile ───────────────────────────────────────────────────────────────────

@extend_schema(tags=["Auth"])
class ProfileView(generics.RetrieveUpdateAPIView):
    """Retrieve or update the authenticated user's profile."""

    serializer_class = UserProfileSerializer
    permission_classes = [IsAuthenticated]

    def get_object(self):
        return self.request.user


# ── Helpers ───────────────────────────────────────────────────────────────────

def _get_client_ip(request) -> str:
    x_forwarded = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded:
        return x_forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "")
