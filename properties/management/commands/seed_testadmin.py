from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password, make_password
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Create the local test administrator for development."

    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("This command requires DJANGO_DEBUG=True.")

        password = "12345678"
        user, created = get_user_model().objects.get_or_create(
            username="testadmin",
            defaults={
                "password": lambda: make_password(password),
                "is_active": True,
                "is_staff": True,
                "is_superuser": True,
            },
        )

        if created:
            self.stdout.write(self.style.SUCCESS("Test administrator created."))
            return

        if (
            not user.is_active
            or not user.is_staff
            or not user.is_superuser
            or not check_password(password, user.password)
        ):
            raise CommandError("An existing testadmin account has different credentials or access.")

        self.stdout.write("Test administrator already configured.")
