from django.db import migrations
from django.db.models import OuterRef, Subquery


def assign_default_variants(apps, schema_editor):
    ProductVariant = apps.get_model("products_app", "ProductVariant")
    CartItem = apps.get_model("cart_app", "CartItem")
    default_variant = ProductVariant.objects.filter(product_id=OuterRef("product_id"), size="", color="")
    CartItem.objects.filter(variant__isnull=True).update(variant_id=Subquery(default_variant.values("id")[:1]))


class Migration(migrations.Migration):

    dependencies = [
        ("cart_app", "0002_cart_item_variant"),
    ]

    operations = [
        migrations.RunPython(assign_default_variants, migrations.RunPython.noop),
    ]
