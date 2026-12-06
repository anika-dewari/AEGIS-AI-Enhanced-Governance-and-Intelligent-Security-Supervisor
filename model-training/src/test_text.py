import pandas as pd
from explain import SHAPExplainer, _load_test_sample
from explain_text import describe

explainer = SHAPExplainer()
sample = _load_test_sample(explainer, n=50)

for label in ("Malicious", "Benign"):
    for _, row in sample.iterrows():
        result = explainer.explain(row)
        if result["prediction"] == label:
            print(f"--- {label} example ---")
            print(describe(result))
            print()
            break
