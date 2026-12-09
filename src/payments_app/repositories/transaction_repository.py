from src.payments_app.models import PaymentTransaction


class PaymentTransactionRepository:

    @staticmethod
    def record(payment, transaction_type, status, source, amount, gateway_reference="", metadata=None, refund=None):
        return PaymentTransaction.objects.create(
            payment=payment,
            refund=refund,
            transaction_type=transaction_type,
            status=status,
            source=source,
            amount=amount,
            gateway_reference=gateway_reference or "",
            metadata=metadata or {},
        )
