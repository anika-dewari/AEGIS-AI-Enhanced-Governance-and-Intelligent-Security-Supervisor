"""
explain_text.py - turns SHAP output into a plain-English explanation (no LLM).

Takes the dictionary returned by SHAPExplainer.explain() and builds a short
text for the dashboard using fixed rules and templates. The same input always
gives the same text, and it can only say what the SHAP numbers support.

Usage:
    from explain import SHAPExplainer
    from explain_text import describe

    result = SHAPExplainer().explain(flow_features)
    print(describe(result))

Wording rule: the text says a feature "contributed to the model's prediction".
It never says the feature proves an attack, because SHAP explains the model,
not the real cause of the traffic.
"""

from __future__ import annotations

# Plain-language names for the CIC-IDS2017 features. Features not listed here
# are shown with their original column name.
FEATURE_NAMES = {
    "Fwd Packet Length Mean": "average size of forward packets",
    "Fwd Packet Length Max": "largest forward packet",
    "Avg Fwd Segment Size": "average forward segment size",
    "Destination Port": "destination port",
    "Avg Bwd Segment Size": "average backward segment size",
    "Total Length of Fwd Packets": "total bytes sent forward",
    "Total Length of Bwd Packets": "total bytes sent backward",
    "Init_Win_bytes_forward": "initial forward TCP window size",
    "Init_Win_bytes_backward": "initial backward TCP window size",
    "Bwd Packet Length Max": "largest backward packet",
    "Bwd Packet Length Mean": "average size of backward packets",
    "Bwd Packet Length Std": "variation in backward packet sizes",
    "Subflow Fwd Bytes": "bytes sent forward in the subflow",
    "act_data_pkt_fwd": "number of forward packets carrying data",
    "Bwd Header Length": "backward header length",
    "Fwd Header Length": "forward header length",
    "Fwd Header Length.1": "forward header length",
    "Flow Duration": "flow duration",
    "Flow Bytes/s": "bytes per second",
    "Flow Packets/s": "packets per second",
    "Total Fwd Packets": "number of forward packets",
    "Total Backward Packets": "number of backward packets",
}

# Features whose importance may come from the dataset rather than real attack behaviour.
DATASET_CAUTION = {"Destination Port"}


def _name(feature: str) -> str:
    return FEATURE_NAMES.get(feature, feature)


def _fmt(x) -> str:
    if x is None:
        return "n/a"
    return f"{x:,.0f}" if abs(x) >= 100 or float(x).is_integer() else f"{x:.2f}"


def _confidence_word(p: float) -> str:
    """How sure the model is about its own prediction (distance from 50%)."""
    c = max(p, 1 - p)
    if c >= 0.90:
        return "very high"
    if c >= 0.75:
        return "high"
    if c >= 0.60:
        return "moderate"
    return "low"


def _join(items: list[str]) -> str:
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def _factor(item: dict) -> str:
    v = item["input_value"]
    return f"{_name(item['feature'])} (value {_fmt(v)})" if v is not None else _name(item["feature"])


def describe(result: dict, top_n: int = 3) -> str:
    """Return a plain-English explanation for one SHAP result."""
    p = result["malicious_probability"]
    label = result["prediction"]

    # ignore the combined "Other N features" row
    rows = [r for r in result["shap"] if r["input_value"] is not None and r["value"] is not None]
    to_malicious = [r for r in rows if r["value"] > 0][:top_n]
    to_benign = [r for r in rows if r["value"] < 0][:top_n]

    parts = [
        f"The model classified this flow as {label} "
        f"(malicious probability {p:.0%}, {_confidence_word(p)} confidence)."
    ]

    # list the group that supports the predicted class first
    first, second = (to_malicious, to_benign) if label == "Malicious" else (to_benign, to_malicious)
    first_to = "Malicious" if label == "Malicious" else "Benign"
    second_to = "Benign" if label == "Malicious" else "Malicious"

    if first:
        parts.append(
            f"The features that contributed most towards {first_to} were "
            f"{_join([_factor(r) for r in first])}."
        )
    if second:
        parts.append(
            f"The features pushing the other way, towards {second_to}, were "
            f"{_join([_factor(r) for r in second])}."
        )

    shown = {r["feature"] for r in first + second}
    if shown & DATASET_CAUTION:
        parts.append(
            "Destination port is a strong factor here, which may reflect patterns in the "
            "training data and not general attack behaviour."
        )

    if label == "Malicious":
        parts.append("This alert should be reviewed by an analyst.")

    parts.append(
        "These are the factors that influenced the model's prediction; "
        "they do not by themselves confirm the cause of the traffic."
    )
    return " ".join(parts)


if __name__ == "__main__":
    # Test alerts based on Table 7.1 (top features are real; the "Other" rows and the
    # Destination Port value in the benign example are made up for this test).
    malicious = {
        "prediction": "Malicious", "malicious_probability": 1.0, "base": 0.4999,
        "space": "probability",
        "shap": [
            {"feature": "Fwd Packet Length Mean", "value": 0.042, "input_value": 6},
            {"feature": "Avg Fwd Segment Size", "value": 0.040, "input_value": 6},
            {"feature": "Bwd Header Length", "value": 0.038, "input_value": 0},
            {"feature": "Fwd Packet Length Max", "value": 0.036, "input_value": 6},
            {"feature": "Init_Win_bytes_forward", "value": 0.031, "input_value": 256},
            {"feature": "Other 73 features", "value": 0.31, "input_value": None},
        ],
    }
    benign = {
        "prediction": "Benign", "malicious_probability": 0.0, "base": 0.4999,
        "space": "probability",
        "shap": [
            {"feature": "Fwd Packet Length Max", "value": -0.048, "input_value": 43},
            {"feature": "Fwd Packet Length Mean", "value": -0.048, "input_value": 43},
            {"feature": "Avg Fwd Segment Size", "value": -0.044, "input_value": 43},
            {"feature": "Init_Win_bytes_forward", "value": -0.039, "input_value": -1},
            {"feature": "Destination Port", "value": -0.030, "input_value": 443},
            {"feature": "Other 73 features", "value": -0.29, "input_value": None},
        ],
    }
    for r in (malicious, benign):
        print(describe(r), "\n")
