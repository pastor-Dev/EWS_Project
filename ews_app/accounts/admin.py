from django.contrib import admin

# Register your models here.


from django.contrib.auth.models import AbstractUser
from django.db import models
from django.contrib import admin

# Register your models here.

"""
accounts/admin.py
-----------------
Registers the custom User model in the Django admin panel,
extending the built-in UserAdmin to expose our custom 'role'
and 'contact_info' fields.
"""

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import User


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    """
    Customized admin interface for the User model.

    Extends Django's BaseUserAdmin so we keep all the built-in functionality
    (password hashing, group management, permission widgets) and only add
    our custom fields to the appropriate sections.
    """

    # Columns shown in the user list view
    list_display = (
        "username",
        "email",
        "get_full_name",
        "role",
        "is_active",
        "date_joined",
    )

    # Filters shown in the right sidebar
    list_filter = ("role", "is_active", "is_staff", "date_joined")

    # Searchable fields
    search_fields = ("username", "email", "first_name", "last_name")

    # Default ordering
    ordering = ("-date_joined",)

    # Add 'role' and 'contact_info' to the user detail page
    # We extend the parent class's fieldsets to keep all defaults
    fieldsets = BaseUserAdmin.fieldsets + (
        ("EWS Role & Contact", {
            "fields": ("role", "contact_info"),
        }),
    )

    # Add 'role' to the "create new user" form too
    add_fieldsets = BaseUserAdmin.add_fieldsets + (
        ("EWS Role & Contact", {
            "fields": ("role", "contact_info", "email"),
        }),
    )