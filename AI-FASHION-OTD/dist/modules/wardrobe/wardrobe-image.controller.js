"use strict";
var __importDefault = (this && this.__importDefault) || function (mod) {
    return (mod && mod.__esModule) ? mod : { "default": mod };
};
Object.defineProperty(exports, "__esModule", { value: true });
exports.uploadWardrobeItemImageController = uploadWardrobeItemImageController;
exports.deleteWardrobeItemImageController = deleteWardrobeItemImageController;
exports.getWardrobeImageStreamController = getWardrobeImageStreamController;
exports.recognizeGarmentController = recognizeGarmentController;
const mongoose_1 = __importDefault(require("mongoose"));
const wardrobe_image_service_1 = require("./wardrobe-image.service");
const gridfs_service_1 = require("../../integrations/storage/gridfs.service");
const clothing_recognition_service_1 = require("./clothing-recognition.service");
const clothing_recognition_client_1 = require("../../integrations/ai/clothing-recognition.client");
function handleImageControllerError(error, res) {
    if (error instanceof wardrobe_image_service_1.WardrobeImageServiceError) {
        res.status(error.statusCode).json({
            success: false,
            message: error.message,
        });
        return;
    }
    if (error instanceof clothing_recognition_client_1.AiServiceError) {
        res.status(error.statusCode).json({
            success: false,
            message: error.message,
        });
        return;
    }
    res.status(500).json({
        success: false,
        message: "An unexpected error occurred while processing the wardrobe image.",
    });
}
function getAuthenticatedUserId(req, res) {
    if (!req.user?.id) {
        res.status(401).json({
            success: false,
            message: "Authentication is required.",
        });
        return null;
    }
    return req.user.id;
}
function getWardrobeItemId(param) {
    if (typeof param !== "string" || !param.trim()) {
        return null;
    }
    return param.trim();
}
/**
 * POST /api/wardrobe/:id/image
 * Uploads or replaces the image for a wardrobe item.
 * Requires upload middleware to populate req.file.
 */
async function uploadWardrobeItemImageController(req, res, _next) {
    const userId = getAuthenticatedUserId(req, res);
    if (!userId)
        return;
    const itemId = getWardrobeItemId(req.params.id);
    if (!itemId) {
        res.status(400).json({
            success: false,
            message: "A valid wardrobe item ID is required.",
        });
        return;
    }
    const file = req.file;
    if (!file) {
        res.status(400).json({
            success: false,
            message: "Please upload an image using the 'image' field.",
        });
        return;
    }
    try {
        const result = await (0, wardrobe_image_service_1.uploadWardrobeItemImage)(userId, itemId, {
            filename: file.originalname,
            contentType: file.mimetype,
            buffer: file.buffer,
        });
        res.status(200).json({
            success: true,
            message: "Wardrobe image uploaded successfully.",
            data: result,
        });
    }
    catch (error) {
        handleImageControllerError(error, res);
    }
}
/**
 * DELETE /api/wardrobe/:id/image
 * Deletes the image attached to a wardrobe item.
 */
async function deleteWardrobeItemImageController(req, res, _next) {
    const userId = getAuthenticatedUserId(req, res);
    if (!userId)
        return;
    const itemId = getWardrobeItemId(req.params.id);
    if (!itemId) {
        res.status(400).json({
            success: false,
            message: "A valid wardrobe item ID is required.",
        });
        return;
    }
    try {
        await (0, wardrobe_image_service_1.deleteWardrobeItemImage)(userId, itemId);
        res.status(200).json({
            success: true,
            message: "Wardrobe image deleted successfully.",
        });
    }
    catch (error) {
        handleImageControllerError(error, res);
    }
}
/**
 * GET /api/wardrobe/images/:fileId
 * Streams a stored image from MongoDB GridFS.
 */
async function getWardrobeImageStreamController(req, res, _next) {
    const rawFileId = req.params.fileId;
    const fileId = typeof rawFileId === "string" ? rawFileId : Array.isArray(rawFileId) ? rawFileId[0] : null;
    if (!fileId || !mongoose_1.default.isValidObjectId(fileId)) {
        res.status(400).json({
            success: false,
            message: "Invalid image file ID format.",
        });
        return;
    }
    try {
        const stream = (0, gridfs_service_1.getImageStream)(fileId);
        stream.on("error", (error) => {
            if (!res.headersSent) {
                res.status(404).json({
                    success: false,
                    message: "Image file not found in storage.",
                });
            }
        });
        // Set default Content-Type for image responses
        res.setHeader("Content-Type", "image/jpeg");
        stream.pipe(res);
    }
    catch (error) {
        if (error instanceof gridfs_service_1.GridFSServiceError) {
            res.status(error.statusCode).json({
                success: false,
                message: error.message,
            });
            return;
        }
        handleImageControllerError(error, res);
    }
}
/**
 * POST /api/wardrobe/recognize
 * Analyzes a garment image via the FastAPI AI service and returns predictions.
 */
async function recognizeGarmentController(req, res, _next) {
    const userId = getAuthenticatedUserId(req, res);
    if (!userId)
        return;
    const file = req.file;
    const body = req.body || {};
    let imageUrl = body.imageUrl;
    let imageBase64 = body.imageBase64;
    const minimumConfidence = body.minimumConfidence !== undefined ? Number(body.minimumConfidence) : 0.65;
    if (!Number.isFinite(minimumConfidence) || minimumConfidence < 0 || minimumConfidence > 1) {
        res.status(400).json({
            success: false,
            message: "minimumConfidence must be a number between 0 and 1.",
        });
        return;
    }
    if (file) {
        imageBase64 = file.buffer.toString("base64");
    }
    if (!imageUrl && !imageBase64) {
        res.status(400).json({
            success: false,
            message: "Please upload an image file or provide an imageUrl/imageBase64.",
        });
        return;
    }
    try {
        const result = await (0, clothing_recognition_service_1.detectClothingAttributes)({
            imageUrl,
            imageBase64,
            mimeType: file?.mimetype || body.mimeType,
        }, minimumConfidence);
        res.status(200).json({
            success: true,
            message: "Garment recognized successfully.",
            data: result,
        });
    }
    catch (error) {
        handleImageControllerError(error, res);
    }
}
