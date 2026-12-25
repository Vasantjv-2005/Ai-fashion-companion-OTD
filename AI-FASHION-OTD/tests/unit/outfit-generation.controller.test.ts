import type { NextFunction, Request, Response } from "express";
import { beforeEach, describe, expect, it, vi } from "vitest";

const { generateMock } = vi.hoisted(() => ({
    generateMock: vi.fn(),
}));

vi.mock("../../src/modules/outfits/outfit-generation.service", () => ({
    generateOutfitRecommendations: generateMock,
}));

import { generateOutfitsController } from "../../src/modules/outfits/outfits.controller";

function makeResponse() {
    const status = vi.fn().mockReturnThis();
    const json = vi.fn();
    const response = { status, json } as unknown as Response;
    return { response, status, json };
}

function makeRequest(user?: { id: string }, body: unknown = {}): Request {
    return { user, body } as unknown as Request;
}

describe("generateOutfitsController", () => {
    beforeEach(() => {
        vi.clearAllMocks();
    });

    it("requires an authenticated user", async () => {
        const { response, status, json } = makeResponse();

        await generateOutfitsController(
            makeRequest(),
            response,
            vi.fn() as NextFunction,
        );

        expect(status).toHaveBeenCalledWith(401);
        expect(json).toHaveBeenCalledWith({
            success: false,
            message: "Authentication required.",
        });
        expect(generateMock).not.toHaveBeenCalled();
    });

    it("rejects invalid context before calling recommendation generation", async () => {
        const { response, status } = makeResponse();

        await generateOutfitsController(
            makeRequest({ id: "user-1" }, { unexpected: true }),
            response,
            vi.fn() as NextFunction,
        );

        expect(status).toHaveBeenCalledWith(400);
        expect(generateMock).not.toHaveBeenCalled();
    });

    it("passes validated context and user ID to generation", async () => {
        const result = { recommendations: [] };
        generateMock.mockResolvedValue(result);
        const { response, status, json } = makeResponse();

        await generateOutfitsController(
            makeRequest({ id: "user-1" }, {}),
            response,
            vi.fn() as NextFunction,
        );

        expect(generateMock).toHaveBeenCalledWith("user-1", {});
        expect(status).toHaveBeenCalledWith(200);
        expect(json).toHaveBeenCalledWith({ success: true, data: result });
    });
});
