import type { RequestHandler } from "express";
import {
    deleteWardrobeImage,
    saveWardrobeImage,
} from "../../integrations/storage/gridfs.service";
import {
    getReviewStatus,
    inferClothingFromImage,
} from "./wardrobe-intelligence.service";
import { validateClothingInference } from "./wardrobe-intelligence.validator";
import { createWardrobeItem } from "../wardrobe/wardrobe.service";
import { wardrobeImageBelongsToOwner } from "../../integrations/storage/gridfs.service";

function getUserId(req: Parameters<RequestHandler>[0]): string | null {
    const user = (
        req as typeof req & {
            user?: { id?: string; _id?: string };
        }
    ).user;

    const id = user?.id ?? user?._id;
    return id ? String(id) : null;
}

export const recognizeClothingController: RequestHandler = async (
    req,
    res,
    next,
) => {
    const file = req.file;
    const userId = getUserId(req);

    if (!userId) {
        res.status(401).json({
            success: false,
            message: "Authentication required.",
        });
        return;
    }

    if (!file || file.size === 0) {
        res.status(400).json({
            success: false,
            message: "Upload a non-empty image using the image field.",
        });
        return;
    }

    let savedStorageKey: string | undefined;

    try {
        const inference = await inferClothingFromImage(
            file.buffer,
            file.mimetype,
        );

        const savedImage = await saveWardrobeImage(
            file.buffer,
            file.originalname,
            file.mimetype,
            userId,
        );
        savedStorageKey = savedImage.storageKey;

        const host = req.get("host");
        if (!host) {
            throw new Error("Could not determine the server address.");
        }

        const imageUrl = new URL(
            `/api/wardrobe/images/${encodeURIComponent(savedImage.storageKey)}`,
            `${req.protocol}://${host}`,
        ).toString();

        const validation = validateClothingInference({
            ...inference,
            image: {
                imageUrl,
                storageKey: savedImage.storageKey,
            },
        });

        if (!validation.success) {
            await deleteWardrobeImage(savedImage.storageKey);
            savedStorageKey = undefined;

            res.status(502).json({
                success: false,
                message: "The AI result could not be validated.",
            });
            return;
        }

        res.status(200).json({
            success: true,
            data: validation.data,
            reviewStatus: getReviewStatus(),
        });

        savedStorageKey = undefined;
    } catch (error) {
        if (savedStorageKey) {
            await deleteWardrobeImage(savedStorageKey).catch(() => undefined);
        }
        console.error("Clothing recognition failed:", error);
        
        next(error);
    }
};

export const confirmClothingController: RequestHandler = async (
    req,
    res,
    next,
) => {
    const userId = getUserId(req);

    if (!userId) {
        res.status(401).json({
            success: false,
            message: "Authentication required.",
        });
        return;
    }

    const validation = validateClothingInference(req.body);

    if (!validation.success) {
        res.status(400).json({
            success: false,
            message: "Invalid clothing confirmation data.",
            errors: validation.error.issues.map((issue) => ({
                field: issue.path.join("."),
                message: issue.message,
            })),
        });
        return;
    }

    const inference = validation.data;

    if (!inference.color) {
        res.status(400).json({
            success: false,
            message: "Confirm a color before saving this item.",
        });
        return;
    }

    if (!inference.image) {
        res.status(400).json({
            success: false,
            message: "The recognized image reference is required.",
        });
        return;
    }

    try {
        const ownsImage = await wardrobeImageBelongsToOwner(
            inference.image.storageKey,
            userId,
        );

        if (!ownsImage) {
            res.status(404).json({
                success: false,
                message: "Image not found.",
            });
            return;
        }

        const item = await createWardrobeItem(userId, inference);

        res.status(201).json({
            success: true,
            data: item,
        });
    } catch (error) {
        next(error);
    }
};