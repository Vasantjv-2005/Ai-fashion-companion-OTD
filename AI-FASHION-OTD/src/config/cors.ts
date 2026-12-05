import type { RequestHandler } from "express";
import { env } from "./env";

const corsMiddleware: RequestHandler = (req, res, next) => {
  const origin = req.headers.origin;
  const allowedOrigin = env.FRONTEND_URL;

  if (origin === allowedOrigin) {
    res.header("Access-Control-Allow-Origin", origin);
    res.header("Access-Control-Allow-Credentials", "true");
    res.header(
      "Access-Control-Allow-Methods",
      "GET, POST, PUT, PATCH, DELETE, OPTIONS",
    );
    res.header(
      "Access-Control-Allow-Headers",
      "Content-Type, Authorization",
    );
    res.header("Vary", "Origin");
  }

  if (req.method === "OPTIONS") {
    res.sendStatus(204);
    return;
  }

  next();
};

export default corsMiddleware;