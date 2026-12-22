
import csv
from pathlib import Path
from collections import Counter


# ==========================================
# 1. PROJECT ROOT
# ==========================================

CURRENT_FOLDER = Path(__file__).resolve().parent

# kundana-clothing-recognition -> ai-ml -> AI-FASHION-OTD -> OTD
OTD_ROOT = CURRENT_FOLDER.parents[2]


# ==========================================
# 2. AUTOMATICALLY FIND CSV FILES
# ==========================================

GROUND_TRUTH = OTD_ROOT / "week7_ground_truth.csv"

prediction_matches = list(
    OTD_ROOT.rglob("week7_live_evaluation.csv")
)

if not GROUND_TRUTH.is_file():
    raise FileNotFoundError(
        f"Ground truth CSV not found: {GROUND_TRUTH}"
    )

if not prediction_matches:
    raise FileNotFoundError(
        "week7_live_evaluation.csv not found anywhere inside OTD."
    )

if len(prediction_matches) > 1:
    print("Multiple prediction files found:")
    for path in prediction_matches:
        print(path)
    raise RuntimeError(
        "Multiple prediction files found. Keep only the correct one."
    )

PREDICTIONS = prediction_matches[0]

OUTPUT = OTD_ROOT / "reports" / "week7_category_metrics.txt"


# ==========================================
# 3. READ CSV FILES
# ==========================================

def read_csv(path):
    with open(path, "r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


actual_rows = read_csv(GROUND_TRUTH)
prediction_rows = read_csv(PREDICTIONS)


# ==========================================
# 4. PREPARE GROUND TRUTH
# ==========================================

actual = {}

for row in actual_rows:
    image_name = row["image"].strip()
    category = row["category"].strip()
    actual[image_name] = category


# ==========================================
# 5. PREPARE PREDICTIONS
# ==========================================

predictions = {}

for row in prediction_rows:

    image_name = (
        row.get("image")
        or row.get("filename")
        or row.get("file_name")
    )

    category = row.get("category")

    if image_name and category:
        predictions[Path(image_name.strip()).name] = category.strip()


# ==========================================
# 6. CALCULATE METRICS
# ==========================================

correct = 0
incorrect = 0
missing = 0

confusion = Counter()

for image_name, true_category in actual.items():

    predicted_category = predictions.get(image_name)

    if predicted_category is None:
        missing += 1
        continue

    confusion[(true_category, predicted_category)] += 1

    if true_category == predicted_category:
        correct += 1
    else:
        incorrect += 1


total = len(actual)
evaluated = correct + incorrect

accuracy = correct / evaluated * 100 if evaluated else 0


# ==========================================
# 7. DISPLAY RESULTS
# ==========================================

print("\n" + "=" * 65)
print("             WEEK 7 CATEGORY EVALUATION")
print("=" * 65)

print(f"Ground truth file : {GROUND_TRUTH}")
print(f"Prediction file   : {PREDICTIONS}")

print("\nSUMMARY")
print("-" * 65)

print(f"Total images          : {total}")
print(f"Evaluated images      : {evaluated}")
print(f"Correct predictions   : {correct}")
print(f"Incorrect predictions : {incorrect}")
print(f"Missing predictions   : {missing}")
print(f"Accuracy              : {accuracy:.2f}%")


# ==========================================
# 8. IMAGE-WISE COMPARISON
# ==========================================

print("\nIMAGE-WISE RESULTS")
print("-" * 65)

for image_name, true_category in actual.items():

    predicted_category = predictions.get(image_name, "MISSING")

    result = (
        "CORRECT"
        if true_category == predicted_category
        else "INCORRECT"
    )

    print(
        f"{image_name:22} | "
        f"Actual: {true_category:10} | "
        f"Predicted: {predicted_category:10} | "
        f"{result}"
    )


# ==========================================
# 9. CONFUSION MATRIX
# ==========================================

labels = sorted(
    set(actual.values()) | set(predictions.values())
)

print("\nCONFUSION MATRIX")
print("-" * 65)

print("Actual / Predicted".ljust(22), end="")

for label in labels:
    print(label[:12].ljust(14), end="")

print()

for true_label in labels:

    print(true_label.ljust(22), end="")

    for predicted_label in labels:
        value = confusion[(true_label, predicted_label)]
        print(str(value).ljust(14), end="")

    print()


# ==========================================
# 10. SAVE REPORT
# ==========================================

OUTPUT.parent.mkdir(parents=True, exist_ok=True)

with open(OUTPUT, "w", encoding="utf-8") as file:

    file.write("WEEK 7 CATEGORY EVALUATION\n")
    file.write("=" * 45 + "\n")

    file.write(f"Total images: {total}\n")
    file.write(f"Evaluated images: {evaluated}\n")
    file.write(f"Correct predictions: {correct}\n")
    file.write(f"Incorrect predictions: {incorrect}\n")
    file.write(f"Missing predictions: {missing}\n")
    file.write(f"Accuracy: {accuracy:.2f}%\n\n")

    file.write("IMAGE-WISE RESULTS\n")

    for image_name, true_category in actual.items():
        predicted = predictions.get(image_name, "MISSING")
        file.write(
            f"{image_name}: Actual={true_category}, "
            f"Predicted={predicted}\n"
        )

    file.write("\nCONFUSION MATRIX\n")
    file.write("Actual / Predicted".ljust(22))

    for label in labels:
        file.write(label[:12].ljust(14))

    file.write("\n")

    for true_label in labels:
        file.write(true_label.ljust(22))

        for predicted_label in labels:
            file.write(
                str(confusion[(true_label, predicted_label)]).ljust(14)
            )

        file.write("\n")


# ==========================================
# 11. COMPLETION
# ==========================================

print("\n" + "=" * 65)
print("EVALUATION COMPLETED SUCCESSFULLY")
print(f"Report saved at: {OUTPUT}")
print("=" * 65)
