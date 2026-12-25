import type { Request, RequestHandler } from "express";
import jwt, { type JwtPayload } from "jsonwebtoken";
import { env } from "../config/env";

export interface AuthenticatedRequest extends Request {
    user?: {
        id: string;
        email: string;
    };
}

export const authMiddleware: RequestHandler = (req, res, next) => {
    const authorization = req.headers.authorization;

    if (!authorization?.startsWith("Bearer ")) {
        res.status(401).json({
            success: false,
            message: "Authentication is required.",
        });
        return;
    }

    const token = authorization.slice("Bearer ".length).trim();

    if (!token) {
        res.status(401).json({
            success: false,
            message: "Authentication is required.",
        });
        return;
    }

    try {
        const secret = process.env.JWT_ACCESS_SECRET || env.JWT_ACCESS_SECRET;
        const decoded = jwt.verify(token, secret, {
            algorithms: ["HS256"],
        });

        if (typeof decoded === "string") {
            res.status(401).json({
                success: false,
                message: "Invalid access token.",
            });
            return;
        }

        const claims = decoded as JwtPayload;

        if (claims.type !== undefined && claims.type !== "access") {
            res.status(401).json({
                success: false,
                message: "Invalid access token.",
            });
            return;
        }

        const possibleIds = [
            claims.sub,
            claims.userId,
            claims.id,
            claims._id,
        ];
        const userId = possibleIds.find(
            (value): value is string =>
                typeof value === "string" && value.length > 0,
        );

        if (!userId || typeof claims.email !== "string") {
            res.status(401).json({
                success: false,
                message: "Access token is missing required user details.",
            });
            return;
        }

        const authenticatedReq = req as AuthenticatedRequest;
        authenticatedReq.user = {
            id: userId,
            email: claims.email,
        };

        next();
    } catch {
        res.status(401).json({
            success: false,
            message: "Invalid or expired access token.",
        });
    }
};