from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class KnowWiseUserAdmin(UserAdmin):
    fieldsets = UserAdmin.fieldsets + (("KnowWise", {"fields": ("role",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("KnowWise", {"fields": ("role",)}),)
    list_display = ("username", "email", "role", "is_staff")
    list_filter = UserAdmin.list_filter + ("role",)
