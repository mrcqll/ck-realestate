"""Load Sprint 3 samples with manage.py shell against a disposable local database."""

import os
from pathlib import Path

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.db import transaction

from properties.forms import PropertyForm
from properties.models import Neighborhood, Property, PropertyType

PHOTO_DIR = settings.BASE_DIR / "docs/static/landing"
PHOTOS = ("featured.png", "living_room.jpg", "kitchen.jpg", "bedroom.jpg")


def seed():
    if not settings.DEBUG or not os.environ.get("DJANGO_DATA_DIR"):
        raise RuntimeError("Use a disposable DJANGO_DATA_DIR with DJANGO_DEBUG=True.")
    if Path(settings.DATA_DIR).resolve() == settings.BASE_DIR.resolve():
        raise RuntimeError("Use a database directory separate from the repository root.")

    with transaction.atomic():
        call_command("seed_lookup_data")
        call_command("seed_demo_realtor")
        users = get_user_model().objects
        realtor = users.get(username=os.environ["DEMO_REALTOR_USERNAME"])
        for username, is_staff, is_active in (
            ("sprint3_member", False, True),
            ("sprint3_inactive", True, False),
        ):
            user, created = users.get_or_create(
                username=username, defaults={"is_staff": is_staff, "is_active": is_active}
            )
            if created:
                user.set_password(os.environ["DEMO_REALTOR_PASSWORD"])
                user.save()
                if is_staff:
                    user.user_permissions.set(realtor.user_permissions.all())

        for address, price, home_type, neighborhood, status in (
            ("101 Sprint Test Avenue", "285000", "Ranch", "Benson", "AVAILABLE"),
            ("202 Sprint Test Avenue", "395000", "Two-story", "Dundee", "AVAILABLE"),
            ("303 Sprint Test Avenue", "525000", "Condo", "Dundee", "PENDING"),
        ):
            if Property.objects.filter(street_address=address, created_by_admin=realtor).exists():
                continue
            data = {
                "street_address": address,
                "city": "Omaha",
                "state": "NE",
                "postal_code": "68104",
                "price": price,
                "property_type": PropertyType.objects.get(type_name=home_type).pk,
                "neighborhood": Neighborhood.objects.get(neighborhood_name=neighborhood).pk,
                "status": status,
                "bedrooms": "3",
                "bathrooms": "2.0",
                "garage_parking_spaces": "2",
                "description": f"Sample listing at {address}.",
            }
            uploads = {}
            for number, filename in enumerate(PHOTOS, 1):
                mime_type = "image/png" if filename.endswith(".png") else "image/jpeg"
                uploads[f"photo_{number}"] = SimpleUploadedFile(
                    filename, (PHOTO_DIR / filename).read_bytes(), content_type=mime_type
                )
                data[f"alt_{number}"] = Path(filename).stem.replace("_", " ")
            form = PropertyForm(data, uploads, user=realtor)
            if not form.is_valid():
                raise RuntimeError(form.errors.as_json())
            form.save()


seed()
