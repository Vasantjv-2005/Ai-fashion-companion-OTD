import {
    CLOTHING_CATEGORIES,
    CLOTHING_COLORS,
    CLOTHING_FABRICS,
    CLOTHING_OCCASIONS,
    CLOTHING_PATTERNS,
} from "../wardrobe/wardrobe.types";

import type {
    ClothingCategory,
    ClothingColor,
    ClothingFabric,
    ClothingOccasion,
    ClothingPattern,
    ClothingImageReference,
    ClothingItemInference,
    ClothingSeason,
    ClothingStyle,
    SleeveLength,
} from "../wardrobe/wardrobe.types";

import type {
    FashionCLIPData,
    FashionCLIPResponse,
} from "../../integrations/ai/ai.types";

function normalize(value: string): string {
    return value.trim().toLowerCase().replace(/[\s-]+/g, "_");
}

function findEnumValue<T extends string>(
    values: readonly T[],
    value: string | null | undefined,
): T | null {
    if (!value || normalize(value) === "unknown") {
        return null;
    }

    const normalized = normalize(value);
    return values.find((item) => item === normalized) ?? null;
}

const CATEGORY_ALIASES: Record<string, ClothingCategory> = {
    shirt: "tops",
    tshirt: "tops",
    t_shirt: "tops",
    top: "tops",
    blouse: "tops",
    trousers: "bottoms",
    jeans: "bottoms",
    shorts: "bottoms",
    skirt: "bottoms",
    dress: "dresses",
    jacket: "outerwear",
    coat: "outerwear",
    sweater: "outerwear",
    hoodie: "outerwear",
    suit: "outerwear",
    shoes: "shoes",
    accessory: "accessories",
    accessories: "accessories",
};

export function mapClothingCategory(
    value: string,
): ClothingCategory | null {
    const normalized = normalize(value);
    const mapped = CATEGORY_ALIASES[normalized] ?? normalized;

    return CLOTHING_CATEGORIES.find((category) => category === mapped) ?? null;
}

export function mapClothingColor(
    value: string | null | undefined,
): ClothingColor | null {
    const normalized = normalize(value ?? "");
    const aliases: Record<string, ClothingColor> = {
        grey: "gray",
        lightgray: "gray",
        light_grey: "gray",
        multicolored: "multicolor",
    };

    return findEnumValue(CLOTHING_COLORS, aliases[normalized] ?? normalized);
}

export function mapClothingFabric(
    value: string | null | undefined,
): ClothingFabric | null {
    const normalized = normalize(value ?? "");
    const aliases: Record<string, ClothingFabric> = {
        synthetic: "synthetic_blend",
        "synthetic blend": "synthetic_blend",
        "natural blend": "natural_blend",
    };

    return findEnumValue(CLOTHING_FABRICS, aliases[normalized] ?? normalized);
}

export function mapClothingPattern(
    value: string | null | undefined,
): ClothingPattern | null {
    const normalized = normalize(value ?? "")
        .replace(/_patterned$/, "")
        .replace(/_pattern$/, "");

    const aliases: Record<string, ClothingPattern> = {
        plain: "solid",
        polka: "polka_dot",
        animal: "animal_print",
        color_block: "colorblock",
    };

    return findEnumValue(CLOTHING_PATTERNS, aliases[normalized] ?? normalized);
}

export function mapClothingOccasion(
    value: string | null | undefined,
): ClothingOccasion | null {
    const normalized = normalize(value ?? "");

    const aliases: Record<string, ClothingOccasion> = {
        casual: "everyday",
        party_wear: "party",
        business_casual: "business",
        traditional: "formal",
    };

    return findEnumValue(CLOTHING_OCCASIONS, aliases[normalized] ?? normalized);
}

export function mapSleeveLength(value: string | null | undefined): SleeveLength {
    const normalized = normalize(value ?? "");

    if (normalized.includes("sleeveless")) return "sleeveless";
    if (normalized.includes("three_quarter")) return "three-quarter";
    if (normalized.includes("short")) return "short";
    if (normalized.includes("full") || normalized.includes("long")) return "full";
    if (normalized.includes("not_applicable")) return "not-applicable";

    return "unknown";
}

function normalizeConfidence(score: number): number {
    const normalized = score > 1 ? score / 100 : score;
    return Math.max(0, Math.min(1, normalized));
}

export function mapFashionCLIPResponse(
    response: FashionCLIPResponse,
    image: ClothingImageReference | null = null,
): ClothingItemInference {
    const prediction: FashionCLIPData = response.data;
    const category = mapClothingCategory(prediction.category);

    if (!category) {
        throw new Error(`Unsupported clothing category: ${prediction.category}`);
    }

    const material =
        prediction.attributes.material ??
        prediction.materialMatches[0]?.material ??
        null;

    return {
        name: prediction.category.trim(),
        category,
        color: mapClothingColor(prediction.color),
        secondaryColor: mapClothingColor(prediction.secondaryColor),
        attributes: {
            // FashionCLIP's verified response does not provide style or season.
            // The user selects these required fields when creating the closet item.
            style: null as ClothingStyle | null,
            sleeveLength: mapSleeveLength(prediction.attributes.sleeve),
            fabric: mapClothingFabric(material),
            pattern: mapClothingPattern(prediction.attributes.pattern),
            season: null as ClothingSeason | null,
            occasion: mapClothingOccasion(prediction.attributes.occasion),
            brand: null,
        },
        confidence: normalizeConfidence(
            prediction.confidenceScores.category,
        ),
        rawPrediction: prediction,
        modelVersion: null,
        requestId: null,
        image,
    };
}