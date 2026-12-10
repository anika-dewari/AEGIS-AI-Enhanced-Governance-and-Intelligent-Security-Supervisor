"""
demo_input_output.py - prints a clean sample input and output for the report screenshots.

Run from the model-training folder:
    C:\\aegis-venv\\Scripts\\python.exe src/demo_input_output.py
"""
import json

from explain import SHAPExplainer, _load_test_sample
from explain_text import describe

explainer = SHAPExplainer()
sample = _load_test_sample(explainer, n=50)

done = set()
for _, row in sample.iterrows():
    result = explainer.explain(row, top_k=5)
    label = result["prediction"]
    if label in done:
        continue
    done.add(label)

    print("=" * 72)
    print(f"EXAMPLE: {label.upper()} FLOW")
    print("\nINPUT (selected features of the flow given to the module):")
    for item in result["shap"][:-1]:          # skip the combined "Other N features" row
        print(f"  {item['feature']:<30} = {item['input_value']}")

    print("\nOUTPUT 1 - SHAP explanation (structured format):")
    print(json.dumps(result, indent=2))

    print("\nOUTPUT 2 - Text explanation:")
    print(describe(result))
    print()

    if len(done) == 2:
        break
