from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import render, redirect, get_object_or_404
from .models import Booking, Message, Review

def _get_authorized_booking(user, pk):
    booking = get_object_or_404(
        Booking.objects.select_related("listing", "provider", "customer", "conversation"),
        pk=pk,
    )
    if user.id not in (booking.provider_id, booking.customer_id):
        raise PermissionDenied("You are not a participant in this booking.")
    return booking

@login_required
def booking_list(request):
    bookings = Booking.objects.filter(
        Q(provider=request.user) | Q(customer=request.user)
    ).select_related("listing", "provider", "customer")
    return render(request, "bookings/list.html", {"bookings": bookings})

@login_required
def booking_detail(request, pk):
    booking = _get_authorized_booking(request.user, pk)
    chat_messages = booking.conversation.messages.select_related("sender")
    user_review = booking.reviews.filter(reviewer=request.user).first()
    reviews = booking.reviews.select_related("reviewer")
    return render(request, "bookings/detail.html", {
        "booking": booking,
        "chat_messages": chat_messages,
        "user_review": user_review,
        "reviews": reviews,
    })

@login_required
def send_message_view(request, pk):
    booking = _get_authorized_booking(request.user, pk)
    if request.method == "POST":
        body = request.POST.get("body", "").strip()
        if body:
            Message.objects.create(conversation=booking.conversation, sender=request.user, body=body)
    return redirect("booking_detail", pk=pk)

@login_required
def poll_messages_view(request, pk):
    booking = _get_authorized_booking(request.user, pk)
    after_id = int(request.GET.get("after", 0))
    msgs = booking.conversation.messages.select_related("sender").filter(id__gt=after_id)
    data = [
        {"id": m.id, "sender": m.sender.username, "body": m.body, "created_at": m.created_at.strftime("%H:%M")}
        for m in msgs
    ]
    return JsonResponse({"messages": data})

@login_required
def complete_booking_view(request, pk):
    booking = _get_authorized_booking(request.user, pk)
    if request.method == "POST" and booking.customer_id == request.user.id:
        booking.status = "completed"
        booking.save(update_fields=["status"])
        messages.success(request, "Booking marked as completed! You can now leave a review.")
    return redirect("booking_detail", pk=pk)

@login_required
def submit_review_view(request, pk):
    booking = _get_authorized_booking(request.user, pk)
    if request.method == "POST":
        if booking.status != "completed":
            messages.error(request, "You can only review a completed booking.")
        else:
            rating = int(request.POST.get("rating", 5))
            comment = request.POST.get("comment", "").strip()
            Review.objects.update_or_create(
                booking=booking,
                reviewer=request.user,
                defaults={"rating": max(1, min(5, rating)), "comment": comment},
            )
            messages.success(request, "Review submitted!")
    return redirect("booking_detail", pk=pk)
