from django.contrib import messages
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render

from .models import Profile
from .profile_forms import ProfileForm

User = get_user_model()


def _get_user_listings(target_user):
    try:
        from apps.listings.models import Listing
        return Listing.objects.filter(provider=target_user).order_by("-created_at")
    except Exception:
        return []


@login_required
def my_profile(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    listings = _get_user_listings(request.user)
    return render(
        request,
        "accounts/profile_detail.html",
        {
            "profile_user": request.user,
            "profile": profile,
            "listings": listings,
            "is_owner": True,
        },
    )


def public_profile(request, username):
    profile_user = get_object_or_404(User, username=username)
    profile, _ = Profile.objects.get_or_create(user=profile_user)
    listings = _get_user_listings(profile_user)
    return render(
        request,
        "accounts/profile_detail.html",
        {
            "profile_user": profile_user,
            "profile": profile,
            "listings": listings,
            "is_owner": request.user.is_authenticated and request.user == profile_user,
        },
    )


@login_required
def edit_profile(request):
    profile, _ = Profile.objects.get_or_create(user=request.user)
    if request.method == "POST":
        form = ProfileForm(request.POST, request.FILES, instance=profile)
        if form.is_valid():
            form.save()
            messages.success(request, "Your profile has been updated.")
            return redirect("my_profile")
    else:
        form = ProfileForm(instance=profile)
    return render(
        request,
        "accounts/profile_edit.html",
        {"form": form, "profile": profile},
    )
