from django.core.exceptions import ValidationError
from django.db import models, transaction


class Listing(models.Model):
    STATUS_CHOICES = [
        ("AVAILABLE", "Available"),
        ("PENDING", "Pending"),
        ("SOLD", "Sold"),
    ]
    HOME_TYPE_CHOICES = [
        ("HOUSE", "House"),
        ("CONDO", "Condo"),
        ("TOWNHOUSE", "Townhouse"),
        ("MULTI", "Multi-family"),
        ("LAND", "Land"),
    ]

    address = models.CharField(max_length=200)
    price = models.DecimalField(max_digits=12, decimal_places=2)
    description = models.TextField()
    features = models.TextField(blank=True)
    home_type = models.CharField(max_length=20, choices=HOME_TYPE_CHOICES)
    neighborhood = models.CharField(max_length=100)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="AVAILABLE")
    photo_1 = models.ImageField(upload_to="listings/")
    photo_2 = models.ImageField(upload_to="listings/", blank=True)
    photo_3 = models.ImageField(upload_to="listings/", blank=True)
    photo_4 = models.ImageField(upload_to="listings/", blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    is_public = models.BooleanField(default=True)
    is_featured = models.BooleanField(default=False)

    def __str__(self):
        return self.address

    def clean(self):
        super().clean()
        if self.is_featured and (self.status != "AVAILABLE" or not self.is_public):
            # Keep the listing record valid while clearing an obsolete designation.
            self.is_featured = False

    def save(self, *args, **kwargs):
        if self.status != "AVAILABLE" or not self.is_public:
            self.is_featured = False
        self.full_clean()
        with transaction.atomic():
            if self.is_featured:
                Listing.objects.select_for_update().exclude(pk=self.pk).update(is_featured=False)
            super().save(*args, **kwargs)

    class Meta:
        permissions = [
            ("can_view_listings", "Can view listings"),
            ("can_edit_listings", "Can edit listings"),
            ("can_delete_listings", "Can delete listings"),
        ]