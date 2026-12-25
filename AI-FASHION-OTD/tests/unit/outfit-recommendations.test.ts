import { describe, expect, it } from "vitest";
import { rankOutfits } from "../../src/modules/outfits/outfit-ranking.service";
import { removeRepeatedOutfits } from "../../src/modules/outfits/outfit-repetition.service";
import { validateRecommendations } from "../../src/modules/outfits/outfit-validation.service";

const recommendations = [
    { itemIds: ["top-1", "bottom-1"], score: 0.7, explanation: "A" },
    { itemIds: ["top-2"], score: 0.9, explanation: "B" },
];

describe("outfit recommendation safeguards", () => {
    it("ranks higher-scoring recommendations first", () => {
        expect(rankOutfits(recommendations)[0].explanation).toBe("B");
    });

    it("removes combinations already worn regardless of item order", () => {
        expect(removeRepeatedOutfits(recommendations, [["bottom-1", "top-1"]])).toEqual([recommendations[1]]);
    });

    it("keeps only unique, owned, non-excluded item combinations", () => {
        expect(validateRecommendations([
            recommendations[0],
            { itemIds: ["top-1", "top-1"], score: 0.8, explanation: "duplicate" },
            { itemIds: ["unknown"], score: 0.9, explanation: "unowned" },
        ], { ownedItemIds: ["top-1", "bottom-1"] })).toEqual([recommendations[0]]);
    });
});
