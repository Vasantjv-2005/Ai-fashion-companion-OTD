import type { Request, RequestHandler } from "express";
import jwt, { type JwtPayload } from "jsonwebtoken";
import { env } from "../config/env";

type AuthenticatedRequest = Request & {
  user?: { id: string };
};

export const authMiddleware: RequestHandler = (req, res, next) => {
  const authorization = req.headers.authorization;

  if (!authorization?.startsWith("Bearer ")) {
    res.status(401).json({
      success: false,
      message: "Authentication required.",
    });
    return;
  }

  const token = authorization.slice("Bearer ".length);

  try {
    const decoded = jwt.verify(token, env.JWT_ACCESS_SECRET);

    if (typeof decoded === "string") {
      res.status(401).json({
        success: false,
        message: "Invalid access token.",
      });
      return;
    }

    const claims = decoded as JwtPayload;
    const userId = claims.userId ?? claims.id ?? claims._id ?? claims.sub;

    if (typeof userId !== "string" || !userId) {
      res.status(401).json({
        success: false,
        message: "Access token has no user ID.",
      });
      return;
    }

    (req as AuthenticatedRequest).user = { id: userId };
    next();
  } catch {
    res.status(401).json({
      success: false,
      message: "Invalid or expired access token.",
    });
  }
};