from django.db import migrations
from django.db.models import OuterRef, Subquery


def assign_default_variants(apps, schema_editor):
    ProductVariant = apps.get_model("products_app", "ProductVariant")
    OrderItem = apps.get_model("orders_app", "OrderItem")
    default_variant = ProductVariant.objects.filter(product_id=OuterRef("product_id"), size="", color="")
    OrderItem.objects.filter(variant__isnull=True).update(variant_id=Subquery(default_variant.values("id")[:1]))


class Migration(migrations.Migration):

    dependencies = [
        ("orders_app", "0004_order_item_variant"),
    ]

    operations = [
        migrations.RunPython(assign_default_variants, migrations.RunPython.noop),
    ]
