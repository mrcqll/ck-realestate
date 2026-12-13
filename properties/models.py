from decimal import Decimal

from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models, transaction


class PropertyType(models.Model):
    type_name = models.CharField(max_length=100)

    def __str__(self):
        return self.type_name


class Neighborhood(models.Model):
    neighborhood_name = models.CharField(max_length=120)

    def __str__(self):
        return self.neighborhood_name


class PropertyFeature(models.Model):
    feature_name = models.CharField(max_length=120)

    def __str__(self):
        return self.feature_name


class Property(models.Model):
    class Status(models.TextChoices):
        AVAILABLE = "AVAILABLE", "Available"
        PENDING = "PENDING", "Pending"
        SOLD = "SOLD", "Sold"

    created_by_admin = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="properties"
    )
    property_type = models.ForeignKey(PropertyType, on_delete=models.PROTECT)
    neighborhood = models.ForeignKey(Neighborhood, on_delete=models.PROTECT)
    features = models.ManyToManyField(PropertyFeature, blank=True)

    street_address = models.CharField(max_length=255)
    city = models.CharField(max_length=100)
    state = models.CharField(max_length=2)
    postal_code = models.CharField(max_length=10)
    price = models.DecimalField(
        max_digits=12, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))]
    )
    description = models.TextField()
    bedrooms = models.PositiveSmallIntegerField()
    bathrooms = models.DecimalField(
        max_digits=3, decimal_places=1, validators=[MinValueValidator(Decimal("0"))]
    )
    garage_parking_spaces = models.PositiveSmallIntegerField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.AVAILABLE)
    is_featured = models.BooleanField(default=False)
    is_visible = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.street_address

    def save(self, *args, **kwargs):
        if self.status != self.Status.AVAILABLE or not self.is_visible:
            self.is_featured = False
        # Listings migrated from the old Listing table have no ZIP code. Don't let
        # that block saves such as Feature or Remove. New listings still need a ZIP,
        # and the edit form still requires one.
        legacy_without_zip = self.pk is not None and not self.postal_code
        self.full_clean(exclude=["postal_code"] if legacy_without_zip else None)
        with transaction.atomic():
            if self.is_featured:
                Property.objects.select_for_update().exclude(pk=self.pk).update(is_featured=False)
            super().save(*args, **kwargs)

    class Meta:
        verbose_name_plural = "properties"
        permissions = [
            ("can_view_listings", "Can view listings"),
            ("can_edit_listings", "Can edit listings"),
            ("can_delete_listings", "Can delete listings"),
        ]


class PropertyPhoto(models.Model):
    property = models.ForeignKey(Property, on_delete=models.CASCADE, related_name="photos")
    photo_data = models.BinaryField()
    photo_mime_type = models.CharField(max_length=80)
    display_order = models.PositiveSmallIntegerField(
        validators=[MinValueValidator(1), MaxValueValidator(4)]
    )
    alt_text = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ["display_order"]
        constraints = [
            models.UniqueConstraint(
                fields=["property", "display_order"], name="unique_photo_order_per_property"
            )
        ]