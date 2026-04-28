"""
predictions/urls.py
-------------------
URL routes for CSV upload, prediction results, and history.
"""

from django.urls import path

from . import views

app_name = "predictions"

urlpatterns = [
    path("upload/", views.UploadView.as_view(), name="upload"),
    path("history/", views.BatchListView.as_view(), name="batch_list"),
    path("batch/<int:pk>/", views.BatchDetailView.as_view(), name="batch_detail"),
]