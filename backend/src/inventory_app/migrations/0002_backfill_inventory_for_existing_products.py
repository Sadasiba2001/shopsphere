from django.db import migrations


def create_missing_inventories(apps, schema_editor):
    Product = apps.get_model("products_app", "Product")
    Inventory = apps.get_model("inventory_app", "Inventory")
    product_ids = Product.objects.filter(inventory__isnull=True).values_list("id", flat=True)
    Inventory.objects.bulk_create(Inventory(product_id=product_id) for product_id in product_ids)


class Migration(migrations.Migration):

    dependencies = [
        ("inventory_app", "0001_initial"),
        ("products_app", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(create_missing_inventories, migrations.RunPython.noop),
    ]
