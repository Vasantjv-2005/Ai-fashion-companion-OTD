import mongoose, { Types } from "mongoose";
import { WardrobeItem } from "../../models/WardrobeItem";

import type {
    CreateWardrobeItemInput,
    UpdateWardrobeItemInput,
    WardrobeItemResponse,
    WardrobeListOptions,
    PaginatedWardrobeResponse,
} from "./wardrobe.types";

export class WardrobeServiceError extends Error {
    constructor(
        message: string,
        public readonly statusCode: number,
    ) {
        super(message);
        this.name = "WardrobeServiceError";
    }
}

function validateId(value: string, label: string): Types.ObjectId {
    if (!/^[a-f\d]{24}$/i.test(value) ||
        !mongoose.isValidObjectId(value)) {
        throw new WardrobeServiceError(`Invalid ${label}.`, 400);
    }

    return new Types.ObjectId(value);
}

function escapeRegex(value: string): string {
    return value.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
}

function toResponse(item: any): WardrobeItemResponse {
    return {
        id: String(item._id),
        userId: String(item.userId),
        name: item.name,
        category: item.category,
        color: item.color,
        style: item.style,
        season: item.season,

        ...(item.secondaryColor !== undefined
            ? { secondaryColor: item.secondaryColor } : {}),
        ...(item.fabric !== undefined
            ? { fabric: item.fabric } : {}),
        ...(item.pattern !== undefined
            ? { pattern: item.pattern } : {}),
        ...(item.occasion !== undefined
            ? { occasion: item.occasion } : {}),
        ...(item.sleeveLength !== undefined
            ? { sleeveLength: item.sleeveLength } : {}),

        ...(item.brand !== undefined ? { brand: item.brand } : {}),
        ...(item.notes !== undefined ? { notes: item.notes } : {}),

        ...(item.imageFileId
            ? { imageFileId: String(item.imageFileId) }
            : {}),

        createdAt: item.createdAt,
        updatedAt: item.updatedAt,
    };
}

export async function createWardrobeItem(
    userId: string,
    input: CreateWardrobeItemInput,
): Promise<WardrobeItemResponse> {
    const ownerId = validateId(userId, "user ID");

    const item = await WardrobeItem.create({
        ...input,
        userId: ownerId,
    });

    return toResponse(item);
}

export async function getWardrobeItems(
    userId: string,
    options: WardrobeListOptions = {},
): Promise<PaginatedWardrobeResponse> {
    const ownerId = validateId(userId, "user ID");
    const page = Math.max(1, Math.floor(options.page ?? 1));
    const limit = Math.min(
        100,
        Math.max(1, Math.floor(options.limit ?? 20)),
    );

    const filter: Record<string, unknown> = {
        userId: ownerId,
    };

    if (options.category) filter.category = options.category;
    if (options.style) filter.style = options.style;
    if (options.season) filter.season = options.season;

    if (options.color) {
        filter.color = {
            $regex: escapeRegex(options.color),
            $options: "i",
        };
    }

    if (options.search) {
        const search = escapeRegex(options.search);

        filter.$or = [
            { name: { $regex: search, $options: "i" } },
            { brand: { $regex: search, $options: "i" } },
            { notes: { $regex: search, $options: "i" } },
        ];
    }

    const sortBy = options.sortBy ?? "createdAt";
    const sortOrder = options.sortOrder === "asc" ? 1 : -1;

    const [items, totalItems] = await Promise.all([
        WardrobeItem.find(filter)
            .sort({ [sortBy]: sortOrder })
            .skip((page - 1) * limit)
            .limit(limit)
            .lean()
            .exec(),

        WardrobeItem.countDocuments(filter).exec(),
    ]);

    return {
        items: items.map(toResponse),
        pagination: {
            page,
            limit,
            totalItems,
            totalPages: Math.ceil(totalItems / limit),
        },
    };
}

export async function getWardrobeItemById(
    userId: string,
    itemId: string,
): Promise<WardrobeItemResponse> {
    const ownerId = validateId(userId, "user ID");
    const id = validateId(itemId, "wardrobe item ID");

    const item = await WardrobeItem.findOne({
        _id: id,
        userId: ownerId,
    }).lean().exec();

    if (!item) {
        throw new WardrobeServiceError(
            "Wardrobe item not found.",
            404,
        );
    }

    return toResponse(item);
}

export async function updateWardrobeItem(
    userId: string,
    itemId: string,
    input: UpdateWardrobeItemInput,
): Promise<WardrobeItemResponse> {
    const ownerId = validateId(userId, "user ID");
    const id = validateId(itemId, "wardrobe item ID");

    if (Object.keys(input).length === 0) {
        throw new WardrobeServiceError(
            "Provide a field to update.",
            400,
        );
    }

    const item = await WardrobeItem.findOneAndUpdate(
        {
            _id: id,
            userId: ownerId,
        },
        { $set: input },
        {
            new: true,
            runValidators: true,
        },
    ).lean().exec();

    if (!item) {
        throw new WardrobeServiceError(
            "Wardrobe item not found.",
            404,
        );
    }

    return toResponse(item);
}

export async function deleteWardrobeItem(
    userId: string,
    itemId: string,
): Promise<void> {
    const ownerId = validateId(userId, "user ID");
    const id = validateId(itemId, "wardrobe item ID");

    const deleted = await WardrobeItem.findOneAndDelete({
        _id: id,
        userId: ownerId,
    }).exec();

    if (!deleted) {
        throw new WardrobeServiceError(
            "Wardrobe item not found.",
            404,
        );
    }
}