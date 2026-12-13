import mongoose, { Types } from "mongoose";
import { WardrobeItem } from "../../models/WardrobeItem";
import {
    saveWardrobeImage,
    deleteWardrobeImage,
    findWardrobeImageForOwner,
    wardrobeImageBelongsToOwner,
} from "../../integrations/storage/gridfs.service";

export class WardrobeImageServiceError extends Error {
    constructor(message: string, public readonly statusCode: number) {
        super(message);
        this.name = "WardrobeImageServiceError";
    }
}

export async function uploadWardrobeItemImage(
    userId: string,
    itemId: string,
    file: { buffer: Buffer; filename: string; contentType: string },
) {
    if (!mongoose.isValidObjectId(userId) || !mongoose.isValidObjectId(itemId)) {
        throw new WardrobeImageServiceError("Invalid user or item ID.", 400);
    }

    const item = await WardrobeItem.findOne({
        _id: new Types.ObjectId(itemId),
        userId: new Types.ObjectId(userId),
    });

    if (!item) throw new WardrobeImageServiceError("Wardrobe item not found.", 404);

    const uploaded = await saveWardrobeImage(
        file.buffer,
        file.filename,
        file.contentType,
        userId,
    );

    const previousId = item.imageFileId?.toString();

    try {
        item.imageFileId = new Types.ObjectId(uploaded.storageKey);
        await item.save();
    } catch {
        await deleteWardrobeImage(uploaded.storageKey).catch(() => undefined);
        throw new WardrobeImageServiceError("Could not attach the uploaded image.", 500);
    }

    if (previousId) {
        await deleteWardrobeImage(previousId).catch(() => undefined);
    }

    return {
        itemId: item.id,
        image: {
            fileId: uploaded.storageKey,
            filename: file.filename,
            contentType: file.contentType,
            size: file.buffer.length,
        },
    };
}

export async function deleteWardrobeItemImage(
    userId: string,
    itemId: string,
): Promise<void> {
    if (!mongoose.isValidObjectId(userId) || !mongoose.isValidObjectId(itemId)) {
        throw new WardrobeImageServiceError("Invalid user or item ID.", 400);
    }

    const item = await WardrobeItem.findOne({
        _id: new Types.ObjectId(itemId),
        userId: new Types.ObjectId(userId),
    });

    if (!item) throw new WardrobeImageServiceError("Wardrobe item not found.", 404);
    if (!item.imageFileId) throw new WardrobeImageServiceError("This item has no image.", 404);

    await deleteWardrobeImage(item.imageFileId.toString());
    item.imageFileId = undefined;
    await item.save();
}

export async function getWardrobeImageForUser(
    fileId: string,
    userId: string,
) {
    if (!mongoose.isValidObjectId(fileId)) return null;
    return findWardrobeImageForOwner(fileId, userId);
}

export async function wardrobeImageIsOwnedByUser(
    fileId: string,
    userId: string,
): Promise<boolean> {
    return wardrobeImageBelongsToOwner(fileId, userId);
}