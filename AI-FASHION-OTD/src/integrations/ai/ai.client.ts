import { env } from "../../config/env";
import type {
    FashionCLIPData,
    FashionCLIPResponse,
} from "./ai.types";

function isRecord(value: unknown): value is Record<string, unknown> {
    return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isNumber(value: unknown): value is number {
    return typeof value === "number" && Number.isFinite(value);
}

function validateFashionCLIPResponse(data: unknown): FashionCLIPResponse {
    if (!isRecord(data) || data.status !== "success" || !isRecord(data.data)) {
        throw new Error("FashionCLIP returned an invalid response.");
    }

    const result = data.data;

    if (
        typeof result.category !== "string" ||
        typeof result.color !== "string" ||
        !(result.secondaryColor === null || typeof result.secondaryColor === "string") ||
        !isRecord(result.attributes) ||
        !isRecord(result.confidenceScores) ||
        !Array.isArray(result.materialMatches) ||
        !Array.isArray(result.colorRGB) ||
        result.colorRGB.length !== 3 ||
        !result.colorRGB.every(
            (value) => Number.isInteger(value) && value >= 0 && value <= 255,
        )
    ) {
        throw new Error("FashionCLIP response is missing required fields.");
    }

    for (const key of ["material", "pattern", "occasion", "sleeve", "neckline"]) {
        const value = result.attributes[key];

        if (value !== undefined && value !== null && typeof value !== "string") {
            throw new Error(`FashionCLIP returned an invalid attribute: ${key}.`);
        }
    }

    for (const key of ["category", "pattern", "occasion", "material"]) {
        if (!isNumber(result.confidenceScores[key])) {
            throw new Error(`FashionCLIP returned an invalid ${key} score.`);
        }
    }

    for (const match of result.materialMatches) {
        if (
            !isRecord(match) ||
            typeof match.material !== "string" ||
            !isNumber(match.match_score)
        ) {
            throw new Error("FashionCLIP returned an invalid material match.");
        }
    }

    return data as unknown as FashionCLIPResponse;
}

export async function predictClothing(
    imageBuffer: Buffer,
    mimeType: string,
): Promise<FashionCLIPResponse> {
    const serviceURL = env.AI_SERVICE_URL;

    if (!serviceURL) {
        throw new Error("AI_SERVICE_URL is not configured.");
    }

    const extension =
        mimeType === "image/png" ? "png" :
        mimeType === "image/jpeg" ? "jpg" :
        null;

    if (!extension) {
        throw new Error("FashionCLIP accepts JPEG and PNG images only.");
    }

    const formData = new FormData();
    const imageBlob = new Blob([new Uint8Array(imageBuffer)], { type: mimeType });

    formData.append("file", imageBlob, `clothing-image.${extension}`);

    let response: Response;

    try {
        response = await fetch(
            `${serviceURL.replace(/\/+$/, "")}/predict`,
            {
                method: "POST",
                body: formData,
                signal: AbortSignal.timeout(env.AI_SERVICE_TIMEOUT_MS),
            },
        );
    } catch {
        throw new Error("Unable to connect to the FashionCLIP service.");
    }

    if (!response.ok) {
        throw new Error(`FashionCLIP service returned HTTP ${response.status}.`);
    }

    let result: unknown;

    try {
        result = await response.json();
    } catch {
        throw new Error("FashionCLIP service returned invalid JSON.");
    }

    return validateFashionCLIPResponse(result);
}