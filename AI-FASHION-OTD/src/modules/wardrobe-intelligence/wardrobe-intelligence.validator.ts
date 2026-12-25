import { z } from "zod";

import {
  CLOTHING_CATEGORIES,
  CLOTHING_COLORS,
  CLOTHING_FABRICS,
  CLOTHING_OCCASIONS,
  CLOTHING_PATTERNS,
  CLOTHING_SEASONS,
  CLOTHING_STYLES,
} from "../wardrobe/wardrobe.types";
import { objectIdSchema } from "../../validators/common.validator";
import {
  WARDROBE_GAP_PRIORITIES,
  WARDROBE_GAP_STATUSES,
} from "../../models/WardrobeGap";
import { WARDROBE_USAGE_OCCASIONS } from "../../models/WardrobeUsage";

const score100 = z.number().finite().min(0).max(100);

const rawPredictionSchema = z.object({
  category: z.string().trim().min(1),
  color: z.string().trim().min(1),
  secondaryColor: z.string().nullable(),
  attributes: z.object({
    material: z.string().nullable().optional(),
    pattern: z.string().nullable().optional(),
    occasion: z.string().nullable().optional(),
    sleeve: z.string().nullable().optional(),
    neckline: z.string().nullable().optional(),
  }),
  confidenceScores: z.object({
    category: score100,
    pattern: score100,
    occasion: score100,
    material: score100,
  }),
  materialMatches: z.array(
    z.object({
      material: z.string().trim().min(1),
      match_score: score100,
    }),
  ),
  colorRGB: z.tuple([
    z.number().int().min(0).max(255),
    z.number().int().min(0).max(255),
    z.number().int().min(0).max(255),
  ]),
});

export const clothingInferenceSchema = z.object({
  name: z.string().trim().min(1).max(120),
  category: z.enum(CLOTHING_CATEGORIES),
  color: z.enum(CLOTHING_COLORS).nullable(),
  secondaryColor: z.enum(CLOTHING_COLORS).nullable(),

  attributes: z.object({
    style: z.enum(CLOTHING_STYLES).nullable(),
    sleeveLength: z.enum([
      "sleeveless",
      "short",
      "three-quarter",
      "full",
      "not-applicable",
      "unknown",
    ]),
    fabric: z.enum(CLOTHING_FABRICS).nullable(),
    pattern: z.enum(CLOTHING_PATTERNS).nullable(),
    season: z.enum(CLOTHING_SEASONS).nullable(),
    occasion: z.enum(CLOTHING_OCCASIONS).nullable(),
    brand: z.string().nullable(),
  }),

  confidence: z.number().finite().min(0).max(1),
  rawPrediction: rawPredictionSchema,
  modelVersion: z.string().nullable(),
  requestId: z.string().nullable(),
  image: z
    .object({
      imageUrl: z.string().url(),
      storageKey: z.string().min(1),
    })
    .nullable(),
});

export function validateClothingInference(data: unknown) {
  return clothingInferenceSchema.safeParse(data);
}

export const logUsageSchema = z.object({
  wardrobeItemId: objectIdSchema,
  outfitId: objectIdSchema.optional(),
  eventId: objectIdSchema.optional(),
  occasion: z.enum(WARDROBE_USAGE_OCCASIONS).optional().default("daily"),
  usedAt: z
    .union([z.string().datetime(), z.date()])
    .optional()
    .transform((date) => (date ? new Date(date) : new Date())),
  notes: z.string().trim().max(1000).optional(),
});

export const updateGapStatusSchema = z.object({
  status: z.enum(WARDROBE_GAP_STATUSES),
});

export const gapQuerySchema = z.object({
  status: z.enum(WARDROBE_GAP_STATUSES).optional(),
  priority: z.enum(WARDROBE_GAP_PRIORITIES).optional(),
  category: z.string().trim().max(100).optional(),
});

export type LogUsageDto = z.infer<typeof logUsageSchema>;
export type UpdateGapStatusDto = z.infer<typeof updateGapStatusSchema>;
export type GapQueryDto = z.infer<typeof gapQuerySchema>;

export function validateLogUsage(data: unknown) {
  return logUsageSchema.safeParse(data);
}

export function validateUpdateGapStatus(data: unknown) {
  return updateGapStatusSchema.safeParse(data);
}

export function validateGapQuery(data: unknown) {
  return gapQuerySchema.safeParse(data);
}