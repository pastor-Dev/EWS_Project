"""
predictions/models.py
---------------------
Database models for prediction batches and individual student results.

Architecture decision:
    A "PredictionBatch" represents one CSV upload by an advisor.
    Each batch contains many "PredictionResult" rows — one per student.
    This 1-to-many relationship lets us:
        - Show batch-level stats (how many at-risk, etc.)
        - Drill into individual student records
        - Preserve full history even after advisor accounts are deactivated
"""

from django.conf import settings
from django.db import models
from django.urls import reverse


class PredictionBatch(models.Model):
    """
    One CSV upload event. Contains many PredictionResult rows.

    Naming corresponds to a real-world unit of work — an advisor uploads
    one CSV per class per assessment cycle and gets one batch of results.
    """

    # Who uploaded this batch
    uploaded_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,  # preserve batch even if advisor is deleted
        null=True,
        related_name='prediction_batches',
    )

    # Optional human-friendly label (e.g. "CSC404 Mid-Semester")
    label = models.CharField(
        max_length=200,
        blank=True,
        help_text="Optional name for this batch (e.g. course code, semester).",
    )

    # The original CSV file (kept for audit/debugging)
    csv_file = models.FileField(
        upload_to='csv_uploads/%Y/%m/',
        help_text="The uploaded CSV file.",
    )

    # Summary stats (denormalized for dashboard performance)
    total_records = models.PositiveIntegerField(default=0)
    safe_count = models.PositiveIntegerField(default=0)
    at_risk_count = models.PositiveIntegerField(default=0)

    # Snapshot of feature importances at the time of prediction
    # (stored as JSON so we can render the chart even if model changes later)
    feature_importances = models.JSONField(
        default=dict,
        blank=True,
        help_text="Snapshot of {feature: importance} from the model.",
    )

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'Prediction batches'

    def __str__(self):
        return f"{self.label or 'Batch'} #{self.pk} — {self.created_at:%Y-%m-%d %H:%M}"

    def get_absolute_url(self):
        return reverse('predictions:batch_detail', kwargs={'pk': self.pk})

    @property
    def at_risk_percentage(self):
        """Percentage of students flagged at-risk (rounded to 1 decimal)."""
        if self.total_records == 0:
            return 0.0
        return round((self.at_risk_count / self.total_records) * 100, 1)


class PredictionResult(models.Model):
    """
    The prediction for a single student within a batch.

    Stores both the input features (so we can display the data in the
    results table) and the model's output (RiskStatus + confidence score).
    """

    class RiskStatus(models.TextChoices):
        AT_RISK = 'AT_RISK', 'At-Risk'
        SAFE = 'SAFE', 'Safe'

    batch = models.ForeignKey(
        PredictionBatch,
        on_delete=models.CASCADE,
        related_name='results',
    )

    # Student identifier
    matric_number = models.CharField(max_length=50, db_index=True)

    # Input features (snapshot from the CSV)
    prev_gpa = models.DecimalField(max_digits=3, decimal_places=2)
    attendance = models.PositiveIntegerField()
    current_ca = models.DecimalField(max_digits=4, decimal_places=1)
    assignment_score = models.DecimalField(max_digits=3, decimal_places=1)
    study_hours_per_week = models.PositiveIntegerField()

    # Model output
    risk_status = models.CharField(
        max_length=10,
        choices=RiskStatus.choices,
        db_index=True,
    )
    confidence = models.FloatField(
        help_text="Model's predicted probability for the assigned class (0-1).",
    )

    class Meta:
        ordering = ['risk_status', 'matric_number']  # at-risk first
        indexes = [
            models.Index(fields=['batch', 'risk_status']),
        ]

    def __str__(self):
        return f"{self.matric_number} — {self.get_risk_status_display()}"

    @property
    def is_at_risk(self):
        return self.risk_status == self.RiskStatus.AT_RISK

    @property
    def confidence_percentage(self):
        return round(self.confidence * 100, 1)