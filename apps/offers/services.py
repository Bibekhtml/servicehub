from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from apps.bookings.models import Booking, Conversation
from .models import Offer, OfferEvent

def create_offer(customer, listing, proposed_price, message=""):
    if not customer.is_verified:
        raise ValidationError("Please verify your email before making an offer.")
    if listing.provider_id == customer.id:
        raise ValidationError("You cannot make an offer on your own listing.")
    if proposed_price <= 0:
        raise ValidationError("Proposed price must be greater than zero.")
    if listing.min_price is not None and proposed_price < listing.min_price:
        raise ValidationError(f"Offer must be at least ₹{listing.min_price}.")
    if Offer.objects.filter(listing=listing, customer=customer, status="pending").exists():
        raise ValidationError("You already have a pending offer on this listing.")

    offer = Offer.objects.create(
        listing=listing,
        customer=customer,
        proposed_price=proposed_price,
        message=message,
    )
    OfferEvent.objects.create(offer=offer, actor=customer, action="created", note=f"Proposed ₹{proposed_price}")
    return offer

def accept_offer(offer_id, actor):
    """Atomic, row-locked, authorized, and idempotent offer acceptance."""
    with transaction.atomic():
        offer = Offer.objects.select_for_update().select_related("listing", "customer").get(pk=offer_id)
        if offer.listing.provider_id != actor.id:
            raise PermissionDenied("Only the listing owner can accept offers.")

        # Idempotency: if already accepted, return existing booking
        if offer.status == "accepted":
            return Booking.objects.get(offer=offer)

        if offer.status != "pending":
            raise ValidationError(f"Cannot accept an offer with status '{offer.status}'.")

        offer.status = "accepted"
        offer.save(update_fields=["status"])
        OfferEvent.objects.create(offer=offer, actor=actor, action="accepted")

        booking, _ = Booking.objects.get_or_create(
            offer=offer,
            defaults={
                "listing": offer.listing,
                "provider": offer.listing.provider,
                "customer": offer.customer,
                "agreed_price": offer.proposed_price,
                "status": "confirmed",
            },
        )
        Conversation.objects.get_or_create(booking=booking)
        return booking

def reject_offer(offer_id, actor):
    with transaction.atomic():
        offer = Offer.objects.select_for_update().select_related("listing").get(pk=offer_id)
        if offer.listing.provider_id != actor.id:
            raise PermissionDenied("Only the listing owner can reject offers.")
        if offer.status != "pending":
            raise ValidationError("Only pending offers can be rejected.")
        offer.status = "rejected"
        offer.save(update_fields=["status"])
        OfferEvent.objects.create(offer=offer, actor=actor, action="rejected")
        return offer
