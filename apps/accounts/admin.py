from django.contrib import admin
from django.contrib.auth.admin import UserAdmin
from .models import User, EmailToken

@admin.register(User)
class CustomUserAdmin(UserAdmin):
    list_display = ("email", "username", "is_verified", "is_staff")
    fieldsets = UserAdmin.fieldsets + (("Verification", {"fields": ("is_verified",)}),)

admin.site.register(EmailToken)
