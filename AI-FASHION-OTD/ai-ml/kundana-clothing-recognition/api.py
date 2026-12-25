
import os
import tempfile
import time
import threading
import asyncio

from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI, UploadFile, File, HTTPException
from starlette.concurrency import run_in_threadpool
from PIL import Image, UnidentifiedImageError

import src.clothing_classifier as clothing_classifier_module

from src.model_manager import FashionCLIPManager
from src.clothing_classifier import ClothingClassifier
from src.color_detector import ColorDetector
from src.pattern_detector import PatternDetector
from src.attribute_detector import AttributeDetector
from src.style_detector import StyleDetector
from src.material_detector import MaterialDetector


# --------------------------------------------------
# FASTAPI APPLICATION
# --------------------------------------------------

app = FastAPI(
    title="OTD Clothing Recognition API",
    description="Optimized AI-powered clothing image recognition",
    version="1.8"
)


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BOTTOMWEAR = {
    "jeans",
    "trousers",
    "shorts",
    "leggings",
    "skirt"
}

ALLOWED_EXTENSIONS = {
    ".jpg",
    ".jpeg",
    ".png"
}

MAX_FILE_SIZE = 10 * 1024 * 1024

AI_LOCK = threading.Lock()

executor = ThreadPoolExecutor(max_workers=4)


# --------------------------------------------------
# LOAD AI MODELS ONLY ONCE
# --------------------------------------------------

print("\nLoading OTD AI Models...")

print("\n========== CLASSIFIER FILE CHECK ==========")
print("Imported classifier file:")
print(clothing_classifier_module.__file__)

print(
    "Version 2.1 present:",
    "Classifier Version: 2.1" in open(
        clothing_classifier_module.__file__,
        encoding="utf-8"
    ).read()
)

print("===========================================\n")

model_manager = FashionCLIPManager()

classifier = ClothingClassifier(model_manager)
pattern_detector = PatternDetector(model_manager)
attribute_detector = AttributeDetector(model_manager)
style_detector = StyleDetector(model_manager)
material_detector = MaterialDetector(model_manager)

color_detector = ColorDetector()

print("\nAll OTD AI Models Loaded Successfully!\n")


# --------------------------------------------------
# HOME
# --------------------------------------------------

@app.get("/")
def home():

    return {
        "message": "OTD Clothing Recognition API is running",
        "status": "success",
        "version": "1.8",
        "models_loaded": True
    }


# --------------------------------------------------
# HEALTH CHECK
# --------------------------------------------------

@app.get("/health")
def health():

    return {
        "status": "healthy",
        "models_loaded": True,
        "service": "OTD Clothing Recognition API",
        "version": "1.8"
    }


# --------------------------------------------------
# AI PREDICTIONS
# --------------------------------------------------

def run_ai_predictions(image_path):

    start_time = time.perf_counter()

    with AI_LOCK:

        # 1. CATEGORY DETECTION

        print("\nCalling Clothing Classifier...")

        category_result = classifier.predict(
            image_path,
            top_k=5
        )

        # NEW: DEBUG CLASSIFIER OUTPUT

        print("\n========== CLASSIFIER DEBUG ==========")

        print("Classifier returned:")

        print(category_result)

        print("Number of predictions:", len(category_result))

        print("======================================\n")

        if not category_result:

            raise ValueError(
                "Category detection returned no results"
            )

        # 2. DISPLAY CATEGORY ALTERNATIVES

        print("\n" + "=" * 55)
        print("CATEGORY ALTERNATIVES")
        print("=" * 55)

        for index, item in enumerate(
            category_result,
            start=1
        ):

            print(
                f"{index}. {item['category']}: "
                f"{item['match_score']}%"
            )

        print("=" * 55 + "\n")

        # 3. FINAL CATEGORY

        category = category_result[0]["category"].title()

        # 4. PATTERN DETECTION

        pattern_result = pattern_detector.detect_pattern(
            image_path
        )

        # 5. OCCASION DETECTION

        occasion_result = style_detector.detect_style(
            image_path
        )

        # 6. SLEEVE AND NECKLINE DETECTION

        if category.lower() not in BOTTOMWEAR:

            detected_attributes = attribute_detector.detect_attributes(
                image_path
            )

            sleeve = detected_attributes["sleeve"]["attribute"]

            neckline = detected_attributes["neckline"]["attribute"]

        else:

            sleeve = "Not applicable"
            neckline = "Not applicable"

        # 7. MATERIAL DETECTION

        material_results = material_detector.detect_material(
            image_path,
            top_k=3
        )

        if not material_results:

            raise ValueError(
                "Material detector returned no results"
            )

        best_material = material_results[0]

        material_matches = [
            {
                "material": item["material"],
                "match_score": item["match_score"]
            }
            for item in material_results
        ]

    return {

        "category": category,

        "category_score": category_result[0]["match_score"],

        "category_alternatives": category_result,

        "pattern": pattern_result,

        "occasion": occasion_result,

        "sleeve": sleeve,

        "neckline": neckline,

        "best_material": best_material,

        "material_matches": material_matches,

        "processing_time": round(
            time.perf_counter() - start_time,
            2
        )
    }


# --------------------------------------------------
# IMAGE VALIDATION
# --------------------------------------------------

def validate_image(image_path):

    try:

        with Image.open(image_path) as image:

            image.verify()

    except (
        UnidentifiedImageError,
        OSError,
        ValueError
    ):

        raise ValueError(
            "Invalid image. Please upload a valid JPG or PNG file."
        )


# --------------------------------------------------
# CLOTHING RECOGNITION API
# --------------------------------------------------

@app.post("/predict")
async def predict_clothing(
    file: UploadFile = File(...)
):

    image_path = None
    color_future = None

    try:

        # 1. VALIDATE FILE EXTENSION

        extension = os.path.splitext(
            file.filename or ""
        )[1].lower()

        if extension not in ALLOWED_EXTENSIONS:

            raise HTTPException(
                status_code=400,
                detail="Only JPG, JPEG and PNG images are supported"
            )

        # 2. READ IMAGE WITH SIZE LIMIT

        image_bytes = await file.read(
            MAX_FILE_SIZE + 1
        )

        if not image_bytes:

            raise HTTPException(
                status_code=400,
                detail="Uploaded image is empty"
            )

        if len(image_bytes) > MAX_FILE_SIZE:

            raise HTTPException(
                status_code=413,
                detail="Image size must be 10 MB or less"
            )

        # 3. SAVE TEMPORARY IMAGE

        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=extension
        ) as temp_file:

            temp_file.write(image_bytes)

            image_path = temp_file.name

        del image_bytes

        # 4. VALIDATE IMAGE CONTENT

        try:

            await run_in_threadpool(
                validate_image,
                image_path
            )

        except ValueError as error:

            raise HTTPException(
                status_code=400,
                detail=str(error)
            )

        start_time = time.perf_counter()

        # 5. START COLOR DETECTION

        color_future = executor.submit(
            color_detector.detect_color,
            image_path
        )

        # 6. RUN AI PREDICTIONS

        ai_result = await run_in_threadpool(
            run_ai_predictions,
            image_path
        )

        # 7. GET COLOR RESULT

        color_result = await asyncio.wrap_future(
            color_future
        )

        if not color_result:

            raise ValueError(
                "Color detector returned no results"
            )

        # 8. EXTRACT RESULTS

        best_material = ai_result["best_material"]

        pattern_result = ai_result["pattern"]

        occasion_result = ai_result["occasion"]

        # 9. PROCESSING TIME

        total_time = round(
            time.perf_counter() - start_time,
            2
        )

        # 10. API RESPONSE

        return {

            "status": "success",

            "data": {

                "category": ai_result["category"],

                "categoryAlternatives": ai_result[
                    "category_alternatives"
                ],

                "color": color_result["color"],

                "secondaryColor": color_result["secondary_color"],

                "attributes": {

                    "material": best_material["material"],

                    "pattern": pattern_result["pattern"],

                    "occasion": occasion_result["style"],

                    "sleeve": ai_result["sleeve"],

                    "neckline": ai_result["neckline"]
                },

                "confidenceScores": {

                    "category": ai_result["category_score"],

                    "pattern": pattern_result["match_score"],

                    "occasion": occasion_result["match_score"],

                    "material": best_material["match_score"]
                },

                "materialMatches": ai_result["material_matches"],

                "colorRGB": color_result["rgb"],

                "processingTime": total_time
            }
        }

    except HTTPException:

        raise

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Clothing recognition failed: {str(error)}"
        )

    finally:

        # WAIT FOR COLOR DETECTION BEFORE DELETING IMAGE

        if color_future is not None:

            try:

                await asyncio.wrap_future(
                    color_future
                )

            except Exception:

                pass

        # DELETE TEMPORARY IMAGE

        if image_path and os.path.exists(image_path):

            try:

                os.remove(image_path)

            except OSError:

                pass

        # CLOSE UPLOADED FILE

        await file.close()


# --------------------------------------------------
# SHUTDOWN
# --------------------------------------------------

@app.on_event("shutdown")
def shutdown_executor():

    executor.shutdown(
        wait=True,
        cancel_futures=True
    )

    print("OTD AI Recognition API stopped.")
