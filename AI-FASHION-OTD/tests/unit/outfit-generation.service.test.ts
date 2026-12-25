import { beforeEach, describe, expect, it, vi } from "vitest";

const { wardrobeFindMock, generationCreateMock, recentWornMock } = vi.hoisted(() => ({
    wardrobeFindMock: vi.fn(),
    generationCreateMock: vi.fn(),
    recentWornMock: vi.fn(),
}));

vi.mock("../../src/models/WardrobeItem", () => ({
    default: { find: wardrobeFindMock },
}));

vi.mock("../../src/models/OutfitGeneration", () => ({
    default: { create: generationCreateMock },
}));

vi.mock("../../src/modules/outfits/outfit-history.service", () => ({
    getRecentWornCombinations: recentWornMock,
}));

import {
    generateOutfitRecommendations,
    OutfitGenerationServiceError,
} from "../../src/modules/outfits/outfit-generation.service";

const userId = "507f1f77bcf86cd799439011";
const closet = [
    { _id: "507f1f77bcf86cd799439101", category: "dresses", name: "Blue dress", color: "blue", style: "classic", season: "summer", occasion: "formal" },
    { _id: "507f1f77bcf86cd799439102", category: "shoes", name: "Black shoes", color: "black", style: "classic", season: "all_season", occasion: "formal" },
];

function returnCloset(items: typeof closet) {
    wardrobeFindMock.mockReturnValue({
        lean: () => ({ exec: async () => items }),
    });
}

describe("generateOutfitRecommendations", () => {
    beforeEach(() => {
        vi.clearAllMocks();
        recentWornMock.mockResolvedValue([]);
        generationCreateMock.mockResolvedValue({});
    });

    it("returns ranked recommendations for a compatible owned closet", async () => {
        returnCloset(closet);

        const result = await generateOutfitRecommendations(userId, { occasion: "formal" });

        expect(wardrobeFindMock).toHaveBeenCalledOnce();
        expect(result.total).toBeGreaterThan(0);
        expect(result.recommendations[0]?.itemIds).toEqual([
            "507f1f77bcf86cd799439101",
            "507f1f77bcf86cd799439102",
        ]);
        expect(generationCreateMock).toHaveBeenCalledOnce();
        expect(generationCreateMock.mock.calls[0]?.[0]).toMatchObject({
            userId: expect.anything(),
            occasion: "formal",
            status: "completed",
        });
    });

    it("rejects an empty closet without recording a generation", async () => {
        returnCloset([]);

        await expect(generateOutfitRecommendations(userId)).rejects.toBeInstanceOf(
            OutfitGenerationServiceError,
        );
        expect(generationCreateMock).not.toHaveBeenCalled();
    });
});
