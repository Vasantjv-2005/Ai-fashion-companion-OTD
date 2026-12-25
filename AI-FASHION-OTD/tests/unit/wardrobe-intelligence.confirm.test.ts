import { beforeEach, describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => ({
    createWardrobeItem: vi.fn(),
}));

vi.mock("../../src/modules/wardrobe/wardrobe.service", () => ({
    createWardrobeItem: mocks.createWardrobeItem,
    WardrobeServiceError: class WardrobeServiceError extends Error {
        statusCode: number;

        constructor(message: string, statusCode: number) {
            super(message);
            this.statusCode = statusCode;
        }
    },
}));

import { createWardrobeItemController } from "../../src/modules/wardrobe/wardrobe.controller";

type HandlerArgs = Parameters<typeof createWardrobeItemController>;

const validBody = {
    name: "Jacket",
    category: "outerwear",
    color: "brown",
    style: "casual",
    season: ["autumn"],
};

function makeRequest(body: unknown, user?: { id: string }): HandlerArgs[0] {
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

describe("createWardrobeItemController", () => {
    beforeEach(() => {
        vi.clearAllMocks();
    });

    it("requires authentication", async () => {
        const { response, status } = makeResponse();

        await createWardrobeItemController(
            makeRequest(validBody),
            response,
            vi.fn() as unknown as HandlerArgs[2],
        );

        expect(status).toHaveBeenCalledWith(401);
        expect(mocks.createWardrobeItem).not.toHaveBeenCalled();
    });

    it("rejects the old AI category value", async () => {
        const { response, status } = makeResponse();

        await createWardrobeItemController(
            makeRequest({ ...validBody, category: "jacket" }, { id: "test-user" }),
            response,
            vi.fn() as unknown as HandlerArgs[2],
        );

        expect(status).toHaveBeenCalledWith(400);
        expect(mocks.createWardrobeItem).not.toHaveBeenCalled();
    });

    it("creates a user-confirmed wardrobe item", async () => {
        const savedItem = { id: "item-123" };
        mocks.createWardrobeItem.mockResolvedValue(savedItem);

        const { response, status, json } = makeResponse();

        await createWardrobeItemController(
            makeRequest(validBody, { id: "test-user" }),
            response,
            vi.fn() as unknown as HandlerArgs[2],
        );

        expect(status).toHaveBeenCalledWith(201);
        expect(json).toHaveBeenCalledWith(
            expect.objectContaining({
                success: true,
                data: savedItem,
            }),
        );
        expect(mocks.createWardrobeItem).toHaveBeenCalledWith(
            "test-user",
            validBody,
        );
    });
});