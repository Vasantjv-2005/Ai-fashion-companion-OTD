import { beforeEach, describe, expect, it, vi } from "vitest";
import { Types } from "mongoose";
import type { CreateWardrobeItemInput } from "../../src/modules/wardrobe/wardrobe.types";

const { createMock } = vi.hoisted(() => ({
    createMock: vi.fn(),
}));

vi.mock("../../src/models/WardrobeItem", () => ({
    WardrobeItem: {
        create: createMock,
    },
}));

import { createWardrobeItem } from "../../src/modules/wardrobe/wardrobe.service";

const userId = "507f1f77bcf86cd799439011";

const confirmedItem: CreateWardrobeItemInput = {
    name: "Jacket",
    category: "outerwear",
    color: "brown",
    style: "casual",
    season: ["autumn"],
};

describe("createWardrobeItem", () => {
    beforeEach(() => {
        createMock.mockReset();
    });

    it("creates a confirmed item using the main branch fields", async () => {
        const saved = {
            _id: "507f1f77bcf86cd799439012",
            userId,
            ...confirmedItem,
            createdAt: new Date("2026-01-01T00:00:00.000Z"),
            updatedAt: new Date("2026-01-01T00:00:00.000Z"),
        };
        createMock.mockResolvedValue(saved);

        const result = await createWardrobeItem(userId, confirmedItem);

        expect(createMock).toHaveBeenCalledWith(
            expect.objectContaining({
                ...confirmedItem,
                userId: expect.any(Types.ObjectId),
            }),
        );
        expect(result.category).toBe("outerwear");
        expect(result.imageFileId).toBeUndefined();
    });
});