import { predictClothing } from "../../integrations/ai/ai.client";
import { mapFashionCLIPResponse } from "./clothing-mapping";

import type {
    ClothingItemInference,
    ClothingImageReference,
    ClothingReviewStatus,
} from "../wardrobe/wardrobe.types";

export function getReviewStatus(): ClothingReviewStatus {
    return "needs_user_review";
}

export async function inferClothingFromImage(
    imageBuffer: Buffer,
    mimeType: string,
    image: ClothingImageReference | null = null,
): Promise<ClothingItemInference> {
    const aiResponse = await predictClothing(imageBuffer, mimeType);
    return mapFashionCLIPResponse(aiResponse, image);
}

export function prepareClothingInference(
    inference: ClothingItemInference,
): ClothingItemInference {
    return {
        ...inference,
        name: inference.name.trim(),
    };
}