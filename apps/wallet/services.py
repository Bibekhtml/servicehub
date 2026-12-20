import uuid
from decimal import Decimal
from django.db import transaction
from .models import Wallet, WalletTransaction


class InsufficientBalanceError(Exception):
    pass


def transfer_for_offer(customer, provider, amount: Decimal, offer_id: int, listing_title: str = ""):
    amount = Decimal(str(amount)).quantize(Decimal("0.01"))
    if amount <= 0:
        raise ValueError("Payment amount must be greater than zero.")

    with transaction.atomic():
        # Lock rows in deterministic order to avoid deadlocks
        user_ids = sorted([customer.id, provider.id])
        wallets = {
            w.user_id: w
            for w in Wallet.objects.select_for_update().filter(user_id__in=user_ids)
        }
        sender_wallet = wallets.get(customer.id) or Wallet.objects.select_for_update().get_or_create(user=customer)[0]
        receiver_wallet = wallets.get(provider.id) or Wallet.objects.select_for_update().get_or_create(user=provider)[0]

        if sender_wallet.balance < amount:
            raise InsufficientBalanceError(
                f"Insufficient balance (₹{sender_wallet.balance}). Please deposit at least ₹{amount - sender_wallet.balance}."
            )

        sender_wallet.balance -= amount
        sender_wallet.save(update_fields=["balance", "updated_at"])

        receiver_wallet.balance += amount
        receiver_wallet.save(update_fields=["balance", "updated_at"])

        ref = f"SH-{uuid.uuid4().hex[:10].upper()}"
        desc_title = f" for {listing_title}" if listing_title else f" (Offer #{offer_id})"

        WalletTransaction.objects.create(
            wallet=sender_wallet,
            tx_type="PAYMENT_SENT",
            amount=amount,
            balance_after=sender_wallet.balance,
            status="SUCCESS",
            description=f"Paid @{provider.username}{desc_title}",
            reference_id=f"{ref}-OUT",
            counterparty=provider,
            offer_id=offer_id,
        )
        WalletTransaction.objects.create(
            wallet=receiver_wallet,
            tx_type="PAYMENT_RECEIVED",
            amount=amount,
            balance_after=receiver_wallet.balance,
            status="SUCCESS",
            description=f"Received from @{customer.username}{desc_title}",
            reference_id=f"{ref}-IN",
            counterparty=customer,
            offer_id=offer_id,
        )
    return ref
