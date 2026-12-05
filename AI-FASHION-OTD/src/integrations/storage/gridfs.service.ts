import mongoose from "mongoose";
import { randomUUID } from "node:crypto";
import { extname } from "node:path";
import { getGridFSBucket } from "../../config/gridfs";

const ALLOWED_IMAGE_TYPES = new Set([
    "image/jpeg",
    "image/png",
    "image/webp",
]);

export async function saveWardrobeImage(
    buffer: Buffer,
    originalName: string,
    contentType: string,
    ownerId: string,
): Promise<{ storageKey: string }> {
    if (!buffer.length) {
        throw new Error("Cannot store an empty image.");
    }

    const normalizedType = contentType.toLowerCase();

    if (!ALLOWED_IMAGE_TYPES.has(normalizedType)) {
        throw new Error("Unsupported image content type.");
    }

    const filename = `${randomUUID()}${extname(originalName).toLowerCase()}`;

    const upload = getGridFSBucket().openUploadStream(filename, {
        metadata: {
            ownerId,
            originalName,
            contentType: normalizedType,
        },
    });

    await new Promise<void>((resolve, reject) => {
        upload.once("finish", resolve);
        upload.once("error", reject);
        upload.end(buffer);
    });

    return { storageKey: upload.id.toString() };
}

export async function findWardrobeImageForOwner(
    storageKey: string,
    ownerId: string,
) {
    if (!mongoose.isValidObjectId(storageKey)) {
        return null;
    }

    const id = new mongoose.Types.ObjectId(storageKey);
    const bucket = getGridFSBucket();
    const files = await bucket.find({ _id: id }).toArray();
    const file = files[0];

    if (!file || file.metadata?.ownerId !== ownerId) {
        return null;
    }

    const storedContentType = file.metadata?.contentType;

    return {
        stream: bucket.openDownloadStream(id),
        contentType:
            typeof storedContentType === "string"
                ? storedContentType
                : "application/octet-stream",
    };
}

export async function deleteWardrobeImage(
    storageKey: string,
): Promise<void> {
    if (mongoose.isValidObjectId(storageKey)) {
        await getGridFSBucket().delete(
            new mongoose.Types.ObjectId(storageKey),
        );
    }
}

export async function wardrobeImageBelongsToOwner(
    storageKey: string,
    ownerId: string,
): Promise<boolean> {
    if (!mongoose.isValidObjectId(storageKey)) {
        return false;
    }

    const id = new mongoose.Types.ObjectId(storageKey);
    const files = await getGridFSBucket().find({ _id: id }).toArray();

    return files[0]?.metadata?.ownerId === ownerId;
}