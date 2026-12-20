from apps.accounts import profile_views
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path
from apps.core.views import health_check
from apps.accounts import views as acc_views
from apps.listings import views as list_views
from apps.offers import views as off_views
from apps.bookings import views as book_views
from apps.support_bot import views as bot_views

urlpatterns = [
    path("wallet/", include("apps.wallet.urls")),
    path("profile/", profile_views.my_profile, name="my_profile"),
    path("profile/edit/", profile_views.edit_profile, name="edit_profile"),
    path("u/<str:username>/", profile_views.public_profile, name="public_profile"),

    path("admin/", admin.site.urls),
    path("health/", health_check, name="health_check"),

    # Accounts
    path("signup/", acc_views.signup_view, name="signup"),
    path("login/", auth_views.LoginView.as_view(template_name="accounts/login.html", authentication_form=acc_views.StyledLoginForm), name="login"),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("verify-code/", acc_views.verify_code_view, name="verify_code"),
    path("resend-verification/", acc_views.resend_verification_view, name="resend_verification"),

    # Listings
    path("", list_views.listing_list, name="listing_list"),
    path("listings/new/", list_views.listing_create, name="listing_create"),
    path("listings/<int:pk>/", list_views.listing_detail, name="listing_detail"),

    # Offers
    path("listings/<int:listing_pk>/offer/", off_views.send_offer_view, name="send_offer"),
    path("offers/", off_views.my_offers_view, name="my_offers"),
    path("offers/<int:offer_id>/accept/", off_views.accept_offer_view, name="accept_offer"),
    path("offers/<int:offer_id>/reject/", off_views.reject_offer_view, name="reject_offer"),

    # Bookings & Chat
    path("bookings/", book_views.booking_list, name="booking_list"),
    path("bookings/<int:pk>/", book_views.booking_detail, name="booking_detail"),
    path("bookings/<int:pk>/message/", book_views.send_message_view, name="send_message"),
    path("bookings/<int:pk>/messages/poll/", book_views.poll_messages_view, name="poll_messages"),
    path("bookings/<int:pk>/complete/", book_views.complete_booking_view, name="complete_booking"),
    path("bookings/<int:pk>/review/", book_views.submit_review_view, name="submit_review"),
    # AI Support & Listing Writer
    path("support/", bot_views.support_chat_view, name="support_chat"),
    path("api/support/ask/", bot_views.support_ask_api, name="support_ask"),
    path("api/ai/improve-listing/", bot_views.ai_improve_listing, name="ai_improve_listing"),
]

from django.conf import settings
from django.conf.urls.static import static
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
