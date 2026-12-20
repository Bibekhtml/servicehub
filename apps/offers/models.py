from django.conf import settings
from django.db import models
from django.db.models import Q, CheckConstraint, UniqueConstraint
from apps.listings.models import ServiceListing

class Offer(models.Model):
    STATUS_CHOICES = [
        ("pending", "Pending"),
        ("accepted", "Accepted"),
        ("rejected", "Rejected"),
        ("withdrawn", "Withdrawn"),
        ("expired", "Expired"),
    ]
    listing = models.ForeignKey(ServiceListing, on_delete=models.CASCADE, related_name="offers")
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="sent_offers")
    proposed_price = models.DecimalField(max_digits=10, decimal_places=2)
    message = models.TextField(blank=True)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="pending", db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            CheckConstraint(condition=Q(proposed_price__gt=0), name="offer_price_gt_0"),
            UniqueConstraint(
                fields=["listing", "customer"],
                condition=Q(status="pending"),
                name="one_pending_offer_per_customer_per_listing",
            ),
        ]

    def __str__(self):
        return f"Offer ₹{self.proposed_price} on {self.listing.title} ({self.status})"

class OfferEvent(models.Model):
    offer = models.ForeignKey(Offer, on_delete=models.CASCADE, related_name="events")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True)
    action = models.CharField(max_length=32)
    note = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
