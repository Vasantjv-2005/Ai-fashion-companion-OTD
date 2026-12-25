import { env } from "../../config/env";
import type { FashionCLIPResponse } from "./ai.types";

export class AIClientError extends Error {
  constructor(
    message: string,
    public readonly statusCode: number = 502,
  ) {
    super(message);
    this.name = "AIClientError";
  }
}

interface AIRequestOptions {
  timeoutMs?: number;
  headers?: Record<string, string>;
}

function getAIServiceURL(): string {
  const serviceURL = env.AI_SERVICE_URL;

  if (!serviceURL) {
    throw new AIClientError("AI_SERVICE_URL is not configured.", 503);
  }

  return serviceURL.replace(/\/+$/, "");
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function isNumber(value: unknown): value is number {
  return typeof value === "number" && Number.isFinite(value);
}

function validateFashionCLIPResponse(data: unknown): FashionCLIPResponse {
  if (!isRecord(data) || data.status !== "success" || !isRecord(data.data)) {
    throw new AIClientError("FashionCLIP returned an invalid response.");
  }

  const result = data.data;

  if (
    typeof result.category !== "string" ||
    typeof result.color !== "string" ||
    !(result.secondaryColor === null || typeof result.secondaryColor === "string") ||
    !isRecord(result.attributes) ||
    !isRecord(result.confidenceScores) ||
    !Array.isArray(result.materialMatches) ||
    !Array.isArray(result.colorRGB) ||
    result.colorRGB.length !== 3 ||
    !result.colorRGB.every(
      (value) =>
        Number.isInteger(value) &&
        typeof value === "number" &&
        value >= 0 &&
        value <= 255,
    )
  ) {
    throw new AIClientError("FashionCLIP response is missing required fields.");
  }

  for (const key of ["material", "pattern", "occasion", "sleeve", "neckline"]) {
    const value = result.attributes[key];
    if (value !== undefined && value !== null && typeof value !== "string") {
      throw new AIClientError(`FashionCLIP returned an invalid attribute: ${key}.`);
    }
  }

  for (const key of ["category", "pattern", "occasion", "material"]) {
    if (!isNumber(result.confidenceScores[key])) {
      throw new AIClientError(`FashionCLIP returned an invalid ${key} score.`);
    }
  }

  for (const match of result.materialMatches) {
    if (
      !isRecord(match) ||
      typeof match.material !== "string" ||
      !isNumber(match.match_score)
    ) {
      throw new AIClientError("FashionCLIP returned an invalid material match.");
    }
  }

  return data as unknown as FashionCLIPResponse;
}

export async function aiRequest<TResponse>(
  endpoint: string,
  payload: unknown,
  options: AIRequestOptions = {},
): Promise<TResponse> {
  if (!endpoint.trim()) {
    throw new AIClientError("AI endpoint is required.", 400);
  }

  const normalizedEndpoint = endpoint.replace(/^\/+/, "");
  if (normalizedEndpoint.split("/").includes("..")) {
    throw new AIClientError("Invalid AI endpoint.", 400);
  }

  const timeoutMs = options.timeoutMs ?? env.AI_SERVICE_TIMEOUT_MS;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const response = await fetch(`${getAIServiceURL()}/${normalizedEndpoint}`, {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
        Accept: "application/json",
        ...options.headers,
      },
      body: JSON.stringify(payload),
      signal: controller.signal,
    });

    if (!response.ok) {
      throw new AIClientError(`AI service returned HTTP ${response.status}.`);
    }

    try {
      return (await response.json()) as TResponse;
    } catch {
      throw new AIClientError("AI service returned an invalid JSON response.");
    }
  } catch (error: unknown) {
    if (error instanceof AIClientError) throw error;
    if (error instanceof Error && error.name === "AbortError") {
      throw new AIClientError("AI service request timed out.", 504);
    }
    throw new AIClientError("Unable to connect to the AI service.", 503);
  } finally {
    clearTimeout(timeout);
  }
}

export async function predictClothing(
  imageBuffer: Buffer,
  mimeType: string,
): Promise<FashionCLIPResponse> {
  const extension =
    mimeType === "image/png" ? "png" : mimeType === "image/jpeg" ? "jpg" : null;

  if (!extension) {
    throw new AIClientError("FashionCLIP accepts JPEG and PNG images only.", 400);
  }

  const formData = new FormData();
  const imageBlob = new Blob([new Uint8Array(imageBuffer)], { type: mimeType });
  formData.append("file", imageBlob, `clothing-image.${extension}`);

  let response: Response;
  try {
    response = await fetch(`${getAIServiceURL()}/predict`, {
      method: "POST",
      body: formData,
      signal: AbortSignal.timeout(env.AI_SERVICE_TIMEOUT_MS),
    });
  } catch (error: unknown) {
    if (error instanceof Error && error.name === "TimeoutError") {
      throw new AIClientError("FashionCLIP request timed out.", 504);
    }
    throw new AIClientError("Unable to connect to the FashionCLIP service.", 503);
  }

  if (!response.ok) {
    throw new AIClientError(
      `FashionCLIP service returned HTTP ${response.status}.`,
    );
  }

  let result: unknown;
  try {
    result = await response.json();
  } catch {
    throw new AIClientError("FashionCLIP service returned invalid JSON.");
  }

  return validateFashionCLIPResponse(result);
}