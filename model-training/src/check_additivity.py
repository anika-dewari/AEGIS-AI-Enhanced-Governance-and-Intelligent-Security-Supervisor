"""
check_additivity.py - testing values for the SHAP module (for the report's testing section).

Run from the model-training folder:
    C:\\aegis-venv\\Scripts\\python.exe src/check_additivity.py

It prints one clean summary you can screenshot.
"""
import time

import numpy as np

from explain import SHAPExplainer, _load_test_sample

N_FLOWS = 500

ex = SHAPExplainer()
sample = _load_test_sample(ex, n=N_FLOWS)
X = ex._prepare(sample)

# 1) SHAP values and how long they take
start = time.time()
sv = ex._malicious_shap(X)
seconds = time.time() - start

# 2) Additivity: base value + sum of SHAP values should equal the predicted probability
proba = ex.classifier.predict_proba(X.values)[:, ex.malicious_index]
err = np.abs(ex.base_value + sv.sum(axis=1) - proba)

# 3) Same check on the final output format (top 8 + "Other N features", rounded)
results = ex.explain_batch(sample, top_k=8)
out_err = np.array([
    abs(r["base"] + sum(i["value"] for i in r["shap"]) - r["malicious_probability"])
    for r in results
])

n_mal = int((proba >= 0.5).sum())
print("=" * 60)
print("SHAP MODULE - TESTING SUMMARY")
print("=" * 60)
print(f"Test flows explained            : {len(X)}")
print(f"Predicted Malicious / Benign    : {n_mal} / {len(X) - n_mal}")
print(f"Base value (average output)     : {ex.base_value:.4f}")
print("-" * 60)
print("Additivity check (base + sum of SHAP values vs probability)")
print(f"  Mean absolute difference      : {err.mean():.6f}")
print(f"  Maximum absolute difference   : {err.max():.6f}")
print(f"  Flows with difference < 0.001 : {int((err < 0.001).sum())} of {len(err)}")
print("Same check on the final output format (top 8 + Other, rounded)")
print(f"  Mean absolute difference      : {out_err.mean():.6f}")
print(f"  Maximum absolute difference   : {out_err.max():.6f}")
print("-" * 60)
print(f"Time to explain {len(X)} flows        : {seconds:.2f} s ({1000 * seconds / len(X):.1f} ms per flow)")
print("=" * 60)
