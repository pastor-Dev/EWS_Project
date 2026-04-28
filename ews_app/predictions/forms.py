"""
predictions/forms.py
--------------------
Form for uploading a CSV file containing student records.
Validates: file extension, file size, required columns, data types.
"""

import io

import pandas as pd
from django import forms
from django.conf import settings

from .ml_service import get_prediction_service


# Maximum upload size (5 MB) — generous for thousands of student records
MAX_UPLOAD_SIZE = 5 * 1024 * 1024


class CSVUploadForm(forms.Form):
    """
    Single-field form for uploading a student CSV file.

    Validation pipeline:
        1. File extension must be .csv
        2. File size must be < 5 MB
        3. CSV must parse without pandas errors
        4. CSV must contain ALL required feature columns + MatricNumber
        5. Numeric columns must contain valid numbers
    """

    label = forms.CharField(
        required=False,
        max_length=200,
        widget=forms.TextInput(attrs={
            "class": (
                "w-full px-4 py-3 border border-slate-300 rounded-xl bg-slate-50 "
                "focus:bg-white focus:outline-none focus:ring-4 focus:ring-brand-100 "
                "focus:border-brand-500 transition-all"
            ),
            "placeholder": "e.g. CSC404 Mid-Semester (optional)",
        }),
    )

    csv_file = forms.FileField(
        widget=forms.FileInput(attrs={
            "accept": ".csv",
            "class": "hidden",
            "id": "id_csv_file",
        }),
    )

    # Cache the parsed DataFrame so the view can use it without re-reading
    _parsed_df = None

    def clean_csv_file(self):
        """Validate the uploaded CSV file."""
        f = self.cleaned_data["csv_file"]

        # 1. Extension check
        if not f.name.lower().endswith(".csv"):
            raise forms.ValidationError("File must have a .csv extension.")

        # 2. Size check
        if f.size > MAX_UPLOAD_SIZE:
            raise forms.ValidationError(
                f"File too large ({f.size / 1024 / 1024:.1f} MB). Maximum is "
                f"{MAX_UPLOAD_SIZE / 1024 / 1024:.0f} MB."
            )

        # 3. Try to parse with pandas
        try:
            f.seek(0)
            df = pd.read_csv(io.BytesIO(f.read()))
            f.seek(0)  # rewind so the file can be saved later
        except Exception as exc:
            raise forms.ValidationError(
                f"Could not parse CSV file: {exc}. Please check the file format."
            )

        # 4. Schema check — must have MatricNumber + all feature columns
        required_columns = ["MatricNumber"] + get_prediction_service().feature_columns
        missing = [c for c in required_columns if c not in df.columns]
        if missing:
            raise forms.ValidationError(
                f"Missing required columns: {', '.join(missing)}. "
                f"Expected: {', '.join(required_columns)}."
            )

        # 5. Numeric validation — try to coerce feature columns
        feature_cols = get_prediction_service().feature_columns
        for col in feature_cols:
            try:
                df[col] = pd.to_numeric(df[col], errors="raise")
            except Exception:
                raise forms.ValidationError(
                    f"Column '{col}' contains non-numeric values. "
                    f"Please ensure all rows have valid numbers."
                )

        # 6. Empty file check
        if len(df) == 0:
            raise forms.ValidationError("The CSV file contains no student records.")

        # 7. Sanity bounds — flag obviously broken data early
        if (df["PrevGPA"] < 0).any() or (df["PrevGPA"] > 5).any():
            raise forms.ValidationError(
                "PrevGPA values must be between 0 and 5 (5-point scale)."
            )
        if (df["Attendance"] < 0).any() or (df["Attendance"] > 100).any():
            raise forms.ValidationError(
                "Attendance values must be between 0 and 100 (percentage)."
            )

        # Cache the cleaned DataFrame for the view to use
        self._parsed_df = df

        return f

    def get_dataframe(self):
        """Return the parsed DataFrame after successful validation."""
        return self._parsed_df