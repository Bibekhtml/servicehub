import math
from django.conf import settings
from django.db import models
from django.db.models import Q, CheckConstraint

CATEGORY_CHOICES = [
    ("plumbing", "Plumbing"),
    ("ac_repair", "AC Repair"),
    ("electrician", "Electrician"),
    ("tutoring", "Tutoring"),
    ("cleaning", "Home Cleaning"),
    ("carpentry", "Carpentry"),
    ("other", "Other"),
]

class ServiceListing(models.Model):
    provider = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="listings")
    title = models.CharField(max_length=140)
    description = models.TextField()
    category = models.CharField(max_length=32, choices=CATEGORY_CHOICES, db_index=True)
    asking_price = models.DecimalField(max_digits=10, decimal_places=2)
    min_price = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    latitude = models.FloatField(default=28.6139)
    longitude = models.FloatField(default=77.2090)
    service_radius_km = models.PositiveIntegerField(default=10)
    area_label = models.CharField(max_length=120, default="Delhi")
    is_active = models.BooleanField(default=True, db_index=True)
    image = models.ImageField(upload_to="listings/", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        constraints = [
            CheckConstraint(condition=Q(asking_price__gt=0), name="asking_price_gt_0"),
            CheckConstraint(condition=Q(min_price__isnull=True) | Q(min_price__gt=0), name="min_price_gt_0"),
        ]

    def __str__(self):
        return f"{self.title} (₹{self.asking_price})"

    def approx_coords(self):
        """Privacy: round public coordinates so exact home/shop address stays private."""
        return round(self.latitude, 2), round(self.longitude, 2)

    def distance_km_from(self, lat, lon):
        r = 6371.0
        dlat = math.radians(self.latitude - lat)
        dlon = math.radians(self.longitude - lon)
        a = (
            math.sin(dlat / 2) ** 2
            + math.cos(math.radians(lat))
            * math.cos(math.radians(self.latitude))
            * math.sin(dlon / 2) ** 2
        )
        return round(r * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a)), 1)
