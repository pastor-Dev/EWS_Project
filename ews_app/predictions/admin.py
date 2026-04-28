"""
predictions/admin.py
--------------------
Registers prediction models in the Django admin panel for inspection
and debugging.
"""

from django.contrib import admin

from .models import PredictionBatch, PredictionResult


class PredictionResultInline(admin.TabularInline):
    """Show individual predictions inline on the batch detail page."""
    model = PredictionResult
    extra = 0
    readonly_fields = (
        'matric_number', 'prev_gpa', 'attendance', 'current_ca',
        'assignment_score', 'study_hours_per_week',
        'risk_status', 'confidence',
    )
    can_delete = False

    def has_add_permission(self, request, obj=None):
        return False


@admin.register(PredictionBatch)
class PredictionBatchAdmin(admin.ModelAdmin):
    list_display = (
        'pk', 'label', 'uploaded_by',
        'total_records', 'safe_count', 'at_risk_count',
        'created_at',
    )
    list_filter = ('created_at', 'uploaded_by')
    search_fields = ('label', 'uploaded_by__username')
    readonly_fields = (
        'uploaded_by', 'csv_file', 'total_records',
        'safe_count', 'at_risk_count', 'feature_importances',
        'created_at',
    )
    inlines = [PredictionResultInline]
    date_hierarchy = 'created_at'


@admin.register(PredictionResult)
class PredictionResultAdmin(admin.ModelAdmin):
    list_display = (
        'matric_number', 'risk_status', 'confidence',
        'prev_gpa', 'current_ca', 'attendance', 'batch',
    )
    list_filter = ('risk_status', 'batch')
    search_fields = ('matric_number',)
    readonly_fields = [f.name for f in PredictionResult._meta.fields]