from django.db import models

# Create your models here.
"""
accounts/models.py
------------------
Custom User model for the Early Warning System.

WHY a custom User model?
    Django's official documentation strongly recommends defining a custom User
    model from day one of any new project. Switching later requires a full
    database wipe. We extend AbstractUser to add a 'role' field so we can
    distinguish Academic Advisors from Admin (Head of Department) users.
"""
"""
accounts/models.py
------------------
Custom User model for the Early Warning System.

WHY a custom User model?
    Django's official documentation strongly recommends defining a custom User
    model from day one of any new project. Switching later requires a full
    database wipe. We extend AbstractUser to add a 'role' field so we can
    distinguish Academic Advisors from Admin (Head of Department) users.
"""

from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """
    Custom User model extending Django's AbstractUser.

    Roles:
        - ADMIN:   Head of Department — manages advisor accounts and
                   views departmental-level prediction logs.
        - ADVISOR: Academic Advisor — uploads CSVs and runs predictions.

    All standard fields (username, email, password, first_name, last_name,
    is_active, date_joined) are inherited from AbstractUser.
    """

    class Role(models.TextChoices):
        ADMIN = "ADMIN", "Administrator (HOD)"
        ADVISOR = "ADVISOR", "Academic Advisor"

    role = models.CharField(
        max_length=10,
        choices=Role.choices,
        default=Role.ADVISOR,
        help_text="Determines what areas of the system this user can access.",
    )

    contact_info = models.CharField(
        max_length=100,
        blank=True,
        help_text="Optional phone number or office contact.",
    )

    # Email should be unique — we'll use it as a secondary login identifier
    email = models.EmailField(unique=True)

    def __str__(self):
        return f"{self.get_full_name() or self.username} ({self.get_role_display()})"

    @property
    def is_admin_user(self):
        """Convenience property for templates and views."""
        return self.role == self.Role.ADMIN

    @property
    def is_advisor(self):
        """Convenience property for templates and views."""
        return self.role == self.Role.ADVISOR