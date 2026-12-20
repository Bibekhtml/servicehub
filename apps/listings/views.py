from django import forms
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect, get_object_or_404
from .models import ServiceListing, CATEGORY_CHOICES

class ListingForm(forms.ModelForm):
    class Meta:
        model = ServiceListing
        fields = [
            "title", "description", "category", "image",
            "asking_price", "min_price",
            "area_label", "latitude", "longitude", "service_radius_km"
        ]
        widgets = {
            "latitude": forms.HiddenInput(),
            "longitude": forms.HiddenInput(),
        }

def listing_list(request):
    qs = ServiceListing.objects.filter(is_active=True).select_related("provider")
    category = request.GET.get("category", "")
    max_price = request.GET.get("max_price", "")
    q = request.GET.get("q", "").strip()
    user_lat = request.GET.get("lat")
    user_lon = request.GET.get("lon")

    if category:
        qs = qs.filter(category=category)
    if max_price:
        try:
            qs = qs.filter(asking_price__lte=float(max_price))
        except ValueError:
            pass
    if q:
        qs = qs.filter(title__icontains=q) | qs.filter(description__icontains=q)

    listings = list(qs)
    if user_lat and user_lon:
        try:
            lat_f, lon_f = float(user_lat), float(user_lon)
            for item in listings:
                item.distance_km = item.distance_km_from(lat_f, lon_f)
            listings.sort(key=lambda x: x.distance_km)
        except ValueError:
            pass

    return render(request, "listings/list.html", {
        "listings": listings,
        "categories": CATEGORY_CHOICES,
        "selected_category": category,
        "max_price": max_price,
        "q": q,
    })

def listing_detail(request, pk):
    listing = get_object_or_404(ServiceListing.objects.select_related("provider"), pk=pk)
    user_pending_offer = None
    if request.user.is_authenticated:
        user_pending_offer = listing.offers.filter(customer=request.user, status="pending").first()
    return render(request, "listings/detail.html", {
        "listing": listing,
        "user_pending_offer": user_pending_offer,
    })

@login_required
def listing_create(request):
    if not request.user.is_verified:
        messages.error(request, "Please verify your email before posting a listing.")
        return redirect("listing_list")

    if request.method == "POST":
        form = ListingForm(request.POST, request.FILES)
        if form.is_valid():
            listing = form.save(commit=False)
            listing.provider = request.user
            listing.save()
            messages.success(request, "Listing published!")
            return redirect("listing_detail", pk=listing.pk)
    else:
        form = ListingForm(initial={"latitude": 28.6139, "longitude": 77.2090})
    return render(request, "listings/create.html", {"form": form})
