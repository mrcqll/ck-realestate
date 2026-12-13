from io import BytesIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
from django.urls import reverse
from PIL import Image

from properties.forms import PropertyForm
from properties.models import Neighborhood, Property, PropertyPhoto, PropertyType


class RealtorLoginTests(TestCase):
    password = "Testing-a-secure-password-74"

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.realtor = User.objects.create_user("realtor", password=cls.password, is_staff=True)
        cls.member = User.objects.create_user("member", password=cls.password)
        cls.inactive = User.objects.create_user(
            "inactive", password=cls.password, is_staff=True, is_active=False
        )

    def login(self, username="realtor", password=None, **extra):
        return self.client.post(reverse("admin:login"), {
            "username": username, "password": password or self.password, **extra,
        })

    def test_authorized_realtor_login(self):
        response = self.login()
        self.assertRedirects(response, reverse("admin:index"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.realtor.pk)

    def test_invalid_accounts_have_identical_generic_errors(self):
        for username, password in [
            ("realtor", "wrong"), ("unknown", self.password),
            ("inactive", self.password), ("member", self.password),
        ]:
            with self.subTest(username=username):
                response = self.login(username, password)
                self.assertContains(response, "Unable to sign in with those credentials.")
                self.assertNotIn("_auth_user_id", self.client.session)
                self.assertNotContains(response, f'value="{password}"')

    def test_login_page_accessible_fields(self):
        response = self.client.get(reverse("admin:login"))
        self.assertContains(response, "Realtor Login")
        self.assertContains(response, 'type="password"')
        self.assertContains(response, 'for="id_username"')
        self.assertContains(response, 'for="id_password"')

    def test_safe_next_and_external_next(self):
        for destination, expected in [
            ("/admin/password_change/", "/admin/password_change/"),
            ("https://evil.example/", reverse("admin:index")),
            ("//evil.example/", reverse("admin:index")),
        ]:
            with self.subTest(destination=destination):
                self.client.logout()
                response = self.login(next=destination)
                self.assertRedirects(response, expected)

    def test_all_existing_admin_pages_and_actions_require_authorization(self):
        targets = [
            reverse("admin:index"), reverse("admin:auth_user_changelist"),
            reverse("admin:auth_user_add"),
            reverse("admin:auth_user_change", args=[self.realtor.pk]),
            reverse("admin:auth_user_delete", args=[self.realtor.pk]),
            reverse("admin:auth_group_add"), reverse("admin:password_change"),
            reverse("admin:autocomplete"),
        ]
        for authenticated in (False, True):
            if authenticated:
                self.client.force_login(self.member)
            for target in targets:
                for method in ("get", "post"):
                    with self.subTest(authenticated=authenticated, target=target, method=method):
                        response = getattr(self.client, method)(target, {"username": "intruder"})
                        self.assertEqual(response.status_code, 403 if authenticated else 302)
                        if not authenticated:
                            self.assertTrue(response.url.startswith(reverse("admin:login") + "?next="))
        self.assertEqual(get_user_model().objects.count(), 3)
        self.realtor.refresh_from_db()
        self.assertEqual(self.realtor.username, "realtor")

    def test_staff_still_need_model_permissions(self):
        self.client.force_login(self.realtor)
        for method in ("get", "post"):
            response = getattr(self.client, method)(reverse("admin:auth_user_add"))
            self.assertEqual(response.status_code, 403)

    def test_csrf_and_post_only_logout(self):
        client = Client(enforce_csrf_checks=True)
        login_url = reverse("admin:login")
        response = client.get(login_url)
        token = client.cookies["csrftoken"].value
        credentials = {"username": "realtor", "password": self.password}
        self.assertEqual(client.post(login_url, credentials).status_code, 403)
        response = client.post(login_url, {**credentials, "csrfmiddlewaretoken": token})
        self.assertRedirects(response, reverse("admin:index"))
        logout_url = reverse("admin:logout")
        self.assertEqual(client.get(logout_url).status_code, 405)
        self.assertEqual(client.post(logout_url).status_code, 403)
        self.assertIn("_auth_user_id", client.session)
        response = client.post(logout_url, {
            "csrfmiddlewaretoken": client.cookies["csrftoken"].value,
        })
        self.assertRedirects(response, reverse("home") + "?logged_out=1")
        self.assertNotIn("_auth_user_id", client.session)

    def test_admin_has_post_logout_control(self):
        self.client.force_login(self.realtor)
        response = self.client.get(reverse("admin:index"))
        self.assertContains(response, 'id="logout-form"')
        self.assertContains(response, 'method="post"')
        self.assertContains(response, 'name="csrfmiddlewaretoken"')

    def test_public_home_remains_available(self):
        self.assertContains(self.client.get(reverse("home")), "CK Realestate")

    def test_logout_control_is_consistent_across_admin_sections(self):
        self.realtor.user_permissions.add(Permission.objects.get(codename="view_user"))
        self.client.force_login(self.realtor)
        targets = [
            reverse("admin:index"),
            reverse("admin:auth_user_changelist"),
            reverse("admin:password_change"),
        ]
        for target in targets:
            with self.subTest(target=target):
                response = self.client.get(target)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'id="logout-form"')
                self.assertContains(response, 'method="post"')
                self.assertContains(response, 'action="/admin/logout/"')

    def test_logout_ends_session_and_returns_to_public_logged_out_result(self):
        self.client.force_login(self.realtor)

        response = self.client.post(reverse("admin:logout"))

        self.assertRedirects(response, reverse("home") + "?logged_out=1")
        self.assertNotIn("_auth_user_id", self.client.session)

        home = self.client.get(reverse("home") + "?logged_out=1")
        self.assertContains(home, "You have been logged out.")

    def test_old_session_cannot_access_or_submit_admin_requests_after_logout(self):
        self.client.force_login(self.realtor)
        old_cookie = self.client.cookies["sessionid"].value
        self.client.post(reverse("admin:logout"))

        self.client.cookies["sessionid"] = old_cookie
        targets = [
            reverse("admin:index"),
            reverse("admin:auth_user_changelist"),
            reverse("admin:auth_user_add"),
        ]
        for target in targets:
            with self.subTest(method="get", target=target):
                response = self.client.get(target)
                self.assertEqual(response.status_code, 302)
                self.assertTrue(response.url.startswith(reverse("admin:login") + "?next="))
            with self.subTest(method="post", target=target):
                response = self.client.post(target, {"username": "intruder"})
                self.assertIn(response.status_code, (302, 403))

        self.assertEqual(get_user_model().objects.filter(username="intruder").count(), 0)

    def test_admin_branding_and_dashboard_link_present(self):
        self.client.force_login(self.realtor)
        response = self.client.get(reverse("admin:index"))
        self.assertContains(response, 'id="site-name"')
        self.assertContains(response, 'href="/admin/"')
        self.assertContains(response, 'id="logout-form"')


def make_image(name="photo.png"):
    buffer = BytesIO()
    Image.new("RGB", (10, 10), "white").save(buffer, "PNG")
    return SimpleUploadedFile(name, buffer.getvalue(), content_type="image/png")


class PropertyTestMixin:
    password = "Testing-a-secure-password-74"

    @classmethod
    def setUpTestData(cls):
        cls.owner = get_user_model().objects.create_user("owner", password=cls.password, is_staff=True)
        cls.property_type = PropertyType.objects.get(type_name="Ranch")
        cls.neighborhood = Neighborhood.objects.get(neighborhood_name="Benson")

    def make_property(self, street_address, **overrides):
        values = {
            "created_by_admin": self.owner,
            "property_type": self.property_type,
            "neighborhood": self.neighborhood,
            "street_address": street_address,
            "city": "Omaha",
            "state": "NE",
            "postal_code": "68104",
            "price": "285000.00",
            "description": "A featured test property.",
            "bedrooms": 3,
            "bathrooms": "2.0",
            "garage_parking_spaces": 2,
            "status": "AVAILABLE",
            "is_visible": True,
            "is_featured": False,
        }
        values.update(overrides)
        return Property.objects.create(**values)

    def form_data(self, **overrides):
        data = {
            "street_address": "10 Test Street",
            "city": "Omaha",
            "state": "NE",
            "postal_code": "68104",
            "price": "285000",
            "property_type": self.property_type.pk,
            "neighborhood": self.neighborhood.pk,
            "status": "AVAILABLE",
            "bedrooms": "3",
            "bathrooms": "2.0",
            "garage_parking_spaces": "2",
            "description": "A nice home.",
        }
        data.update(overrides)
        return data

    def photo_files(self, count=4):
        return {f"photo_{n}": make_image(f"{n}.png") for n in range(1, count + 1)}


class FeaturedPropertyTests(PropertyTestMixin, TestCase):
    def test_only_one_available_visible_property_can_be_featured(self):
        first = self.make_property("1 First Street", is_featured=True)
        second = self.make_property("2 Second Street", is_featured=True)

        first.refresh_from_db()
        second.refresh_from_db()
        self.assertFalse(first.is_featured)
        self.assertTrue(second.is_featured)
        self.assertEqual(Property.objects.filter(is_featured=True).count(), 1)

    def test_ineligible_property_cannot_remain_featured_and_no_replacement_is_automatic(self):
        featured = self.make_property("1 Featured Street", is_featured=True)
        replacement = self.make_property("2 Available Street")

        featured.status = "PENDING"
        featured.save()
        featured.refresh_from_db()
        replacement.refresh_from_db()

        self.assertFalse(featured.is_featured)
        self.assertFalse(replacement.is_featured)
        self.assertEqual(Property.objects.filter(is_featured=True).count(), 0)

    def test_hidden_property_cannot_be_featured(self):
        listing = self.make_property("3 Hidden Street", is_featured=True, is_visible=False)
        listing.refresh_from_db()
        self.assertFalse(listing.is_featured)

    def test_featured_property_is_promoted_on_landing_page(self):
        featured = self.make_property("4 Landing Street", is_featured=True)

        response = self.client.get(reverse("home"))

        self.assertContains(response, "Featured Property")
        self.assertContains(response, featured.street_address)
        self.assertContains(response, "Available")

    def test_only_admin_change_controls_allow_feature_selection(self):
        listing = self.make_property("5 Admin Street")
        response = self.client.post(reverse("admin:properties_property_changelist"), {
            "action": "N/A",
            "_selected_action": str(listing.pk),
        })
        self.assertEqual(response.status_code, 302)
        self.assertTrue(response.url.startswith(reverse("admin:login") + "?next="))


class AddPropertyFormTests(PropertyTestMixin, TestCase):
    def test_four_photos_create_property_with_ordered_photos(self):
        form = PropertyForm(self.form_data(), self.photo_files(), user=self.owner)
        self.assertTrue(form.is_valid(), form.errors)
        listing = form.save()

        self.assertEqual(listing.created_by_admin, self.owner)
        photos = list(listing.photos.all())
        self.assertEqual([p.display_order for p in photos], [1, 2, 3, 4])
        self.assertTrue(all(p.photo_mime_type == "image/png" for p in photos))

    def test_fewer_than_four_photos_is_rejected(self):
        form = PropertyForm(self.form_data(), self.photo_files(count=3), user=self.owner)
        self.assertFalse(form.is_valid())
        self.assertIn("photo_4", form.errors)
        self.assertEqual(Property.objects.count(), 0)

    def test_non_image_upload_is_rejected(self):
        files = self.photo_files()
        files["photo_1"] = SimpleUploadedFile("bad.txt", b"not an image", content_type="text/plain")
        form = PropertyForm(self.form_data(), files, user=self.owner)
        self.assertFalse(form.is_valid())
        self.assertIn("photo_1", form.errors)

    def test_price_must_be_positive(self):
        form = PropertyForm(self.form_data(price="0"), self.photo_files(), user=self.owner)
        self.assertFalse(form.is_valid())
        self.assertIn("price", form.errors)

    def test_add_view_requires_login(self):
        response = self.client.get(reverse("add_listing"))
        self.assertEqual(response.status_code, 302)

    def test_view_only_realtor_cannot_open_or_submit_add_property(self):
        self.owner.user_permissions.add(Permission.objects.get(codename="view_property"))
        self.client.force_login(self.owner)

        url = reverse("add_listing")
        self.assertEqual(self.client.get(url).status_code, 403)
        self.assertEqual(self.client.post(url, self.form_data()).status_code, 403)
        self.assertFalse(Property.objects.exists())

    def test_realtor_with_only_add_permission_is_sent_to_an_accessible_page(self):
        self.owner.user_permissions.add(Permission.objects.get(codename="add_property"))
        self.client.force_login(self.owner)

        response = self.client.post(
            reverse("add_listing"), {**self.form_data(), **self.photo_files()}, follow=True
        )

        # assertRedirects also checks that the page we land on loads (200, not 403)
        self.assertRedirects(response, reverse("add_listing"))
        self.assertEqual(Property.objects.count(), 1)
        self.assertEqual(PropertyPhoto.objects.count(), 4)
        self.assertIn(
            "Property added successfully.", [str(m) for m in response.context["messages"]]
        )


class RealtorFlowTests(PropertyTestMixin, TestCase):
    def setUp(self):
        for codename in ("view_property", "add_property", "change_property", "delete_property"):
            self.owner.user_permissions.add(Permission.objects.get(codename=codename))
        self.client.force_login(self.owner)

    def test_realtor_who_can_view_listings_is_sent_to_manage_listings_after_adding(self):
        response = self.client.post(
            reverse("add_listing"), {**self.form_data(), **self.photo_files()}, follow=True
        )

        self.assertRedirects(response, reverse("manage_listings"))
        self.assertEqual(Property.objects.count(), 1)

    def test_dashboard_has_four_actions(self):
        response = self.client.get(reverse("realtor_dashboard"))
        for label in ("Add New Property", "Manage Listings", "Monthly Report", "Log Out"):
            self.assertContains(response, label)

    def test_manage_listings_shows_status_and_featured_label(self):
        self.make_property("1 Featured Street", is_featured=True)
        response = self.client.get(reverse("manage_listings"))
        self.assertContains(response, "1 Featured Street")
        self.assertContains(response, "Featured")
        for label in ("Edit", "Feature on Homepage", "Remove"):
            self.assertContains(response, label)

    def test_feature_on_homepage_replaces_previous_featured(self):
        first = self.make_property("1 First Street", is_featured=True)
        second = self.make_property("2 Second Street")
        self.client.post(reverse("feature_listing", args=[second.pk]))
        first.refresh_from_db()
        second.refresh_from_db()
        self.assertFalse(first.is_featured)
        self.assertTrue(second.is_featured)

    def test_pending_property_cannot_be_featured(self):
        pending = self.make_property("3 Pending Street", status="PENDING")
        self.client.post(reverse("feature_listing", args=[pending.pk]))
        pending.refresh_from_db()
        self.assertFalse(pending.is_featured)

    def test_remove_hides_property_but_keeps_record(self):
        listing = self.make_property("4 Sold Street", status="SOLD")
        self.client.post(reverse("remove_listing", args=[listing.pk]))
        listing.refresh_from_db()
        self.assertFalse(listing.is_visible)
        response = self.client.get(reverse("manage_listings"))
        self.assertNotIn(listing, response.context["listings"])

    def test_manage_pages_require_login(self):
        self.client.logout()
        for name in ("realtor_dashboard", "manage_listings", "add_listing"):
            self.assertEqual(self.client.get(reverse(name)).status_code, 302)

    def test_edit_updates_property_without_new_photos(self):
        listing = self.make_property("6 Edit Street")
        for n in range(1, 5):
            PropertyPhoto.objects.create(
                property=listing, photo_data=b"x", photo_mime_type="image/png", display_order=n
            )

        response = self.client.post(
            reverse("edit_listing", args=[listing.pk]),
            self.form_data(street_address="6 Edited Street"),
        )

        self.assertRedirects(response, reverse("manage_listings"), fetch_redirect_response=False)
        listing.refresh_from_db()
        self.assertEqual(listing.street_address, "6 Edited Street")
        self.assertEqual(listing.photos.count(), 4)

        

class RealtorPortalLoginTests(TestCase):
    password = "Testing-a-secure-password-74"

    @classmethod
    def setUpTestData(cls):
        User = get_user_model()
        cls.allowed = User.objects.create_user("allowed", password=cls.password, is_staff=True)
        cls.allowed.user_permissions.add(
            Permission.objects.get(codename="view_property", content_type__app_label="properties")
        )
        cls.no_permission = User.objects.create_user(
            "nopermission", password=cls.password, is_staff=True
        )

    def portal_login(self, username):
        return self.client.post(
            reverse("realtor_login"), {"username": username, "password": self.password}
        )

    def test_staff_with_view_property_reaches_dashboard(self):
        response = self.portal_login("allowed")

        self.assertRedirects(response, reverse("realtor_dashboard"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.allowed.pk)

    def test_empty_submission_has_required_field_errors(self):
        response = self.client.post(reverse("realtor_login"))
        self.assertFormError(response.context["form"], "username", "This field is required.")
        self.assertFormError(response.context["form"], "password", "This field is required.")

    def test_staff_without_view_property_cannot_sign_in(self):
        response = self.portal_login("nopermission")

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Unable to sign in with those credentials.")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_signed_in_staff_without_view_property_is_not_sent_to_dashboard(self):
        self.client.force_login(self.no_permission)

        response = self.client.get(reverse("realtor_login"))

        self.assertEqual(response.status_code, 200)