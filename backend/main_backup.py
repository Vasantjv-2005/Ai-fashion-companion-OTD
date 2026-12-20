
import base64
import uuid
import itertools

from io import BytesIO
from pathlib import Path
from typing import Optional

from PIL import Image, ImageOps

from fastapi import (
    FastAPI,
    UploadFile,
    File,
    Depends,
    HTTPException
)

from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from pydantic import BaseModel
from sqlalchemy.orm import Session

from transformers import pipeline

import models
from database import engine, get_db


# ==================================================
# FASTAPI SETUP
# ==================================================

app = FastAPI(
    title="OTD Digital Closet API",
    description="AI-powered personal digital wardrobe",
    version="3.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

models.Base.metadata.create_all(bind=engine)

BASE_DIR = Path(__file__).resolve().parent

UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

app.mount(
    "/uploads",
    StaticFiles(directory=str(UPLOAD_DIR)),
    name="uploads"
)


# ==================================================
# AI MODEL SETUP - CLIP
# ==================================================

MODEL_NAME = "openai/clip-vit-base-patch32"

classifier = None
model_error = None


def load_classifier():

    global classifier, model_error

    if classifier is not None:
        return classifier

    if model_error is not None:
        raise RuntimeError(model_error)

    try:

        print("Loading CLIP clothing AI model...")

        classifier = pipeline(
            "zero-shot-image-classification",
            model=MODEL_NAME
        )

        print("CLIP clothing AI model loaded successfully!")

        return classifier

    except Exception as error:

        model_error = str(error)

        raise RuntimeError(
            "Could not load CLIP model: " + str(error)
        )


# ==================================================
# CLOTHING CATEGORY LABELS
# ==================================================

CLOTHING_CATEGORIES = [

    "Kurta",
    "Kurti",
    "Saree",
    "Lehenga",
    "Salwar Suit",
    "Anarkali Dress",
    "Ethnic Wear",
    "Gown",
    "Jumpsuit",

    "Dress",
    "Shirt",
    "T-Shirt",
    "Blouse",
    "Top",

    "Jeans",
    "Trousers",
    "Palazzo Pants",
    "Leggings",
    "Shorts",
    "Skirt",

    "Hoodie",
    "Sweater",
    "Cardigan",
    "Jacket",
    "Blazer",
    "Coat",
    "Track Pants",

    "Shoes",
    "Sneakers",
    "Sandals",
    "Heels",
    "Boots",
    "Slippers",

    "Bag",
    "Handbag",
    "Scarf",
    "Watch"
]


# ==================================================
# CLOTHING COLOR LABELS
# ==================================================

CLOTHING_COLORS = [

    "Black",
    "White",
    "Grey",
    "Red",
    "Blue",
    "Navy Blue",
    "Sky Blue",
    "Green",
    "Olive Green",
    "Yellow",
    "Mustard Yellow",
    "Orange",
    "Pink",
    "Purple",
    "Brown",
    "Dark Brown",
    "Beige",
    "Cream",
    "Maroon",
    "Peach",
    "Gold",
    "Silver"
]


# ==================================================
# CATEGORY PREDICTION
# ==================================================

def predict_category(image, model):

    results = model(
        image,
        candidate_labels=CLOTHING_CATEGORIES,
        hypothesis_template="A photo of a person wearing {}.",
        multi_label=False
    )

    if not results:
        return "Unknown", 0.0

    best_prediction = results[0]

    category = best_prediction["label"]

    confidence = float(
        best_prediction["score"]
    )

    return category, confidence


# ==================================================
# COLOR PREDICTION
# ==================================================

def predict_color(image, model):

    width, height = image.size

    # Focus on the central clothing area.
    # This reduces some background influence,
    # but does not guarantee perfect garment isolation.

    cropped_image = image.crop((
        int(width * 0.20),
        int(height * 0.15),
        int(width * 0.80),
        int(height * 0.90)
    ))

    results = model(
        cropped_image,
        candidate_labels=CLOTHING_COLORS,
        hypothesis_template="The main color of the clothing garment is {}.",
        multi_label=False
    )

    if not results:
        return "Unknown"

    return results[0]["label"]


# ==================================================
# PYDANTIC SCHEMAS
# ==================================================

class ClothingCreate(BaseModel):

    category: str
    color: str

    fabric: Optional[str] = "Unknown"
    pattern: Optional[str] = "Unknown"

    confidence: Optional[float] = None
    image_path: Optional[str] = None


class ClothingUpdate(BaseModel):

    category: Optional[str] = None
    color: Optional[str] = None

    fabric: Optional[str] = None
    pattern: Optional[str] = None

    confidence: Optional[float] = None
    image_path: Optional[str] = None


# ==================================================
# IMAGE STORAGE
# ==================================================

def save_uploaded_image(image_data):

    try:

        if not image_data:
            return None

        if image_data.startswith("data:"):

            if "," not in image_data:
                raise ValueError("Invalid image data URL.")

            image_data = image_data.split(",", 1)[1]

        image_bytes = base64.b64decode(
            image_data,
            validate=True
        )

        if len(image_bytes) > 10 * 1024 * 1024:
            raise ValueError(
                "Image size must be below 10 MB."
            )

        image = Image.open(
            BytesIO(image_bytes)
        )

        image = ImageOps.exif_transpose(image)
        image = image.convert("RGB")

        filename = f"{uuid.uuid4().hex}.jpg"

        filepath = UPLOAD_DIR / filename

        image.save(
            filepath,
            format="JPEG",
            quality=90,
            optimize=True
        )

        return f"/uploads/{filename}"

    except Exception as error:

        raise HTTPException(
            status_code=400,
            detail=f"Invalid image data: {str(error)}"
        )


def prepare_image(contents):

    try:

        image = Image.open(
            BytesIO(contents)
        )

        image = ImageOps.exif_transpose(image)
        image = image.convert("RGB")

        return image

    except Exception:

        raise HTTPException(
            status_code=400,
            detail="The uploaded file is not a valid image."
        )


# ==================================================
# ITEM SERIALIZATION
# ==================================================

def serialize_item(item):

    return {
        "id": item.id,
        "category": item.category,
        "color": item.color,
        "fabric": item.fabric,
        "pattern": item.pattern,
        "confidence": item.confidence,
        "image_path": item.image_path
    }


# ==================================================
# ROOT AND HEALTH
# ==================================================

@app.get("/")
def home():

    return {
        "status": "success",
        "message": "OTD Digital Closet API is running",
        "version": "3.0"
    }


@app.get("/health")
def health():

    return {
        "status": "success",
        "database": "connected",
        "ai_model": (
            "loaded" if classifier is not None
            else "not loaded yet"
        ),
        "model_name": MODEL_NAME
    }


# ==================================================
# AI CLOTHING ANALYSIS
# ==================================================

@app.post("/analyze-clothing")
async def analyze_clothing(
    file: UploadFile = File(...)
):

    allowed_types = [
        "image/jpeg",
        "image/png",
        "image/webp"
    ]

    if file.content_type not in allowed_types:

        raise HTTPException(
            status_code=400,
            detail="Please upload a JPG, PNG or WebP image."
        )

    try:

        contents = await file.read()

        if not contents:

            raise HTTPException(
                status_code=400,
                detail="The uploaded image is empty."
            )

        if len(contents) > 10 * 1024 * 1024:

            raise HTTPException(
                status_code=400,
                detail="Image size must be below 10 MB."
            )

        image = prepare_image(contents)

        model = load_classifier()

        # Predict clothing category

        category, confidence = predict_category(
            image,
            model
        )

        # Predict clothing color

        color = predict_color(
            image,
            model
        )

        return {
            "status": "success",
            "analysis": {
                "category": category,
                "color": color,
                "confidence": round(
                    confidence * 100,
                    2
                )
            }
        }

    except HTTPException:
        raise

    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Image analysis failed: {str(error)}"
        )

    finally:

        await file.close()


# ==================================================
# GET ALL CLOTHING ITEMS
# ==================================================

@app.get("/clothing-items")
def get_clothing_items(
    db: Session = Depends(get_db)
):

    items = (
        db.query(models.ClothingItem)
        .order_by(models.ClothingItem.id.desc())
        .all()
    )

    return [
        serialize_item(item)
        for item in items
    ]


# ==================================================
# ADD CLOTHING ITEM
# ==================================================

@app.post("/clothing-items")
def add_clothing_item(
    clothing: ClothingCreate,
    db: Session = Depends(get_db)
):

    saved_image_path = None

    if clothing.image_path:

        saved_image_path = save_uploaded_image(
            clothing.image_path
        )

    new_item = models.ClothingItem(

        category=clothing.category,
        color=clothing.color,

        fabric=clothing.fabric or "Unknown",
        pattern=clothing.pattern or "Unknown",

        confidence=clothing.confidence,

        image_path=saved_image_path
    )

    try:

        db.add(new_item)

        db.commit()

        db.refresh(new_item)

    except Exception:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Could not save the clothing item."
        )

    return {
        "status": "success",
        "message": "Clothing item saved successfully",
        "item": serialize_item(new_item)
    }


# ==================================================
# UPDATE CLOTHING ITEM
# ==================================================

@app.put("/clothing-items/{item_id}")
def update_clothing_item(
    item_id: int,
    clothing: ClothingUpdate,
    db: Session = Depends(get_db)
):

    item = (
        db.query(models.ClothingItem)
        .filter(
            models.ClothingItem.id == item_id
        )
        .first()
    )

    if not item:

        raise HTTPException(
            status_code=404,
            detail="Clothing item not found"
        )

    # Compatible with Pydantic v1 and v2

    if hasattr(clothing, "model_dump"):

        update_data = clothing.model_dump(
            exclude_unset=True
        )

    else:

        update_data = clothing.dict(
            exclude_unset=True
        )

    for field, value in update_data.items():

        if field == "image_path":

            if value and value.startswith("data:"):

                value = save_uploaded_image(value)

        if value is not None:

            setattr(
                item,
                field,
                value
            )

    try:

        db.commit()

        db.refresh(item)

    except Exception:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Could not update the clothing item."
        )

    return {
        "status": "success",
        "message": "Clothing item updated successfully",
        "item": serialize_item(item)
    }


# ==================================================
# DELETE CLOTHING ITEM
# ==================================================

@app.delete("/clothing-items/{item_id}")
def delete_clothing_item(
    item_id: int,
    db: Session = Depends(get_db)
):

    item = (
        db.query(models.ClothingItem)
        .filter(
            models.ClothingItem.id == item_id
        )
        .first()
    )

    if not item:

        raise HTTPException(
            status_code=404,
            detail="Clothing item not found"
        )

    image_file = None

    if item.image_path:

        filename = Path(item.image_path).name

        image_file = UPLOAD_DIR / filename

    try:

        db.delete(item)

        db.commit()

    except Exception:

        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Could not delete the clothing item."
        )

    if image_file and image_file.exists():

        try:

            image_file.unlink()

        except OSError:
            pass

    return {
        "status": "success",
        "message": "Clothing item deleted successfully"
    }


# ==================================================
# OUTFIT RECOMMENDATION HELPERS
# ==================================================

def get_item_group(category):

    category = (
        category or ""
    ).lower().strip()

    dresses = [
        "dress",
        "gown",
        "saree",
        "lehenga",
        "jumpsuit",
        "ethnic wear",
        "traditional wear",
        "salwar suit",
        "anarkali dress"
    ]

    tops = [
        "shirt",
        "t-shirt",
        "top",
        "blouse",
        "kurti",
        "kurta",
        "sweater",
        "hoodie",
        "jacket",
        "blazer",
        "coat",
        "cardigan"
    ]

    bottoms = [
        "jeans",
        "trousers",
        "pants",
        "shorts",
        "leggings",
        "jeggings",
        "skirt",
        "palazzo pants",
        "track pants"
    ]

    shoes = [
        "shoes",
        "footwear",
        "sandals",
        "heels",
        "sneakers",
        "boots",
        "slippers"
    ]

    accessories = [
        "bag",
        "handbag",
        "watch",
        "belt",
        "scarf",
        "accessories"
    ]

    if category in dresses:
        return "dress"

    if category in tops:
        return "top"

    if category in bottoms:
        return "bottom"

    if category in shoes:
        return "shoes"

    if category in accessories:
        return "accessory"

    return "other"


def occasion_score(item, occasion):

    category = (
        item.category or ""
    ).lower()

    occasion = occasion.lower()

    score = 1

    if any(
        word in occasion
        for word in ["office", "work", "meeting"]
    ):

        if category in [
            "shirt",
            "trousers",
            "pants",
            "blazer",
            "kurti",
            "kurta"
        ]:

            score += 5

    if any(
        word in occasion
        for word in ["party", "wedding", "function"]
    ):

        if category in [
            "dress",
            "gown",
            "saree",
            "lehenga",
            "blazer",
            "salwar suit",
            "anarkali dress"
        ]:

            score += 5

    if any(
        word in occasion
        for word in ["college", "casual", "outing"]
    ):

        if category in [
            "jeans",
            "t-shirt",
            "top",
            "kurti",
            "kurta",
            "sneakers"
        ]:

            score += 5

    return score


def outfit_score(outfit, occasion):

    score = sum(
        occasion_score(item, occasion)
        for item in outfit
    )

    colors = [
        (item.color or "").lower()
        for item in outfit
    ]

    if len(set(colors)) < len(colors):
        score += 1

    return score


# ==================================================
# OUTFIT RECOMMENDATIONS
# ==================================================

@app.get("/recommend-outfit")
def recommend_outfit(
    occasion: str,
    variation: int = 0,
    db: Session = Depends(get_db)
):

    if variation < 0:

        raise HTTPException(
            status_code=400,
            detail="Variation must be zero or greater."
        )

    occasion = occasion.strip()

    if not occasion:

        raise HTTPException(
            status_code=400,
            detail="Please provide an occasion."
        )

    all_items = (
        db.query(models.ClothingItem)
        .order_by(models.ClothingItem.id.asc())
        .all()
    )

    if not all_items:

        return {
            "status": "success",
            "occasion": occasion,
            "message": "Your closet is empty. Add clothing items first.",
            "total_outfits": 0,
            "outfit": [],
            "outfits": []
        }

    groups = {
        "top": [],
        "bottom": [],
        "dress": [],
        "shoes": [],
        "accessory": [],
        "other": []
    }

    for item in all_items:

        group = get_item_group(
            item.category
        )

        groups[group].append(item)

    for group_name in groups:

        groups[group_name].sort(
            key=lambda item: (
                occasion_score(item, occasion),
                item.id
            ),
            reverse=True
        )

    tops = groups["top"][:20]

    bottoms = groups["bottom"][:20]

    dresses = groups["dress"][:20]

    shoes = groups["shoes"][:15]

    accessories = groups["accessory"][:15]

    combinations = []

    shoe_options = shoes if shoes else [None]

    accessory_options = (
        accessories[:5]
        if accessories
        else [None]
    )

    # Dress combinations

    for dress in dresses:

        for shoe, accessory in itertools.product(
            shoe_options,
            accessory_options
        ):

            outfit = [dress]

            if shoe:
                outfit.append(shoe)

            if accessory:
                outfit.append(accessory)

            combinations.append(outfit)

    # Top + bottom combinations

    for top, bottom in itertools.product(
        tops,
        bottoms
    ):

        for shoe, accessory in itertools.product(
            shoe_options,
            accessory_options
        ):

            outfit = [
                top,
                bottom
            ]

            if shoe:
                outfit.append(shoe)

            if accessory:
                outfit.append(accessory)

            combinations.append(outfit)

    # Fallback

    if not combinations:

        fallback_items = (
            tops
            + bottoms
            + dresses
            + shoes
            + accessories
        )

        if not fallback_items:

            fallback_items = groups["other"]

        combinations = [
            [item]
            for item in fallback_items
        ]

    # Remove duplicates

    unique_combinations = []

    seen = set()

    for outfit in combinations:

        outfit_key = tuple(
            sorted(
                item.id
                for item in outfit
            )
        )

        if outfit_key not in seen:

            seen.add(outfit_key)

            unique_combinations.append(outfit)

    unique_combinations.sort(
        key=lambda outfit: (
            outfit_score(outfit, occasion),
            len(outfit)
        ),
        reverse=True
    )

    if not unique_combinations:

        return {
            "status": "success",
            "occasion": occasion,
            "message": "Not enough clothing items to create an outfit.",
            "total_outfits": 0,
            "outfit": [],
            "outfits": []
        }

    total = len(unique_combinations)

    start_index = (
        variation * 3
    ) % total

    rotated = (
        unique_combinations[start_index:]
        + unique_combinations[:start_index]
    )

    selected_outfits = rotated[:3]

    response_outfits = []

    for index, outfit in enumerate(
        selected_outfits
    ):

        response_outfits.append({

            "outfit_number": index + 1,

            "items": [
                serialize_item(item)
                for item in outfit
            ],

            "match_score": outfit_score(
                outfit,
                occasion
            )
        })

    return {

        "status": "success",

        "occasion": occasion,

        "message": (
            f"Found {len(response_outfits)} outfit "
            f"combination(s) for {occasion}."
        ),

        "total_outfits": total,

        "outfit": response_outfits[0]["items"],

        "outfits": response_outfits
    }
