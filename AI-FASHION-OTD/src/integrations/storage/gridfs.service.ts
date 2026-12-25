import mongoose from "mongoose";
import { randomUUID } from "node:crypto";
import { extname } from "node:path";
import {
  deleteImage,
  downloadImage,
  getGridFSBucket,
  uploadImage,
} from "../../config/gridfs";
import type {
  GridFSBucketReadStream,
  GridFSBucketWriteStream,
} from "mongodb";

const MAX_IMAGE_SIZE_BYTES = 5 * 1024 * 1024;
const ALLOWED_IMAGE_TYPES = new Set(["image/jpeg", "image/png", "image/webp"]);

export class GridFSServiceError extends Error {
  constructor(
    message: string,
    public readonly statusCode = 500,
  ) {
    super(message);
    this.name = "GridFSServiceError";
  }
}

export interface ImageUploadInput {
  filename: string;
  contentType: string;
  buffer: Buffer;
}

export interface ImageUploadResult {
  fileId: string;
  filename: string;
  contentType: string;
  size: number;
}

function validateImage(input: ImageUploadInput): void {
  if (!input.filename.trim()) {
    throw new GridFSServiceError("Image filename is required.", 400);
  }
  if (!ALLOWED_IMAGE_TYPES.has(input.contentType.toLowerCase())) {
    throw new GridFSServiceError("Only JPEG, PNG, and WebP images are allowed.", 415);
  }
  if (!Buffer.isBuffer(input.buffer) || input.buffer.length === 0) {
    throw new GridFSServiceError("The uploaded image is empty.", 400);
  }
  if (input.buffer.length > MAX_IMAGE_SIZE_BYTES) {
    throw new GridFSServiceError("Image size must not exceed 5 MB.", 413);
  }
}

export async function saveImage(input: ImageUploadInput): Promise<ImageUploadResult> {
  validateImage(input);

  return new Promise((resolve, reject) => {
    const contentType = input.contentType.toLowerCase();
    const stream: GridFSBucketWriteStream = uploadImage(input.filename.trim(), contentType);

    stream.once("error", (error: Error) => {
      reject(new GridFSServiceError(`Image upload failed: ${error.message}`, 500));
    });

    stream.once("finish", () => {
      resolve({
        fileId: stream.id.toString(),
        filename: input.filename.trim(),
        contentType,
        size: input.buffer.length,
      });
    });

    stream.end(input.buffer);
  });
}

export function getImageStream(fileId: string): GridFSBucketReadStream {
  try {
    return downloadImage(fileId);
  } catch {
    throw new GridFSServiceError("Unable to open the requested image.", 400);
  }
}

export async function removeImage(fileId: string): Promise<void> {
  if (!fileId.trim()) {
    throw new GridFSServiceError("Image file ID is required.", 400);
  }

  try {
    await deleteImage(fileId);
  } catch (error: unknown) {
    if (error instanceof Error && error.message === "FileNotFound") {
      throw new GridFSServiceError("Image file was not found.", 404);
    }
    throw new GridFSServiceError("Unable to delete the requested image.", 500);
  }
}

export async function saveWardrobeImage(
  buffer: Buffer,
  originalName: string,
  contentType: string,
  ownerId: string,
): Promise<{ storageKey: string }> {
  if (!buffer.length) throw new GridFSServiceError("Cannot store an empty image.", 400);

  const normalizedType = contentType.toLowerCase();
  if (!ALLOWED_IMAGE_TYPES.has(normalizedType)) {
    throw new GridFSServiceError("Unsupported image content type.", 415);
  }

  const filename = `${randomUUID()}${extname(originalName).toLowerCase()}`;
  const upload = getGridFSBucket().openUploadStream(filename, {
    metadata: { ownerId, originalName, contentType: normalizedType },
  });

  await new Promise<void>((resolve, reject) => {
    upload.once("finish", resolve);
    upload.once("error", reject);
    upload.end(buffer);
  });

  return { storageKey: upload.id.toString() };
}

export async function findWardrobeImageForOwner(storageKey: string, ownerId: string) {
  if (!mongoose.isValidObjectId(storageKey)) return null;

  const id = new mongoose.Types.ObjectId(storageKey);
  const bucket = getGridFSBucket();
  const file = (await bucket.find({ _id: id }).toArray())[0];

  if (!file || file.metadata?.ownerId !== ownerId) return null;

  const storedContentType = file.metadata?.contentType;
  return {
    stream: bucket.openDownloadStream(id),
    contentType:
      typeof storedContentType === "string"
        ? storedContentType
        : "application/octet-stream",
  };
}

export async function deleteWardrobeImage(storageKey: string): Promise<void> {
  if (mongoose.isValidObjectId(storageKey)) {
    await getGridFSBucket().delete(new mongoose.Types.ObjectId(storageKey));
  }
}

export async function wardrobeImageBelongsToOwner(
  storageKey: string,
  ownerId: string,
): Promise<boolean> {
  if (!mongoose.isValidObjectId(storageKey)) return false;

  const id = new mongoose.Types.ObjectId(storageKey);
  const files = await getGridFSBucket().find({ _id: id }).toArray();
  return files[0]?.metadata?.ownerId === ownerId;
}