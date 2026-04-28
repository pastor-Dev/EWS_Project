"""
train_model.py
--------------
Trains a Random Forest classifier on the synthetic student dataset
and exports the trained model as a .pkl file for the Django app to use.

Outputs:
    - random_forest_model.pkl       (the trained model)
    - feature_importance.png        (chart for Chapter 4)
    - confusion_matrix.png          (chart for Chapter 4)
    - model_metadata.pkl            (feature names, label encoder, etc.)
"""

import joblib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_score,
    recall_score,
    f1_score,
)
from sklearn.model_selection import train_test_split

# Reproducibility — same seed as generate_dataset.py
RANDOM_SEED = 42

# ---------------------------------------------------------------------
# STEP 1: Load the dataset
# ---------------------------------------------------------------------
print("=" * 60)
print("LOADING DATASET")
print("=" * 60)

df = pd.read_csv("ml_training/student_data.csv")
print(f"Loaded {len(df)} records with {len(df.columns)} columns.")
print(f"Columns: {list(df.columns)}")


# ---------------------------------------------------------------------
# STEP 2: Separate features (X) and target (y)
# ---------------------------------------------------------------------
# X = the features the model will learn from
# y = the label we want to predict
#
# We DROP MatricNumber from features because it's an identifier, not a
# predictor. A model trained on matric numbers would memorize specific
# students instead of learning patterns.

FEATURE_COLUMNS = [
    "PrevGPA",
    "Attendance",
    "CurrentCA",
    "AssignmentScore",
    "StudyHoursPerWeek",
]
TARGET_COLUMN = "RiskStatus"

X = df[FEATURE_COLUMNS]
y = df[TARGET_COLUMN]

print(f"\nFeatures (X): {FEATURE_COLUMNS}")
print(f"Target (y): {TARGET_COLUMN}")
print(f"Class distribution:\n{y.value_counts()}")


# ---------------------------------------------------------------------
# STEP 3: Train/Test Split
# ---------------------------------------------------------------------
# We hold back 20% of the data as a "test set" — the model never sees
# this during training. After training, we evaluate on this unseen data
# to measure how well the model generalizes to new students.
#
# stratify=y: ensures both train and test sets have the same Safe/At-Risk
# ratio as the original dataset. Critical for imbalanced classes.

X_train, X_test, y_train, y_test = train_test_split(
    X, y,
    test_size=0.20,
    random_state=RANDOM_SEED,
    stratify=y,
)

print("\n" + "=" * 60)
print("TRAIN/TEST SPLIT")
print("=" * 60)
print(f"Training set: {len(X_train)} records")
print(f"Test set:     {len(X_test)} records")


# ---------------------------------------------------------------------
# STEP 4: Train the Random Forest
# ---------------------------------------------------------------------
# Hyperparameters explained briefly:
#   n_estimators=100        → build 100 decision trees and average them
#   max_depth=10            → limit each tree's depth (prevents overfitting)
#   min_samples_split=5     → a node must have at least 5 samples to split
#   class_weight='balanced' → automatically up-weight the minority class
#   random_state=42         → reproducibility
#   n_jobs=-1               → use all CPU cores

print("\n" + "=" * 60)
print("TRAINING RANDOM FOREST")
print("=" * 60)

model = RandomForestClassifier(
    n_estimators=200,
    max_depth=None,
    min_samples_split=5,
    min_samples_leaf=2,
    class_weight="balanced",
    random_state=RANDOM_SEED,
    n_jobs=-1,
)

model.fit(X_train, y_train)
print("✓ Model trained successfully.")


# ---------------------------------------------------------------------
# STEP 5: Evaluate the model
# ---------------------------------------------------------------------
print("\n" + "=" * 60)
print("MODEL EVALUATION")
print("=" * 60)

# Predict on the test set (data the model has never seen)
y_pred = model.predict(X_test)

# Core metrics
accuracy = accuracy_score(y_test, y_pred)
precision = precision_score(y_test, y_pred, pos_label="At-Risk")
recall = recall_score(y_test, y_pred, pos_label="At-Risk")
f1 = f1_score(y_test, y_pred, pos_label="At-Risk")

print(f"Accuracy:  {accuracy:.4f}  ({accuracy * 100:.2f}%)")
print(f"Precision: {precision:.4f}  (of those flagged At-Risk, how many truly were)")
print(f"Recall:    {recall:.4f}  (of all true At-Risk students, how many we caught)")
print(f"F1 Score:  {f1:.4f}  (harmonic mean of precision & recall)")

print("\nFull classification report:")
print(classification_report(y_test, y_pred))


# ---------------------------------------------------------------------
# STEP 6: Confusion matrix → save as image
# ---------------------------------------------------------------------
cm = confusion_matrix(y_test, y_pred, labels=["At-Risk", "Safe"])

plt.figure(figsize=(7, 5))
sns.heatmap(
    cm,
    annot=True,
    fmt="d",
    cmap="Blues",
    xticklabels=["At-Risk", "Safe"],
    yticklabels=["At-Risk", "Safe"],
    cbar=False,
    annot_kws={"size": 16},
)
plt.title("Confusion Matrix — Random Forest Classifier", fontsize=13, pad=15)
plt.xlabel("Predicted Label", fontsize=11)
plt.ylabel("True Label", fontsize=11)
plt.tight_layout()
plt.savefig("ml_training/confusion_matrix.png", dpi=150, bbox_inches="tight")
plt.close()
print("\n✓ Confusion matrix saved → ml_training/confusion_matrix.png")


# ---------------------------------------------------------------------
# STEP 7: Feature importance → save as image
# ---------------------------------------------------------------------
# This is the "interpretability" piece your project promises.
# Random Forest reports how much each feature contributed to predictions.

importances = model.feature_importances_
importance_df = pd.DataFrame({
    "Feature": FEATURE_COLUMNS,
    "Importance": importances,
}).sort_values("Importance", ascending=True)

print("\n" + "=" * 60)
print("FEATURE IMPORTANCE")
print("=" * 60)
for _, row in importance_df.iloc[::-1].iterrows():
    print(f"  {row['Feature']:<20} {row['Importance']:.4f}  "
          f"({row['Importance'] * 100:.1f}%)")

plt.figure(figsize=(9, 5))
colors = sns.color_palette("viridis", len(importance_df))
plt.barh(importance_df["Feature"], importance_df["Importance"], color=colors)
plt.xlabel("Importance Score", fontsize=11)
plt.title("Feature Importance — What Drives Risk Predictions?",
          fontsize=13, pad=15)
for i, (feature, importance) in enumerate(
    zip(importance_df["Feature"], importance_df["Importance"])
):
    plt.text(importance + 0.005, i, f"{importance:.3f}",
             va="center", fontsize=10)
plt.tight_layout()
plt.savefig("ml_training/feature_importance.png", dpi=150, bbox_inches="tight")
plt.close()
print("\n✓ Feature importance chart saved → ml_training/feature_importance.png")


# ---------------------------------------------------------------------
# STEP 8: Save the trained model and metadata
# ---------------------------------------------------------------------
# joblib is more efficient than pickle for sklearn models because it
# handles large numpy arrays better.

joblib.dump(model, "ml_training/random_forest_model.pkl")
print("\n✓ Model saved → ml_training/random_forest_model.pkl")

# Save metadata Django will need: feature order, class labels, training stats
metadata = {
    "feature_columns": FEATURE_COLUMNS,
    "target_column": TARGET_COLUMN,
    "classes": list(model.classes_),
    "training_accuracy": accuracy,
    "training_precision": precision,
    "training_recall": recall,
    "training_f1": f1,
    "training_size": len(X_train),
    "test_size": len(X_test),
    "feature_importances": dict(zip(FEATURE_COLUMNS, importances.tolist())),
}
joblib.dump(metadata, "ml_training/model_metadata.pkl")
print("✓ Metadata saved → ml_training/model_metadata.pkl")

print("\n" + "=" * 60)
print("✅ TRAINING COMPLETE")
print("=" * 60)
print(f"Final test accuracy: {accuracy * 100:.2f}%")
print("Ready to integrate into Django.")