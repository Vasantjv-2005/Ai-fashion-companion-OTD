import base64
import itertools
import threading
import uuid

from collections import Counter
from colorsys import rgb_to_hsv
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
    version="5.0"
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
# AI MODEL
# ==================================================

MODEL_NAME = "openai/clip-vit-base-patch32"

classifier = None
model_error = None
model_lock = threading.Lock()


def load_classifier():
    global classifier, model_error

    if classifier is not None:
        return classifier

    with model_lock:
        if classifier is not None:
            return classifier

        if model_error:
            raise RuntimeError(model_error)

        try:
            print("Loading OTD CLIP model...")

            classifier = pipeline(
                "zero-shot-image-classification",
                model=MODEL_NAME
            )

            print("OTD CLIP model loaded.")
            return classifier

        except Exception as error:
            model_error = str(error)
            raise RuntimeError(
                "Could not load the CLIP model: " + str(error)
            )


# ==================================================
# CLOTHING CATEGORIES
# ==================================================


CATEGORY_DESCRIPTIONS = {
    # Indian ethnic wear
    "Kurta": "a straight cut Indian kurta tunic, usually worn with pants",
    "Kurti": "a short Indian women's kurti top ending around the hips or thighs",
    "Saree": "an Indian saree, a long fabric draped around the body with a blouse",
    "Lehenga": "an Indian lehenga, a flared embroidered long skirt with a matching blouse",
    "Salwar Suit": "an Indian salwar kameez outfit with a tunic and loose trousers",
    "Anarkali Dress": "an Indian Anarkali dress with a fitted upper body and flared skirt",
    "Ethnic Wear": "traditional Indian clothing that is not a saree or lehenga",

    # Dresses
    "Gown": "a floor length formal evening gown",
    "Bodycon Dress": "a tight fitted dress that closely follows the body's shape",
    "Party Dress": "a fashionable cocktail dress designed for parties",
    "Maxi Dress": "a long flowing dress reaching the ankles",
    "Midi Dress": "a dress with a hemline between the knees and ankles",
    "Mini Dress": "a short dress ending above the knees",
    "Jumpsuit": "a one piece garment with a connected top and trousers",
    "Dress": "a one piece garment with a connected bodice and skirt",

    # Tops
    "Shirt": "a collared shirt with a front button opening",
    "T-Shirt": "a casual jersey knit tee with a simple round or V neckline",
    "Blouse": "a women's blouse, a separate upper body garment with a tailored shape",
    "Top": "a separate upper body fashion garment that is not a shirt or t shirt",
    "Crop Top": "a short top that ends above the waist",
    "Tank Top": "a sleeveless top with shoulder straps",

    # Bottom wear
    "Jeans": "denim trousers with characteristic denim fabric and pockets",
    "Trousers": "formal or casual full length pants made from woven fabric",
    "Palazzo Pants": "very wide leg loose flowing trousers",
    "Leggings": "tight stretch fabric pants fitted closely to the legs",
    "Shorts": "short pants ending above the knees",
    "Skirt": "a separate lower body garment hanging from the waist",

    # Outerwear
    "Hoodie": "a sweatshirt with an attached hood",
    "Sweater": "a knitted pullover sweater",
    "Cardigan": "an open front knitted cardigan",
    "Jacket": "a short outerwear jacket with sleeves",
    "Blazer": "a structured formal jacket with lapels",
    "Coat": "a long heavy outerwear coat",
    "Track Pants": "loose athletic sports trousers",

    # Footwear
    "Shoes": "a pair of conventional closed footwear",
    "Sneakers": "a pair of athletic or casual lace up sports shoes",
    "Sandals": "open footwear with straps and exposed toes",
    "Heels": "women's footwear with elevated heels",
    "Boots": "ankle height or knee height footwear covering the feet",
    "Slippers": "simple casual slip on footwear",

    # Accessories
    "Bag": "a bag carried by hand or over the shoulder",
    "Handbag": "a structured women's fashion handbag",
    "Scarf": "a fabric scarf worn around the neck",
    "Watch": "a wristwatch worn on the wrist",
    "Belt": "a belt worn around the waist",
    "Cap": "a head covering cap with a brim",
    "Socks": "fabric socks worn on the feet",
    "Dupatta": "a long Indian dupatta scarf worn with ethnic clothing",

    "Unknown": "an unidentifiable clothing or fashion accessory item"
}


# ==================================================
# CATEGORY RECOGNITION
# ==================================================


def predict_category(image, model):
    """
    Multi-prompt CLIP category prediction.
    Combines predictions from multiple visual descriptions.
    """

    import numpy as np

    categories = [
        category
        for category in CATEGORY_DESCRIPTIONS
        if category != "Unknown"
    ]

    descriptions = [
        CATEGORY_DESCRIPTIONS[category]
        for category in categories
    ]

    templates = [
        "A clear photograph of {}.",
        "A fashion catalog image showing {}.",
        "A person wearing {}."
    ]

    # Collect predictions from multiple prompts
    all_scores = []

    for template in templates:
        results = model(
            image,
            candidate_labels=descriptions,
            hypothesis_template=template,
            multi_label=False
        )

        score_map = {
            result["label"]: float(result["score"])
            for result in results
        }

        all_scores.append(score_map)

    # Average scores across prompts
    category_scores = {}

    for category, description in zip(categories, descriptions):
        scores = [
            result.get(description, 0.0)
            for result in all_scores
        ]

        category_scores[category] = float(np.mean(scores))

    # Sort categories by combined score
    ranked = sorted(
        category_scores.items(),
        key=lambda item: item[1],
        reverse=True
    )

    if not ranked:
        return "Unknown", 0.0, []

    best_category, best_score = ranked[0]

    alternatives = [
        {
            "category": category,
            "score": round(score * 100, 2)
        }
        for category, score in ranked[1:5]
    ]

    return (
        best_category,
        round(best_score * 100, 2),
        alternatives
    )

# ==================================================
# COLOUR RECOGNITION
# ==================================================

COLOR_NAMES = {
    "Black": (20, 20, 20),
    "White": (245, 245, 245),
    "Grey": (128, 128, 128),
    "Charcoal Grey": (65, 65, 65),
    "Light Grey": (200, 200, 200),
    "Red": (210, 30, 30),
    "Dark Red": (110, 15, 25),
    "Maroon": (110, 20, 55),
    "Blue": (35, 90, 190),
    "Navy Blue": (20, 35, 90),
    "Sky Blue": (100, 180, 230),
    "Royal Blue": (45, 65, 190),
    "Green": (35, 140, 65),
    "Olive Green": (105, 110, 45),
    "Dark Green": (20, 75, 40),
    "Mint Green": (155, 220, 190),
    "Yellow": (245, 220, 35),
    "Mustard Yellow": (190, 145, 30),
    "Orange": (235, 115, 25),
    "Pink": (235, 145, 175),
    "Baby Pink": (245, 195, 210),
    "Hot Pink": (230, 35, 130),
    "Purple": (125, 55, 165),
    "Lavender": (190, 165, 220),
    "Brown": (125, 75, 40),
    "Dark Brown": (70, 40, 25),
    "Beige": (215, 195, 155),
    "Cream": (240, 230, 205),
    "Peach": (240, 175, 145),
    "Gold": (195, 155, 45),
    "Silver": (185, 185, 190)
}


def color_distance(first, second):
    return sum(
        (int(a) - int(b)) ** 2
        for a, b in zip(first, second)
    )



def predict_color(image, model=None):
    """
    Estimate garment colour using dominant colour clustering.
    Reduces the influence of background, shadows and highlights.
    """

    import numpy as np
    from collections import Counter

    # Resize image for faster processing
    image = image.convert("RGB")
    image.thumbnail((180, 180))

    pixels = np.array(image).reshape(-1, 3)

    if len(pixels) == 0:
        return "Unknown", 0.0

    # Remove extreme shadows and highlights
    brightness = pixels.mean(axis=1)

    usable = pixels[
        (brightness > 12) &
        (brightness < 245)
    ]

    if len(usable) < 20:
        usable = pixels

    # Quantize RGB values to reduce noise
    quantized = (usable // 32) * 32 + 16

    counts = Counter(map(tuple, quantized))

    # Select the most common colour groups
    dominant = counts.most_common(5)

    best_color = None
    best_distance = float("inf")

    for rgb, count in dominant:
        for name, reference in COLOR_NAMES.items():
            distance = color_distance(rgb, reference)

            # Prefer frequent colour groups
            adjusted_distance = distance / (
                1 + count / max(1, len(usable))
            )

            if adjusted_distance < best_distance:
                best_distance = adjusted_distance
                best_color = name

    if best_color is None:
        return "Unknown", 0.0

    # Heuristic score, not calibrated AI probability
    confidence = min(
        90.0,
        max(40.0, 85.0 - best_distance / 8)
    )

    return best_color, round(confidence, 2)


# ==================================================
# REQUEST MODELS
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
# IMAGE HANDLING
# ==================================================

def prepare_image(contents):
    try:
        image = Image.open(BytesIO(contents))
        image = ImageOps.exif_transpose(image)
        return image.convert("RGB")

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="The uploaded file is not a valid image."
        )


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
            raise ValueError("Image must be below 10 MB.")

        image = prepare_image(image_bytes)

        filename = f"{uuid.uuid4().hex}.jpg"
        filepath = UPLOAD_DIR / filename

        image.save(
            filepath,
            format="JPEG",
            quality=90,
            optimize=True
        )

        return f"/uploads/{filename}"

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid image data: {error}"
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
        "version": "5.0"
    }


@app.get("/health")
def health():
    return {
        "status": "success",
        "database": "connected",
        "database_file": str(
            BASE_DIR / "digital_closet.db"
        ),
        "ai_model": (
            "loaded" if classifier is not None
            else "not loaded yet"
        ),
        "model_name": MODEL_NAME
    }


# ==================================================
# AI ANALYSIS
# ==================================================

@app.post("/analyze-clothing")
async def analyze_clothing(file: UploadFile = File(...)):
    allowed_types = {
        "image/jpeg",
        "image/png",
        "image/webp"
    }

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

        category, confidence, alternatives = predict_category(
            image,
            model
        )

        color, color_confidence = predict_color(image)

        return {
            "status": "success",
            "analysis": {
                "category": category,
                "color": color,
                "confidence": confidence,
                "color_confidence": color_confidence,
                "alternatives": alternatives
            }
        }

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=f"Image analysis failed: {error}"
        )

    finally:
        await file.close()


# ==================================================
# DIGITAL CLOSET
# ==================================================

@app.get("/clothing-items")
def get_clothing_items(db: Session = Depends(get_db)):
    items = (
        db.query(models.ClothingItem)
        .order_by(models.ClothingItem.id.desc())
        .all()
    )

    return [serialize_item(item) for item in items]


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
        category=clothing.category.strip(),
        color=clothing.color.strip(),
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


@app.put("/clothing-items/{item_id}")
def update_clothing_item(
    item_id: int,
    clothing: ClothingUpdate,
    db: Session = Depends(get_db)
):
    item = (
        db.query(models.ClothingItem)
        .filter(models.ClothingItem.id == item_id)
        .first()
    )

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Clothing item not found."
        )

    update_data = clothing.dict(exclude_unset=True)

    for field, value in update_data.items():
        if field == "image_path" and value and value.startswith("data:"):
            value = save_uploaded_image(value)

        if value is not None:
            setattr(item, field, value)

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
@app.delete("/clothing-items/{item_id}")
def delete_clothing_item(
    item_id: int,
    db: Session = Depends(get_db)
):
    item = (
        db.query(models.ClothingItem)
        .filter(models.ClothingItem.id == item_id)
        .first()
    )

    if not item:
        raise HTTPException(
            status_code=404,
            detail="Clothing item not found."
        )

    image_file = None

    if item.image_path:
        image_file = UPLOAD_DIR / Path(item.image_path).name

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
# OUTFIT GROUPS
# ==================================================

DRESS_CATEGORIES = {
    "dress", "gown", "saree", "lehenga",
    "salwar suit", "anarkali dress", "ethnic wear",
    "traditional wear", "jumpsuit", "bodycon dress",
    "party dress", "maxi dress", "mini dress",
    "midi dress"
}

TOP_CATEGORIES = {
    "shirt", "t-shirt", "top", "blouse",
    "kurti", "kurta", "sweater", "hoodie",
    "jacket", "blazer", "coat", "cardigan",
    "crop top", "tank top"
}

BOTTOM_CATEGORIES = {
    "jeans", "trousers", "pants", "shorts",
    "leggings", "jeggings", "skirt",
    "palazzo pants", "track pants"
}

SHOE_CATEGORIES = {
    "shoes", "footwear", "sandals",
    "heels", "sneakers", "boots", "slippers"
}

ACCESSORY_CATEGORIES = {
    "bag", "handbag", "watch", "belt",
    "scarf", "cap", "socks", "sunglasses",
    "hat", "dupatta"
}


def get_item_group(category):
    category = (category or "").lower().strip()

    if category in DRESS_CATEGORIES:
        return "dress"

    if category in TOP_CATEGORIES:
        return "top"

    if category in BOTTOM_CATEGORIES:
        return "bottom"

    if category in SHOE_CATEGORIES:
        return "shoes"

    if category in ACCESSORY_CATEGORIES:
        return "accessory"

    return "other"


# ==================================================
# OCCASION PREFERENCES
# ==================================================

OCCASION_PREFERENCES = {
    "party": {
        "bodycon dress", "party dress", "gown",
        "mini dress", "midi dress", "maxi dress",
        "jumpsuit", "dress", "crop top", "top",
        "blouse", "skirt", "heels", "handbag"
    },
    "birthday": {
        "bodycon dress", "party dress", "gown",
        "mini dress", "midi dress", "jumpsuit",
        "dress", "crop top", "top", "skirt",
        "heels", "handbag"
    },
    "date night": {
        "bodycon dress", "party dress", "midi dress",
        "mini dress", "gown", "jumpsuit", "dress",
        "top", "blouse", "skirt", "heels", "handbag"
    },
    "wedding": {
        "saree", "lehenga", "salwar suit",
        "anarkali dress", "gown", "kurta",
        "dupatta", "heels", "handbag"
    },
    "reception": {
        "saree", "lehenga", "gown",
        "anarkali dress", "salwar suit",
        "heels", "handbag"
    },
    "family function": {
        "saree", "lehenga", "salwar suit",
        "anarkali dress", "kurta", "kurti",
        "gown", "dupatta"
    },
    "festival": {
        "saree", "lehenga", "kurta", "kurti",
        "salwar suit", "anarkali dress",
        "dupatta"
    },
    "office": {
        "shirt", "trousers", "blazer", "kurti",
        "kurta", "skirt", "blouse", "heels", "shoes"
    },
    "formal meeting": {
        "shirt", "trousers", "blazer",
        "skirt", "blouse", "shoes", "heels"
    },
    "college": {
        "t-shirt", "top", "jeans", "kurti",
        "kurta", "leggings", "sneakers", "sandals"
    },
    "casual": {
        "t-shirt", "top", "jeans", "shorts",
        "skirt", "dress", "sneakers", "sandals"
    },
    "shopping": {
        "top", "t-shirt", "jeans", "dress",
        "skirt", "sneakers", "sandals"
    },
    "beach vacation": {
        "dress", "maxi dress", "mini dress",
        "top", "shorts", "skirt", "sandals"
    },
    "travel": {
        "t-shirt", "top", "jeans", "trousers",
        "jumpsuit", "sneakers", "jacket"
    },
    "dinner": {
        "dress", "bodycon dress", "midi dress",
        "gown", "jumpsuit", "top", "skirt",
        "heels", "handbag"
    },
    "sports": {
        "t-shirt", "track pants", "shorts",
        "leggings", "sneakers", "hoodie"
    }
}


def normalize_text(value):
    value = (value or "").lower().strip()
    value = value.replace("_", " ").replace("-", " ")
    return " ".join(value.split())


def normalize_occasion(occasion):
    occasion = normalize_text(occasion)

    if not occasion:
        raise HTTPException(
            status_code=400,
            detail="Please provide an occasion."
        )

    aliases = {
        "birthday party": "birthday",
        "birthday celebration": "birthday",
        "party night": "party",
        "date": "date night",
        "wedding function": "wedding",
        "marriage": "wedding",
        "reception party": "reception",
        "family event": "family function",
        "office meeting": "formal meeting",
        "business meeting": "formal meeting",
        "college event": "college",
        "college day": "college",
        "casual outing": "casual",
        "shopping mall": "shopping",
        "beach": "beach vacation"
    }

    return aliases.get(occasion, occasion)


def occasion_score(item, occasion):
    category = normalize_text(item.category)
    occasion = normalize_occasion(occasion)

    preferred = OCCASION_PREFERENCES.get(occasion)

    if preferred is None:
        # A custom occasion is accepted. Keep the score neutral
        # rather than rejecting the user's custom text.
        return 10

    if category in preferred:
        return 30

    group = get_item_group(category)

    if group == "shoes":
        return 12

    if group == "accessory":
        return 5

    return 0


# ==================================================
# DESTINATION RULES
# ==================================================

DESTINATION_PREFERENCES = {
    "beach": {
        "preferred": {
            "dress", "maxi dress", "mini dress",
            "top", "shorts", "skirt", "sandals",
            "slippers", "cap", "hat"
        },
        "avoid": {
            "coat", "sweater", "boots",
            "hoodie", "cardigan"
        }
    },
    "hill station": {
        "preferred": {
            "jacket", "coat", "sweater", "hoodie",
            "jeans", "trousers", "boots", "cardigan"
        },
        "avoid": {
            "shorts", "slippers", "sandals"
        }
    },
    "office": {
        "preferred": {
            "shirt", "trousers", "blazer",
            "skirt", "kurti", "kurta", "shoes"
        },
        "avoid": {
            "slippers", "nightwear"
        }
    },
    "gym": {
        "preferred": {
            "t-shirt", "track pants", "shorts",
            "leggings", "sneakers"
        },
        "avoid": {
            "saree", "lehenga", "gown", "heels"
        }
    },
    "restaurant": {
        "preferred": {
            "dress", "bodycon dress", "midi dress",
            "shirt", "top", "jeans", "trousers",
            "heels", "handbag"
        },
        "avoid": {
            "nightwear", "slippers"
        }
    },
    "wedding venue": {
        "preferred": {
            "saree", "lehenga", "salwar suit",
            "anarkali dress", "gown", "kurta",
            "dupatta", "heels"
        },
        "avoid": {
            "slippers"
        }
    },
    "college": {
        "preferred": {
            "t-shirt", "top", "jeans", "kurti",
            "kurta", "sneakers", "sandals"
        },
        "avoid": {
            "gown"
        }
    }
}


def destination_score(item, destination):
    destination = normalize_text(destination)
    category = normalize_text(item.category)

    for place, rules in DESTINATION_PREFERENCES.items():
        if place in destination:
            if category in rules["avoid"]:
                return -15

            if category in rules["preferred"]:
                return 20

            return 5

    return 10


# ==================================================
# WEATHER RULES
# ==================================================

WEATHER_PREFERENCES = {
    "hot": {
        "preferred": {
            "t-shirt", "top", "shorts", "dress",
            "skirt", "sandals"
        },
        "avoid": {
            "coat", "sweater", "hoodie",
            "boots", "cardigan"
        }
    },
    "sunny": {
        "preferred": {
            "t-shirt", "top", "shorts", "dress",
            "skirt", "sandals", "cap"
        },
        "avoid": {
            "coat", "sweater", "hoodie", "boots"
        }
    },
    "humid": {
        "preferred": {
            "t-shirt", "top", "shorts",
            "dress", "skirt", "sandals"
        },
        "avoid": {
            "sweater", "hoodie", "coat", "boots"
        }
    },
    "rainy": {
        "preferred": {
            "jacket", "boots", "shoes",
            "trousers", "jeans"
        },
        "avoid": {
            "slippers", "heels"
        }
    },
    "cold": {
        "preferred": {
            "sweater", "hoodie", "jacket",
            "coat", "jeans", "trousers",
            "boots", "scarf", "cardigan"
        },
        "avoid": {
            "shorts", "slippers", "sandals"
        }
    },
    "windy": {
        "preferred": {
            "jacket", "coat", "hoodie",
            "sweater", "jeans", "trousers"
        },
        "avoid": {
            "shorts", "slippers"
        }
    }
}


def normalize_weather(weather, temperature=None):
    weather = normalize_text(weather or "general")

    aliases = {
        "clear": "sunny",
        "warm": "hot",
        "very hot": "hot",
        "rain": "rainy",
        "drizzle": "rainy",
        "heavy rain": "rainy",
        "chilly": "cold",
        "very cold": "cold",
        "cloudy": "general",
        "mild": "general"
    }

    weather = aliases.get(weather, weather)

    if weather == "general" and temperature is not None:
        if temperature >= 30:
            return "hot"

        if temperature <= 15:
            return "cold"

    return weather


def weather_score(item, weather, temperature=None):
    category = normalize_text(item.category)
    weather = normalize_weather(weather, temperature)

    rules = WEATHER_PREFERENCES.get(weather)

    if not rules:
        return 10

    if category in rules["avoid"]:
        return -15

    if category in rules["preferred"]:
        return 20

    return 8


# ==================================================
# MOOD AND STYLE
# ==================================================

MOOD_PREFERENCES = {
    "confident": {
        "categories": {
            "blazer", "shirt", "trousers",
            "jeans", "dress", "heels", "jacket"
        },
        "colors": {
            "black", "red", "maroon",
            "royal blue", "navy blue", "white"
        }
    },
    "elegant": {
        "categories": {
            "dress", "gown", "saree", "lehenga",
            "blouse", "blazer", "skirt", "heels"
        },
        "colors": {
            "black", "white", "cream", "beige",
            "navy blue", "maroon", "gold", "silver"
        }
    },
    "casual": {
        "categories": {
            "t-shirt", "top", "jeans", "shorts",
            "sneakers", "sandals", "dress"
        },
        "colors": {
            "blue", "white", "grey", "pink",
            "green", "black", "yellow"
        }
    },
    "relaxed": {
        "categories": {
            "t-shirt", "top", "hoodie", "sweater",
            "jeans", "shorts", "leggings", "sandals"
        },
        "colors": {
            "white", "grey", "beige",
            "cream", "baby pink", "sky blue"
        }
    },
    "bold": {
        "categories": {
            "blazer", "jacket", "dress", "gown",
            "shirt", "skirt", "heels", "boots"
        },
        "colors": {
            "red", "hot pink", "black",
            "orange", "royal blue", "purple"
        }
    },
    "romantic": {
        "categories": {
            "dress", "gown", "skirt", "blouse",
            "top", "saree", "heels"
        },
        "colors": {
            "pink", "baby pink", "peach",
            "lavender", "purple", "red", "cream"
        }
    },
    "minimal": {
        "categories": {
            "shirt", "t-shirt", "top", "trousers",
            "jeans", "dress", "skirt", "blazer"
        },
        "colors": {
            "black", "white", "grey", "beige",
            "cream", "brown", "navy blue"
        }
    }
}


STYLE_PREFERENCES = {
    "western": {
        "categories": {
            "shirt", "t-shirt", "top", "blouse",
            "dress", "gown", "jeans", "trousers",
            "shorts", "skirt", "blazer", "jacket",
            "sweater", "hoodie", "sneakers", "heels"
        }
    },
    "traditional": {
        "categories": {
            "kurta", "kurti", "saree", "lehenga",
            "salwar suit", "anarkali dress",
            "ethnic wear", "dupatta", "blouse"
        }
    },
    "indo-western": {
        "categories": {
            "kurti", "kurta", "jeans", "palazzo pants",
            "top", "shirt", "skirt", "dupatta",
            "jacket", "dress", "blouse"
        }
    },
    "streetwear": {
        "categories": {
            "t-shirt", "hoodie", "jeans", "shorts",
            "track pants", "jacket", "sneakers", "cap"
        }
    },
    "minimalist": {
        "categories": {
            "shirt", "t-shirt", "top", "trousers",
            "jeans", "dress", "skirt", "blazer",
            "sweater", "cardigan", "sneakers"
        }
    },
    "casual": {
        "categories": {
            "t-shirt", "top", "jeans", "shorts",
            "dress", "sneakers", "sandals"
        }
    },
    "formal": {
        "categories": {
            "shirt", "trousers", "blazer",
            "skirt", "blouse", "heels", "shoes"
        }
    }
}


def normalize_mood(mood):
    mood = normalize_text(mood or "general")

    aliases = {
        "smart": "confident",
        "professional": "confident",
        "classy": "elegant",
        "comfortable": "relaxed",
        "chill": "relaxed",
        "simple": "minimal",
        "cute": "romantic"
    }

    return aliases.get(mood, mood)


def normalize_style(style):
    style = normalize_text(style or "general")

    aliases = {
        "ethnic": "traditional",
        "indian": "traditional",
        "western wear": "western",
        "indo western": "indo-western",
        "simple": "minimalist",
        "minimal": "minimalist"
    }

    return aliases.get(style, style)
def mood_score(item, mood):
    mood = normalize_mood(mood)
    rules = MOOD_PREFERENCES.get(mood)

    if not rules:
        return 10

    category = normalize_text(item.category)
    color = normalize_text(item.color)

    score = 20 if category in rules["categories"] else 5

    if color in rules["colors"]:
        score += 5

    return score


def style_score(item, style):
    style = normalize_style(style)
    rules = STYLE_PREFERENCES.get(style)

    if not rules:
        return 10

    category = normalize_text(item.category)

    return 20 if category in rules["categories"] else 5


# ==================================================
# COLOUR MATCHING
# ==================================================

NEUTRAL_COLORS = {
    "black", "white", "grey", "gray",
    "charcoal grey", "light grey",
    "navy blue", "beige", "cream",
    "brown", "dark brown", "silver"
}


COLOR_FAMILIES = {
    "blue": {
        "blue", "navy blue", "sky blue", "royal blue"
    },
    "green": {
        "green", "olive green", "dark green", "mint green"
    },
    "pink": {
        "pink", "baby pink", "hot pink"
    },
    "red": {
        "red", "dark red", "maroon"
    },
    "yellow": {
        "yellow", "mustard yellow", "gold"
    },
    "purple": {
        "purple", "lavender"
    },
    "brown": {
        "brown", "dark brown", "beige", "cream", "peach"
    },
    "grey": {
        "grey", "gray", "charcoal grey", "light grey", "silver"
    }
}


def get_color_family(color):
    color = normalize_text(color)

    for family, shades in COLOR_FAMILIES.items():
        if color in shades:
            return family

    return color


def colors_are_compatible(first, second):
    first = normalize_text(first)
    second = normalize_text(second)

    if not first or not second:
        return 1

    if first in {"unknown", "other", "multicolor"}:
        return 1

    if second in {"unknown", "other", "multicolor"}:
        return 1

    if first == second:
        return 2

    if first in NEUTRAL_COLORS or second in NEUTRAL_COLORS:
        return 3

    family_one = get_color_family(first)
    family_two = get_color_family(second)

    compatible_pairs = {
        frozenset(("blue", "brown")),
        frozenset(("blue", "yellow")),
        frozenset(("green", "brown")),
        frozenset(("green", "yellow")),
        frozenset(("pink", "grey")),
        frozenset(("pink", "purple")),
        frozenset(("purple", "grey")),
        frozenset(("orange", "blue"))
    }

    if family_one == family_two:
        return 2

    if frozenset((family_one, family_two)) in compatible_pairs:
        return 3

    return 0


def calculate_color_match(outfit):
    core = [
        item for item in outfit
        if get_item_group(item.category) in {
            "top", "bottom", "dress", "shoes"
        }
    ]

    if len(core) < 2:
        return 65

    pairs = [
        colors_are_compatible(a.color, b.color)
        for a, b in itertools.combinations(core, 2)
    ]

    return round(
        sum(pairs) / (3 * len(pairs)) * 100
    )


# ==================================================
# OUTFIT SCORING
# ==================================================

def outfit_structure_score(outfit):
    groups = [
        get_item_group(item.category)
        for item in outfit
    ]

    if "dress" in groups:
        return 100

    if "top" in groups and "bottom" in groups:
        return 100

    return 25


def outfit_score(
    outfit,
    occasion,
    destination="general",
    weather="general",
    temperature=None,
    mood="general",
    style="general"
):
    if not outfit:
        return 0

    main_items = [
        item for item in outfit
        if get_item_group(item.category) in {
            "top", "bottom", "dress"
        }
    ]

    if not main_items:
        return 0

    weights = {
        "top": 1.0,
        "bottom": 1.0,
        "dress": 1.0,
        "shoes": 0.35,
        "accessory": 0.10,
        "other": 0.25
    }

    weighted_items = [
        item for item in outfit
        if get_item_group(item.category) != "accessory"
    ]

    total_weight = sum(
        weights[get_item_group(item.category)]
        for item in weighted_items
    ) or 1

    def average_score(function):
        value = sum(
            function(item) * weights[get_item_group(item.category)]
            for item in weighted_items
        )

        return value / total_weight

    occasion_match = average_score(
        lambda item: occasion_score(item, occasion)
    )

    destination_match = average_score(
        lambda item: destination_score(item, destination)
    )

    weather_match = average_score(
        lambda item: weather_score(item, weather, temperature)
    )

    mood_match = average_score(
        lambda item: mood_score(item, mood)
    )

    style_match = average_score(
        lambda item: style_score(item, style)
    )

    structure_match = outfit_structure_score(outfit)
    color_match = calculate_color_match(outfit)

    def normalize(value):
        return max(0, min(100, ((value + 15) / 45) * 100))

    final = (
        normalize(occasion_match) * 0.28
        + normalize(destination_match) * 0.12
        + normalize(weather_match) * 0.12
        + normalize(mood_match) * 0.10
        + normalize(style_match) * 0.13
        + structure_match * 0.15
        + color_match * 0.10
    )

    groups = [
        get_item_group(item.category)
        for item in outfit
    ]

    if "dress" not in groups and not (
        "top" in groups and "bottom" in groups
    ):
        final -= 20

    return round(max(0, min(100, final)))


# ==================================================
# OUTFIT GENERATION
# ==================================================

def make_outfit_combinations(
    tops,
    bottoms,
    dresses,
    shoes,
    accessories
):
    combinations = []
    seen = set()

    shoe_options = shoes[:8] if shoes else [None]

    # One-piece outfits.
    for dress in dresses:
        for shoe in shoe_options:
            outfit = [dress]

            if shoe:
                outfit.append(shoe)

            key = tuple(sorted(item.id for item in outfit))

            if key not in seen:
                seen.add(key)
                combinations.append(outfit)

    # Two-piece outfits.
    for top, bottom in itertools.product(tops, bottoms):
        for shoe in shoe_options:
            outfit = [top, bottom]

            if shoe:
                outfit.append(shoe)

            key = tuple(sorted(item.id for item in outfit))

            if key not in seen:
                seen.add(key)
                combinations.append(outfit)

    # Add one optional accessory to a limited number of combinations.
    # Accessories are not required for an outfit to be complete.
    if accessories:
        expanded = []

        for outfit in combinations:
            expanded.append(outfit)

            for accessory in accessories[:8]:
                if accessory.id not in {
                    item.id for item in outfit
                }:
                    expanded.append(outfit + [accessory])

        combinations = expanded

    return combinations


def select_diverse_outfits(
    ranked_outfits,
    occasion,
    destination,
    weather,
    temperature,
    mood,
    style,
    limit=3
):
    selected = []
    used_accessories = set()

    for candidate in ranked_outfits:
        if len(selected) >= limit:
            break

        accessory_ids = {
            item.id for item in candidate
            if get_item_group(item.category) == "accessory"
        }

        # Do not repeat the same accessory in every recommendation.
        if accessory_ids and accessory_ids.issubset(used_accessories):
            continue

        candidate_main_ids = {
            item.id for item in candidate
            if get_item_group(item.category) in {
                "top", "bottom", "dress"
            }
        }

        too_similar = False

        for chosen in selected:
            chosen_main_ids = {
                item.id for item in chosen
                if get_item_group(item.category) in {
                    "top", "bottom", "dress"
                }
            }

            if candidate_main_ids == chosen_main_ids:
                too_similar = True
                break

        if too_similar:
            continue

        selected.append(candidate)
        used_accessories.update(accessory_ids)

    return selected


# ==================================================
# OUTFIT RECOMMENDATION API
# ==================================================

@app.get("/recommend-outfit")
def recommend_outfit(
    occasion: str,
    destination: str = "general",
    weather: str = "general",
    temperature: Optional[float] = None,
    mood: str = "general",
    style: str = "general",
    variation: int = 0,
    db: Session = Depends(get_db)
):
    if variation < 0:
        raise HTTPException(
            status_code=400,
            detail="Variation must be zero or greater."
        )

    occasion = normalize_occasion(occasion)
    destination = (destination or "general").strip()
    weather = normalize_weather(weather, temperature)
    mood = normalize_mood(mood)
    style = normalize_style(style)

    if temperature is not None and not -50 <= temperature <= 70:
        raise HTTPException(
            status_code=400,
            detail="Temperature must be between -50 and 70 Celsius."
        )

    allowed_moods = {
        "general", "confident", "elegant", "casual",
        "relaxed", "bold", "romantic", "minimal"
    }

    allowed_styles = {
        "general", "western", "traditional",
        "indo-western", "streetwear", "minimalist",
        "casual", "formal"
    }

    if mood not in allowed_moods:
        raise HTTPException(
            status_code=400,
            detail="Unsupported mood."
        )

    if style not in allowed_styles:
        raise HTTPException(
            status_code=400,
            detail="Unsupported personal style."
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
            "destination": destination,
            "weather": weather,
            "temperature": temperature,
            "mood": mood,
            "style": style,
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
        groups[get_item_group(item.category)].append(item)

    def preference_sort(item):
        return (
            occasion_score(item, occasion)
            + destination_score(item, destination)
            + weather_score(item, weather, temperature)
            + mood_score(item, mood)
            + style_score(item, style),
            item.id
        )

    for group in groups.values():
        group.sort(key=preference_sort, reverse=True)

    tops = groups["top"][:30]
    bottoms = groups["bottom"][:30]
    dresses = groups["dress"][:30]
    shoes = groups["shoes"][:15]
    accessories = groups["accessory"][:15]

    combinations = make_outfit_combinations(
        tops,
        bottoms,
        dresses,
        shoes,
        accessories
    )

    if not combinations:
        return {
            "status": "success",
            "occasion": occasion,
            "destination": destination,
            "weather": weather,
            "temperature": temperature,
            "mood": mood,
            "style": style,
            "message": (
                "Not enough clothing items to create a complete outfit. "
                "Add a dress, or add both a top and a bottom."
            ),
            "total_outfits": 0,
            "outfit": [],
            "outfits": []
        }

    ranked = sorted(
        combinations,
        key=lambda outfit: (
            outfit_score(
                outfit,
                occasion,
                destination,
                weather,
                temperature,
                mood,
                style
            ),
            -len({
                item.id for item in outfit
                if get_item_group(item.category) == "accessory"
            })
        ),
        reverse=True
    )

    # Rotate the ranked list for the "Generate Another Outfit" button.
    page_size = 30
    start = (variation * page_size) % len(ranked)

    rotated = ranked[start:] + ranked[:start]

    selected = select_diverse_outfits(
        rotated,
        occasion,
        destination,
        weather,
        temperature,
        mood,
        style,
        limit=3
    )

    response_outfits = []

    for index, outfit in enumerate(selected):
        response_outfits.append({
            "outfit_number": index + 1,
            "items": [
                serialize_item(item)
                for item in outfit
            ],
            "match_score": outfit_score(
                outfit,
                occasion,
                destination,
                weather,
                temperature,
                mood,
                style
            )
        })

    return {
        "status": "success",
        "occasion": occasion,
        "destination": destination,
        "weather": weather,
        "temperature": temperature,
        "mood": mood,
        "style": style,
        "message": (
            f"Created {len(response_outfits)} outfit option(s) "
            f"for {occasion} at {destination}."
        ),
        "total_outfits": len(ranked),
        "outfit": (
            response_outfits[0]["items"]
            if response_outfits else []
        ),
        "outfits": response_outfits
    }