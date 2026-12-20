from django.conf import settings
from django.core.mail import send_mail
from .models import EmailToken

def send_verification_code(user):
    _, raw_code = EmailToken.create_otp_for_user(user)
    send_mail(
        subject="Your ServiceHub verification code",
        message=(
            f"Hi {user.username},\n\n"
            f"Your 6-digit ServiceHub verification code is: {raw_code}\n\n"
            f"This code expires in 15 minutes. If you did not request this, you can ignore this email."
        ),
        from_email=getattr(settings, "DEFAULT_FROM_EMAIL", "noreply@servicehub.local"),
        recipient_list=[user.email],
        fail_silently=False,
    )
    return raw_code
