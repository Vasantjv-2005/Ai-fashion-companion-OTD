import express from "express";
import helmet from "helmet";
import cookieParser from "cookie-parser";
import morgan from "morgan";

import corsMiddleware from "./config/cors";
import wardrobeIntelligenceRoutes from "./modules/wardrobe-intelligence/wardrobe-intelligence.routes";
import { notFoundMiddleware } from "./middlewares/not-found.middleware";
import { errorMiddleware } from "./middlewares/error.middleware";
import wardrobeImageRoutes from "./modules/wardrobe/wardrobe-image.routes";

export const app = express();
app.set("trust proxy", 1);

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

app.use("/api/wardrobe", wardrobeIntelligenceRoutes);
app.use("/api/wardrobe", wardrobeImageRoutes);

app.use(notFoundMiddleware);
app.use(errorMiddleware);

export default app;