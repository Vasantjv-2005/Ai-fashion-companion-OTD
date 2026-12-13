import { describe, expect, it } from "vitest";
import { validateOutfitGenerationRequest } from "../../src/modules/outfits/outfits.validator";

describe("outfit generation context validation", () => {
    it("accepts supported occasion, style, season, color and accessories", () => {
        expect(validateOutfitGenerationRequest({
            occasion: "work",
            requestedStyle: "smart-casual",
            season: "autumn",
            preferredColor: "navy",
            includeAccessories: true,
            excludedItemIds: ["507f1f77bcf86cd799439011"],
        }).success).toBe(true);
    });

    it("accepts an empty context and applies service defaults", () => {
        expect(validateOutfitGenerationRequest({}).success).toBe(true);
    });

    it("rejects invalid or duplicate excluded item IDs", () => {
        expect(validateOutfitGenerationRequest({ excludedItemIds: ["not-an-id"] }).success).toBe(false);
        expect(validateOutfitGenerationRequest({ excludedItemIds: ["507f1f77bcf86cd799439011", "507f1f77bcf86cd799439011"] }).success).toBe(false);
    });

    it("rejects unknown fields rather than silently dropping them", () => {
        expect(validateOutfitGenerationRequest({ weather: "sunny" }).success).toBe(false);
    });
});
