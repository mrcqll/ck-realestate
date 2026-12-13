from django.core.management.base import BaseCommand

from properties.models import Neighborhood, PropertyFeature, PropertyType

PROPERTY_TYPES = ["Ranch", "Two-story", "Townhouse", "Condo", "Split-level"]
NEIGHBORHOODS = ["Benson", "West Omaha", "Dundee", "Midtown", "Elkhorn", "Millard"]
FEATURES = [
    "Fireplace", "Deck", "Finished basement", "Walk-in closet",
    "Hardwood floors", "Central air/heat", "Granite countertops",
]


class Command(BaseCommand):
    help = "Create the property types, neighborhoods, and features used by the listing form."

    def handle(self, *args, **options):
        for model, field, names in (
            (PropertyType, "type_name", PROPERTY_TYPES),
            (Neighborhood, "neighborhood_name", NEIGHBORHOODS),
            (PropertyFeature, "feature_name", FEATURES),
        ):
            for name in names:
                model.objects.get_or_create(**{field: name})
        self.stdout.write(self.style.SUCCESS("Lookup data ready."))                             