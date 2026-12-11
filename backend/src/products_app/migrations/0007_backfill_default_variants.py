from django.db import migrations


def create_default_variants(apps, schema_editor):
    Product = apps.get_model("products_app", "Product")
    ProductVariant = apps.get_model("products_app", "ProductVariant")
    product_ids = Product.objects.filter(variants__isnull=True).values_list("id", flat=True)
    ProductVariant.objects.bulk_create(ProductVariant(product_id=product_id) for product_id in product_ids)


class Migration(migrations.Migration):

    dependencies = [
        ("products_app", "0006_product_variant"),
    ]

    operations = [
        migrations.RunPython(create_default_variants, migrations.RunPython.noop),
    ]
