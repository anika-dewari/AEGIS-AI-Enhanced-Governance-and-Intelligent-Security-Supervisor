# Random Forest NIDS — Binary Classification

A Python training pipeline for a Network Intrusion Detection System using CIC-IDS2017, Random Forest, and SHAP.

## Goal
Classify network-flow records as **Benign (0)** or **Malicious (1)**, evaluate the model, and explain feature contributions using SHAP.

> This repository provides training code, not pre-computed experimental results. Run the code on your own dataset before reporting metrics.

## Structure
```text
├── data/raw/                 # Put CIC-IDS2017 CSV files here (not committed)
├── models/                   # Trained model artifacts (ignored by Git)
├── results/                  # Evaluation report and plots (ignored by Git)
├── src/train.py              # Preprocessing, training, evaluation, SHAP
├── requirements.txt
└── .gitignore
```

## 1. Dataset
Download the CIC-IDS2017 MachineLearningCSV files from:
https://www.unb.ca/cic/datasets/ids-2017.html

Extract CSV files into `data/raw/`. Do not upload the dataset to GitHub. Follow the dataset provider's terms and cite it in your report.

## 2. Setup
Python 3.10+ is recommended.

```bash
python -m venv .venv
```

Windows PowerShell:
```powershell
.venv\Scripts\Activate.ps1
```

macOS/Linux:
```bash
source .venv/bin/activate
```

Install dependencies:
```bash
pip install -r requirements.txt
```

## 3. Run
From the repository root:
```bash
python src/train.py
```

The script combines CSV files in `data/raw/`, converts `BENIGN` to 0 and all attack labels to 1, removes common identifier columns, imputes missing values using training data, trains a Random Forest model, and generates evaluation and SHAP outputs.

Expected outputs:
- `models/random_forest_nids.joblib`
- `results/evaluation_report.txt`
- `results/confusion_matrix.png`
- `results/plots/shap_feature_importance.png`
- `results/plots/shap_summary.png`

## 4. Use the saved model
```python
import joblib
import pandas as pd

package = joblib.load("models/random_forest_nids.joblib")
pipeline = package["pipeline"]
feature_columns = package["feature_columns"]

# new_flows must contain the same feature columns and compatible units.
X_new = new_flows[feature_columns]
predictions = pipeline.predict(X_new)
malicious_probability = pipeline.predict_proba(X_new)[:, 1]
```

Predicted probabilities are model estimates, not automatically calibrated confidence scores. Evaluate calibration before using them as confidence signals in a downstream Supervisor Agent.

## 5. Evaluation note
The script uses a stratified random train/test split as a first baseline. For stronger research evidence, also evaluate on a separate capture day/file not used for training. Related network flows can appear across a random split, potentially inflating results. Report the actual results produced by your experiment; do not invent or copy metrics.

## 6. Upload to GitHub
Create an empty GitHub repository, e.g. `random-forest-nids`, then run from this folder:

```bash
git init
git add .
git commit -m "Add Random Forest NIDS training pipeline"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/random-forest-nids.git
git push -u origin main
```

Replace `YOUR-USERNAME` with your GitHub username. Dataset files and trained model binaries are ignored by default. If you publish a trained model later, consider GitHub Releases or Git LFS.

## Dataset reference
Canadian Institute for Cybersecurity, CIC-IDS2017: https://www.unb.ca/cic/datasets/ids-2017.html
