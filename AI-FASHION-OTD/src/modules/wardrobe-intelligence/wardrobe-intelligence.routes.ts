import { Router } from "express";
import { authMiddleware } from "../../middlewares/auth.middleware";
import {
  uploadSingleImage,
} from "../../middlewares/upload.middleware";
import {
  recognizeClothingController,
  getAnalyticsController,
  analyzeGapsController,
  getGapsController,
  updateGapStatusController,
  logUsageController,
  getItemStatsController,
} from "./wardrobe-intelligence.controller";

const router = Router();

router.use(authMiddleware);

router.post("/recognize", uploadSingleImage, recognizeClothingController);

router.get("/analytics", getAnalyticsController);

router.post("/gaps/analyze", analyzeGapsController);
router.get("/gaps", getGapsController);
router.patch("/gaps/:id/status", updateGapStatusController);

router.post("/usage", logUsageController);
router.get("/usage/:itemId", getItemStatsController);

export default router;