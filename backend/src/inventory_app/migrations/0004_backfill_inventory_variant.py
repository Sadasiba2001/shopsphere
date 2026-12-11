from django.db import migrations
from django.db.models import OuterRef, Subquery


def assign_default_variants(apps, schema_editor):
    ProductVariant = apps.get_model("products_app", "ProductVariant")
    Inventory = apps.get_model("inventory_app", "Inventory")
    default_variant = ProductVariant.objects.filter(product_id=OuterRef("product_id"), size="", color="")
    Inventory.objects.filter(variant__isnull=True).update(variant_id=Subquery(default_variant.values("id")[:1]))


class Migration(migrations.Migration):

    dependencies = [
        ("inventory_app", "0003_inventory_variant"),
    ]

    operations = [
        migrations.RunPython(assign_default_variants, migrations.RunPython.noop),
    ]
