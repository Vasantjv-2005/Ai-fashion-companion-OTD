import { Router } from "express";
import { authMiddleware } from "../../middlewares/auth.middleware";
import { uploadSingleImage } from "../../middlewares/upload.middleware";
import {
    confirmClothingController,
    recognizeClothingController,
} from "./wardrobe-intelligence.controller";

const router = Router();

router.post(
    "/recognize",
    authMiddleware,
    uploadSingleImage,
    recognizeClothingController,
);

router.post(
    "/confirm",
    authMiddleware,
    confirmClothingController,
);

export default router;