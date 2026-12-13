from django.db import migrations


def seed_property_lookups(apps, schema_editor):
    database = schema_editor.connection.alias
    defaults = (
        ("PropertyType", "type_name", ("Ranch", "Two-story", "Townhouse", "Condo", "Split-level")),
        ("Neighborhood", "neighborhood_name", ("Benson", "West Omaha", "Dundee", "Midtown", "Elkhorn", "Millard")),
        ("PropertyFeature", "feature_name", (
            "Fireplace", "Deck", "Finished basement", "Walk-in closet",
            "Hardwood floors", "Central air/heat", "Granite countertops",
        )),
    )
    for model_name, field, names in defaults:
        rows = apps.get_model("properties", model_name).objects.using(database)
        existing = set(rows.filter(**{f"{field}__in": names}).values_list(field, flat=True))
        rows.bulk_create([rows.model(**{field: name}) for name in names if name not in existing])


class Migration(migrations.Migration):
    dependencies = [("properties", "0007_delete_generalinquiry")]

    # Existing properties may reference these choices after migration.
    operations = [migrations.RunPython(seed_property_lookups, migrations.RunPython.noop)]
