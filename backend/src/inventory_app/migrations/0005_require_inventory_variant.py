import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("inventory_app", "0004_backfill_inventory_variant"),
    ]

    operations = [
        migrations.AlterField(
            model_name="inventory",
            name="variant",
            field=models.OneToOneField(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="inventory",
                to="products_app.productvariant",
            ),
        ),
    ]
