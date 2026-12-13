import { Router } from "express";
import { authMiddleware } from "../../middlewares/auth.middleware";
import { uploadSingleImage } from "../../middlewares/upload.middleware";
import { recognizeClothingController } from "./wardrobe-intelligence.controller";

const router = Router();

router.post(
    "/recognize",
    authMiddleware,
    uploadSingleImage,
    recognizeClothingController,
);

export default router;