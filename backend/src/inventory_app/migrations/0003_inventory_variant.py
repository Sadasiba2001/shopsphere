import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("inventory_app", "0002_backfill_inventory_for_existing_products"),
        ("products_app", "0007_backfill_default_variants"),
    ]

    operations = [
        migrations.AlterField(
            model_name="inventory",
            name="product",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="inventories",
                to="products_app.product",
            ),
        ),
        migrations.AddField(
            model_name="inventory",
            name="variant",
            field=models.OneToOneField(
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="inventory",
                to="products_app.productvariant",
            ),
        ),
    ]
