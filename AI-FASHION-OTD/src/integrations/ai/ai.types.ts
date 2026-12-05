export interface FashionCLIPAttributes {
    material?: string | null;
    pattern?: string | null;
    occasion?: string | null;
    sleeve?: string | null;
    neckline?: string | null;
}

export interface FashionCLIPConfidenceScores {
    category: number;
    pattern: number;
    occasion: number;
    material: number;
}

export interface FashionCLIPMaterialMatch {
    material: string;
    match_score: number;
}

export interface FashionCLIPData {
    category: string;
    color: string;
    secondaryColor: string | null;
    attributes: FashionCLIPAttributes;
    confidenceScores: FashionCLIPConfidenceScores;
    materialMatches: FashionCLIPMaterialMatch[];
    colorRGB: [number, number, number];
}

export interface FashionCLIPResponse {
    status: "success";
    data: FashionCLIPData;
}