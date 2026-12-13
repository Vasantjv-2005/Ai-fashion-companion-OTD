import express from "express";
import helmet from "helmet";
import cookieParser from "cookie-parser";
import morgan from "morgan";

import corsMiddleware from "./config/cors";
import wardrobeRoutes from "./modules/wardrobe/wardrobe.routes";
import wardrobeImageRoutes from "./modules/wardrobe/wardrobe-image.routes";
import wardrobeIntelligenceRoutes from "./modules/wardrobe-intelligence/wardrobe-intelligence.routes";
import outfitRoutes from "./modules/outfits/outfits.routes";

import { notFoundMiddleware } from "./middlewares/not-found.middleware";
import { errorMiddleware } from "./middlewares/error.middleware";

export const app = express();

app.disable("x-powered-by");
app.use(helmet());
app.use(corsMiddleware);
app.use(express.json({ limit: "2mb" }));
app.use(express.urlencoded({ extended: true, limit: "2mb" }));
app.use(cookieParser());

if (process.env.NODE_ENV !== "test") {
    app.use(morgan("dev"));
}

app.get("/health", (_req, res) => {
    res.status(200).json({
        success: true,
        message: "AI Fashion Companion API is running.",
    });
});

app.use("/api/wardrobe", wardrobeRoutes);
app.use("/api/wardrobe", wardrobeImageRoutes);
app.use("/api/wardrobe-intelligence", wardrobeIntelligenceRoutes);
app.use("/api/outfits", outfitRoutes);

app.use(notFoundMiddleware);
app.use(errorMiddleware);

export default app;