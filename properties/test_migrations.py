import tempfile
from contextlib import contextmanager
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.core.files.base import ContentFile
from django.core.files.storage import default_storage
from django.db import connection, migrations
from django.db.migrations.exceptions import IrreversibleError
from django.db.migrations.executor import MigrationExecutor
from django.test import TransactionTestCase, override_settings
from django.urls import reverse

from properties.models import Property as LiveProperty


class ListingToPropertyMigrationTests(TransactionTestCase):
    """Start from the schema develop already has (0002), add data, then upgrade."""

    migrate_from = [
        ('properties', '0002_alter_listing_options_listing_is_featured_and_more'),
        ('contenttypes', '0002_remove_content_type_name'),
        ('auth', '0012_alter_user_first_name_max_length'),
    ]
    migrate_to = [('properties', '0005_finalize_property_schema')]

    @contextmanager
    def rollback_allowed(self, executor):
        """Switch off 0005's rollback guard so setUp can recreate develop's schema."""
        migration = executor.loader.get_migration('properties', '0005_finalize_property_schema')
        guard = next(op for op in migration.operations if isinstance(op, migrations.RunPython))
        original = guard.reverse_code
        guard.reverse_code = migrations.RunPython.noop
        try:
            yield
        finally:
            guard.reverse_code = original

    def setUp(self):
        super().setUp()
        media = tempfile.TemporaryDirectory()
        self.addCleanup(media.cleanup)
        media_override = override_settings(MEDIA_ROOT=media.name)
        media_override.enable()
        self.addCleanup(media_override.disable)

        executor = MigrationExecutor(connection)
        with self.rollback_allowed(executor):
            executor.migrate(self.migrate_from)
        old_apps = executor.loader.project_state(self.migrate_from).apps

        ContentType = old_apps.get_model('contenttypes', 'ContentType')
        Permission = old_apps.get_model('auth', 'Permission')
        Group = old_apps.get_model('auth', 'Group')
        User = old_apps.get_model(*settings.AUTH_USER_MODEL.split('.'))
        Listing = old_apps.get_model('properties', 'Listing')

        listing_type, _ = ContentType.objects.get_or_create(app_label='properties', model='listing')
        permissions = {
            codename: Permission.objects.get_or_create(
                content_type=listing_type, codename=codename, defaults={'name': codename}
            )[0]
            for codename in ('add_listing', 'view_listing', 'change_listing', 'can_view_listings')
        }

        group = Group.objects.create(name='Realtors')
        group.permissions.add(permissions['add_listing'], permissions['view_listing'])
        User.objects.create(username='admin', password='x', is_staff=True, is_superuser=True)
        realtor = User.objects.create(username='realtor', password='x', is_staff=True)
        realtor.groups.add(group)
        realtor.user_permissions.add(permissions['change_listing'])

        front = default_storage.save('listings/front.jpg', ContentFile(b'front-bytes'))
        side = default_storage.save('listings/side.png', ContentFile(b'side-bytes'))
        listing = Listing.objects.create(
            address='123 Test St', price=Decimal('250000.00'), description='Nice house',
            features='Garage, Fireplace\nDeck', home_type='HOUSE', neighborhood='Dundee',
            status='PENDING', photo_1=front, photo_3=side, is_featured=True, is_public=False,
        )
        self.original_created_at = Listing.objects.get(pk=listing.pk).created_at
        Listing.objects.create(
            address='9 Missing Photo Ln', price=Decimal('100000.00'), description='No file on disk',
            home_type='CONDO', neighborhood='Dundee', photo_1='listings/gone.jpg',
        )

        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(self.migrate_to)
        self.new_apps = executor.loader.project_state(self.migrate_to).apps

    def tearDown(self):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()
        executor.migrate(executor.loader.graph.leaf_nodes())
        super().tearDown()

    def test_rollback_past_the_final_migration_is_refused(self):
        executor = MigrationExecutor(connection)
        executor.loader.build_graph()

        with self.assertRaises(IrreversibleError):
            executor.migrate([('properties', '0004_copy_listings_to_property')])

        self.assertNotIn('properties_listing', connection.introspection.table_names())
        Property = self.new_apps.get_model('properties', 'Property')
        self.assertEqual(Property.objects.count(), 2)

    def test_listings_become_properties(self):
        Property = self.new_apps.get_model('properties', 'Property')
        self.assertEqual(Property.objects.count(), 2)

        prop = Property.objects.get(street_address='123 Test St')
        self.assertEqual(prop.price, Decimal('250000.00'))
        self.assertEqual(prop.status, 'PENDING')
        self.assertTrue(prop.is_featured)
        self.assertFalse(prop.is_visible)
        self.assertEqual(prop.neighborhood.neighborhood_name, 'Dundee')
        self.assertEqual(prop.property_type.type_name, 'House')
        self.assertEqual(prop.created_by_admin.username, 'admin')
        self.assertEqual(prop.created_at, self.original_created_at)
        self.assertCountEqual(
            prop.features.values_list('feature_name', flat=True), ['Garage', 'Fireplace', 'Deck']
        )

    def test_photos_are_preserved_in_order(self):
        Property = self.new_apps.get_model('properties', 'Property')
        photos = list(Property.objects.get(street_address='123 Test St').photos.all())
        self.assertEqual([photo.display_order for photo in photos], [1, 3])
        self.assertEqual([bytes(photo.photo_data) for photo in photos], [b'front-bytes', b'side-bytes'])
        self.assertEqual([photo.photo_mime_type for photo in photos], ['image/jpeg', 'image/png'])

    def test_listing_with_missing_photo_file_is_still_copied(self):
        Property = self.new_apps.get_model('properties', 'Property')
        prop = Property.objects.get(street_address='9 Missing Photo Ln')
        self.assertEqual(prop.photos.count(), 0)

    def test_realtor_permissions_are_carried_over(self):
        User = get_user_model()
        realtor = User.objects.get(username='realtor')
        self.assertTrue(realtor.has_perm('properties.add_property'))   # via group
        self.assertTrue(realtor.has_perm('properties.view_property'))  # via group
        self.assertTrue(realtor.has_perm('properties.change_property'))  # direct user permission
        self.assertFalse(realtor.has_perm('properties.delete_property'))

    def test_feature_and_remove_work_on_a_migrated_listing_without_a_zip_code(self):
        listing = LiveProperty.objects.get(street_address='9 Missing Photo Ln')
        self.assertEqual(listing.postal_code, '')
        self.client.force_login(get_user_model().objects.get(username='admin'))

        response = self.client.post(reverse('feature_listing', args=[listing.pk]))
        self.assertRedirects(response, reverse('manage_listings'), fetch_redirect_response=False)
        listing.refresh_from_db()
        self.assertTrue(listing.is_featured)

        response = self.client.post(reverse('remove_listing', args=[listing.pk]))
        self.assertRedirects(response, reverse('manage_listings'), fetch_redirect_response=False)
        listing.refresh_from_db()
        self.assertFalse(listing.is_visible)

    def test_new_listings_still_require_a_zip_code(self):
        existing = LiveProperty.objects.get(street_address='123 Test St')

        with self.assertRaises(ValidationError):
            LiveProperty.objects.create(
                created_by_admin=existing.created_by_admin,
                property_type=existing.property_type,
                neighborhood=existing.neighborhood,
                street_address='1 New Street', city='Omaha', state='NE', postal_code='',
                price=Decimal('100000.00'), description='No ZIP on purpose',
                bedrooms=1, bathrooms=1, garage_parking_spaces=1,
            )