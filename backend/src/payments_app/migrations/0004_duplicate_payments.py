from django.db import migrations, models

DUPLICATE_CAPTURE_REASON = "Captured after the order was already paid. Refund this payment from the Razorpay Dashboard."


def flag_existing_duplicates(apps, schema_editor):
    payments = apps.get_model("payments_app", "Payment").objects.using(schema_editor.connection.alias)
    payments.filter(status="PROCESSING", failure_reason=DUPLICATE_CAPTURE_REASON).update(is_duplicate=True)


def reopen_refunded_duplicates(apps, schema_editor):
    payments = apps.get_model("payments_app", "Payment").objects.using(schema_editor.connection.alias)
    payments.filter(status="REFUNDED", is_duplicate=True).update(
        status="PROCESSING",
        failure_reason=DUPLICATE_CAPTURE_REASON,
    )


class Migration(migrations.Migration):

    dependencies = [
        ("payments_app", "0003_refund_source_reference"),
    ]

    operations = [
        migrations.RemoveConstraint(
            model_name="payment",
            name="payment_one_captured_per_order",
        ),
        migrations.AddField(
            model_name="payment",
            name="is_duplicate",
            field=models.BooleanField(default=False),
        ),
        migrations.AddConstraint(
            model_name="payment",
            constraint=models.UniqueConstraint(
                condition=models.Q(
                    ("is_duplicate", False),
                    ("status__in", ("SUCCESS", "REFUND_PENDING", "PARTIALLY_REFUNDED", "REFUNDED")),
                ),
                fields=("order",),
                name="payment_one_captured_per_order",
            ),
        ),
        migrations.RunPython(flag_existing_duplicates, reopen_refunded_duplicates),
    ]
