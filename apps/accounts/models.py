import hashlib
import secrets
from datetime import timedelta
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone

class User(AbstractUser):
    email = models.EmailField(unique=True)
    is_verified = models.BooleanField(default=False)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["username"]

    def __str__(self):
        return f"{self.email} ({'verified' if self.is_verified else 'unverified'})"

class EmailToken(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="email_tokens")
    token_hash = models.CharField(max_length=64, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    expires_at = models.DateTimeField()
    used_at = models.DateTimeField(null=True, blank=True)

    @staticmethod
    def hash_code(raw_code: str) -> str:
        return hashlib.sha256(raw_code.strip().encode("utf-8")).hexdigest()

    @classmethod
    def create_otp_for_user(cls, user):
        # Invalidate any previous unused codes for this user
        cls.objects.filter(user=user, used_at__isnull=True).update(used_at=timezone.now())
        raw_code = f"{secrets.randbelow(900000) + 100000}"  # 6-digit numeric code
        obj = cls.objects.create(
            user=user,
            token_hash=cls.hash_code(raw_code),
            expires_at=timezone.now() + timedelta(minutes=15),
        )
        return obj, raw_code

    @property
    def is_valid(self) -> bool:
        return self.used_at is None and timezone.now() < self.expires_at
from django.conf import settings
from django.db import models
from django.db.models.signals import post_save
from django.dispatch import receiver


class Profile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    full_name = models.CharField(max_length=120, blank=True)
    profession = models.CharField(max_length=120, blank=True)
    about = models.TextField(blank=True)
    photo = models.ImageField(upload_to="profiles/", blank=True, null=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.full_name or self.user.username


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_or_save_user_profile(sender, instance, created, **kwargs):
    if created:
        Profile.objects.get_or_create(user=instance)
    else:
        Profile.objects.get_or_create(user=instance)
