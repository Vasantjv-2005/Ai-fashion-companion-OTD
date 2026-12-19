import type { Types } from "mongoose";
import type { FashionCLIPData } from "../../integrations/ai/ai.types";

export const CLOTHING_CATEGORIES = [
    "tops",
    "bottoms",
    "dresses",
    "outerwear",
    "shoes",
    "accessories",
    "activewear",
    "ethnic-wear",
    "other",
] as const;

export type ClothingCategory = (typeof CLOTHING_CATEGORIES)[number];

export const CLOTHING_SEASONS = [
    "spring",
    "summer",
    "autumn",
    "winter",
    "all-season",
] as const;

export type ClothingSeason = (typeof CLOTHING_SEASONS)[number];

export const CLOTHING_STYLES = [
    "casual",
    "formal",
    "smart-casual",
    "streetwear",
    "sporty",
    "traditional",
    "party",
    "minimalist",
    "other",
] as const;

export type ClothingStyle = (typeof CLOTHING_STYLES)[number];

export const CLOTHING_COLORS = [
    "black", "white", "gray", "navy", "blue", "light_blue",
    "teal", "green", "olive", "yellow", "orange", "red",
    "burgundy", "pink", "purple", "brown", "tan", "beige",
    "cream", "gold", "silver", "multicolor",
] as const;

export type ClothingColor = (typeof CLOTHING_COLORS)[number];

export const CLOTHING_FABRICS = [
    "cotton", "denim", "wool", "linen", "silk", "leather",
    "suede", "polyester", "nylon", "rayon", "viscose",
    "acrylic", "cashmere", "spandex", "canvas", "rubber",
    "synthetic_blend", "natural_blend", "other",
] as const;

export type ClothingFabric = (typeof CLOTHING_FABRICS)[number];

export const CLOTHING_PATTERNS = [
    "solid", "striped", "checked", "plaid", "polka_dot",
    "floral", "graphic", "abstract", "animal_print",
    "colorblock", "other",
] as const;

export type ClothingPattern = (typeof CLOTHING_PATTERNS)[number];

export const CLOTHING_OCCASIONS = [
    "everyday", "work", "business", "formal", "party",
    "wedding", "athletic", "travel", "outdoor", "lounge",
] as const;

export type ClothingOccasion = (typeof CLOTHING_OCCASIONS)[number];

export const SLEEVE_LENGTHS = [
    "sleeveless",
    "short",
    "three-quarter",
    "full",
    "not-applicable",
    "unknown",
] as const;

export type SleeveLength = (typeof SLEEVE_LENGTHS)[number];

export interface WardrobeItemAttributes {
    name: string;
    category: ClothingCategory;
    color: string;
    style: ClothingStyle;
    season: ClothingSeason[];

    secondaryColor?: ClothingColor | null;
    fabric?: ClothingFabric | null;
    pattern?: ClothingPattern | null;
    occasion?: ClothingOccasion | null;
    sleeveLength?: SleeveLength | null;

    brand?: string;
    notes?: string;
    imageFileId?: Types.ObjectId | string;
}

export interface CreateWardrobeItemInput
    extends WardrobeItemAttributes {}

export type UpdateWardrobeItemInput =
    Partial<WardrobeItemAttributes>;

export interface WardrobeItemResponse
    extends WardrobeItemAttributes {
    id: string;
    userId: string;
    createdAt: Date;
    updatedAt: Date;
}

export interface WardrobeListOptions {
    page?: number;
    limit?: number;
    category?: ClothingCategory;
    color?: string;
    style?: ClothingStyle;
    season?: ClothingSeason;
    search?: string;
    sortBy?: "createdAt" | "updatedAt" | "name";
    sortOrder?: "asc" | "desc";
}

export interface PaginatedWardrobeResponse {
    items: WardrobeItemResponse[];
    pagination: {
        page: number;
        limit: number;
        totalItems: number;
        totalPages: number;
    };
}

export interface ClothingAttributes {
    style: ClothingStyle | null;
    sleeveLength: SleeveLength;
    fabric: ClothingFabric | null;
    pattern: ClothingPattern | null;
    season: ClothingSeason | null;
    occasion: ClothingOccasion | null;
    brand: string | null;
}

export interface ClothingImageReference {
    imageUrl: string;
    storageKey: string;
}

export interface ClothingItemInference {
    name: string;
    category: ClothingCategory;
    color: ClothingColor | null;
    secondaryColor: ClothingColor | null;
    attributes: ClothingAttributes;
    confidence: number;
    rawPrediction: FashionCLIPData;
    modelVersion: string | null;
    requestId: string | null;
    image: ClothingImageReference | null;
}

export type ClothingReviewStatus =
    | "suggested"
    | "needs_attribute_review"
    | "needs_user_review";