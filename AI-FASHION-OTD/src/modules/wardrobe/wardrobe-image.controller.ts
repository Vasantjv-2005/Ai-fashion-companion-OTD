import type { RequestHandler } from "express";
import { getWardrobeImageForUser } from "./wardrobe-image.service";

export const getWardrobeImageController: RequestHandler = async (
    req,
    res,
    next,
) => {
    const user = (req as typeof req & {
        user?: { id?: string; _id?: string };
    }).user;
    const userId = user?.id ?? user?._id;

    if (!userId) {
        res.status(401).json({
            success: false,
            message: "Authentication required.",
        });
        return;
    }

    try {
        const image = await getWardrobeImageForUser(
            req.params.storageKey as string,
            userId,
        );

        if (!image) {
            res.status(404).json({
                success: false,
                message: "Image not found.",
            });
            return;
        }

        res.setHeader("Content-Type", image.contentType);
        res.setHeader("Cache-Control", "private, no-store");

        image.stream.on("error", (error: Error) => {
            if (res.headersSent) {
                res.destroy(error);
            } else {
                next(error);
            }
        });

        image.stream.pipe(res);
    } catch (error) {
        next(error);
    }
};