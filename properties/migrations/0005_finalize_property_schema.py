import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models
from django.db.migrations.exceptions import IrreversibleError


def refuse_rollback(apps, schema_editor):
    raise IrreversibleError(
        "Cannot roll back past properties 0005: it drops the legacy Listing table, "
        "and rolling back would recreate that table empty. "
        "Restore a database backup taken before this migration instead."
    )


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ('properties', '0004_copy_listings_to_property'),
    ]

    operations = [
        migrations.AlterField(
            model_name='property',
            name='created_by_admin',
            field=models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='properties', to=settings.AUTH_USER_MODEL),
        ),
        migrations.DeleteModel(
            name='Listing',
        ),
        # Keep this last. Django undoes operations in reverse order, so on a
        # rollback this runs first and stops it before the empty Listing table
        # is recreated.
        migrations.RunPython(migrations.RunPython.noop, refuse_rollback),
    ]