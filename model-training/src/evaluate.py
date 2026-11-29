
import pandas as pd
import numpy as np
import joblib
import matplotlib.pyplot as plt
import seaborn as sns

from sklearn.model_selection import train_test_split
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix,
    classification_report
)

# Load dataset
df = pd.read_csv("data/raw/dataset.csv", low_memory=False)
df.columns = df.columns.str.strip()

# Binary labels: Benign = 0, Malicious = 1
df["Label"] = df["Label"].astype(str).str.strip()
y = (df["Label"].str.upper() != "BENIGN").astype(int)

# Prepare features (same preprocessing as train.py)
X = df.drop(columns=["Label"])
X = X.select_dtypes(include=np.number)
X = X.replace([np.inf, -np.inf], np.nan)
X = X.dropna(axis=1, how="all")

valid = X.notna().any(axis=1)
X = X.loc[valid]
y = y.loc[valid]

# Recreate the same test split
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)

# Load trained model
saved = joblib.load("random_forest_nids.joblib")
model = saved["pipeline"]

# Predict
predictions = model.predict(X_test)

# Evaluation metrics
print("MODEL EVALUATION")
print("----------------")
print("Accuracy:", accuracy_score(y_test, predictions))
print("Precision:", precision_score(y_test, predictions, zero_division=0))
print("Recall:", recall_score(y_test, predictions, zero_division=0))
print("F1 Score:", f1_score(y_test, predictions, zero_division=0))

print("\nClassification Report:")
print(classification_report(
    y_test,
    predictions,
    target_names=["Benign", "Malicious"],
    zero_division=0
))

# Confusion matrix
cm = confusion_matrix(y_test, predictions)

plt.figure(figsize=(6, 5))
sns.heatmap(
    cm,
    annot=True,
    fmt="d",
    cmap="Blues",
    xticklabels=["Benign", "Malicious"],
    yticklabels=["Benign", "Malicious"]
)

plt.xlabel("Predicted")
plt.ylabel("Actual")
plt.title("Random Forest NIDS - Confusion Matrix")
plt.tight_layout()

plt.savefig("confusion_matrix.png")
plt.show()
