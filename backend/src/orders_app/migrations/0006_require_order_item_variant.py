import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("orders_app", "0005_backfill_order_item_variant"),
    ]

    operations = [
        migrations.AlterField(
            model_name="orderitem",
            name="variant",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name="order_items",
                to="products_app.productvariant",
            ),
        ),
        migrations.RemoveConstraint(model_name="orderitem", name="order_item_product_unique_per_order"),
        migrations.AddConstraint(
            model_name="orderitem",
            constraint=models.UniqueConstraint(fields=("order", "variant"), name="order_item_variant_unique_per_order"),
        ),
    ]
