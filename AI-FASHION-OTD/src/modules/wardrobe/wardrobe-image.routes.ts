import { Router } from "express";
import { authMiddleware } from "../../middlewares/auth.middleware";
import { uploadSingleImage } from "../../middlewares/upload.middleware";
import { recognizeClothingController } from "../wardrobe-intelligence/wardrobe-intelligence.controller";
import {
    uploadWardrobeItemImageController,
    deleteWardrobeItemImageController,
    getWardrobeImageController,
} from "./wardrobe-image.controller";

const router = Router();

router.use(authMiddleware);

router.post("/recognize", uploadSingleImage, recognizeClothingController);
router.post("/:id/image", uploadSingleImage, uploadWardrobeItemImageController);
router.delete("/:id/image", deleteWardrobeItemImageController);
router.get("/images/:fileId", getWardrobeImageController);

export default router;