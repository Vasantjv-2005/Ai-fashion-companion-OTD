import type { Request, RequestHandler } from "express";
import {
    getReviewStatus,
    inferClothingFromImage,
} from "./wardrobe-intelligence.service";
import { validateClothingInference } from "./wardrobe-intelligence.validator";

function getUserId(req: Request): string | null {
    const user = (req as Request & {
        user?: { id?: string; _id?: string };
    }).user;

    return user?.id ?? user?._id ?? null;
}

export const recognizeClothingController: RequestHandler = async (req, res, next) => {
    const userId = getUserId(req);

    if (!userId) {
        res.status(401).json({
            success: false,
            message: "Authentication is required.",
        });
        return;
    }

    const file = req.file;

    if (!file || file.size === 0) {
        res.status(400).json({
            success: false,
            message: "Upload a non-empty image using the image field.",
        });
        return;
    }

    try {
        const inference = await inferClothingFromImage(
            file.buffer,
            file.mimetype,
        );

        const validation = validateClothingInference(inference);

        if (!validation.success) {
            res.status(502).json({
                success: false,
                message: "The AI returned data that failed validation.",
            });
            return;
        }

        res.status(200).json({
            success: true,
            data: validation.data,
            reviewStatus: getReviewStatus(),
        });
    } catch (error) {
        console.error("Clothing recognition failed:", error);
        next(error);
    }
};