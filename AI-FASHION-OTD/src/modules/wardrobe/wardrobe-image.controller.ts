import type { Request, RequestHandler } from "express";
import {
    uploadWardrobeItemImage,
    deleteWardrobeItemImage,
    getWardrobeImageForUser,
    WardrobeImageServiceError,
} from "./wardrobe-image.service";

function getUserId(req: Request): string | null {
    const user = (req as Request & {
        user?: { id?: string; _id?: string };
    }).user;
    return user?.id ?? user?._id ?? null;
}

function respondError(error: unknown, res: Parameters<RequestHandler>[1]): void {
    if (error instanceof WardrobeImageServiceError) {
        res.status(error.statusCode).json({ success: false, message: error.message });
        return;
    }
    res.status(500).json({ success: false, message: "Internal server error." });
}

export const uploadWardrobeItemImageController: RequestHandler = async (req, res) => {
    const userId = getUserId(req);
    if (!userId) {
        res.status(401).json({ success: false, message: "Authentication is required." });
        return;
    }
    if (!req.file || !req.file.size) {
        res.status(400).json({
            success: false,
            message: "Upload an image using the 'image' field.",
        });
        return;
    }

    try {
        const result = await uploadWardrobeItemImage(
            userId,
            String(req.params.id),
            {
                buffer: req.file.buffer,
                filename: req.file.originalname,
                contentType: req.file.mimetype,
            },
        );
        res.status(200).json({
            success: true,
            message: "Wardrobe image uploaded successfully.",
            data: result,
        });
    } catch (error) {
        respondError(error, res);
    }
};

export const deleteWardrobeItemImageController: RequestHandler = async (req, res) => {
    const userId = getUserId(req);
    if (!userId) {
        res.status(401).json({ success: false, message: "Authentication is required." });
        return;
    }

    try {
        await deleteWardrobeItemImage(userId, String(req.params.id));
        res.status(200).json({ success: true, message: "Wardrobe image deleted." });
    } catch (error) {
        respondError(error, res);
    }
};

export const getWardrobeImageController: RequestHandler = async (req, res, next) => {
    const userId = getUserId(req);
    if (!userId) {
        res.status(401).json({ success: false, message: "Authentication is required." });
        return;
    }

    try {
        const image = await getWardrobeImageForUser(
            String(req.params.fileId),
            userId,
        );
        if (!image) {
            res.status(404).json({ success: false, message: "Image not found." });
            return;
        }

        res.setHeader("Content-Type", image.contentType);
        res.setHeader("Cache-Control", "private, no-store");
        image.stream.on("error", (error: Error) => {
            if (res.headersSent) res.destroy(error);
            else next(error);
        });
        image.stream.pipe(res);
    } catch (error) {
        next(error);
    }
};