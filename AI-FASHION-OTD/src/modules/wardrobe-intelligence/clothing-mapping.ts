import {
    CLOTHING_CATEGORIES,
    CLOTHING_COLORS,
    CLOTHING_FABRICS,
    CLOTHING_PATTERNS,
    CLOTHING_STYLES,
    CLOTHING_SEASONS,
    CLOTHING_OCCASIONS,
} from "../../models/WardrobeItem";

import type {
    ClothingCategory,
    ClothingColor,
    ClothingFabric,
    ClothingPattern,
    ClothingStyle,
    ClothingSeason,
    ClothingOccasion,
    ClothingItemInference,
    ClothingImageReference,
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

function mapPattern(value: string | null | undefined): ClothingPattern | null {
    if (!value) {
        return null;
    }

    const normalized = normalize(value);
    const aliases: Record<string, ClothingPattern> = {
        plain: "solid",
    };

    return findEnumValue(
        CLOTHING_PATTERNS,
        aliases[normalized] ?? normalized,
    );
}

function mapOccasion(value: string | null | undefined): ClothingOccasion | null {
    if (!value) {
        return null;
    }

    const normalized = normalize(value);
    const aliases: Record<string, ClothingOccasion> = {
        casual: "everyday",
        party_wear: "party",
        business_casual: "business",
    };

    return findEnumValue(
        CLOTHING_OCCASIONS,
        aliases[normalized] ?? normalized,
    );
}

function mapSleeveLength(value: string | null | undefined) {
    if (!value) {
        return "unknown" as const;
    }

    const normalized = normalize(value);

    if (normalized.includes("sleeveless")) return "sleeveless" as const;
    if (normalized.includes("three_quarter")) return "three-quarter" as const;
    if (normalized.includes("short")) return "short" as const;
    if (normalized.includes("full") || normalized.includes("long")) return "full" as const;
    if (normalized.includes("not_applicable")) return "not-applicable" as const;

    return "unknown" as const;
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

    const category = findEnumValue(
        CLOTHING_CATEGORIES,
        prediction.category,
    );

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
        color: findEnumValue(CLOTHING_COLORS, prediction.color),
        secondaryColor: findEnumValue(
            CLOTHING_COLORS,
            prediction.secondaryColor,
        ),
        attributes: {
            style: null as ClothingStyle | null,
            sleeveLength: mapSleeveLength(prediction.attributes.sleeve),
            fabric: findEnumValue(CLOTHING_FABRICS, material),
            pattern: mapPattern(prediction.attributes.pattern),
            season: null as ClothingSeason | null,
            occasion: mapOccasion(prediction.attributes.occasion),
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