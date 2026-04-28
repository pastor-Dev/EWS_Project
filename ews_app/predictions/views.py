"""
predictions/views.py
--------------------
Views for CSV upload, prediction processing, and results display.
"""

from collections import Counter
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.shortcuts import redirect
from django.views.generic import (
    DetailView, FormView, ListView,
)

from .forms import CSVUploadForm
from .ml_service import get_prediction_service
from .models import PredictionBatch, PredictionResult


class UploadView(LoginRequiredMixin, FormView):
    """
    Handles CSV upload, validation, prediction, and persistence.
    """

    form_class = CSVUploadForm
    template_name = "predictions/upload.html"
    login_url = "accounts:login"

    @transaction.atomic
    def form_valid(self, form):
        """Process the uploaded CSV and persist results in one atomic transaction."""
        df = form.get_dataframe()
        service = get_prediction_service()

        # Run predictions
        try:
            predictions = service.predict_dataframe(df)
        except Exception as exc:
            messages.error(self.request, f"Prediction failed: {exc}")
            return self.form_invalid(form)

        # Create the batch
        batch = PredictionBatch.objects.create(
            uploaded_by=self.request.user,
            label=form.cleaned_data.get("label", "") or "",
            csv_file=form.cleaned_data["csv_file"],
            total_records=len(df),
            feature_importances=service.feature_importances,
        )

        # Build all PredictionResult rows
        results_to_create = []
        status_counter = Counter()

        for (_, row), (label, confidence) in zip(df.iterrows(), predictions):
            risk_status = (
                PredictionResult.RiskStatus.AT_RISK
                if label == "At-Risk"
                else PredictionResult.RiskStatus.SAFE
            )
            status_counter[risk_status] += 1

            results_to_create.append(PredictionResult(
                batch=batch,
                matric_number=str(row["MatricNumber"]),
                prev_gpa=Decimal(str(row["PrevGPA"])),
                attendance=int(row["Attendance"]),
                current_ca=Decimal(str(row["CurrentCA"])),
                assignment_score=Decimal(str(row["AssignmentScore"])),
                study_hours_per_week=int(row["StudyHoursPerWeek"]),
                risk_status=risk_status,
                confidence=confidence,
            ))

        PredictionResult.objects.bulk_create(results_to_create)

        # Update batch summary stats
        batch.at_risk_count = status_counter[PredictionResult.RiskStatus.AT_RISK]
        batch.safe_count = status_counter[PredictionResult.RiskStatus.SAFE]
        batch.save(update_fields=["at_risk_count", "safe_count"])

        messages.success(
            self.request,
            f"Analyzed {batch.total_records} students — "
            f"{batch.at_risk_count} flagged as at-risk.",
        )
        return redirect("predictions:batch_detail", pk=batch.pk)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        service = get_prediction_service()
        context["required_columns"] = ["MatricNumber"] + service.feature_columns
        context["model_accuracy"] = round(service.training_accuracy * 100, 1)
        return context


class BatchDetailView(LoginRequiredMixin, DetailView):
    """The results page — charts, stats, filterable table."""

    model = PredictionBatch
    template_name = "predictions/batch_detail.html"
    context_object_name = "batch"
    login_url = "accounts:login"

    def get_queryset(self):
        qs = PredictionBatch.objects.all()
        if not self.request.user.is_admin_user:
            qs = qs.filter(uploaded_by=self.request.user)
        return qs

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        batch = self.object
        results = batch.results.all()

        sorted_importances = sorted(
            batch.feature_importances.items(),
            key=lambda x: x[1],
            reverse=True,
        )
        context["feature_importance_labels"] = [k for k, _ in sorted_importances]
        context["feature_importance_values"] = [
            round(v * 100, 2) for _, v in sorted_importances
        ]

        context["top_at_risk"] = (
            results.filter(risk_status=PredictionResult.RiskStatus.AT_RISK)
            .order_by("-confidence")[:5]
        )
        context["all_results"] = results
        return context


class BatchListView(LoginRequiredMixin, ListView):
    """History page — all past prediction batches."""

    model = PredictionBatch
    template_name = "predictions/batch_list.html"
    context_object_name = "batches"
    paginate_by = 15
    login_url = "accounts:login"

    def get_queryset(self):
        qs = PredictionBatch.objects.select_related("uploaded_by")
        if not self.request.user.is_admin_user:
            qs = qs.filter(uploaded_by=self.request.user)
        return qs.order_by("-created_at")
        