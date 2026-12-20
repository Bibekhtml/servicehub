from django import forms
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm
from django.shortcuts import redirect, render
from django.utils import timezone
from .models import EmailToken, User
from .services import send_verification_code

INPUT_CLASS = (
    "w-full rounded-lg border border-slate-300 px-3.5 py-2.5 text-sm text-slate-900 "
    "placeholder-slate-400 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-500/20"
)

class StyledLoginForm(AuthenticationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Email address"
        self.fields["username"].widget.attrs.update({
            "class": INPUT_CLASS,
            "placeholder": "you@example.com",
            "autocomplete": "email",
        })
        self.fields["password"].widget.attrs.update({
            "class": INPUT_CLASS,
            "placeholder": "Enter your password",
            "autocomplete": "current-password",
        })

class SignupForm(forms.ModelForm):
    password = forms.CharField(
        widget=forms.PasswordInput(attrs={
            "class": INPUT_CLASS,
            "placeholder": "Create a password",
            "autocomplete": "new-password",
        })
    )

    class Meta:
        model = User
        fields = ["username", "email", "password"]
        widgets = {
            "username": forms.TextInput(attrs={"class": INPUT_CLASS, "placeholder": "Your name or handle"}),
            "email": forms.EmailInput(attrs={"class": INPUT_CLASS, "placeholder": "you@example.com"}),
        }

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])
        if commit:
            user.save()
        return user

def signup_view(request):
    if request.method == "POST":
        form = SignupForm(request.POST)
        if form.is_valid():
            user = form.save()
            try:
                send_verification_code(user)
                messages.success(request, f"We sent a 6-digit verification code to {user.email}.")
            except Exception as e:
                messages.error(request, f"Account created, but email failed to send: {e}")
            login(request, user)
            return redirect("verify_code")
    else:
        form = SignupForm()
    return render(request, "accounts/signup.html", {"form": form})

@login_required
def verify_code_view(request):
    if request.user.is_verified:
        return redirect("listing_list")

    if request.method == "POST":
        code = request.POST.get("code", "").strip()
        code_hash = EmailToken.hash_code(code)
        token_obj = (
            EmailToken.objects.filter(user=request.user, token_hash=code_hash)
            .order_by("-created_at")
            .first()
        )
        if not token_obj or not token_obj.is_valid:
            messages.error(request, "Invalid or expired verification code. Please try again.")
        else:
            token_obj.used_at = timezone.now()
            token_obj.save(update_fields=["used_at"])
            request.user.is_verified = True
            request.user.save(update_fields=["is_verified"])
            messages.success(request, "Email verified! Welcome to ServiceHub.")
            return redirect("listing_list")

    return render(request, "accounts/verify_code.html")

@login_required
def resend_verification_view(request):
    if request.user.is_verified:
        messages.info(request, "Your email is already verified.")
        return redirect("listing_list")
    try:
        send_verification_code(request.user)
        messages.success(request, f"A new 6-digit code was sent to {request.user.email}.")
    except Exception as e:
        messages.error(request, f"Could not send email: {e}")
    return redirect("verify_code")
