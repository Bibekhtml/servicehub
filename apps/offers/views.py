from decimal import Decimal, InvalidOperation
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.shortcuts import render, redirect, get_object_or_404
from apps.listings.models import ServiceListing
from .models import Offer
from .services import create_offer, accept_offer, reject_offer

@login_required
def send_offer_view(request, listing_pk):
    listing = get_object_or_404(ServiceListing, pk=listing_pk)
    if request.method == "POST":
        try:
            price = Decimal(request.POST.get("proposed_price", "0"))
            msg = request.POST.get("message", "").strip()
            create_offer(request.user, listing, price, msg)
            messages.success(request, "Offer sent to the provider!")
        except (InvalidOperation, ValidationError) as e:
            messages.error(request, str(e))
    return redirect("listing_detail", pk=listing.pk)

@login_required
def my_offers_view(request):
    received = Offer.objects.filter(listing__provider=request.user).select_related("listing", "customer")
    sent = Offer.objects.filter(customer=request.user).select_related("listing", "listing__provider")
    return render(request, "offers/dashboard.html", {"received": received, "sent": sent})

@login_required
def accept_offer_view(request, offer_id):
    if request.method == "POST":
        try:
            booking = accept_offer(offer_id, request.user)
            messages.success(request, "Offer accepted! Booking created and private chat is now open.")
            return redirect("booking_detail", pk=booking.pk)
        except (PermissionDenied, ValidationError) as e:
            messages.error(request, str(e))
    return redirect("my_offers")

@login_required
def reject_offer_view(request, offer_id):
    if request.method == "POST":
        try:
            reject_offer(offer_id, request.user)
            messages.info(request, "Offer rejected.")
        except (PermissionDenied, ValidationError) as e:
            messages.error(request, str(e))
    return redirect("my_offers")
