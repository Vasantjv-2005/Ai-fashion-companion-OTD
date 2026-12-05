import { beforeEach, describe, expect, it, vi } from "vitest";
import type { ClothingItemInference } from "../../src/modules/wardrobe/wardrobe.types";

const { createMock } = vi.hoisted(() => ({
    createMock: vi.fn(),
}));

vi.mock("../../src/models/WardrobeItem", () => ({
    WardrobeItem: {
        create: createMock,
    },
}));

import { createWardrobeItem } from "../../src/modules/wardrobe/wardrobe.service";

const validInference: ClothingItemInference = {
    name: "Jacket",
    category: "jacket",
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
        ],
        colorRGB: [108, 77, 55],
    },
    modelVersion: null,
    requestId: null,
    image: {
        imageUrl: "https://example.com/api/wardrobe/images/test-key",
        storageKey: "test-key",
    },
};

describe("createWardrobeItem", () => {
    beforeEach(() => {
        createMock.mockReset();
    });

    it("saves the confirmed item's image URL and GridFS key", async () => {
        const savedItem = { _id: "mock-item-id" };
        createMock.mockResolvedValue(savedItem);

        const result = await createWardrobeItem(
            "test-user-id",
            validInference,
        );

        expect(result).toBe(savedItem);
        expect(createMock).toHaveBeenCalledWith(
            expect.objectContaining({
                name: "Jacket",
                category: "jacket",
                color: "brown",
                image_url: "/api/wardrobe/images/test-key",
                image_storage_key: "test-key",
                user_id: "test-user-id",
            }),
        );
    });

    it("stores null image fields when there is no image", async () => {
        createMock.mockResolvedValue({ _id: "mock-item-id" });

        await createWardrobeItem("test-user-id", {
            ...validInference,
            image: null,
        });

        expect(createMock).toHaveBeenCalledWith(
            expect.objectContaining({
                image_url: null,
                image_storage_key: null,
            }),
        );
    });

    it("does not save when color has not been confirmed", async () => {
        await expect(
            createWardrobeItem("test-user-id", {
                ...validInference,
                color: null,
            }),
        ).rejects.toThrow("A color must be confirmed before saving this item.");

        expect(createMock).not.toHaveBeenCalled();
    });
});