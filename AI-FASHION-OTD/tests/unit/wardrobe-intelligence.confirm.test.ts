import { beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
    ownsImage: vi.fn(),
    createWardrobeItem: vi.fn(),
}));

vi.mock("../../src/integrations/storage/gridfs.service", () => ({
    deleteWardrobeImage: vi.fn(),
    saveWardrobeImage: vi.fn(),
    wardrobeImageBelongsToOwner: mocks.ownsImage,
}));

vi.mock("../../src/modules/wardrobe/wardrobe.service", () => ({
    createWardrobeItem: mocks.createWardrobeItem,
}));

vi.mock("../../src/modules/wardrobe-intelligence/wardrobe-intelligence.service", () => ({
    getReviewStatus: vi.fn(),
    inferClothingFromImage: vi.fn(),
}));

import { confirmClothingController } from "../../src/modules/wardrobe-intelligence/wardrobe-intelligence.controller";

const validInference = {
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
        materialMatches: [],
        colorRGB: [108, 77, 55],
    },
    modelVersion: null,
    requestId: null,
    image: {
        imageUrl: "https://example.com/api/wardrobe/images/test-key",
        storageKey: "test-key",
    },
};

type HandlerArgs = Parameters<typeof confirmClothingController>;

function makeRequest(
    body: unknown,
    user?: { id: string },
): HandlerArgs[0] {
    return { body, user } as unknown as HandlerArgs[0];
}

function makeResponse() {
    const status = vi.fn().mockReturnThis();
    const json = vi.fn().mockReturnThis();

    return {
        response: { status, json } as unknown as HandlerArgs[1],
        status,
        json,
    };
}

describe("confirmClothingController", () => {
    beforeEach(() => {
        vi.clearAllMocks();
    });

    it("requires authentication", async () => {
        const { response, status } = makeResponse();
        const next = vi.fn();

        await confirmClothingController(
            makeRequest(validInference),
            response,
            next as unknown as HandlerArgs[2],
        );

        expect(status).toHaveBeenCalledWith(401);
        expect(mocks.createWardrobeItem).not.toHaveBeenCalled();
    });

    it("rejects an image that does not belong to the user", async () => {
        mocks.ownsImage.mockResolvedValue(false);

        const { response, status } = makeResponse();
        const next = vi.fn();

        await confirmClothingController(
            makeRequest(validInference, { id: "test-user-id" }),
            response,
            next as unknown as HandlerArgs[2],
        );

        expect(status).toHaveBeenCalledWith(404);
        expect(mocks.createWardrobeItem).not.toHaveBeenCalled();
    });

    it("saves an owned, validated confirmation", async () => {
        const savedItem = { _id: "mock-item-id" };
        mocks.ownsImage.mockResolvedValue(true);
        mocks.createWardrobeItem.mockResolvedValue(savedItem);

        const { response, status, json } = makeResponse();
        const next = vi.fn();

        await confirmClothingController(
            makeRequest(validInference, { id: "test-user-id" }),
            response,
            next as unknown as HandlerArgs[2],
        );

        expect(status).toHaveBeenCalledWith(201);
        expect(json).toHaveBeenCalledWith({
            success: true,
            data: savedItem,
        });
        expect(mocks.createWardrobeItem).toHaveBeenCalledWith(
            "test-user-id",
            expect.objectContaining({ image: validInference.image }),
        );
    });
});