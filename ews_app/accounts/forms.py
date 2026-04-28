"""
accounts/forms.py
-----------------
Forms for advisor account management (HOD-only operations).
"""

from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.core.exceptions import ValidationError

from .models import User


# Shared Tailwind classes for input styling — keeps forms consistent
INPUT_CLASSES = (
    "w-full px-4 py-3 border border-slate-300 rounded-xl bg-slate-50 "
    "focus:bg-white focus:outline-none focus:ring-4 focus:ring-brand-100 "
    "focus:border-brand-500 transition-all duration-200 text-slate-900 "
    "placeholder-slate-400"
)


class AdvisorCreateForm(UserCreationForm):
    """
    Form for HOD to create a new Academic Advisor account.

    Extends Django's built-in UserCreationForm to inherit:
        - Strong password validation (length, common-password check, etc.)
        - Password confirmation field
        - Built-in password hashing on save

    We add: first_name, last_name, email, contact_info, and force role=ADVISOR.
    """

    first_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            "class": INPUT_CLASSES,
            "placeholder": "e.g. John",
        }),
    )

    last_name = forms.CharField(
        max_length=150,
        required=True,
        widget=forms.TextInput(attrs={
            "class": INPUT_CLASSES,
            "placeholder": "e.g. Adamu",
        }),
    )

    email = forms.EmailField(
        required=True,
        widget=forms.EmailInput(attrs={
            "class": INPUT_CLASSES,
            "placeholder": "advisor@adsu.edu.ng",
        }),
    )

    contact_info = forms.CharField(
        max_length=100,
        required=False,
        widget=forms.TextInput(attrs={
            "class": INPUT_CLASSES,
            "placeholder": "Optional: phone or office",
        }),
    )

    class Meta:
        model = User
        fields = (
            "username",
            "first_name",
            "last_name",
            "email",
            "contact_info",
            "password1",
            "password2",
        )
        widgets = {
            "username": forms.TextInput(attrs={
                "class": INPUT_CLASSES,
                "placeholder": "e.g. j.adamu",
            }),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Apply Tailwind classes to password fields too
        self.fields["password1"].widget.attrs.update({
            "class": INPUT_CLASSES,
            "placeholder": "Min. 8 characters",
        })
        self.fields["password2"].widget.attrs.update({
            "class": INPUT_CLASSES,
            "placeholder": "Repeat password",
        })

    def clean_email(self):
        """Ensure email is unique."""
        email = self.cleaned_data.get("email")
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("An account with this email already exists.")
        return email

    def save(self, commit=True):
        """Save the advisor with the correct role."""
        user = super().save(commit=False)
        user.role = User.Role.ADVISOR  # force ADVISOR role
        user.email = self.cleaned_data["email"]
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.contact_info = self.cleaned_data.get("contact_info", "")
        if commit:
            user.save()
        return user


class AdvisorEditForm(forms.ModelForm):
    """
    Form for HOD to edit an existing advisor's details.
    Does NOT include password — password resets are a separate action.
    """

    class Meta:
        model = User
        fields = ("first_name", "last_name", "email", "contact_info", "is_active")
        widgets = {
            "first_name": forms.TextInput(attrs={"class": INPUT_CLASSES}),
            "last_name": forms.TextInput(attrs={"class": INPUT_CLASSES}),
            "email": forms.EmailInput(attrs={"class": INPUT_CLASSES}),
            "contact_info": forms.TextInput(attrs={"class": INPUT_CLASSES}),
        }

    def clean_email(self):
        """Ensure email uniqueness, excluding the current user."""
        email = self.cleaned_data.get("email")
        qs = User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk)
        if qs.exists():
            raise ValidationError("An account with this email already exists.")
        return email