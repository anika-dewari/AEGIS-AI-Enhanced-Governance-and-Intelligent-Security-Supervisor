"""
explain.py - SHAP explanations for the AEGIS Random Forest NIDS.

What this module does
---------------------
Loads the model saved by train.py (random_forest_nids.joblib) and explains
its predictions with SHAP. It returns plain Python dictionaries, so the
backend can send them straight to the frontend as JSON.

SHAP only explains WHY the model gave its answer. It does not compute the
risk score and it does not write the text summary; those are separate modules.

Usage from other code (for example the backend):

    from explain import SHAPExplainer

    explainer = SHAPExplainer()          # load once when the app starts
    result = explainer.explain({"Destination Port": 80, "Flow Duration": 3, ...})

Command line (run from the model-training folder, after train.py):

    python src/explain.py

This creates the global SHAP plots in results/plots/ and prints an example
explanation for one malicious and one benign alert.

Output format of explain() - matches what the frontend (ShapChart.jsx) expects:

    {
      "prediction": "Malicious" | "Benign",
      "malicious_probability": 0.97,
      "base": 0.48,              # model's average output before seeing the alert
      "space": "probability",    # SHAP values are in probability units
      "shap": [                  # sorted by absolute value, biggest first
        {"feature": "Bwd Packet Length Std", "value": 0.044, "input_value": 3346.36},
        ...
        {"feature": "Other 70 features", "value": 0.21, "input_value": null}
      ]
    }

Positive SHAP values push toward Malicious, negative values toward Benign.
"""

from __future__ import annotations

import os
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import shap

# model-training/ folder (this file is in model-training/src/)
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_PATH = BASE_DIR / "data" / "raw" / "dataset.csv"
PLOTS_DIR = BASE_DIR / "results" / "plots"
MODEL_NAME = "random_forest_nids.joblib"


def _find_model(model_path=None) -> Path:
    """Find the saved model. Order: argument, AEGIS_MODEL_PATH, models/, model-training/."""
    candidates = [
        model_path,
        os.environ.get("AEGIS_MODEL_PATH"),
        BASE_DIR / "models" / MODEL_NAME,
        BASE_DIR / MODEL_NAME,
        Path(MODEL_NAME),
    ]
    for c in candidates:
        if c and Path(c).is_file():
            return Path(c)
    raise FileNotFoundError(
        f"Could not find {MODEL_NAME}. Run 'python src/train.py' from the "
        "model-training folder first, or set AEGIS_MODEL_PATH."
    )


def _clean_number(x, digits: int = 5):
    """Convert numpy numbers to plain rounded floats; NaN/inf become None (valid JSON)."""
    x = float(x)
    return round(x, digits) if np.isfinite(x) else None


class SHAPExplainer:
    """SHAP explanations for the Random Forest saved by train.py."""

    def __init__(self, model_path=None):
        package = joblib.load(_find_model(model_path))
        self.pipeline = package["pipeline"]                   # imputer + classifier
        self.feature_columns = list(package["feature_columns"])

        # The pipeline = SimpleImputer -> RandomForest. SHAP must explain the
        # forest itself, on the imputed numbers the forest actually sees.
        self.imputer = self.pipeline.named_steps["imputer"]
        self.classifier = self.pipeline.named_steps["classifier"]
        self.explainer = shap.TreeExplainer(self.classifier)

        classes = list(self.classifier.classes_)
        self.malicious_index = classes.index(1)               # 1 = Malicious
        expected = np.ravel(self.explainer.expected_value)
        self.base_value = float(expected[min(self.malicious_index, len(expected) - 1)])

    # ------------------------------------------------------------------ input
    def _prepare(self, data) -> pd.DataFrame:
        """Turn a dict / list of dicts / DataFrame into the exact table the model saw
        in training: same columns, same order, numbers only, missing values filled."""
        if isinstance(data, dict):
            frame = pd.DataFrame([data])
        elif isinstance(data, pd.Series):
            frame = data.to_frame().T
        else:
            frame = pd.DataFrame(data)

        frame.columns = frame.columns.astype(str).str.strip()  # train.py strips names too
        frame = frame.reindex(columns=self.feature_columns)    # missing -> NaN, extras dropped
        frame = frame.apply(pd.to_numeric, errors="coerce")
        frame = frame.replace([np.inf, -np.inf], np.nan)

        imputed = self.imputer.transform(frame)
        return pd.DataFrame(imputed, columns=self.feature_columns)

    def _malicious_shap(self, X: pd.DataFrame) -> np.ndarray:
        """SHAP values for the Malicious class, shape (rows, features).
        Handles the different output shapes of different shap versions."""
        values = self.explainer.shap_values(X, check_additivity=False)
        if isinstance(values, list):
            return np.asarray(values[self.malicious_index])
        values = np.asarray(values)
        if values.ndim == 3:
            return values[:, :, self.malicious_index]
        return values

    # ---------------------------------------------------------------- explain
    def explain_batch(self, data, top_k: int = 8, include_other: bool = True) -> list[dict]:
        """Explain many alerts at once (faster than one by one)."""
        X = self._prepare(data)
        sv = self._malicious_shap(X)
        proba = self.classifier.predict_proba(X.values)[:, self.malicious_index]

        results = []
        for r in range(len(X)):
            order = np.argsort(-np.abs(sv[r]))
            shown = order[:top_k]
            items = [
                {
                    "feature": self.feature_columns[j],
                    "value": _clean_number(sv[r, j]),
                    "input_value": _clean_number(X.iloc[r, j]),
                }
                for j in shown
            ]
            rest = order[top_k:]
            if include_other and len(rest) > 0:
                items.append({
                    "feature": f"Other {len(rest)} feature" + ("s" if len(rest) != 1 else ""),
                    "value": _clean_number(sv[r, rest].sum()),
                    "input_value": None,
                })
            results.append({
                "prediction": "Malicious" if proba[r] >= 0.5 else "Benign",
                "malicious_probability": round(float(proba[r]), 4),
                "base": round(self.base_value, 4),
                "space": "probability",
                "shap": items,
            })
        return results

    def explain(self, features, top_k: int = 8, include_other: bool = True) -> dict:
        """Explain ONE alert. `features` is a dict {feature name: value} or a 1-row DataFrame."""
        return self.explain_batch(features, top_k, include_other)[0]

    # ----------------------------------------------------------------- global
    def global_importance(self, data, top_k: int = 15) -> list[dict]:
        """Average absolute SHAP value per feature over many alerts (the bar chart)."""
        X = self._prepare(data)
        mean_abs = np.abs(self._malicious_shap(X)).mean(axis=0)
        order = np.argsort(-mean_abs)[:top_k]
        return [
            {"feature": self.feature_columns[j], "mean_abs_shap": _clean_number(mean_abs[j])}
            for j in order
        ]

    def save_global_plots(self, data, out_dir=PLOTS_DIR, max_display: int = 15):
        """Save the SHAP bar chart and dot plot as PNG files."""
        import matplotlib
        matplotlib.use("Agg")                      # no window needed
        import matplotlib.pyplot as plt

        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        X = self._prepare(data)
        sv = self._malicious_shap(X)

        shap.summary_plot(sv, X, plot_type="bar", max_display=max_display, show=False)
        plt.tight_layout()
        plt.savefig(out_dir / "shap_feature_importance.png", dpi=150, bbox_inches="tight")
        plt.close()

        shap.summary_plot(sv, X, max_display=max_display, show=False)
        plt.tight_layout()
        plt.savefig(out_dir / "shap_summary.png", dpi=150, bbox_inches="tight")
        plt.close()
        return out_dir


# ------------------------------------------------------------ command line
def _load_test_sample(explainer: SHAPExplainer, n: int = 500) -> pd.DataFrame:
    """Rebuild the same test split as train.py and return n random test rows."""
    from sklearn.model_selection import train_test_split

    df = pd.read_csv(DATA_PATH, low_memory=False)
    df.columns = df.columns.str.strip()
    df["Label"] = df["Label"].astype(str).str.strip()
    y = (df["Label"].str.upper() != "BENIGN").astype(int)

    # same preprocessing as train.py
    X = df.drop(columns=["Label"])
    X = X.select_dtypes(include=np.number)
    X = X.replace([np.inf, -np.inf], np.nan)
    X = X.dropna(axis=1, how="all")
    valid = X.notna().any(axis=1)
    X, y = X.loc[valid], y.loc[valid]

    _, X_test, _, _ = train_test_split(X, y, test_size=0.20, random_state=42, stratify=y)
    return X_test.sample(min(n, len(X_test)), random_state=42)


if __name__ == "__main__":
    import json

    explainer = SHAPExplainer()
    sample = _load_test_sample(explainer, n=500)

    folder = explainer.save_global_plots(sample)
    print(f"Saved SHAP plots in: {folder}")

    print("\nTop 10 features overall (mean |SHAP|):")
    for row in explainer.global_importance(sample, top_k=10):
        print(f"  {row['feature']:<35} {row['mean_abs_shap']:.4f}")

    results = explainer.explain_batch(sample)
    for label in ("Malicious", "Benign"):
        hit = next((r for r in results if r["prediction"] == label), None)
        if hit:
            print(f"\nExample explanation for a {label} alert:")
            print(json.dumps(hit, indent=2))
