"""
accounts/urls.py
----------------
URL routes for authentication, dashboard, and advisor management.
"""

from django.urls import path
from django.contrib.auth import views as auth_views

from . import views

app_name = 'accounts'

urlpatterns = [
    # Auth
    path('', views.LoginView.as_view(), name='login'),
    path('logout/', auth_views.LogoutView.as_view(next_page='accounts:login'), name='logout'),

    # Dashboard
    path('dashboard/', views.DashboardView.as_view(), name='dashboard'),

    # Advisor management (HOD only)
    path('advisors/', views.AdvisorListView.as_view(), name='advisors_list'),
    path('advisors/new/', views.AdvisorCreateView.as_view(), name='advisor_create'),
    path('advisors/<int:pk>/edit/', views.AdvisorUpdateView.as_view(), name='advisor_edit'),
    path('advisors/<int:pk>/delete/', views.AdvisorDeleteView.as_view(), name='advisor_delete'),
]