import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("cart_app", "0003_backfill_cart_item_variant"),
    ]

    operations = [
        migrations.AlterField(
            model_name="cartitem",
            name="variant",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name="cart_items",
                to="products_app.productvariant",
            ),
        ),
        migrations.RemoveConstraint(model_name="cartitem", name="cart_item_product_unique_per_cart"),
        migrations.AddConstraint(
            model_name="cartitem",
            constraint=models.UniqueConstraint(fields=("cart", "variant"), name="cart_item_variant_unique_per_cart"),
        ),
    ]
