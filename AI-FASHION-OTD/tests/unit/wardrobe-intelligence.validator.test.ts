import { describe, expect, it } from "vitest";
import { validateClothingInference } from "../../src/modules/wardrobe-intelligence/wardrobe-intelligence.validator";

const validInference = {
    name: "Jacket",
    category: "outerwear",
    color: "brown",
    secondaryColor: null,
    attributes: {
        style: null,
        sleeveLength: "full",
        fabric: "leather",
        pattern: "solid",
        season: null,
        occasion: "everyday",
        brand: null,
    },
    confidence: 0.9604,
    rawPrediction: {
        category: "Jacket",
        color: "Brown",
        secondaryColor: null,
        attributes: {
            material: "Leather",
            pattern: "Plain",
            occasion: "Casual",
            sleeve: "Full Sleeve",
            neckline: "Unknown",
        },
        confidenceScores: {
            category: 96.04,
            pattern: 89.33,
            occasion: 67.67,
            material: 81.31,
        },
        materialMatches: [
            { material: "Leather", match_score: 81.31 },
            { material: "Fleece", match_score: 5.71 },
            { material: "Cotton", match_score: 4.4 },
        ],
        colorRGB: [108, 77, 55],
    },
    modelVersion: null,
    requestId: null,
    image: {
        imageUrl: "https://example.com/api/wardrobe/images/test-image",
        storageKey: "test-image",
    },
};

const validSamples = [
    validInference,
    { ...validInference, name: "White T-Shirt", category: "tops", color: "white" },
    { ...validInference, name: "Beige Top", category: "tops", color: "beige" },
    { ...validInference, name: "Blue Blouse", category: "tops", color: "blue" },
    { ...validInference, name: "Gray Trousers", category: "bottoms", color: "gray" },
    { ...validInference, name: "Blue Jeans", category: "bottoms", color: "blue" },
    { ...validInference, name: "Green Shorts", category: "bottoms", color: "green" },
    { ...validInference, name: "Pink Skirt", category: "bottoms", color: "pink" },
    { ...validInference, name: "Red Dress", category: "dresses", color: "red" },
    { ...validInference, name: "Navy Jacket", category: "outerwear", color: "navy" },
];

const invalidSamples: unknown[] = [
    { ...validInference, category: "electronics" },
    { ...validInference, color: "transparent" },
    { ...validInference, secondaryColor: "neon" },
    { ...validInference, attributes: { ...validInference.attributes, style: "sport" } },
    { ...validInference, attributes: { ...validInference.attributes, sleeveLength: "long" } },
    { ...validInference, attributes: { ...validInference.attributes, fabric: "organic cotton" } },
    { ...validInference, attributes: { ...validInference.attributes, pattern: "polka-dots" } },
    { ...validInference, attributes: { ...validInference.attributes, season: "monsoon" } },
    { ...validInference, attributes: { ...validInference.attributes, occasion: "daily wear" } },
    { ...validInference, confidence: 1.5 },
];

describe("Clothing Inference Validation", () => {
    validSamples.forEach((sample, index) => {
        it(`accepts valid clothing object ${index + 1}`, () => {
            expect(validateClothingInference(sample).success).toBe(true);
        });
    });

    invalidSamples.forEach((sample, index) => {
        it(`rejects invalid clothing object ${index + 1}`, () => {
            expect(validateClothingInference(sample).success).toBe(false);
        });
    });

    it("rejects a missing clothing name", () => {
        const { name, ...data } = validInference;
        expect(name).toBe("Jacket");
        expect(validateClothingInference(data).success).toBe(false);
    });

    it("rejects an invalid image URL", () => {
        const data = {
            ...validInference,
            image: { ...validInference.image, imageUrl: "not-a-url" },
        };
        expect(validateClothingInference(data).success).toBe(false);
    });

    it("accepts null optional attributes", () => {
        const data = {
            ...validInference,
            attributes: {
                ...validInference.attributes,
                style: null,
                fabric: null,
                pattern: null,
            },
        };
        expect(validateClothingInference(data).success).toBe(true);
    });
});