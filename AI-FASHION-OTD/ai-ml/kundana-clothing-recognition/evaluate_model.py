
import csv
import os
import time
import requests

from pathlib import Path

API_URL = "http://127.0.0.1:8001/predict"
IMAGE_DIR = Path("dataset/images")
REPORT_DIR = Path("reports")

REPORT_DIR.mkdir(exist_ok=True)

results = []

for image_path in sorted(IMAGE_DIR.iterdir()):

    if image_path.suffix.lower() not in [".png", ".jpg", ".jpeg"]:
        continue

    print(f"\nTesting: {image_path.name}")

    try:
        start_time = time.perf_counter()

        with image_path.open("rb") as image:
            response = requests.post(
                API_URL,
                files={
                    "file": (
                        image_path.name,
                        image,
                        "image/png"
                    )
                },
                timeout=180
            )

        elapsed = time.perf_counter() - start_time
        response.raise_for_status()

        result = response.json()

        # Support both direct and wrapped API responses.
        data = result.get("data", result)

        attributes = data.get("attributes", {})
        confidence = data.get("confidenceScores", {})

        row = {
            "image": image_path.name,
            "category": data.get("category", "Unknown"),
            "color": data.get("color", "Unknown"),
            "secondary_color": data.get("secondaryColor", "Unknown"),
            "material": attributes.get("material", "Unknown"),
            "pattern": attributes.get("pattern", "Unknown"),
            "occasion": attributes.get("occasion", "Unknown"),
            "sleeve": attributes.get("sleeve", "Unknown"),
            "neckline": attributes.get("neckline", "Unknown"),
            "category_score": confidence.get("category", ""),
            "material_score": confidence.get("material", ""),
            "pattern_score": confidence.get("pattern", ""),
            "occasion_score": confidence.get("occasion", ""),
            "processing_time_seconds": round(elapsed, 3),
            "status": "success"
        }

        results.append(row)

        print(
            f"Category: {row['category']} | "
            f"Color: {row['color']} | "
            f"Time: {elapsed:.2f}s"
        )

    except Exception as error:
        print(f"Failed: {error}")

        results.append({
            "image": image_path.name,
            "status": f"failed: {error}"
        })


if results:
    output_file = REPORT_DIR / "week7_live_evaluation.csv"

    fieldnames = sorted({
        key for row in results for key in row
    })

    with output_file.open(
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

    successful = [
        row for row in results
        if row.get("status") == "success"
    ]

    print("\n========== EVALUATION SUMMARY ==========")
    print(f"Total images: {len(results)}")
    print(f"Successful: {len(successful)}")
    print(f"Failed: {len(results) - len(successful)}")

    if successful:
        average_time = sum(
            row["processing_time_seconds"]
            for row in successful
        ) / len(successful)

        print(f"Average processing time: {average_time:.3f}s")

    print(f"\nReport saved to: {output_file}")
