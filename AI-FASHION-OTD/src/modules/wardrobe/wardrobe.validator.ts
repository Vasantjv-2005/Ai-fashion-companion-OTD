import { z } from "zod";

import {
    CLOTHING_CATEGORIES,
    CLOTHING_SEASONS,
    CLOTHING_STYLES,
    CLOTHING_COLORS,
    CLOTHING_FABRICS,
    CLOTHING_PATTERNS,
    CLOTHING_OCCASIONS,
    SLEEVE_LENGTHS,
} from "./wardrobe.types";

const nameSchema = z
    .string()
    .trim()
    .min(1, "Clothing item name is required.")
    .max(100, "Name must not exceed 100 characters.");

const colorSchema = z
    .string()
    .trim()
    .min(1, "Color is required.")
    .max(50, "Color must not exceed 50 characters.");

const brandSchema = z
    .string()
    .trim()
    .max(100)
    .optional();

const notesSchema = z
    .string()
    .trim()
    .max(1000)
    .optional();

const imageFileIdSchema = z
    .string()
    .trim()
    .regex(/^[a-f\d]{24}$/i, "Invalid image file ID.")
    .optional();

const seasonSchema = z
    .array(z.enum(CLOTHING_SEASONS))
    .min(1, "Select at least one season.")
    .max(CLOTHING_SEASONS.length)
    .refine(
        (seasons) => new Set(seasons).size === seasons.length,
        "Duplicate seasons are not allowed.",
    );

const optionalAttributes = {
    secondaryColor: z.enum(CLOTHING_COLORS).nullable().optional(),
    fabric: z.enum(CLOTHING_FABRICS).nullable().optional(),
    pattern: z.enum(CLOTHING_PATTERNS).nullable().optional(),
    occasion: z.enum(CLOTHING_OCCASIONS).nullable().optional(),
    sleeveLength: z.enum(SLEEVE_LENGTHS).nullable().optional(),
};

export const createWardrobeItemSchema = z
    .object({
        name: nameSchema,
        category: z.enum(CLOTHING_CATEGORIES),
        color: colorSchema,
        style: z.enum(CLOTHING_STYLES),
        season: seasonSchema,
        ...optionalAttributes,
        brand: brandSchema,
        notes: notesSchema,
        imageFileId: imageFileIdSchema,
    })
    .strict();

export const updateWardrobeItemSchema = z
    .object({
        name: nameSchema.optional(),
        category: z.enum(CLOTHING_CATEGORIES).optional(),
        color: colorSchema.optional(),
        style: z.enum(CLOTHING_STYLES).optional(),
        season: seasonSchema.optional(),
        ...optionalAttributes,
        brand: brandSchema,
        notes: notesSchema,
        imageFileId: imageFileIdSchema,
    })
    .strict()
    .refine(
        (data) => Object.keys(data).length > 0,
        "Provide at least one field to update.",
    );

export const wardrobeItemIdSchema = z
    .string()
    .trim()
    .regex(/^[a-f\d]{24}$/i, "Invalid wardrobe item ID.");

export const wardrobeListQuerySchema = z
    .object({
        page: z.coerce.number().int().min(1).default(1),
        limit: z.coerce.number().int().min(1).max(100).default(20),
        category: z.enum(CLOTHING_CATEGORIES).optional(),
        color: z.string().trim().max(50).optional(),
        style: z.enum(CLOTHING_STYLES).optional(),
        season: z.enum(CLOTHING_SEASONS).optional(),
        search: z.string().trim().max(100).optional(),
        sortBy: z
            .enum(["createdAt", "updatedAt", "name"])
            .default("createdAt"),
        sortOrder: z.enum(["asc", "desc"]).default("desc"),
    })
    .strict();

export type CreateWardrobeItemValidated =
    z.infer<typeof createWardrobeItemSchema>;

export type UpdateWardrobeItemValidated =
    z.infer<typeof updateWardrobeItemSchema>;

export type WardrobeListQueryValidated =
    z.infer<typeof wardrobeListQuerySchema>;

export function validateCreateWardrobeItem(input: unknown) {
    return createWardrobeItemSchema.safeParse(input);
}

export function validateUpdateWardrobeItem(input: unknown) {
    return updateWardrobeItemSchema.safeParse(input);
}

export function validateWardrobeItemId(input: unknown) {
    return wardrobeItemIdSchema.safeParse(input);
}

export function validateWardrobeListQuery(input: unknown) {
    return wardrobeListQuerySchema.safeParse(input);
}