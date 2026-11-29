
import pandas as pd
import numpy as np
import joblib

from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    classification_report,
    confusion_matrix
)

# Load dataset
df = pd.read_csv("data/raw/dataset.csv", low_memory=False)
df.columns = df.columns.str.strip()

# Convert labels into binary classes
df["Label"] = df["Label"].astype(str).str.strip()
y = (df["Label"].str.upper() != "BENIGN").astype(int)

# Prepare input features
X = df.drop(columns=["Label"])
X = X.select_dtypes(include=np.number)
X = X.replace([np.inf, -np.inf], np.nan)
X = X.dropna(axis=1, how="all")

# Remove rows with no usable feature values
valid = X.notna().any(axis=1)
X = X.loc[valid]
y = y.loc[valid]

# Split dataset
X_train, X_test, y_train, y_test = train_test_split(
    X, y,
    test_size=0.20,
    random_state=42,
    stratify=y
)

# Build and train Random Forest
model = Pipeline([
    ("imputer", SimpleImputer(strategy="median")),
    ("classifier", RandomForestClassifier(
        n_estimators=200,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1
    ))
])

model.fit(X_train, y_train)

# Evaluate
predictions = model.predict(X_test)

print("Accuracy:", accuracy_score(y_test, predictions))
print("Precision:", precision_score(y_test, predictions, zero_division=0))
print("Recall:", recall_score(y_test, predictions, zero_division=0))
print("F1 Score:", f1_score(y_test, predictions, zero_division=0))

print(classification_report(y_test, predictions))

# Save model and feature names
joblib.dump({
    "pipeline": model,
    "feature_columns": list(X.columns)
}, "random_forest_nids.joblib")

print("Model training completed!")
