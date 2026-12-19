import type { Request, RequestHandler } from "express";
import { z } from "zod";

import {
    createWardrobeItem,
    getWardrobeItems,
    getWardrobeItemById,
    updateWardrobeItem,
    deleteWardrobeItem,
    WardrobeServiceError,
} from "./wardrobe.service";

import {
    createWardrobeItemSchema,
    updateWardrobeItemSchema,
    wardrobeItemIdSchema,
    wardrobeListQuerySchema,
} from "./wardrobe.validator";

import {
    clothingInferenceSchema,
} from "../wardrobe-intelligence/wardrobe-intelligence.validator";

function getUserId(req: Request): string | null {
    const user = (req as Request & {
        user?: { id?: string; _id?: string };
    }).user;

    return user?.id ?? user?._id ?? null;
}

function sendError(
    error: unknown,
    res: Parameters<RequestHandler>[1],
): void {
    if (error instanceof WardrobeServiceError) {
        res.status(error.statusCode).json({
            success: false,
            message: error.message,
        });
        return;
    }

    res.status(500).json({
        success: false,
        message: "Internal server error.",
    });
}

function sendValidationError(
    res: Parameters<RequestHandler>[1],
    message: string,
    issues: { path: PropertyKey[]; message: string }[],
): void {
    res.status(400).json({
        success: false,
        message,
        errors: issues.map((issue) => ({
            field: issue.path.join("."),
            message: issue.message,
        })),
    });
}

function requireUser(
    req: Request,
    res: Parameters<RequestHandler>[1],
): string | null {
    const userId = getUserId(req);

    if (!userId) {
        res.status(401).json({
            success: false,
            message: "Authentication is required.",
        });
        return null;
    }

    return userId;
}

export const createWardrobeItemController: RequestHandler = async (req, res) => {
    const userId = requireUser(req, res);
    if (!userId) return;

    const validation = createWardrobeItemSchema.safeParse(req.body);

    if (!validation.success) {
        sendValidationError(
            res,
            "Request validation failed.",
            validation.error.issues,
        );
        return;
    }

    try {
        const item = await createWardrobeItem(userId, validation.data);

        res.status(201).json({
            success: true,
            message: "Wardrobe item created successfully.",
            data: item,
        });
    } catch (error) {
        sendError(error, res);
    }
};

export const getWardrobeItemsController: RequestHandler = async (req, res) => {
    const userId = requireUser(req, res);
    if (!userId) return;

    const validation = wardrobeListQuerySchema.safeParse(req.query);

    if (!validation.success) {
        sendValidationError(
            res,
            "Invalid wardrobe query parameters.",
            validation.error.issues,
        );
        return;
    }

    try {
        const result = await getWardrobeItems(userId, validation.data);

        res.status(200).json({
            success: true,
            data: result.items,
            pagination: result.pagination,
        });
    } catch (error) {
        sendError(error, res);
    }
};

export const getWardrobeItemByIdController: RequestHandler = async (req, res) => {
    const userId = requireUser(req, res);
    if (!userId) return;

    const validation = wardrobeItemIdSchema.safeParse(req.params.id);

    if (!validation.success) {
        res.status(400).json({
            success: false,
            message: "Invalid wardrobe item ID.",
        });
        return;
    }

    try {
        const item = await getWardrobeItemById(userId, validation.data);

        res.status(200).json({
            success: true,
            data: item,
        });
    } catch (error) {
        sendError(error, res);
    }
};

export const updateWardrobeItemController: RequestHandler = async (req, res) => {
    const userId = requireUser(req, res);
    if (!userId) return;

    const idValidation = wardrobeItemIdSchema.safeParse(req.params.id);

    if (!idValidation.success) {
        res.status(400).json({
            success: false,
            message: "Invalid wardrobe item ID.",
        });
        return;
    }

    const bodyValidation = updateWardrobeItemSchema.safeParse(req.body);

    if (!bodyValidation.success) {
        sendValidationError(
            res,
            "Request validation failed.",
            bodyValidation.error.issues,
        );
        return;
    }

    try {
        const item = await updateWardrobeItem(
            userId,
            idValidation.data,
            bodyValidation.data,
        );

        res.status(200).json({
            success: true,
            message: "Wardrobe item updated successfully.",
            data: item,
        });
    } catch (error) {
        sendError(error, res);
    }
};

export const deleteWardrobeItemController: RequestHandler = async (req, res) => {
    const userId = requireUser(req, res);
    if (!userId) return;

    const validation = wardrobeItemIdSchema.safeParse(req.params.id);

    if (!validation.success) {
        res.status(400).json({
            success: false,
            message: "Invalid wardrobe item ID.",
        });
        return;
    }

    try {
        await deleteWardrobeItem(userId, validation.data);

        res.status(200).json({
            success: true,
            message: "Wardrobe item deleted successfully.",
        });
    } catch (error) {
        sendError(error, res);
    }
};

// Save clothing after the user reviews the AI suggestion.
const confirmClothingSchema = z.object({
    inference: clothingInferenceSchema,
    confirmed: createWardrobeItemSchema.omit({
        imageFileId: true,
    }),
}).strict();

export const confirmClothingController: RequestHandler = async (req, res) => {
    const userId = requireUser(req, res);
    if (!userId) return;

    const validation = confirmClothingSchema.safeParse(req.body);

    if (!validation.success) {
        sendValidationError(
            res,
            "Confirmation validation failed.",
            validation.error.issues,
        );
        return;
    }

    const { inference, confirmed } = validation.data;

    const itemInput = {
        secondaryColor: inference.secondaryColor,
        fabric: inference.attributes.fabric,
        pattern: inference.attributes.pattern,
        occasion: inference.attributes.occasion,
        sleeveLength: inference.attributes.sleeveLength,

        ...(inference.attributes.brand
            ? { brand: inference.attributes.brand }
            : {}),

        ...confirmed,
    };

    try {
        const item = await createWardrobeItem(userId, itemInput);

        res.status(201).json({
            success: true,
            message: "Confirmed clothing item saved successfully.",
            data: item,
        });
    } catch (error) {
        sendError(error, res);
    }
};