from django.urls import path
from . import views

urlpatterns = [
    path("", views.wallet_dashboard, name="wallet_dashboard"),
    path("deposit/create-order/", views.create_deposit_order, name="wallet_create_order"),
    path("deposit/verify/", views.verify_deposit, name="wallet_verify_deposit"),
    path("pay-offer/<int:offer_id>/", views.pay_offer_from_wallet, name="wallet_pay_offer"),
]
