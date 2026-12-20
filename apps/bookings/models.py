from django.conf import settings
from django.db import models
from django.db.models import Q, CheckConstraint, UniqueConstraint
from apps.listings.models import ServiceListing

class Booking(models.Model):
    STATUS_CHOICES = [
        ("confirmed", "Confirmed"),
        ("completed", "Completed"),
        ("cancelled", "Cancelled"),
    ]
    offer = models.OneToOneField("offers.Offer", on_delete=models.PROTECT, related_name="booking")
    listing = models.ForeignKey(ServiceListing, on_delete=models.PROTECT, related_name="bookings")
    provider = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="provider_bookings")
    customer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="customer_bookings")
    agreed_price = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=16, choices=STATUS_CHOICES, default="confirmed", db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            CheckConstraint(condition=Q(agreed_price__gt=0), name="booking_price_gt_0"),
        ]

    def __str__(self):
        return f"Booking #{self.pk} - {self.listing.title} (₹{self.agreed_price})"

class Conversation(models.Model):
    booking = models.OneToOneField(Booking, on_delete=models.CASCADE, related_name="conversation")
    created_at = models.DateTimeField(auto_now_add=True)

class Message(models.Model):
    conversation = models.ForeignKey(Conversation, on_delete=models.CASCADE, related_name="messages")
    sender = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    body = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["created_at"]

class Review(models.Model):
    booking = models.ForeignKey(Booking, on_delete=models.CASCADE, related_name="reviews")
    reviewer = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    rating = models.PositiveSmallIntegerField()
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            CheckConstraint(condition=Q(rating__gte=1, rating__lte=5), name="rating_1_to_5"),
            UniqueConstraint(fields=["booking", "reviewer"], name="one_review_per_person_per_booking"),
        ]
