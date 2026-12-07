import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models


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
    ]
