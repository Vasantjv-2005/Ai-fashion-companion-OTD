import mongoose, { Types } from "mongoose";
import { WardrobeItem } from "../../models/WardrobeItem";
import {
  saveImage,
  removeImage,
  GridFSServiceError,
  findWardrobeImageForOwner,
  wardrobeImageBelongsToOwner,
  deleteWardrobeImage,
} from "../../integrations/storage/gridfs.service";

export class WardrobeImageServiceError extends Error {
  constructor(message: string, public readonly statusCode: number) {
    super(message);
    this.name = "WardrobeImageServiceError";
  }
}

export interface WardrobeImageUploadInput {
  filename: string;
  contentType: string;
  buffer: Buffer;
}

export interface WardrobeImageUploadResult {
  itemId: string;
  image: {
    fileId: string;
    filename: string;
    contentType: string;
    size: number;
  };
}

function validateObjectId(value: string, label: string): Types.ObjectId {
  if (!mongoose.isValidObjectId(value)) {
    throw new WardrobeImageServiceError(`Invalid ${label}.`, 400);
  }
  return new Types.ObjectId(value);
}

export async function uploadWardrobeItemImage(
  userId: string,
  itemId: string,
  input: WardrobeImageUploadInput,
): Promise<WardrobeImageUploadResult> {
  const ownerId = validateObjectId(userId, "user ID");
  const wardrobeItemId = validateObjectId(itemId, "wardrobe item ID");

  const item = await WardrobeItem.findOne({
    _id: wardrobeItemId,
    userId: ownerId,
  });

  if (!item) {
    throw new WardrobeImageServiceError("Wardrobe item not found.", 404);
  }

  let uploadedImage: Awaited<ReturnType<typeof saveImage>>;
  try {
    uploadedImage = await saveImage(input);
  } catch (error: unknown) {
    if (error instanceof GridFSServiceError) {
      throw new WardrobeImageServiceError(error.message, error.statusCode);
    }
    throw new WardrobeImageServiceError("Image upload failed.", 500);
  }

  const previousImageId = item.imageFileId;

  try {
    item.imageFileId = new Types.ObjectId(uploadedImage.fileId);
    await item.save();
  } catch {
    try {
      await removeImage(uploadedImage.fileId);
    } catch {
      // Keep the original database error.
    }
    throw new WardrobeImageServiceError(
      "Image was uploaded, but could not be attached to the wardrobe item.",
      500,
    );
  }

  if (previousImageId) {
    try {
      await removeImage(previousImageId.toString());
    } catch {
      // The new image is already attached.
    }
  }

  return {
    itemId: item.id,
    image: uploadedImage,
  };
}

export async function deleteWardrobeItemImage(
  userId: string,
  itemId: string,
): Promise<void> {
  const ownerId = validateObjectId(userId, "user ID");
  const wardrobeItemId = validateObjectId(itemId, "wardrobe item ID");

  const item = await WardrobeItem.findOne({
    _id: wardrobeItemId,
    userId: ownerId,
  });

  if (!item) {
    throw new WardrobeImageServiceError("Wardrobe item not found.", 404);
  }
  if (!item.imageFileId) {
    throw new WardrobeImageServiceError("This wardrobe item has no image.", 404);
  }

  try {
    await removeImage(item.imageFileId.toString());
  } catch (error: unknown) {
    if (error instanceof GridFSServiceError) {
      throw new WardrobeImageServiceError(error.message, error.statusCode);
    }
    throw new WardrobeImageServiceError("Unable to delete the wardrobe image.", 500);
  }

  item.imageFileId = undefined;
  await item.save();
}

export async function getWardrobeImageForUser(fileId: string, userId: string) {
  if (!mongoose.isValidObjectId(fileId)) return null;
  return findWardrobeImageForOwner(fileId, userId);
}

export async function wardrobeImageIsOwnedByUser(
  fileId: string,
  userId: string,
): Promise<boolean> {
  return wardrobeImageBelongsToOwner(fileId, userId);
}

export async function deleteWardrobeImageForUser(
  fileId: string,
  userId: string,
): Promise<void> {
  if (!(await wardrobeImageIsOwnedByUser(fileId, userId))) {
    throw new WardrobeImageServiceError("Image not found.", 404);
  }
  await deleteWardrobeImage(fileId);
}