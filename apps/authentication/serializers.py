"""apps/authentication/serializers.py"""

from django.contrib.auth import get_user_model
from django.utils import timezone
from rest_framework import serializers
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer
from rest_framework_simplejwt.tokens import RefreshToken

User = get_user_model()

# ── Token ─────────────────────────────────────────────────────────────────────

class CustomTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Adds custom claims to the JWT payload and enforces account-lock check.
    """

    @classmethod
    def get_token(cls, user):
        token = super().get_token(user)
        token["email"] = user.email
        token["is_network_admin"] = user.is_network_admin
        token["is_staff"] = user.is_staff
        return token

    def validate(self, attrs):
        # Fetch user early to check lock status before calling super()
        try:
            user = User.objects.get(email=attrs.get(self.username_field, "").lower())
        except User.DoesNotExist:
            user = None

        if user and user.is_account_locked:
            remaining = int((user.locked_until - timezone.now()).total_seconds() / 60) + 1
            raise serializers.ValidationError(
                f"Account locked due to too many failed attempts. "
                f"Try again in {remaining} minute(s)."
            )

        try:
            data = super().validate(attrs)
        except Exception:
            if user:
                user.record_failed_login()
            raise

        # Successful login — reset counter and record IP
        self.user.reset_login_attempts()
        return data


# ── User Registration ─────────────────────────────────────────────────────────

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=12, style={"input_type": "password"})
    password_confirm = serializers.CharField(write_only=True, style={"input_type": "password"})

    class Meta:
        model = User
        fields = ["email", "first_name", "last_name", "password", "password_confirm"]

    def validate(self, attrs):
        if attrs["password"] != attrs.pop("password_confirm"):
            raise serializers.ValidationError({"password_confirm": "Passwords do not match."})
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


# ── User Profile ──────────────────────────────────────────────────────────────

class UserProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "first_name", "last_name", "is_network_admin", "is_staff", "date_joined"]
        read_only_fields = ["id", "email", "is_network_admin", "is_staff", "date_joined"]


# ── Token Refresh Response ─────────────────────────────────────────────────────

class TokenResponseSerializer(serializers.Serializer):
    access = serializers.CharField()
    refresh = serializers.CharField()


class LogoutSerializer(serializers.Serializer):
    refresh = serializers.CharField(help_text="The refresh token to blacklist.")
