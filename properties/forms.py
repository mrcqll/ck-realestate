from decimal import Decimal

from django import forms
from django.core.exceptions import ValidationError
from django.db import transaction

from .models import Property, PropertyPhoto

PHOTO_COUNT = 4
MAX_PHOTO_BYTES = 5 * 1024 * 1024
ALLOWED_PHOTO_TYPES = {"image/jpeg", "image/png", "image/webp"}

CITY_CHOICES = [
    (name, name)
    for name in ("Omaha", "Bellevue", "Papillion", "La Vista", "Elkhorn", "Council Bluffs")
]
STATE_CHOICES = [("NE", "Nebraska"), ("IA", "Iowa")]
BEDROOM_CHOICES = [(str(n), str(n)) for n in range(0, 11)]
BATHROOM_CHOICES = [(f"{n / 2:.1f}", f"{n / 2:.1f}") for n in range(0, 17)]
GARAGE_CHOICES = [(str(n), str(n)) for n in range(0, 6)]


def with_blank(label, choices):
    return [("", label), *choices]


class PhotoUploadField(forms.ImageField):
    """Image upload that only accepts JPEG/PNG/WebP up to MAX_PHOTO_BYTES."""

    def to_python(self, data):
        upload = super().to_python(data)
        if upload is not None:
            if upload.content_type not in ALLOWED_PHOTO_TYPES:
                raise ValidationError("Upload a JPEG, PNG, or WebP image.")
            if upload.size > MAX_PHOTO_BYTES:
                raise ValidationError("Each photo must be 5 MB or smaller.")
        return upload


class PropertyForm(forms.ModelForm):
    city = forms.ChoiceField(label="City", choices=with_blank("Choose city", CITY_CHOICES))
    state = forms.ChoiceField(label="State", choices=with_blank("Choose state", STATE_CHOICES))
    bedrooms = forms.TypedChoiceField(
        label="Bedrooms", coerce=int, choices=with_blank("Choose bedrooms", BEDROOM_CHOICES)
    )
    bathrooms = forms.TypedChoiceField(
        label="Bathrooms", coerce=Decimal, choices=with_blank("Choose bathrooms", BATHROOM_CHOICES)
    )
    garage_parking_spaces = forms.TypedChoiceField(
        label="Garage Parking Spaces", coerce=int, choices=with_blank("Choose parking", GARAGE_CHOICES)
    )

    class Meta:
        model = Property
        fields = [
            "street_address", "city", "state", "postal_code", "price",
            "property_type", "neighborhood", "status", "bedrooms", "bathrooms",
            "garage_parking_spaces", "description", "features", "is_featured",
        ]
        labels = {
            "street_address": "Street Address",
            "postal_code": "ZIP Code",
            "price": "Asking Price",
            "property_type": "Property Type",
            "description": "Property Description",
            "features": "Property Features — Select Multiple",
            "is_featured": "Feature This Property on Homepage",
        }
        widgets = {
            "features": forms.SelectMultiple(attrs={"size": 7}),
            "description": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.editing = self.instance.pk is not None
        if not self.editing:
            self.instance.created_by_admin = user
        self.fields["property_type"].empty_label = "Choose property type"
        self.fields["neighborhood"].empty_label = "Choose neighborhood"
        for number in range(1, PHOTO_COUNT + 1):
            self.fields[f"photo_{number}"] = PhotoUploadField(
                label=f"Photo {number} | Display Order: {number}",
                required=not self.editing,
            )
            self.fields[f"alt_{number}"] = forms.CharField(
                label="Alt text (optional)", required=False, max_length=255
            )
        if self.editing:
            for photo in self.instance.photos.all():
                self.fields[f"alt_{photo.display_order}"].initial = photo.alt_text

    @transaction.atomic
    def save(self):
        listing = super().save()
        existing = {p.display_order: p for p in listing.photos.all()}
        for number in range(1, PHOTO_COUNT + 1):
            upload = self.cleaned_data.get(f"photo_{number}")
            alt_text = self.cleaned_data.get(f"alt_{number}", "")
            if upload:
                upload.seek(0)
                PropertyPhoto.objects.update_or_create(
                    property=listing,
                    display_order=number,
                    defaults={
                        "photo_data": upload.read(),
                        "photo_mime_type": upload.content_type,
                        "alt_text": alt_text,
                    },
                )
            elif number in existing and existing[number].alt_text != alt_text:
                existing[number].alt_text = alt_text
                existing[number].save(update_fields=["alt_text"])
        return listing


class GeneralInquiryForm(forms.Form):
    visitor_name = forms.CharField(
        max_length=120,
        label="Full name",
        widget=forms.TextInput(attrs={"placeholder": "Full name"}),
    )
    email = forms.EmailField(
        label="Email address",
        widget=forms.EmailInput(attrs={"placeholder": "Email address"}),
    )
    phone = forms.CharField(
        max_length=30,
        required=False,
        label="Phone number (optional)",
        widget=forms.TextInput(attrs={"placeholder": "Phone number"}),
    )
    message = forms.CharField(
        label="Message",
        min_length=10,
        widget=forms.Textarea(attrs={
            "rows": 5,
            "placeholder": "I would like to learn more about your real estate services.",
        }),
    )

    def clean_visitor_name(self):
        name = self.cleaned_data["visitor_name"].strip()
        if len(name) < 2:
            raise ValidationError("Enter your full name.")
        return name

    def clean_phone(self):
        phone = self.cleaned_data["phone"].strip()
        if phone:
            digits = "".join(character for character in phone if character.isdigit())
            if len(digits) < 7 or len(digits) > 15:
                raise ValidationError("Enter a valid phone number.")
        return phone

    def clean_message(self):
        message = self.cleaned_data["message"].strip()
        if len(message) < 10:
            raise ValidationError("Enter a message of at least 10 characters.")
        return message