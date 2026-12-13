from django.test import TestCase
from django.urls import reverse

from .models import Neighborhood, PropertyType
from .tests import PropertyTestMixin


class PublicListingsTests(PropertyTestMixin, TestCase):
    def test_filters_counts_and_reset(self):
        condo = PropertyType.objects.get(type_name="Condo")
        dundee = Neighborhood.objects.get(neighborhood_name="Dundee")
        ranch = self.make_property("101 Sample Street", price=299999)
        midrange = self.make_property("102 Sample Street", price=300000, neighborhood=dundee)
        pending = self.make_property(
            "103 Sample Street", price=500000, property_type=condo,
            neighborhood=dundee, status="PENDING",
        )
        hidden = self.make_property("104 Sample Street", is_visible=False)
        url = reverse("public_listings")

        for query, expected in (
            ({"property_type": "Ranch"}, [ranch, midrange]),
            ({"neighborhood": "Dundee"}, [midrange, pending]),
            ({"price": "under300"}, [ranch]),
            ({"price": "300to500"}, [midrange]),
            ({"price": "500plus"}, [pending]),
            ({"property_type": "Ranch", "neighborhood": "Dundee", "price": "300to500"}, [midrange]),
            ({"property_type": "Condo", "price": "under300"}, []),
            ({}, [ranch, midrange, pending]),
        ):
            with self.subTest(query=query):
                response = self.client.get(url, query)
                self.assertCountEqual(response.context["listings"], expected)
                self.assertContains(response, f"Showing {len(expected)} of 3 properties")
                for listing in expected:
                    self.assertContains(response, listing.street_address)
                self.assertNotContains(response, hidden.street_address)
                if not expected:
                    self.assertContains(response, "No public properties match these filters.")

    def test_inquiry_on_profile_and_property_details(self):
        listing = self.make_property("101 Sample Street")
        other = self.make_property("102 Sample Street")
        detail_url = reverse("property_details", args=[listing.pk])
        profile_url = reverse("realtor_profile")
        valid = {
            "visitor_name": "Local Visitor",
            "email": "visitor@example.test",
            "message": "Tell me more about this property.",
        }

        self.assertContains(self.client.get(reverse("public_listings")), f"{detail_url}?inquiry=1")
        self.assertContains(self.client.get(detail_url, {"inquiry": "1"}), 'data-open="true"')
        for url in (profile_url, detail_url):
            with self.subTest(url=url):
                response = self.client.post(url, {**valid, "email": "invalid"})
                self.assertContains(response, 'data-open="true"')
                self.assertContains(response, 'value="Local Visitor"')
                self.assertContains(response, 'value="invalid"')
                self.assertContains(response, "Enter a valid email address.")
                if url == detail_url:
                    self.assertEqual(response.context["listing"], listing)
                    self.assertContains(response, f"<strong>{listing.street_address}</strong>")

                response = self.client.post(url, {**valid, "listing": other.pk})
                self.assertContains(response, "Your entries passed validation.")
                self.assertContains(response, "It does not save or send your inquiry.")
                if url == detail_url:
                    self.assertEqual(response.context["listing"], listing)
                else:
                    self.assertIsNone(response.context.get("listing"))

    def test_missing_or_hidden_property_cannot_receive_demo_submission(self):
        hidden = self.make_property("101 Hidden Street", is_visible=False)
        for pk in (hidden.pk, hidden.pk + 1):
            url = reverse("property_details", args=[pk])
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertEqual(self.client.post(url).status_code, 404)
        self.assertEqual(self.client.post(reverse("public_listings")).status_code, 405)
        self.assertEqual(self.client.post("/listings/invalid/").status_code, 404)
