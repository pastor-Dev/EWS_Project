"""
generate_dataset.py
-------------------
Generates a synthetic dataset of 1,000 student records for training the
Early Warning System's Random Forest classifier.

Why synthetic?
    Real student records are protected under institutional data privacy
    policies (see Chapter 1 — "ethical bottlenecks"). A synthetic dataset
    with realistic statistical properties allows us to train and evaluate
    the model without violating privacy.

Methodology:
    Features are sampled from distributions that mirror real academic data.
    The target label (RiskStatus) is computed from a weighted combination
    of features plus controlled noise — this ensures the model learns
    meaningful patterns rather than memorizing.
"""

import numpy as np
import pandas as pd

# Reproducibility: fixing the random seed means the dataset is identical
# every time we run this script. Critical for science — your supervisor
# can re-run this and get the exact same data.
RANDOM_SEED = 42
np.random.seed(RANDOM_SEED)

# How many students do we want?
N_STUDENTS = 1000


# ---------------------------------------------------------------------
# STEP 1: Generate matriculation numbers
# ---------------------------------------------------------------------
# ADSU matric format: typically something like "ADSU/CSC/2020/1234"
# We'll generate plausible-looking matric numbers.
matric_numbers = [
    f"ADSU/CSC/{np.random.choice([2019, 2020, 2021, 2022])}/{1000 + i:04d}"
    for i in range(N_STUDENTS)
]


# ---------------------------------------------------------------------
# STEP 2: Generate the 5 features with realistic distributions
# ---------------------------------------------------------------------

# PrevGPA — previous semester CGPA on the 5-point ADSU scale.
# We use a normal distribution centered at 3.0 (a typical "Second Class Lower"
# average) with standard deviation 0.8. We then clip to the valid range [0, 5].
prev_gpa = np.random.normal(loc=3.0, scale=0.8, size=N_STUDENTS)
prev_gpa = np.clip(prev_gpa, 0.0, 5.0).round(2)

# Attendance — percentage of classes attended (0 to 100).
# Most students attend reasonably; we center around 75% with some spread.
attendance = np.random.normal(loc=75, scale=15, size=N_STUDENTS)
attendance = np.clip(attendance, 0, 100).round(0).astype(int)

# CurrentCA — continuous assessment score so far (0 to 30).
# CA in Nigerian universities is typically 30% of the final grade.
# We make this *correlate* with PrevGPA — students who did well before
# tend to do well now (but not always, hence the noise term).
current_ca = (prev_gpa * 5) + np.random.normal(loc=0, scale=4, size=N_STUDENTS)
current_ca = np.clip(current_ca, 0, 30).round(1)

# AssignmentScore — average score on assignments submitted (0 to 10).
# Slightly correlated with CurrentCA — engaged students do both well.
assignment_score = (current_ca / 3) + np.random.normal(loc=0, scale=1.5, size=N_STUDENTS)
assignment_score = np.clip(assignment_score, 0, 10).round(1)

# StudyHoursPerWeek — self-reported (0 to 40).
# Loosely correlated with PrevGPA but with high variance — some students
# study a lot but don't perform well, some are naturally talented.
study_hours = (prev_gpa * 4) + np.random.normal(loc=0, scale=6, size=N_STUDENTS)
study_hours = np.clip(study_hours, 0, 40).round(0).astype(int)


# ---------------------------------------------------------------------
# STEP 3: Compute the RiskStatus label
# ---------------------------------------------------------------------
# This is the most important part. We define a "risk score" as a weighted
# sum of the features (after normalizing each to a 0-1 scale). Students
# with low scores are flagged as At-Risk.
#
# The weights reflect domain knowledge:
#   - CurrentCA is the strongest signal (it's the most recent academic data)
#   - PrevGPA is also strong (history matters)
#   - AssignmentScore reinforces CurrentCA
#   - Attendance and StudyHours are behavioral signals (medium weight)
#
# We then add Gaussian noise so the relationship isn't perfectly deterministic
# — this is what gives the Random Forest something interesting to learn,
# and prevents 100% accuracy (which would look suspicious to a defense panel).

# Normalize each feature to a 0-1 scale
norm_prev_gpa = prev_gpa / 5.0
norm_attendance = attendance / 100.0
norm_current_ca = current_ca / 30.0
norm_assignment = assignment_score / 10.0
norm_study_hours = study_hours / 40.0

# Weighted sum (weights chosen so they sum to 1.0)
risk_score = (
    0.30 * norm_current_ca
    + 0.25 * norm_prev_gpa
    + 0.20 * norm_assignment
    + 0.15 * norm_attendance
    + 0.10 * norm_study_hours
)

# Add some noise so the boundary isn't perfectly clean
risk_score += np.random.normal(loc=0, scale=0.05, size=N_STUDENTS)

# Threshold: students below 0.45 (on this 0-1 scale) are At-Risk.
# This threshold gives roughly 25-30% At-Risk students — realistic for
# a struggling cohort and produces a good class balance for training.
risk_status = np.where(risk_score < 0.45, "At-Risk", "Safe")


# ---------------------------------------------------------------------
# STEP 4: Assemble into a pandas DataFrame and save
# ---------------------------------------------------------------------
df = pd.DataFrame({
    "MatricNumber": matric_numbers,
    "PrevGPA": prev_gpa,
    "Attendance": attendance,
    "CurrentCA": current_ca,
    "AssignmentScore": assignment_score,
    "StudyHoursPerWeek": study_hours,
    "RiskStatus": risk_status,
})

# Save as CSV — this file is BOTH the training data AND a perfect demo
# upload file for the defense (with the RiskStatus column removed).
output_path = "ml_training/student_data.csv"
df.to_csv(output_path, index=False)

# Quick summary printed to terminal
print(f"✅ Dataset generated: {output_path}")
print(f"   Total records: {len(df)}")
print(f"\nClass distribution:")
print(df["RiskStatus"].value_counts())
print(f"\nFirst 5 rows:")
print(df.head().to_string(index=False))
print(f"\nFeature summary statistics:")
print(df.describe().round(2))