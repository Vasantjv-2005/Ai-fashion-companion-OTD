
import pandas as pd
from pathlib import Path

folder = Path(__file__).resolve().parent
root = folder.parents[2]

truth = pd.read_csv(root / "week7_attribute_ground_truth.csv")
predictions = pd.read_csv(folder / "reports" / "week7_all_attribute_predictions.csv")

data = truth.merge(predictions, on="image")

report = [
    "=" * 65,
    "WEEK 7 ATTRIBUTE EVALUATION",
    "=" * 65,
    f"Images evaluated: {len(data)}"
]

for name, actual_col, predicted_col in [
    ("COLOUR", "actual_color", "color"),
    ("PATTERN", "actual_pattern", "pattern")
]:
    actual = data[actual_col].fillna("").str.strip().str.lower().tolist()
    predicted = data[predicted_col].fillna("").str.strip().str.lower().tolist()

    if name == "PATTERN":
        actual = ["floral" if x == "floral patterned" else x for x in actual]
        predicted = ["floral" if x == "floral patterned" else x for x in predicted]

    labels = sorted(set(actual) | set(predicted))
    correct = sum(a == p for a, p in zip(actual, predicted))

    report.extend([
        "",
        "=" * 65,
        name + " EVALUATION",
        "=" * 65,
        f"Correct predictions: {correct}/{len(actual)}",
        f"Accuracy: {correct / len(actual) * 100:.2f}%",
        "",
        f"{'Class':<18}{'Precision':>12}{'Recall':>12}{'F1-score':>12}"
    ])

    for label in labels:
        tp = sum(a == label and p == label for a, p in zip(actual, predicted))
        fp = sum(a != label and p == label for a, p in zip(actual, predicted))
        fn = sum(a == label and p != label for a, p in zip(actual, predicted))

        precision = tp / (tp + fp) if tp + fp else 0
        recall = tp / (tp + fn) if tp + fn else 0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0

        report.append(
            f"{label:<18}{precision:>11.2%}{recall:>12.2%}{f1:>12.2%}"
        )

output = root / "reports" / "week7_attribute_metrics.txt"
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text("\n".join(report), encoding="utf-8")

print("\n".join(report))
print(f"\nReport saved at: {output}")
