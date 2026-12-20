from django.views.decorators.csrf import csrf_exempt
import hashlib
import hmac
import json
import os
from decimal import Decimal

import razorpay
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from .models import Wallet, WalletTransaction
from .services import InsufficientBalanceError, transfer_for_offer


def _get_razorpay_keys():
    return (
        os.environ.get("RAZORPAY_KEY_ID", "").strip(),
        os.environ.get("RAZORPAY_KEY_SECRET", "").strip(),
    )


@login_required
def wallet_dashboard(request):
    wallet, _ = Wallet.objects.get_or_create(user=request.user)
    transactions = wallet.transactions.select_related("counterparty").all()[:50]
    key_id, _ = _get_razorpay_keys()
    keys_configured = bool(key_id and "YOUR_KEY_ID" not in key_id)

    total_deposited = sum(
        (t.amount for t in transactions if t.tx_type == "DEPOSIT" and t.status == "SUCCESS"),
        Decimal("0.00"),
    )
    total_spent = sum(
        (t.amount for t in transactions if t.tx_type == "PAYMENT_SENT" and t.status == "SUCCESS"),
        Decimal("0.00"),
    )
    total_earned = sum(
        (t.amount for t in transactions if t.tx_type == "PAYMENT_RECEIVED" and t.status == "SUCCESS"),
        Decimal("0.00"),
    )

    return render(
        request,
        "wallet/dashboard.html",
        {
            "wallet": wallet,
            "transactions": transactions,
            "razorpay_key_id": key_id if keys_configured else "",
            "keys_configured": keys_configured,
            "total_deposited": total_deposited,
            "total_spent": total_spent,
            "total_earned": total_earned,
        },
    )


@login_required
@require_POST
def create_deposit_order(request):
    try:
        data = json.loads(request.body.decode("utf-8"))
        amount = Decimal(str(data.get("amount", "0"))).quantize(Decimal("0.01"))
    except Exception:
        return JsonResponse({"error": "Invalid amount."}, status=400)

    if amount < Decimal("1.00") or amount > Decimal("100000.00"):
        return JsonResponse({"error": "Enter an amount between ₹1 and ₹1,00,000."}, status=400)

    key_id, key_secret = _get_razorpay_keys()
    if not key_id or not key_secret or "YOUR_KEY_ID" in key_id:
        return JsonResponse(
            {"error": "Razorpay Test keys are not configured in .env yet."},
            status=400,
        )

    client = razorpay.Client(auth=(key_id, key_secret))
    amount_paise = int(amount * 100)
    try:
        order = client.order.create(
            {
                "amount": amount_paise,
                "currency": "INR",
                "payment_capture": 1,
                "notes": {"user_id": str(request.user.id), "username": request.user.username},
            }
        )
    except Exception as e:
        return JsonResponse({"error": f"Razorpay error: {e}"}, status=502)

    wallet, _ = Wallet.objects.get_or_create(user=request.user)
    WalletTransaction.objects.create(
        wallet=wallet,
        tx_type="DEPOSIT",
        amount=amount,
        balance_after=wallet.balance,
        status="PENDING",
        description="Razorpay Test Mode Deposit",
        reference_id=order["id"],
        razorpay_order_id=order["id"],
    )

    return JsonResponse(
        {
            "order_id": order["id"],
            "amount": amount_paise,
            "currency": "INR",
            "key_id": key_id,
            "user_name": request.user.username,
            "user_email": request.user.email or "",
        }
    )


@csrf_exempt
@require_POST
def verify_deposit(request):
    is_json = "application/json" in (request.content_type or "")
    try:
        data = json.loads(request.body.decode("utf-8")) if is_json else request.POST
        order_id = data["razorpay_order_id"]
        payment_id = data["razorpay_payment_id"]
        signature = data["razorpay_signature"]
    except Exception:
        if is_json:
            return JsonResponse({"error": "Missing payment verification fields."}, status=400)
        messages.error(request, "Payment verification failed: missing fields.")
        return redirect("wallet_dashboard")

    _, key_secret = _get_razorpay_keys()
    expected = hmac.new(
        key_secret.encode("utf-8"),
        f"{order_id}|{payment_id}".encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()

    if not hmac.compare_digest(expected, signature):
        if is_json:
            return JsonResponse({"error": "Invalid payment signature."}, status=400)
        messages.error(request, "Invalid payment signature.")
        return redirect("wallet_dashboard")

    with transaction.atomic():
        tx = get_object_or_404(
            WalletTransaction.objects.select_for_update(),
            razorpay_order_id=order_id,
        )
        if tx.status != "SUCCESS":
            wallet = Wallet.objects.select_for_update().get(id=tx.wallet_id)
            wallet.balance += tx.amount
            wallet.save(update_fields=["balance", "updated_at"])

            tx.status = "SUCCESS"
            tx.razorpay_payment_id = payment_id
            tx.balance_after = wallet.balance
            tx.save(update_fields=["status", "razorpay_payment_id", "balance_after"])
            if not is_json:
                messages.success(request, f"Deposited ?{tx.amount} into your wallet!")
        else:
            wallet = tx.wallet

    if is_json:
        return JsonResponse({"status": "ok", "balance": str(wallet.balance)})
    return redirect("wallet_dashboard")


@login_required
@require_POST
def pay_offer_from_wallet(request, offer_id):
    from apps.offers.models import Offer

    offer = get_object_or_404(
        Offer.objects.select_related("listing", "listing__provider", "customer"),
        id=offer_id,
        customer=request.user,
    )
    if str(offer.status).lower() != "accepted":
        messages.error(request, "You can only pay after the provider accepts your offer.")
        return redirect(request.META.get("HTTP_REFERER", "wallet_dashboard"))

    if WalletTransaction.objects.filter(offer_id=offer.id, tx_type="PAYMENT_SENT", status="SUCCESS").exists():
        messages.info(request, "This offer has already been paid.")
        return redirect(request.META.get("HTTP_REFERER", "wallet_dashboard"))

    try:
        ref = transfer_for_offer(
            customer=request.user,
            provider=offer.listing.provider,
            amount=offer.proposed_price,
            offer_id=offer.id,
            listing_title=offer.listing.title,
        )
        messages.success(request, f"Payment of ₹{offer.proposed_price} sent successfully! Ref: {ref}")
    except InsufficientBalanceError as e:
        messages.error(request, str(e))
        return redirect("wallet_dashboard")
    except Exception as e:
        messages.error(request, f"Payment failed: {e}")

    return redirect(request.META.get("HTTP_REFERER", "wallet_dashboard"))
