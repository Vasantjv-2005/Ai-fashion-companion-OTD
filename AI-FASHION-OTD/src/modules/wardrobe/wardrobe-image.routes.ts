import { Router } from "express";
import { authMiddleware } from "../../middlewares/auth.middleware";
import { getWardrobeImageController } from "./wardrobe-image.controller";

const router = Router();

router.get(
    "/images/:storageKey",
    authMiddleware,
    getWardrobeImageController,
);

export default router;