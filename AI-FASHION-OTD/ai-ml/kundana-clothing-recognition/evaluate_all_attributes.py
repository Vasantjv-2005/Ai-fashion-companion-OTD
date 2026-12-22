
import csv
import requests
import time
from pathlib import Path

# Project paths
BASE_DIR = Path(__file__).resolve().parent
IMAGE_DIR = BASE_DIR / "dataset" / "images"
REPORT_DIR = BASE_DIR / "reports"

API_URL = "http://127.0.0.1:8001/predict"

REPORT_DIR.mkdir(exist_ok=True)

OUTPUT_FILE = REPORT_DIR / "week7_all_attribute_predictions.csv"

# Supported image formats
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}

images = sorted(
    file for file in IMAGE_DIR.iterdir()
    if file.suffix.lower() in IMAGE_EXTENSIONS
)

if not images:
    raise FileNotFoundError(
        f"No images found in {IMAGE_DIR}"
    )

print("=" * 60)
print("WEEK 7 - COMPLETE ATTRIBUTE EVALUATION")
print("=" * 60)

# Check API
try:
    response = requests.get(
        "http://127.0.0.1:8001/health",
        timeout=120
    )
    response.raise_for_status()
    print("AI API is running.")
except requests.RequestException as error:
    raise SystemExit(
        f"AI API is unavailable. Start it first.\n{error}"
    )

results = []

for index, image_path in enumerate(images, start=1):

    print(
        f"\n[{index}/{len(images)}] Testing {image_path.name}"
    )

    try:
        start = time.perf_counter()

        with open(image_path, "rb") as image:
            response = requests.post(
                API_URL,
                files={
                    "file": (
                        image_path.name,
                        image,
                        "image/png"
                    )
                },
                timeout=120
            )

        elapsed = time.perf_counter() - start
        response.raise_for_status()

        data = response.json()

        # Support common response structures
        if isinstance(data.get("data"), dict):
            data = data["data"]

        attributes = data.get("attributes") or {}
        scores = data.get("confidenceScores") or {}

        result = {
            "image": image_path.name,
            "category": data.get("category", "Unknown"),
            "category_score": scores.get("category", ""),
            "color": data.get("color", ""),
            "material": attributes.get("material", data.get("material", "")),
            "material_score": scores.get("material", ""),
            "pattern": attributes.get("pattern", data.get("pattern", "")),
            "pattern_score": scores.get("pattern", ""),
            "occasion": attributes.get("occasion", data.get("occasion", "")),
            "occasion_score": scores.get("occasion", ""),
            "sleeve": attributes.get("sleeve", data.get("sleeve", "")),
            "neckline": attributes.get("neckline", data.get("neckline", "")),
            "processing_time_seconds": round(elapsed, 3),
            "status": "Success"
        }

        results.append(result)

        print(
            f"Category: {result['category']} | "
            f"Color: {result['color']} | "
            f"Time: {elapsed:.2f}s"
        )

    except Exception as error:
        print(f"Failed: {error}")

        results.append({
            "image": image_path.name,
            "status": f"Failed: {error}"
        })

# Save results
fieldnames = [
    "image",
    "category",
    "category_score",
    "color",
    "material",
    "material_score",
    "pattern",
    "pattern_score",
    "occasion",
    "occasion_score",
    "sleeve",
    "neckline",
    "processing_time_seconds",
    "status"
]

with open(
    OUTPUT_FILE,
    "w",
    newline="",
    encoding="utf-8"
) as file:

    writer = csv.DictWriter(
        file,
        fieldnames=fieldnames
    )

    writer.writeheader()
    writer.writerows(results)

successful = sum(
    row["status"] == "Success" for row in results
)

times = [
    row["processing_time_seconds"]
    for row in results
    if row["status"] == "Success"
]

print("\n" + "=" * 60)
print("EVALUATION COLLECTION COMPLETED")
print("=" * 60)

print(f"Total images: {len(images)}")
print(f"Successful: {successful}")
print(f"Failed: {len(images) - successful}")

if times:
    print(f"Average processing time: {sum(times)/len(times):.3f}s")

print(f"\nReport saved: {OUTPUT_FILE}")
