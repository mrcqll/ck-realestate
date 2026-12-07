"""Copy existing Listing rows into the new Property tables and carry realtor
permissions over from the Listing model to the Property model."""

import mimetypes
import re

from django.conf import settings
from django.db import migrations

PHOTO_SLOTS = ((1, 'photo_1'), (2, 'photo_2'), (3, 'photo_3'), (4, 'photo_4'))

HOME_TYPE_LABELS = {
    'HOUSE': 'House',
    'CONDO': 'Condo',
    'TOWNHOUSE': 'Townhouse',
    'MULTI': 'Multi-family',
    'LAND': 'Land',
}

# Listing had no city/state/zip, so existing rows get the client's market.
DEFAULT_CITY = 'Omaha'
DEFAULT_STATE = 'NE'
DEFAULT_POSTAL_CODE = ''

# Old Listing permission codename -> new Property permission codename.
LISTING_TO_PROPERTY_PERMISSIONS = {
    'add_listing': 'add_property',
    'change_listing': 'change_property',
    'delete_listing': 'delete_property',
    'view_listing': 'view_property',
    'can_view_listings': 'can_view_listings',
    'can_edit_listings': 'can_edit_listings',
    'can_delete_listings': 'can_delete_listings',
}

# Same display names Django's create_permissions would generate for Property.
PROPERTY_PERMISSION_NAMES = {
    'add_property': 'Can add property',
    'change_property': 'Can change property',
    'delete_property': 'Can delete property',
    'view_property': 'Can view property',
    'can_view_listings': 'Can view listings',
    'can_edit_listings': 'Can edit listings',
    'can_delete_listings': 'Can delete listings',
}


def get_or_create_named(model, field_name, value):
    existing = model.objects.filter(**{field_name: value}).first()
    return existing or model.objects.create(**{field_name: value})


def split_features(text):
    seen = set()
    names = []
    for part in re.split(r'[,;\n]+', text or ''):
        name = part.strip()[:120]
        if name and name.lower() not in seen:
            seen.add(name.lower())
            names.append(name)
    return names


def pick_creator(User):
    return (
        User.objects.filter(is_superuser=True).order_by('pk').first()
        or User.objects.filter(is_staff=True).order_by('pk').first()
        or User.objects.order_by('pk').first()
    )


def copy_photos(listing, property_obj, PropertyPhoto):
    for display_order, field_name in PHOTO_SLOTS:
        image = getattr(listing, field_name)
        if not image:
            continue
        try:
            with image.storage.open(image.name, 'rb') as handle:
                data = handle.read()
        except (OSError, ValueError):
            print(f'  Skipping photo file that could not be read: {image.name}')
            continue
        PropertyPhoto.objects.create(
            property=property_obj,
            photo_data=data,
            photo_mime_type=mimetypes.guess_type(image.name)[0] or 'application/octet-stream',
            display_order=display_order,
        )


def remap_permissions(apps):
    ContentType = apps.get_model('contenttypes', 'ContentType')
    Permission = apps.get_model('auth', 'Permission')
    Group = apps.get_model('auth', 'Group')
    User = apps.get_model(*settings.AUTH_USER_MODEL.split('.'))

    listing_type = ContentType.objects.filter(app_label='properties', model='listing').first()
    if listing_type is None:
        return
    property_type, _ = ContentType.objects.get_or_create(app_label='properties', model='property')

    for old_codename, new_codename in LISTING_TO_PROPERTY_PERMISSIONS.items():
        old_permission = Permission.objects.filter(content_type=listing_type, codename=old_codename).first()
        if old_permission is None:
            continue
        new_permission, _ = Permission.objects.get_or_create(
            content_type=property_type,
            codename=new_codename,
            defaults={'name': PROPERTY_PERMISSION_NAMES[new_codename]},
        )
        for group in Group.objects.filter(permissions=old_permission):
            group.permissions.add(new_permission)
        for user in User.objects.filter(user_permissions=old_permission):
            user.user_permissions.add(new_permission)


def copy_listings_to_properties(apps, schema_editor):
    Listing = apps.get_model('properties', 'Listing')
    Neighborhood = apps.get_model('properties', 'Neighborhood')
    PropertyFeature = apps.get_model('properties', 'PropertyFeature')
    PropertyType = apps.get_model('properties', 'PropertyType')
    Property = apps.get_model('properties', 'Property')
    PropertyPhoto = apps.get_model('properties', 'PropertyPhoto')
    User = apps.get_model(*settings.AUTH_USER_MODEL.split('.'))

    listings = list(Listing.objects.order_by('pk'))
    if listings:
        creator = pick_creator(User)
        if creator is None:
            raise RuntimeError(
                'Existing listings need a user to record as created_by_admin, but no user exists. '
                'Run "python manage.py createsuperuser" and then migrate again.'
            )

        for listing in listings:
            neighborhood = get_or_create_named(
                Neighborhood, 'neighborhood_name', listing.neighborhood.strip()[:120] or 'Unknown'
            )
            property_type = get_or_create_named(
                PropertyType, 'type_name', HOME_TYPE_LABELS.get(listing.home_type, listing.home_type.title())
            )
            property_obj = Property.objects.create(
                street_address=listing.address,
                city=DEFAULT_CITY,
                state=DEFAULT_STATE,
                postal_code=DEFAULT_POSTAL_CODE,
                price=listing.price,
                description=listing.description,
                bedrooms=0,
                bathrooms=0,
                garage_parking_spaces=0,
                status=listing.status,
                is_featured=listing.is_featured,
                is_visible=listing.is_public,
                created_by_admin=creator,
                neighborhood=neighborhood,
                property_type=property_type,
            )
            # auto_now_add overwrites created_at on insert, so restore the original.
            Property.objects.filter(pk=property_obj.pk).update(created_at=listing.created_at)
            property_obj.features.set(
                [get_or_create_named(PropertyFeature, 'feature_name', name) for name in split_features(listing.features)]
            )
            copy_photos(listing, property_obj, PropertyPhoto)

    remap_permissions(apps)


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('contenttypes', '0002_remove_content_type_name'),
        ('auth', '0012_alter_user_first_name_max_length'),
        ('properties', '0003_property_schema'),
    ]

    operations = [
        # Reversing is a no-op: the copied rows disappear when 0003 is reversed,
        # and the original Listing rows are restored by reversing 0005.
        migrations.RunPython(copy_listings_to_properties, migrations.RunPython.noop),
    ]
