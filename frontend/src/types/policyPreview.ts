export interface PolicyPreviewResult {
  mode: 'shadow_preview';
  existing_fit: number | null;
  fit: number | null;
  qualification: 'met' | 'not_met' | 'unknown';
  scored_weight: number;
  notice: string;
  results: {
    criterion_id: number;
    required: boolean;
    score: number | null;
    qualification: 'met' | 'not_met' | 'unknown';
    evidence: string[];
    reason: string;
    details?: { interview_prompt?: string; flag?: string };
  }[];
}
