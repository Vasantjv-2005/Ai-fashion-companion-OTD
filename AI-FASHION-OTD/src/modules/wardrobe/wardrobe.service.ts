import { WardrobeItem } from "../../models/WardrobeItem";
import type { ClothingItemInference } from "./wardrobe.types";

export async function createWardrobeItem(
    userId: string,
    inference: ClothingItemInference,
) {
    if (!inference.color) {
        throw new Error("A color must be confirmed before saving this item.");
    }

    const imageStorageKey = inference.image?.storageKey ?? null;
    const imageUrl = imageStorageKey
        ? `/api/wardrobe/images/${encodeURIComponent(imageStorageKey)}`
        : null;

    const item = await WardrobeItem.create({
        name: inference.name.trim(),
        category: inference.category,
        color: inference.color.trim().toLowerCase(),
        secondary_color: inference.secondaryColor,
        fabric: inference.attributes.fabric,
        pattern: inference.attributes.pattern,
        style: inference.attributes.style,
        season: inference.attributes.season,
        occasion: inference.attributes.occasion,
        brand: inference.attributes.brand,
        image_url: imageUrl,
        image_storage_key: imageStorageKey,
        user_id: userId,
    });

    return item;
}