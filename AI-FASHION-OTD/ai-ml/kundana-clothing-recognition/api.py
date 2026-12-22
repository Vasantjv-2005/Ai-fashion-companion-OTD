import os
import tempfile
import time
import threading
import asyncio

from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI, UploadFile, File, HTTPException
from starlette.concurrency import run_in_threadpool
from PIL import Image, UnidentifiedImageError

from src.model_manager import FashionCLIPManager
from src.clothing_classifier import ClothingClassifier
from src.color_detector import ColorDetector
from src.pattern_detector import PatternDetector
from src.attribute_detector import AttributeDetector
from src.style_detector import StyleDetector
from src.material_detector import MaterialDetector


app = FastAPI(
    title="OTD Clothing Recognition API",
    description="Optimized AI-powered clothing image recognition",
    version="1.6"
)


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BOTTOMWEAR = {
    "jeans", "trousers", "shorts", "leggings", "skirt"
}

ALLOWED_EXTENSIONS = {
    ".jpg", ".jpeg", ".png"
}

MAX_FILE_SIZE = 10 * 1024 * 1024

# Shared FashionCLIP model protection
AI_LOCK = threading.Lock()

# Independent color detection workers
executor = ThreadPoolExecutor(max_workers=4)


# --------------------------------------------------
# LOAD AI MODELS ONLY ONCE
# --------------------------------------------------

print("Loading OTD AI Models...")

model_manager = FashionCLIPManager()

classifier = ClothingClassifier(model_manager)
pattern_detector = PatternDetector(model_manager)
attribute_detector = AttributeDetector(model_manager)
style_detector = StyleDetector(model_manager)
material_detector = MaterialDetector(model_manager)

color_detector = ColorDetector()

print("All OTD AI Models Loaded Successfully!")


# --------------------------------------------------
# HOME
# --------------------------------------------------

@app.get("/")
def home():

    return {
        "message": "OTD Clothing Recognition API is running",
        "status": "success",
        "version": "1.6",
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
        "version": "1.6"
    }


# --------------------------------------------------
# AI PREDICTIONS
# --------------------------------------------------

def run_ai_predictions(image_path):

    start_time = time.perf_counter()

    # FashionCLIP is shared by multiple detectors.
    # Keep access protected to avoid simultaneous model calls.

    with AI_LOCK:

        # 1. Category detection

        category_result = classifier.predict(
            image_path,
            top_k=1
        )

        if not category_result:
            raise ValueError(
                "Category detection returned no results"
            )

        category = category_result[0]["category"].title()

        # 2. Pattern detection

        pattern_result = pattern_detector.detect_pattern(
            image_path
        )

        # 3. Occasion detection

        occasion_result = style_detector.detect_style(
            image_path
        )

        # 4. Sleeve and neckline detection

        if category.lower() not in BOTTOMWEAR:

            detected_attributes = attribute_detector.detect_attributes(
                image_path
            )

            sleeve = detected_attributes["sleeve"]["attribute"]

            neckline = detected_attributes["neckline"]["attribute"]

        else:

            sleeve = "Not applicable"
            neckline = "Not applicable"

        # 5. Material detection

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

        # 1. Validate extension

        extension = os.path.splitext(
            file.filename or ""
        )[1].lower()

        if extension not in ALLOWED_EXTENSIONS:

            raise HTTPException(
                status_code=400,
                detail="Only JPG, JPEG and PNG images are supported"
            )

        # 2. Read uploaded image with size limit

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

        # 3. Save temporary image

        with tempfile.NamedTemporaryFile(
            delete=False,
            suffix=extension
        ) as temp_file:

            temp_file.write(image_bytes)

            image_path = temp_file.name

        # Release uploaded bytes reference
        del image_bytes

        # 4. Validate image contents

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

        # Start total processing timer

        start_time = time.perf_counter()

        # 5. Start color detection independently

        color_future = executor.submit(
            color_detector.detect_color,
            image_path
        )

        # 6. Run AI predictions in worker thread

        ai_result = await run_in_threadpool(
            run_ai_predictions,
            image_path
        )

        # 7. Wait asynchronously for color detection

        color_result = await asyncio.wrap_future(
            color_future
        )

        if not color_result:

            raise ValueError(
                "Color detector returned no results"
            )

        # 8. Extract prediction results

        best_material = ai_result["best_material"]

        pattern_result = ai_result["pattern"]

        occasion_result = ai_result["occasion"]

        # 9. Calculate total processing time

        total_time = round(
            time.perf_counter() - start_time,
            2
        )

        # 10. Return recognition response

        return {

            "status": "success",

            "data": {

                "category": ai_result["category"],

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

        # Make sure the color task has finished before
        # deleting its temporary image.

        if color_future is not None:

            try:

                await asyncio.wrap_future(
                    color_future
                )

            except Exception:

                pass

        # Delete temporary image

        if image_path and os.path.exists(image_path):

            try:

                os.remove(image_path)

            except OSError:

                pass

        # Close uploaded file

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