import httpx
import base64
import itertools
import threading
import uuid
from collections import Counter
from io import BytesIO
from pathlib import Path
from typing import Optional

import numpy as np
from PIL import Image, ImageOps, ImageColor

from fastapi import (
    FastAPI, UploadFile, File, Depends, HTTPException
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy.orm import Session
from sqlalchemy import inspect, text

import models
from database import engine, get_db


# ==========================================================
# 1. FASTAPI SETUP
# ==========================================================

app = FastAPI(
    title="OTD Digital Closet API",
    description="AI-powered personal digital wardrobe",
    version="5.5"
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


def ensure_clothing_item_columns():
    """Add newer clothing attributes to an existing database safely."""
    required_columns = {
        "secondary_color": "VARCHAR DEFAULT 'Unknown'",
        "occasion": "VARCHAR DEFAULT 'Unknown'",
        "sleeve": "VARCHAR DEFAULT 'Unknown'",
        "neckline": "VARCHAR DEFAULT 'Unknown'"
    }

    inspector = inspect(engine)
    existing_columns = {
        column["name"]
        for column in inspector.get_columns("clothing_items")
    }

    with engine.begin() as connection:
        for column_name, column_type in required_columns.items():
            if column_name not in existing_columns:
                connection.execute(
                    text(
                        f"ALTER TABLE clothing_items "
                        f"ADD COLUMN {column_name} {column_type}"
                    )
                )


ensure_clothing_item_columns()

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

app.mount(
    "/uploads",
    StaticFiles(directory=str(UPLOAD_DIR)),
    name="uploads"
)


# ==========================================================
# 2. AI MODEL
# ==========================================================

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
            from transformers import pipeline

            print("Loading OTD CLIP model...")

            classifier = pipeline(
                "zero-shot-image-classification",
                model=MODEL_NAME
            )

            print("OTD CLIP model loaded successfully.")
            return classifier

        except Exception as error:
            model_error = str(error)
            raise RuntimeError(
                "Could not load the CLIP model: " + str(error)
            )


# ==========================================================
# 3. CLOTHING CATEGORY DESCRIPTIONS
# ==========================================================

CATEGORY_DESCRIPTIONS = {
    # INDIAN ETHNIC WEAR

    "Kurta": "a traditional Indian kurta, a straight cut ethnic tunic",
    "Kurti": "a women's Indian kurti, a short ethnic tunic",
    "Saree": "a traditional Indian saree draped around the body",
    "Lehenga": (
        "a two-piece Indian lehenga choli outfit: a separate short fitted blouse "
        "worn with a separate long, very wide flared traditional skirt, often "
        "with a dupatta; the skirt and blouse are visibly separate garments"
    ),
    "Salwar Suit": "an Indian salwar kameez outfit with a tunic and trousers",
    "Anarkali Dress": (
        "a single-piece Indian Anarkali suit dress: one continuous long tunic "
        "with a fitted bodice and a flared skirt attached at the waist, "
        "usually worn over churidar trousers; not a separate lehenga skirt and blouse"
    ),
    "Ethnic Wear": "traditional Indian ethnic clothing that cannot be identified as a specific garment",

    # DRESSES

    "Fit and Flare Dress": (
        "a fit and flare dress with a clearly fitted waist "
        "and a skirt that becomes wider and flares outward below the waist"
    ),
    "A-Line Dress": (
        "an A-line dress with a fitted upper body and a skirt "
        "that gradually widens from the waist to the hem"
    ),
    "Skater Dress": (
        "a short skater dress with a fitted bodice, defined waist "
        "and a very flared circular skirt"
    ),
    "Sheath Dress": (
        "a straight narrow sheath dress with a fitted silhouette "
        "and little or no flare in the skirt"
    ),
    "Wrap Dress": (
        "a wrap dress with overlapping fabric crossing the front "
        "and tying or fastening around the waist"
    ),
    "Shirt Dress": (
        "a shirt dress with a shirt collar, button front "
        "and dress-length shirt design"
    ),
    "Bodycon Dress": (
        "a tight bodycon dress closely following the body's shape "
        "from the bust through the waist and hips, with no flared skirt"
    ),
    "Party Dress": "a fashionable cocktail or party dress",
    "Maxi Dress": "a long flowing dress reaching the ankles",
    "Midi Dress": "a dress with a hemline between the knees and ankles",
    "Mini Dress": "a short dress ending above the knees",
    "Gown": "a long formal evening gown",
    "Jumpsuit": "a one piece garment with a connected top and trousers",
    "Dress": "a one piece women's garment with a connected bodice and skirt",

    # TOPS

    "Shirt": "a collared shirt with a front button opening",
    "T-Shirt": "a casual jersey knit T-shirt",
    "Blouse": "a women's blouse, a separate upper body garment",
    "Top": "a separate women's upper body fashion garment",
    "Crop Top": "a short top ending above the waist",
    "Tank Top": "a sleeveless top with shoulder straps",

    # BOTTOMS

    "Jeans": (
        "a pair of blue denim jeans: sturdy cotton denim fabric, visible denim "
        "texture, classic five-pocket construction, metal rivets and jeans seams; "
        "may be skinny, straight, slim, bootcut or wide-leg denim jeans"
    ),
    "Trousers": (
        "tailored or casual trousers made from non-denim woven fabric, with a "
        "smooth finish and no characteristic blue denim texture or five-pocket design"
    ),
    "Palazzo Pants": (
        "very wide-leg flowing palazzo pants made from lightweight soft fabric, "
        "loose from the waist through the legs, usually without denim texture or jeans pockets"
    ),
    "Leggings": "tight stretch fabric pants fitted closely to the legs",
    "Shorts": "short pants ending above the knees",
    "Skirt": "a separate lower body garment hanging from the waist",
    "Joggers": "casual tapered trousers with elastic ankle cuffs",
    "Formal Pants": "tailored formal trousers for office or business wear",

    # OUTERWEAR

    "Hoodie": "a sweatshirt with an attached hood",
    "Sweater": "a knitted pullover sweater",
    "Cardigan": "an open front knitted cardigan",
    "Jacket": "a short outerwear jacket with sleeves",
    "Blazer": "a structured formal jacket with lapels",
    "Coat": "a long heavy outerwear coat",
    "Track Pants": "loose athletic sports trousers",

    # FOOTWEAR

    "Shoes": "a pair of conventional closed footwear",
    "Formal Shoes": "a pair of formal office or business shoes",
    "Sneakers": "athletic or casual lace up sports shoes",
    "Sandals": "open footwear with straps and exposed toes",
    "Heels": "women's footwear with elevated heels",
    "Boots": "ankle height or knee height footwear",
    "Slippers": "simple casual slip on footwear",
    "Loafers": "slip-on shoes with a low heel",

    # ACCESSORIES

    "Bag": "a bag carried by hand or over the shoulder",
    "Handbag": "a structured women's fashion handbag",
    "Scarf": "a fabric scarf worn around the neck",
    "Watch": "a wristwatch worn on the wrist",
    "Belt": "a belt worn around the waist",
    "Cap": "a head covering cap with a brim",
    "Socks": "fabric socks worn on the feet",
    "Dupatta": "a long Indian dupatta scarf",
    "Glasses": "fashion glasses or sunglasses",
    "Hat": "a fashion hat worn on the head",
    "Wallet": "a small accessory used to carry money and cards",
    "Jewellery": "fashion jewellery worn as an accessory",
    "Unknown": "an unidentifiable clothing or fashion accessory item"
}


# ==========================================================
# 4. CATEGORY GROUPS
# ==========================================================

CATEGORY_GROUPS = {
    "dress": [
        "Fit and Flare Dress", "A-Line Dress", "Skater Dress",
        "Sheath Dress", "Wrap Dress", "Shirt Dress",
        "Bodycon Dress", "Party Dress", "Maxi Dress",
        "Midi Dress", "Mini Dress", "Gown", "Jumpsuit",
        "Dress", "Saree", "Lehenga", "Salwar Suit",
        "Anarkali Dress", "Ethnic Wear"
    ],

    "top": [
        "Shirt", "T-Shirt", "Blouse", "Top",
        "Crop Top", "Tank Top", "Kurta", "Kurti"
    ],

    "bottom": [
        "Jeans", "Trousers", "Palazzo Pants",
        "Leggings", "Shorts", "Skirt", "Joggers",
        "Formal Pants", "Track Pants"
    ],

    "outerwear": [
        "Hoodie", "Sweater", "Cardigan",
        "Jacket", "Blazer", "Coat"
    ],

    "shoes": [
        "Shoes", "Formal Shoes", "Sneakers",
        "Sandals", "Heels", "Boots",
        "Slippers", "Loafers"
    ],

    "accessory": [
        "Bag", "Handbag", "Scarf", "Watch",
        "Belt", "Cap", "Socks", "Dupatta",
        "Glasses", "Hat", "Wallet", "Jewellery"
    ]
}


BROAD_DESCRIPTIONS = {
    "dress": "a single piece dress or one piece women's garment with a bodice and skirt",
    "top": "a separate upper body clothing garment such as a shirt or blouse",
    "bottom": (
        "a separate lower-body garment such as denim jeans, trousers, palazzo pants, "
        "leggings, a skirt or shorts; show the complete lower garment"
    ),
    "outerwear": "outer clothing such as a jacket coat sweater or hoodie",
    "shoes": "footwear such as shoes sandals boots or heels",
    "accessory": "a fashion accessory such as a bag watch belt scarf or jewellery"
}


# ==========================================================
# 5. CATEGORY CLASSIFICATION
# ==========================================================

def classify_candidates(image, model, categories):
    descriptions = {
        category: CATEGORY_DESCRIPTIONS[category]
        for category in categories
    }

    templates = [
        "A clear fashion product photograph of {}.",
        "A clothing catalog photograph showing {}.",
        "A photograph of a garment with the design of {}.",
        "A fashion item displayed on a plain background: {}."
    ]

    accumulated = {category: [] for category in categories}

    for template in templates:
        results = model(
            image,
            candidate_labels=list(descriptions.values()),
            hypothesis_template=template,
            multi_label=False
        )

        score_map = {
            result["label"]: float(result["score"])
            for result in results
        }

        for category, description in descriptions.items():
            accumulated[category].append(
                score_map.get(description, 0.0)
            )

    return {
        category: float(np.mean(scores))
        for category, scores in accumulated.items()
    }


def refine_bottom_category(image, model):
    """Use garment-construction details to distinguish denim jeans from palazzo pants."""
    candidates = {
        "Jeans": (
            "blue denim jeans with a visible denim waistband, belt loops, "
            "metal waist button, zipper fly, front pockets, rivets and stitched seams; "
            "the legs may be wide or flared"
        ),
        "Palazzo Pants": (
            "flowing palazzo trousers made from lightweight soft fabric, "
            "with a smooth waistband and no denim jeans pockets, rivets or denim seams"
        ),
        "Trousers": (
            "non-denim tailored trousers made from smooth woven fabric, "
            "without a blue denim texture or classic five-pocket jeans construction"
        ),
        "Leggings": "close-fitting stretch leggings with no structured waistband pockets",
        "Joggers": "casual athletic jogger pants with a drawstring waist and tapered ankles"
    }

    width, height = image.size
    crops = [image]
    # The upper garment area contains the most useful evidence: waistband,
    # button, fly, belt loops and front pockets.
    upper = image.crop((
        int(width * 0.12), int(height * 0.18),
        int(width * 0.88), int(height * 0.62)
    ))
    crops.append(upper)

    accumulated = {name: [] for name in candidates}
    templates = [
        "A close-up fashion catalog photograph of {}.",
        "A product photograph clearly showing the construction details of {}."
    ]

    for crop in crops:
        for template in templates:
            results = model(
                crop,
                candidate_labels=list(candidates.values()),
                hypothesis_template=template,
                multi_label=False
            )
            score_map = {
                result["label"]: float(result["score"])
                for result in results
            }
            for name, description in candidates.items():
                accumulated[name].append(score_map.get(description, 0.0))

    return {
        name: float(np.mean(scores))
        for name, scores in accumulated.items()
    }


def predict_category(image, model):
    """Classify the broad garment group, then the specific category.

    CLIP scores are relative ranking scores, not calibrated probabilities.
    """
    broad_groups = list(BROAD_DESCRIPTIONS.keys())
    templates = [
        "A fashion product photograph of {}.",
        "A clothing catalog photograph showing {}.",
        "A clear isolated photograph of {}."
    ]

    broad_scores = {group: [] for group in broad_groups}
    for template in templates:
        results = model(
            image,
            candidate_labels=list(BROAD_DESCRIPTIONS.values()),
            hypothesis_template=template,
            multi_label=False
        )
        result_map = {
            result["label"]: float(result["score"])
            for result in results
        }
        for group, description in BROAD_DESCRIPTIONS.items():
            broad_scores[group].append(result_map.get(description, 0.0))

    averaged_broad = {
        group: float(np.mean(scores))
        for group, scores in broad_scores.items()
    }
    selected_group = max(averaged_broad, key=averaged_broad.get)

    detailed_scores = classify_candidates(
        image, model, CATEGORY_GROUPS[selected_group]
    )

    # A second, construction-focused comparison is used only when the broad
    # classifier identifies the image as a bottom. It is especially useful
    # for wide-leg denim, which can resemble palazzo trousers by silhouette.
    if selected_group == "bottom":
        refined_scores = refine_bottom_category(image, model)
        jeans_score = refined_scores.get("Jeans", 0.0)
        palazzo_score = refined_scores.get("Palazzo Pants", 0.0)
        trousers_score = refined_scores.get("Trousers", 0.0)

        # Require the jeans description to win the focused comparison.
        # This is a model-based reranking, not a hard-coded image label.
        if jeans_score > max(palazzo_score, trousers_score):
            detailed_scores["Jeans"] = max(
                detailed_scores.get("Jeans", 0.0),
                jeans_score
            )
            detailed_scores["Palazzo Pants"] = min(
                detailed_scores.get("Palazzo Pants", 0.0),
                palazzo_score
            )
            detailed_scores["Trousers"] = min(
                detailed_scores.get("Trousers", 0.0),
                trousers_score
            )

    ranked = sorted(
        detailed_scores.items(), key=lambda item: item[1], reverse=True
    )
    if not ranked:
        return "Unknown", 0.0, [], 0.0, "Low"

    best_category, best_score = ranked[0]
    second_score = ranked[1][1] if len(ranked) > 1 else 0.0
    margin = max(0.0, best_score - second_score) * 100.0

    if best_score >= 0.50 and margin >= 20.0:
        confidence_level = "High"
    elif best_score >= 0.35 and margin >= 10.0:
        confidence_level = "Medium"
    else:
        confidence_level = "Low"

    alternatives = [
        {"category": category, "score": round(score * 100, 2)}
        for category, score in ranked[1:6]
    ]

    return (
        best_category,
        round(best_score * 100, 2),
        alternatives,
        round(margin, 2),
        confidence_level
    )


# ==========================================================
# 6. COLOUR PALETTE
# ==========================================================

def format_color_name(name):
    special_names = {
        "gray": "Grey",
        "darkgray": "Dark Grey",
        "dimgray": "Dim Grey",
        "lightgray": "Light Grey",
        "slategray": "Slate Grey",
        "lightslategray": "Light Slate Grey",
        "darkslategray": "Dark Slate Grey",
        "dimgrey": "Dim Grey",
        "darkgrey": "Dark Grey",
        "lightgrey": "Light Grey",
        "slategrey": "Slate Grey",
        "lightslategrey": "Light Slate Grey",
        "darkslategrey": "Dark Slate Grey",
        "rebeccapurple": "Rebecca Purple",
        "whitesmoke": "White Smoke",
        "floralwhite": "Floral White",
        "ghostwhite": "Ghost White",
        "mintcream": "Mint Cream",
        "aliceblue": "Alice Blue",
        "lavenderblush": "Lavender Blush",
        "mistyrose": "Misty Rose",
        "antiquewhite": "Antique White",
        "blanchedalmond": "Blanched Almond",
        "cornsilk": "Cornsilk",
        "lemonchiffon": "Lemon Chiffon",
        "lightgoldenrodyellow": "Light Goldenrod Yellow",
        "papayawhip": "Papaya Whip",
        "peachpuff": "Peach Puff",
        "navajowhite": "Navajo White",
        "palegoldenrod": "Pale Goldenrod",
        "lightpink": "Light Pink",
        "hotpink": "Hot Pink",
        "deeppink": "Deep Pink",
        "mediumvioletred": "Medium Violet Red",
        "darkmagenta": "Dark Magenta",
        "mediumorchid": "Medium Orchid",
        "darkorchid": "Dark Orchid",
        "blueviolet": "Blue Violet",
        "mediumslateblue": "Medium Slate Blue",
        "slateblue": "Slate Blue",
        "darkslateblue": "Dark Slate Blue",
        "royalblue": "Royal Blue",
        "steelblue": "Steel Blue",
        "lightskyblue": "Light Sky Blue",
        "deepskyblue": "Deep Sky Blue",
        "dodgerblue": "Dodger Blue",
        "cornflowerblue": "Cornflower Blue",
        "midnightblue": "Midnight Blue",
        "mediumblue": "Medium Blue",
        "darkblue": "Dark Blue",
        "lightblue": "Light Blue",
        "powderblue": "Powder Blue",
        "cadetblue": "Cadet Blue",
        "mediumaquamarine": "Medium Aquamarine",
        "darkseagreen": "Dark Sea Green",
        "lightseagreen": "Light Sea Green",
        "mediumseagreen": "Medium Sea Green",
        "seagreen": "Sea Green",
        "forestgreen": "Forest Green",
        "darkgreen": "Dark Green",
        "lightgreen": "Light Green",
        "palegreen": "Pale Green",
        "springgreen": "Spring Green",
        "lawngreen": "Lawn Green",
        "yellowgreen": "Yellow Green",
        "olivedrab": "Olive Drab",
        "darkolivegreen": "Dark Olive Green",
        "greenyellow": "Green Yellow",
        "goldenrod": "Goldenrod",
        "darkgoldenrod": "Dark Goldenrod",
        "lightyellow": "Light Yellow",
        "lightcoral": "Light Coral",
        "indianred": "Indian Red",
        "firebrick": "Firebrick",
        "crimson": "Crimson",
        "orangered": "Orange Red",
        "tomato": "Tomato",
        "darkorange": "Dark Orange",
        "lightsalmon": "Light Salmon",
        "darksalmon": "Dark Salmon",
        "salmon": "Salmon",
        "saddlebrown": "Saddle Brown",
        "sandybrown": "Sandy Brown",
        "chocolate": "Chocolate",
        "rosybrown": "Rosy Brown",
        "burlywood": "Burly Wood",
        "darkkhaki": "Dark Khaki",
        "palevioletred": "Pale Violet Red",
        "mediumturquoise": "Medium Turquoise",
        "darkturquoise": "Dark Turquoise",
        "lightcyan": "Light Cyan",
        "darkcyan": "Dark Cyan"
    }

    return special_names.get(name.lower(), name.title())


COLOR_NAMES = {
    format_color_name(name): ImageColor.getrgb(value)
    for name, value in ImageColor.colormap.items()
}

COLOR_NAMES.update({
    "Charcoal Grey": (65, 65, 65),
    "Light Grey": (200, 200, 200),
    "Dark Grey": (75, 75, 75),
    "Navy Blue": (20, 35, 90),
    "Royal Blue": (45, 65, 190),
    "Sky Blue": (100, 180, 230),
    "Mint Green": (155, 220, 190),
    "Olive Green": (105, 110, 45),
    "Dark Green": (20, 75, 40),
    "Baby Pink": (245, 195, 210),
    "Hot Pink": (230, 35, 130),
    "Dark Red": (110, 15, 25),
    "Maroon": (110, 20, 55),
    "Burgundy": (90, 15, 40),
    "Mustard Yellow": (190, 145, 30),
    "Dark Brown": (70, 40, 25),
    "Peach": (240, 175, 145),
    "Gold": (195, 155, 45),
    "Silver": (185, 185, 190),
    "Cream": (245, 240, 220),
    "Ivory": (255, 255, 240),
    "Lavender": (190, 170, 220),
    "Lilac": (200, 180, 220),
    "Teal": (0, 128, 128),
    "Turquoise": (64, 224, 208),
    "Indigo": (75, 0, 130),
    "Violet": (138, 43, 226)
})


# ==========================================================
# 7. IMPROVED COLOUR RECOGNITION
# ==========================================================

def rgb_to_lab(rgb):
    """
    Convert RGB values to CIE Lab.
    Lab distance is generally more perceptually useful
    than raw RGB distance.
    """

    rgb = np.asarray(rgb, dtype=np.float64) / 255.0

    mask = rgb > 0.04045

    rgb[mask] = ((rgb[mask] + 0.055) / 1.055) ** 2.4
    rgb[~mask] = rgb[~mask] / 12.92

    matrix = np.array([
        [0.4124564, 0.3575761, 0.1804375],
        [0.2126729, 0.7151522, 0.0721750],
        [0.0193339, 0.1191920, 0.9503041]
    ])

    xyz = np.dot(rgb, matrix.T)

    white = np.array([0.95047, 1.00000, 1.08883])
    xyz = xyz / white

    delta = 6 / 29

    def transform(value):
        return np.where(
            value > delta ** 3,
            np.cbrt(value),
            value / (3 * delta ** 2) + 4 / 29
        )

    xyz = transform(xyz)

    x, y, z = xyz

    return np.array([
        116 * y - 16,
        500 * (x - y),
        200 * (y - z)
    ])


COLOR_LAB = {
    name: rgb_to_lab(rgb)
    for name, rgb in COLOR_NAMES.items()
}


def color_distance(color1, color2):
    return float(
        np.linalg.norm(
            np.asarray(color1, dtype=float)
            - np.asarray(color2, dtype=float)
        )
    )


def predict_color(image, model=None, category=None):
    """Estimate the main garment colour from a centre-weighted image crop.

    Bright pixels are deliberately retained: filtering every pixel with a
    value above 245 was discarding pure-white fabric. Neutral colours are
    handled separately from saturated colours to reduce white/brown/grey
    confusion. Confidence is a heuristic, not a calibrated probability.
    """
    image = ImageOps.exif_transpose(image).convert("RGB")
    width, height = image.size

    # Central crop reduces (but cannot completely remove) background pixels.
    left, top = int(width * 0.18), int(height * 0.12)
    right, bottom = int(width * 0.82), int(height * 0.88)
    crop = image.crop((left, top, right, bottom)) if right > left and bottom > top else image

    # For lower-body items, sample the central leg area rather than the full
    # product photo, which may contain a large grey studio background.
    if category and category.strip().lower() in {
        "jeans", "palazzo pants", "trousers", "formal pants", "joggers"
    }:
        bottom_crop = image.crop((
            int(width * 0.20), int(height * 0.28),
            int(width * 0.80), int(height * 0.96)
        ))
        bottom_crop.thumbnail((450, 450))
        bottom_hsv = np.asarray(
            bottom_crop.convert("HSV"), dtype=np.uint8
        ).reshape(-1, 3)
        bottom_hue = bottom_hsv[:, 0]
        bottom_sat = bottom_hsv[:, 1]
        bottom_val = bottom_hsv[:, 2]
        blue_mask = (
            (bottom_hue >= 135) & (bottom_hue <= 190)
            & (bottom_sat >= 45) & (bottom_val >= 25)
        )
        blue_ratio = float(np.count_nonzero(blue_mask)) / max(1, len(bottom_hsv))
        if blue_ratio >= 0.12:
            median_blue_value = float(np.median(bottom_val[blue_mask]))
            blue_name = "Navy Blue" if median_blue_value < 105 else "Blue"
            return blue_name, round(min(92.0, 76.0 + blue_ratio * 40.0), 2)

    crop.thumbnail((450, 450))

    rgb = np.asarray(crop, dtype=np.uint8).reshape(-1, 3)
    hsv = np.asarray(crop.convert("HSV"), dtype=np.uint8).reshape(-1, 3)
    h, saturation, value = hsv[:, 0], hsv[:, 1], hsv[:, 2]

    if len(rgb) == 0:
        return "Unknown", 0.0

    # Ignore only near-black sensor noise; do NOT discard bright whites.
    usable_mask = value > 12
    if np.count_nonzero(usable_mask) < 20:
        usable_mask = np.ones(len(rgb), dtype=bool)

    pixels = rgb[usable_mask].astype(np.float32)
    sat = saturation[usable_mask].astype(np.float32)
    val = value[usable_mask].astype(np.float32)

    # Separate neutral fabric from vivid colours. White fabric commonly has
    # high brightness and low saturation, so it must remain eligible.
    neutral_mask = (sat <= 58) & (val >= 45)
    neutral_pixels = pixels[neutral_mask]

    if len(neutral_pixels) >= max(25, int(len(pixels) * 0.08)):
        # Percentile trimming limits a few bright background pixels while
        # retaining genuine white fabric distributed across the garment.
        neutral_hsv = np.asarray(
            Image.fromarray(np.clip(neutral_pixels, 0, 255).astype(np.uint8).reshape(-1, 1, 3)).convert("HSV")
        ).reshape(-1, 3)
        neutral_v = neutral_hsv[:, 2].astype(float)
        neutral_s = neutral_hsv[:, 1].astype(float)
        median_rgb = np.median(neutral_pixels, axis=0)
        median_v = float(np.median(neutral_v))
        median_s = float(np.median(neutral_s))
        r, g, b = median_rgb
        warmth = float(r - b)

        # Neutral decision bands are intentionally conservative.
        if median_v >= 205 and median_s <= 42:
            if warmth >= 13 and (r + g + b) / 3 < 248:
                name = "Ivory" if median_v >= 225 else "Cream"
            else:
                name = "White"
            spread = float(np.percentile(neutral_v, 75) - np.percentile(neutral_v, 25))
            confidence = max(55.0, min(92.0, 88.0 - spread * 0.35))
            return name, round(confidence, 2)

        if median_v >= 155 and median_s <= 55:
            name = "Light Grey" if abs(warmth) < 10 else ("Cream" if warmth > 12 else "Light Grey")
            return name, 72.0

        if median_v <= 75 and median_s <= 55:
            return "Black" if median_v <= 42 else "Dark Grey", 78.0

        if median_s <= 55 and median_v < 155:
            if warmth > 15:
                return "Dark Brown", 68.0
            return "Grey", 68.0

    # For chromatic garments, quantize the most frequent colours and compare
    # in CIE Lab. Low-saturation pixels are excluded only in this branch.
    chromatic = pixels[(sat > 35) & (val > 25)]
    if len(chromatic) < 20:
        chromatic = pixels

    quantized = (np.clip(chromatic, 0, 255).astype(np.uint8) // 8) * 8 + 4
    counts = Counter(map(tuple, quantized))
    dominant = counts.most_common(30)

    best_name = "Unknown"
    best_distance = float("inf")
    best_frequency = 0.0
    for rgb_value, count in dominant:
        frequency = count / max(1, len(chromatic))
        pixel_lab = rgb_to_lab(rgb_value)
        for name, reference_lab in COLOR_LAB.items():
            # Neutral references are handled above to avoid their huge
            # number of near-duplicate CSS names dominating the search.
            if name.lower() in {"white", "whitesmoke", "ivory", "cream", "black", "grey", "gray", "dark grey", "light grey", "dim grey", "darkgray", "lightgray"}:
                continue
            distance = color_distance(pixel_lab, reference_lab)
            adjusted = distance / (1.0 + frequency * 0.5)
            if adjusted < best_distance:
                best_distance, best_name, best_frequency = adjusted, name, frequency

    if best_name == "Unknown":
        return "Unknown", 0.0

    confidence = max(0.0, min(90.0, 100.0 - best_distance * 1.5))
    confidence *= min(1.0, 0.65 + best_frequency)
    return best_name, round(confidence, 2)


# ==========================================================
# 8. REQUEST MODELS
# ==========================================================

class ClothingCreate(BaseModel):
    category: str
    color: str
    secondary_color: Optional[str] = "Unknown"
    fabric: Optional[str] = "Unknown"
    pattern: Optional[str] = "Unknown"
    occasion: Optional[str] = "Unknown"
    sleeve: Optional[str] = "Unknown"
    neckline: Optional[str] = "Unknown"
    confidence: Optional[float] = None
    image_path: Optional[str] = None


class ClothingUpdate(BaseModel):
    category: Optional[str] = None
    color: Optional[str] = None
    secondary_color: Optional[str] = None
    fabric: Optional[str] = None
    pattern: Optional[str] = None
    occasion: Optional[str] = None
    sleeve: Optional[str] = None
    neckline: Optional[str] = None
    confidence: Optional[float] = None
    image_path: Optional[str] = None


# ==========================================================
# 9. IMAGE HANDLING
# ==========================================================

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


# ==========================================================
# 10. ITEM SERIALIZATION
# ==========================================================

def serialize_item(item):
    return {
        "id": item.id,
        "category": item.category,
        "color": item.color,
        "secondary_color": getattr(item, "secondary_color", "Unknown") or "Unknown",
        "fabric": item.fabric,
        "pattern": item.pattern,
        "occasion": getattr(item, "occasion", "Unknown") or "Unknown",
        "sleeve": getattr(item, "sleeve", "Unknown") or "Unknown",
        "neckline": getattr(item, "neckline", "Unknown") or "Unknown",
        "confidence": item.confidence,
        "image_path": item.image_path
    }


# ==========================================================
# 11. ROOT AND HEALTH
# ==========================================================

@app.get("/")
def home():
    return {
        "status": "success",
        "message": "OTD Digital Closet API is running",
        "version": "5.4"
    }


@app.get("/health")
def health():
    return {
        "status": "success",
        "database": "connected",
        "database_file": str(BASE_DIR / "digital_closet.db"),
        "ai_model": (
            "loaded" if classifier is not None
            else "unavailable" if model_error
            else "not loaded yet"
        ),
        "model_name": MODEL_NAME,
        "model_error": model_error
    }


# ==========================================================
# 12. AI IMAGE ANALYSIS
# ==========================================================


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

        # Primary AI: Kundana FashionCLIP
        try:
            async with httpx.AsyncClient(timeout=180.0) as client:

                response = await client.post(
                    "http://127.0.0.1:8001/predict",
                    files={
                        "file": (
                            file.filename or "clothing.jpg",
                            contents,
                            file.content_type
                        )
                    }
                )

                response.raise_for_status()
                result = response.json()

            if result.get("status") != "success":
                raise ValueError("FashionCLIP recognition failed.")

            data = result["data"]

            category = data["category"]
            color = data["color"]

            confidence_scores = data.get(
                "confidenceScores", {}
            )

            confidence = float(
                confidence_scores.get("category", 0)
            )

            confidence_level = (
                "High" if confidence >= 80
                else "Medium" if confidence >= 60
                else "Low"
            )

            return {
                "status": "success",
                "analysis": {
                    "category": category,
                    "color": color,
                    "confidence": confidence,
                    "color_confidence": None,
                    "confidence_type": (
                        "FashionCLIP match score; "
                        "not a calibrated probability"
                    ),
                    "confidence_level": confidence_level,
                    "confidence_margin": None,
                    "needs_confirmation": True,
                    "alternatives": [],

                    # Additional FashionCLIP information
                    "secondary_color": data.get(
                        "secondaryColor"
                    ),
                    "attributes": data.get(
                        "attributes", {}
                    ),
                    "confidence_scores": confidence_scores,
                    "material_matches": data.get(
                        "materialMatches", []
                    ),
                    "color_rgb": data.get("colorRGB"),
                    "recognition_source": "Kundana FashionCLIP"
                }
            }

        except Exception as ai_error:

            print(
                "FashionCLIP unavailable. "
                "Using existing CLIP fallback:",
                ai_error
            )

            # Fallback: existing OTD CLIP model
            image = prepare_image(contents)
            model = load_classifier()

            (
                category,
                confidence,
                alternatives,
                confidence_margin,
                confidence_level
            ) = predict_category(image, model)

            color, color_confidence = predict_color(
                image,
                category=category
            )

            return {
                "status": "success",
                "analysis": {
                    "category": category,
                    "color": color,
                    "confidence": confidence,
                    "color_confidence": color_confidence,
                    "confidence_type": (
                        "CLIP relative ranking score; "
                        "not a calibrated probability"
                    ),
                    "confidence_level": confidence_level,
                    "confidence_margin": confidence_margin,
                    "needs_confirmation": (
                        confidence_level == "Low"
                    ),
                    "alternatives": alternatives,
                    "recognition_source": "Existing OTD CLIP"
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


# ==========================================================
# 13. DIGITAL CLOSET - GET ITEMS
# ==========================================================

@app.get("/clothing-items")
def get_clothing_items(db: Session = Depends(get_db)):
    items = (
        db.query(models.ClothingItem)
        .order_by(models.ClothingItem.id.desc())
        .all()
    )

    return [serialize_item(item) for item in items]


# ==========================================================
# 14. DIGITAL CLOSET - ADD ITEM
# ==========================================================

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
        secondary_color=clothing.secondary_color or "Unknown",
        fabric=clothing.fabric or "Unknown",
        pattern=clothing.pattern or "Unknown",
        occasion=clothing.occasion or "Unknown",
        sleeve=clothing.sleeve or "Unknown",
        neckline=clothing.neckline or "Unknown",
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


# ==========================================================
# 15. DIGITAL CLOSET - UPDATE ITEM
# ==========================================================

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
        if (
            field == "image_path"
            and value
            and value.startswith("data:")
        ):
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


# ==========================================================
# 16. DIGITAL CLOSET - DELETE ITEM
# ==========================================================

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


# ==========================================================
# 17. TEXT NORMALIZATION
# ==========================================================

def normalize_text(value):
    value = (value or "").lower().strip()
    value = value.replace("_", " ").replace("-", " ")
    return " ".join(value.split())


# ==========================================================
# 18. OUTFIT CATEGORY GROUPS
# ==========================================================

DRESS_CATEGORIES = {
    "dress", "gown", "saree", "lehenga",
    "salwar suit", "anarkali dress", "ethnic wear",
    "traditional wear", "jumpsuit", "bodycon dress",
    "party dress", "maxi dress", "mini dress",
    "midi dress", "fit and flare dress", "a line dress",
    "skater dress", "sheath dress", "wrap dress",
    "shirt dress"
}

TOP_CATEGORIES = {
    "shirt", "t-shirt", "top", "blouse", "kurti",
    "kurta", "sweater", "hoodie", "jacket",
    "blazer", "coat", "cardigan", "crop top",
    "tank top"
}

BOTTOM_CATEGORIES = {
    "jeans", "trousers", "pants", "shorts",
    "leggings", "jeggings", "skirt", "palazzo pants",
    "track pants", "joggers", "formal pants"
}

SHOE_CATEGORIES = {
    "shoes", "shoe", "footwear", "formal shoes",
    "formal footwear", "sandals", "heels", "sneakers",
    "boots", "slippers", "loafers", "flats",
    "flip flops"
}

ACCESSORY_CATEGORIES = {
    "bag", "bags", "handbag", "wallet", "watch",
    "watches", "belt", "scarf", "cap", "socks",
    "sunglasses", "glasses", "hat", "dupatta",
    "jewellery", "jewelry", "earrings", "necklace",
    "bracelet", "ring"
}

CATEGORY_ALIASES = {
    "maxi": "maxi dress",
    "mini": "mini dress",
    "midi": "midi dress",
    "bodycon": "bodycon dress",
    "fit and flare": "fit and flare dress",
    "fit flare dress": "fit and flare dress",
    "a line": "a line dress",
    "skater": "skater dress",
    "sheath": "sheath dress",
    "wrap": "wrap dress",
    "gown dress": "gown",
    "traditional outfit": "traditional wear",
    "formal shirt": "shirt",
    "casual shirt": "shirt",
    "t shirt": "t-shirt",
    "tee": "t-shirt",
    "jogger": "joggers",
    "formal trouser": "trousers",
    "formal trousers": "trousers",
    "trouser": "trousers",
    "pant": "pants",
    "jean": "jeans",
    "trackpant": "track pants",
    "trackpants": "track pants",
    "formal shoe": "formal shoes",
    "formal footwear": "formal shoes",
    "sneaker": "sneakers",
    "heel": "heels",
    "boot": "boots",
    "sandal": "sandals",
    "flip flop": "flip flops",
    "spectacles": "glasses",
    "eyeglasses": "glasses",
    "hand bag": "handbag",
    "purse": "handbag",
    "wrist watch": "watch",
    "sun glasses": "sunglasses"
}


def normalize_category(category):
    category = normalize_text(category)
    return CATEGORY_ALIASES.get(category, category)


def get_item_group(category):
    category = normalize_category(category)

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


# ==========================================================
# 19. OCCASION PREFERENCES
# ==========================================================

OCCASION_PREFERENCES = {
    "party": {
        "bodycon dress", "party dress", "gown",
        "mini dress", "midi dress", "maxi dress",
        "fit and flare dress", "a line dress",
        "skater dress", "wrap dress", "jumpsuit",
        "dress", "crop top", "top", "blouse",
        "skirt", "heels", "handbag"
    },

    "birthday": {
        "bodycon dress", "party dress", "gown",
        "mini dress", "midi dress",
        "fit and flare dress", "a line dress",
        "skater dress", "jumpsuit", "dress",
        "crop top", "top", "skirt", "heels",
        "handbag"
    },

    "date night": {
        "bodycon dress", "party dress", "midi dress",
        "mini dress", "fit and flare dress",
        "wrap dress", "gown", "jumpsuit",
        "dress", "top", "blouse", "skirt",
        "heels", "handbag"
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
        "salwar suit", "anarkali dress", "dupatta"
    },

    "office": {
        "shirt", "trousers", "blazer", "kurti",
        "kurta", "skirt", "blouse", "heels",
        "shoes", "formal shoes"
    },

    "formal meeting": {
        "shirt", "trousers", "blazer", "skirt",
        "blouse", "shoes", "heels", "formal shoes"
    },

    "college": {
        "t-shirt", "top", "jeans", "kurti",
        "kurta", "leggings", "sneakers", "sandals"
    },

    "casual": {
        "t-shirt", "top", "jeans", "shorts",
        "skirt", "dress", "fit and flare dress",
        "a line dress", "sneakers", "sandals"
    },

    "shopping": {
        "top", "t-shirt", "jeans", "dress",
        "a line dress", "skirt", "sneakers", "sandals"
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
        "fit and flare dress", "a line dress",
        "gown", "jumpsuit", "top", "skirt",
        "heels", "handbag"
    },

    "sports": {
        "t-shirt", "track pants", "shorts",
        "leggings", "sneakers", "hoodie"
    }
}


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
        "work meeting": "formal meeting",
        "job interview": "formal meeting",
        "college event": "college",
        "college day": "college",
        "casual outing": "casual",
        "shopping mall": "shopping",
        "beach": "beach vacation"
    }

    return aliases.get(occasion, occasion)


def occasion_score(item, occasion):
    category = normalize_category(item.category)
    occasion = normalize_occasion(occasion)
    preferred = OCCASION_PREFERENCES.get(occasion)

    if preferred is None:
        return 10

    if category in preferred:
        return 30

    group = get_item_group(category)

    if group == "shoes":
        return 12
    if group == "accessory":
        return 5

    return 0


# ==========================================================
# 20. DESTINATION RULES
# ==========================================================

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
        "avoid": {"slippers", "nightwear"}
    },

    "gym": {
        "preferred": {
            "t-shirt", "track pants", "shorts",
            "leggings", "sneakers"
        },
        "avoid": {"saree", "lehenga", "gown", "heels"}
    },

    "restaurant": {
        "preferred": {
            "dress", "bodycon dress", "midi dress",
            "fit and flare dress", "a line dress",
            "shirt", "top", "jeans", "trousers",
            "heels", "handbag"
        },
        "avoid": {"nightwear", "slippers"}
    },

    "wedding venue": {
        "preferred": {
            "saree", "lehenga", "salwar suit",
            "anarkali dress", "gown", "kurta",
            "dupatta", "heels"
        },
        "avoid": {"slippers"}
    },

    "college": {
        "preferred": {
            "t-shirt", "top", "jeans", "kurti",
            "kurta", "sneakers", "sandals"
        },
        "avoid": {"gown"}
    }
}


def destination_score(item, destination):
    destination = normalize_text(destination)
    category = normalize_category(item.category)

    for place, rules in DESTINATION_PREFERENCES.items():
        if place in destination:
            if category in rules["avoid"]:
                return -15
            if category in rules["preferred"]:
                return 20
            return 5

    return 10


# ==========================================================
# 21. WEATHER RULES
# ==========================================================

WEATHER_PREFERENCES = {
    "hot": {
        "preferred": {
            "t-shirt", "top", "shorts",
            "dress", "skirt", "sandals"
        },
        "avoid": {
            "coat", "sweater", "hoodie",
            "boots", "cardigan"
        }
    },

    "sunny": {
        "preferred": {
            "t-shirt", "top", "shorts",
            "dress", "skirt", "sandals", "cap"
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
        "avoid": {"slippers", "heels"}
    },

    "cold": {
        "preferred": {
            "sweater", "hoodie", "jacket", "coat",
            "jeans", "trousers", "boots", "scarf",
            "cardigan"
        },
        "avoid": {"shorts", "slippers", "sandals"}
    },

    "windy": {
        "preferred": {
            "jacket", "coat", "hoodie", "sweater",
            "jeans", "trousers"
        },
        "avoid": {"shorts", "slippers"}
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
    category = normalize_category(item.category)
    weather = normalize_weather(weather, temperature)

    if temperature is not None:
        if temperature <= 10:
            cold_avoid = {
                "shorts", "sandals", "slippers",
                "flip flops", "tank top", "crop top"
            }

            cold_preferred = {
                "coat", "sweater", "hoodie", "jacket",
                "cardigan", "boots", "scarf",
                "trousers", "jeans"
            }

            if category in cold_avoid:
                return -25
            if category in cold_preferred:
                return 25

        elif temperature >= 30:
            hot_avoid = {
                "coat", "sweater", "hoodie",
                "boots", "cardigan"
            }

            hot_preferred = {
                "t-shirt", "top", "shorts",
                "dress", "skirt", "sandals"
            }

            if category in hot_avoid:
                return -20
            if category in hot_preferred:
                return 22

    rules = WEATHER_PREFERENCES.get(weather)

    if not rules:
        return 10
    if category in rules["avoid"]:
        return -15
    if category in rules["preferred"]:
        return 20

    return 8


# ==========================================================
# 22. MOOD AND STYLE
# ==========================================================

MOOD_PREFERENCES = {
    "confident": {
        "categories": {
            "blazer", "shirt", "trousers", "jeans",
            "dress", "heels", "jacket"
        },
        "colors": {
            "black", "red", "maroon", "royal blue",
            "navy blue", "white"
        }
    },

    "elegant": {
        "categories": {
            "dress", "gown", "saree", "lehenga",
            "blouse", "blazer", "skirt", "heels",
            "fit and flare dress", "a line dress"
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
            "white", "grey", "beige", "cream",
            "baby pink", "sky blue"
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
    },

    "attractive": {
        "categories": {
            "bodycon dress", "party dress", "midi dress",
            "maxi dress", "dress", "blouse", "top",
            "skirt", "heels", "gown",
            "fit and flare dress", "a line dress"
        },
        "colors": {
            "black", "red", "maroon", "hot pink",
            "purple", "burgundy", "navy blue", "white"
        }
    }
}


STYLE_PREFERENCES = {
    "western": {
        "categories": {
            "shirt", "t-shirt", "top", "blouse",
            "dress", "gown", "jeans", "trousers",
            "shorts", "skirt", "blazer", "jacket",
            "sweater", "hoodie", "sneakers", "heels",
            "fit and flare dress", "a line dress",
            "bodycon dress"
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
        "cute": "romantic",
        "stylish": "attractive",
        "glamorous": "attractive"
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

    category = normalize_category(item.category)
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

    category = normalize_category(item.category)

    return 20 if category in rules["categories"] else 5


# ==========================================================
# 23. COLOUR MATCHING
# ==========================================================

NEUTRAL_COLORS = {
    "black", "white", "grey", "gray",
    "charcoal grey", "light grey", "dark grey",
    "silver", "white smoke", "beige", "cream",
    "ivory", "linen", "brown", "dark brown",
    "tan", "navy blue"
}


COLOR_FAMILIES = {
    "blue": {
        "blue", "navy blue", "sky blue", "royal blue",
        "light blue", "dark blue", "steel blue",
        "dodger blue", "powder blue", "cornflower blue",
        "midnight blue"
    },

    "green": {
        "green", "olive green", "dark green", "mint green",
        "forest green", "light green", "pale green",
        "sea green", "teal", "olive"
    },

    "pink": {
        "pink", "baby pink", "hot pink",
        "deep pink", "light pink"
    },

    "red": {
        "red", "dark red", "maroon", "crimson",
        "firebrick", "indian red", "burgundy"
    },

    "yellow": {
        "yellow", "mustard yellow", "gold",
        "goldenrod", "khaki"
    },

    "purple": {
        "purple", "lavender", "violet", "plum",
        "orchid", "indigo", "lilac"
    },

    "brown": {
        "brown", "dark brown", "beige", "cream",
        "peach", "sienna", "chocolate",
        "saddle brown", "peru", "tan", "burly wood"
    },

    "grey": {
        "grey", "gray", "charcoal grey",
        "light grey", "dark grey", "silver", "slate grey"
    },

    "orange": {
        "orange", "dark orange", "coral",
        "tomato", "salmon", "orange red"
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


# ==========================================================
# 24. ITEM SUITABILITY
# ==========================================================

def item_is_suitable(item, occasion, temperature=None):
    category = normalize_category(item.category)
    occasion = normalize_occasion(occasion)

    casual_categories = {
        "t-shirt", "jeans", "shorts", "joggers",
        "track pants", "hoodie", "slippers",
        "sneakers", "tank top", "crop top"
    }

    if occasion in {"wedding", "reception", "family function"}:
        if category in casual_categories:
            return False

    elif occasion in {"formal meeting", "office"}:
        if category in {
            "shorts", "joggers", "track pants",
            "hoodie", "slippers", "crop top", "tank top"
        }:
            return False

    if temperature is not None and temperature <= 10:
        if category in {
            "shorts", "sandals", "slippers",
            "flip flops", "tank top", "crop top"
        }:
            return False

    return True


# ==========================================================
# 25. OUTFIT SCORING
# ==========================================================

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
            function(item)
            * weights[get_item_group(item.category)]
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
        lambda item: weather_score(
            item, weather, temperature
        )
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
        return max(
            0,
            min(100, ((value + 15) / 45) * 100)
        )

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

    if (
        "dress" not in groups
        and not ("top" in groups and "bottom" in groups)
    ):
        final -= 20

    return round(max(0, min(100, final)))


# ==========================================================
# 26. OUTFIT GENERATION
# ==========================================================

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

    # ONE-PIECE OUTFITS

    for dress in dresses:
        for shoe in shoe_options:
            outfit = [dress]

            if shoe:
                outfit.append(shoe)

            key = tuple(sorted(item.id for item in outfit))

            if key not in seen:
                seen.add(key)
                combinations.append(outfit)

    # TWO-PIECE OUTFITS

    for top, bottom in itertools.product(tops, bottoms):
        for shoe in shoe_options:
            outfit = [top, bottom]

            if shoe:
                outfit.append(shoe)

            key = tuple(sorted(item.id for item in outfit))

            if key not in seen:
                seen.add(key)
                combinations.append(outfit)

    # OPTIONAL ACCESSORIES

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

    # FINAL DEDUPLICATION

    unique_combinations = []
    seen_complete = set()

    for outfit in combinations:
        key = tuple(sorted(item.id for item in outfit))

        if key not in seen_complete:
            seen_complete.add(key)
            unique_combinations.append(outfit)

    return unique_combinations


# ==========================================================
# 27. DIVERSE OUTFIT SELECTION
# ==========================================================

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

        if (
            accessory_ids
            and accessory_ids.issubset(used_accessories)
        ):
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

            if candidate_main_ids and chosen_main_ids:
                overlap = len(
                    candidate_main_ids & chosen_main_ids
                )

                smaller = min(
                    len(candidate_main_ids),
                    len(chosen_main_ids)
                )

                if smaller and overlap / smaller >= 0.8:
                    too_similar = True
                    break

        if too_similar:
            continue

        selected.append(candidate)
        used_accessories.update(accessory_ids)

    return selected


# ==========================================================
# 28. OUTFIT RECOMMENDATION API
# ==========================================================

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

    if (
        temperature is not None
        and not -50 <= temperature <= 70
    ):
        raise HTTPException(
            status_code=400,
            detail="Temperature must be between -50 and 70 Celsius."
        )

    allowed_moods = {
        "general", "confident", "elegant", "casual",
        "relaxed", "bold", "romantic", "minimal",
        "attractive"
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
        if not item_is_suitable(
            item,
            occasion,
            temperature
        ):
            continue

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
        group.sort(
            key=preference_sort,
            reverse=True
        )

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

    # ROTATE RESULTS FOR GENERATE ANOTHER OUTFIT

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
        "total_outfits": len(response_outfits),
        "available_combinations": len(ranked),
        "outfit": (
            response_outfits[0]["items"]
            if response_outfits else []
        ),
        "outfits": response_outfits
    }