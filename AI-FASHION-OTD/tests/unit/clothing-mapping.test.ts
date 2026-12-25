import { describe, expect, it } from "vitest";
import { mapClothingCategory, mapFashionCLIPResponse } from "../../src/modules/wardrobe-intelligence/clothing-mapping";
import type { FashionCLIPResponse } from "../../src/integrations/ai/ai.types";

describe("mapFashionCLIPResponse", () => {
    it("maps the verified FashionCLIP response into wardrobe fields", () => {
        const response: FashionCLIPResponse = {
            status: "success",
            data: {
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
        };

        const result = mapFashionCLIPResponse(response);

        expect(result.category).toBe("outerwear");
        expect(result.color).toBe("brown");
        expect(result.secondaryColor).toBeNull();
        expect(result.attributes.fabric).toBe("leather");
        expect(result.attributes.pattern).toBe("solid");
        expect(result.attributes.occasion).toBe("everyday");
        expect(result.attributes.sleeveLength).toBe("full");
        expect(result.confidence).toBeCloseTo(0.9604);
        expect(result.rawPrediction).toEqual(response.data);
        expect(result.image).toBeNull();
    });

    it("keeps unknown attributes unset", () => {
        const response: FashionCLIPResponse = {
            status: "success",
            data: {
                category: "Jacket",
                color: "Brown",
                secondaryColor: null,
                attributes: {
                    material: "Unknown",
                    pattern: "Unknown",
                    occasion: "Unknown",
                    sleeve: "Unknown",
                    neckline: "Unknown",
                },
                confidenceScores: {
                    category: 80,
                    pattern: 20,
                    occasion: 30,
                    material: 10,
                },
                materialMatches: [],
                colorRGB: [108, 77, 55],
            },
        };

        const result = mapFashionCLIPResponse(response);

        expect(result.attributes.fabric).toBeNull();
        expect(result.attributes.pattern).toBeNull();
        expect(result.attributes.occasion).toBeNull();
        expect(result.attributes.sleeveLength).toBe("unknown");
    });
});
describe("mapClothingCategory", () => {
    const cases: Array<[string, string]> = [
        ["shirt", "tops"], ["tshirt", "tops"], ["top", "tops"], ["blouse", "tops"],
        ["trousers", "bottoms"], ["jeans", "bottoms"], ["shorts", "bottoms"], ["skirt", "bottoms"],
        ["dress", "dresses"], ["jacket", "outerwear"], ["coat", "outerwear"], ["sweater", "outerwear"],
        ["hoodie", "outerwear"], ["suit", "outerwear"], ["shoes", "shoes"], ["accessory", "accessories"], ["other", "other"],
    ];

    it.each(cases)("maps %s to wardrobe category %s", (input, expected) => {
        expect(mapClothingCategory(input)).toBe(expected);
    });

    it("returns null for an unsupported category", () => {
        expect(mapClothingCategory("unknown-garment")).toBeNull();
    });
});
