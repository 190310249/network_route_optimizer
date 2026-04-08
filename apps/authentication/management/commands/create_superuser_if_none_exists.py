"""
apps/authentication/management/commands/create_superuser_if_none_exists.py

Called by the `migrate` service in docker-compose to bootstrap the first
admin account using environment variables — safe to run on every deploy
(idempotent: does nothing if a superuser already exists).
"""

import os

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

User = get_user_model()


class Command(BaseCommand):
    help = "Create a superuser if none exists (idempotent bootstrap helper)."

    def handle(self, *args, **options):
        if User.objects.filter(is_superuser=True).exists():
            self.stdout.write(self.style.WARNING("Superuser already exists — skipping."))
            return

        email = os.environ.get("DJANGO_SUPERUSER_EMAIL", "")
        password = os.environ.get("DJANGO_SUPERUSER_PASSWORD", "")

        if not password:
            self.stderr.write(
                self.style.ERROR(
                    "DJANGO_SUPERUSER_PASSWORD env var is not set. "
                    "Superuser was NOT created."
                )
            )
            return

        User.objects.create_superuser(email=email, password=password, is_superuser=True, is_staff=True)
        self.stdout.write(self.style.SUCCESS(f"Superuser created: {email}"))
