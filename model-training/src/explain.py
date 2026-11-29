
import pandas as pd
import numpy as np
import joblib
import shap
import matplotlib.pyplot as plt

from sklearn.model_selection import train_test_split

# Load dataset
df = pd.read_csv("data/raw/dataset.csv", low_memory=False)
df.columns = df.columns.str.strip()

# Convert labels: Benign = 0, Malicious = 1
df["Label"] = df["Label"].astype(str).str.strip()
y = (df["Label"].str.upper() != "BENIGN").astype(int)

# Prepare features
X = df.drop(columns=["Label"])
X = X.select_dtypes(include=np.number)
X = X.replace([np.inf, -np.inf], np.nan)
X = X.dropna(axis=1, how="all")

valid = X.notna().any(axis=1)
X = X.loc[valid]
y = y.loc[valid]

# Load trained model
saved = joblib.load("random_forest_nids.joblib")
model = saved["pipeline"]
features = saved["feature_columns"]

# Match training feature order
X = X[features]

# Recreate test split
X_train, X_test, y_train, y_test = train_test_split(
    X,
    y,
    test_size=0.20,
    random_state=42,
    stratify=y
)

# Select a small sample for SHAP
sample = X_test.sample(
    n=min(300, len(X_test)),
    random_state=42
)

# Apply the same fitted imputer used by the model
imputer = model.named_steps["imputer"]
forest = model.named_steps["classifier"]

sample_ready = pd.DataFrame(
    imputer.transform(sample),
    columns=sample.columns
)

# Create SHAP explainer
explainer = shap.TreeExplainer(forest)
shap_values = explainer.shap_values(sample_ready)

# Select explanations for Malicious class (1)
if isinstance(shap_values, list):
    malicious_values = shap_values[1]
elif isinstance(shap_values, np.ndarray) and shap_values.ndim == 3:
    malicious_values = shap_values[:, :, 1]
else:
    malicious_values = shap_values

# Global feature importance
shap.summary_plot(
    malicious_values,
    sample_ready,
    plot_type="bar",
    show=False
)

plt.savefig(
    "shap_feature_importance.png",
    dpi=200,
    bbox_inches="tight"
)
plt.close()

# SHAP summary plot
shap.summary_plot(
    malicious_values,
    sample_ready,
    show=False
)

plt.savefig(
    "shap_summary.png",
    dpi=200,
    bbox_inches="tight"
)
plt.close()

print("SHAP explanation completed!")
print("SHAP plots saved successfully.")
