"""
accounts/views.py
-----------------
Class-based views for authentication, dashboard, and advisor management.
"""

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin, UserPassesTestMixin
from django.contrib.auth.views import LoginView as DjangoLoginView
from django.urls import reverse_lazy
from django.views.generic import (
    CreateView, DeleteView, ListView, TemplateView, UpdateView,
)

from .forms import AdvisorCreateForm, AdvisorEditForm
from .models import User


# =============================================================
# AUTH VIEWS
# =============================================================

class LoginView(DjangoLoginView):
    """Custom login view using our Tailwind-styled template."""
    template_name = 'accounts/login.html'
    redirect_authenticated_user = True

    def get_success_url(self):
        return reverse_lazy('accounts:dashboard')


# =============================================================
# DASHBOARD
# =============================================================

class DashboardView(LoginRequiredMixin, TemplateView):
    """The post-login landing page."""
    template_name = 'accounts/dashboard.html'
    login_url = 'accounts:login'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['user_role'] = self.request.user.get_role_display()

        # Stats — only HOD sees advisor count
        if self.request.user.is_admin_user:
            context['total_advisors'] = User.objects.filter(
                role=User.Role.ADVISOR, is_active=True,
            ).count()
        return context


# =============================================================
# HOD-ONLY MIXIN — reusable role guard
# =============================================================

class HODRequiredMixin(LoginRequiredMixin, UserPassesTestMixin):
    """
    Custom mixin that restricts a view to users with the ADMIN (HOD) role.

    UserPassesTestMixin runs the test_func() method; if it returns False,
    the user is redirected (or shown 403). LoginRequiredMixin runs first
    so we never check roles on an anonymous user.
    """
    login_url = 'accounts:login'

    def test_func(self):
        return self.request.user.is_authenticated and self.request.user.is_admin_user

    def handle_no_permission(self):
        """Show a friendly message instead of a raw 403."""
        if self.request.user.is_authenticated:
            messages.error(
                self.request,
                "Only the Head of Department can access that area.",
            )
            return super().handle_no_permission()
        return super().handle_no_permission()


# =============================================================
# ADVISOR MANAGEMENT (HOD-only CRUD)
# =============================================================

class AdvisorListView(HODRequiredMixin, ListView):
    """List all advisor accounts."""
    model = User
    template_name = 'accounts/advisors_list.html'
    context_object_name = 'advisors'
    paginate_by = 20

    def get_queryset(self):
        # Only show advisors, sorted by most recent first
        return User.objects.filter(role=User.Role.ADVISOR).order_by('-date_joined')

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        all_advisors = User.objects.filter(role=User.Role.ADVISOR)
        context['total_count'] = all_advisors.count()
        context['active_count'] = all_advisors.filter(is_active=True).count()
        context['inactive_count'] = all_advisors.filter(is_active=False).count()
        return context


class AdvisorCreateView(HODRequiredMixin, CreateView):
    """HOD creates a new advisor account."""
    model = User
    form_class = AdvisorCreateForm
    template_name = 'accounts/advisor_form.html'
    success_url = reverse_lazy('accounts:advisors_list')

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(
            self.request,
            f"Advisor '{self.object.get_full_name()}' was created successfully.",
        )
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form_title'] = 'Add new advisor'
        context['form_subtitle'] = 'Create an Academic Advisor account.'
        context['submit_label'] = 'Create Advisor'
        return context


class AdvisorUpdateView(HODRequiredMixin, UpdateView):
    """HOD edits an existing advisor."""
    model = User
    form_class = AdvisorEditForm
    template_name = 'accounts/advisor_form.html'
    success_url = reverse_lazy('accounts:advisors_list')

    def get_queryset(self):
        # Only allow editing of advisors (prevent editing other admins)
        return User.objects.filter(role=User.Role.ADVISOR)

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(
            self.request,
            f"Advisor '{self.object.get_full_name()}' was updated.",
        )
        return response

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['form_title'] = 'Edit advisor'
        context['form_subtitle'] = f'Update {self.object.get_full_name()}\'s details.'
        context['submit_label'] = 'Save Changes'
        context['is_edit'] = True
        return context


class AdvisorDeleteView(HODRequiredMixin, DeleteView):
    """HOD deletes (deactivates) an advisor."""
    model = User
    template_name = 'accounts/advisor_confirm_delete.html'
    success_url = reverse_lazy('accounts:advisors_list')
    context_object_name = 'advisor'

    def get_queryset(self):
        return User.objects.filter(role=User.Role.ADVISOR)

    def form_valid(self, form):
        # We DEACTIVATE instead of hard-deleting — preserves prediction history
        advisor_name = self.object.get_full_name()
        self.object.is_active = False
        self.object.save()
        messages.success(self.request, f"Advisor '{advisor_name}' was deactivated.")
        from django.shortcuts import redirect
        return redirect(self.success_url)