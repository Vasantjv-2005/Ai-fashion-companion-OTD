import { Router } from "express";
import { authMiddleware } from "../../middlewares/auth.middleware";

import {
    createWardrobeItemController,
    confirmClothingController,
    getWardrobeItemsController,
    getWardrobeItemByIdController,
    updateWardrobeItemController,
    deleteWardrobeItemController,
} from "./wardrobe.controller";

const router = Router();

router.use(authMiddleware);

router.post("/confirm", confirmClothingController);
router.post("/", createWardrobeItemController);
router.get("/", getWardrobeItemsController);
router.get("/:id", getWardrobeItemByIdController);
router.patch("/:id", updateWardrobeItemController);
router.delete("/:id", deleteWardrobeItemController);

export default router;