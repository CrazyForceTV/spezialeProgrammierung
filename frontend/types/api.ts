// Shared API-Typen fuer die Antworten von Data- und AI-Service.

export interface SeriesPayload {
  dates: string[];
  series: Record<string, number[]>;
}

export interface TrendInfo {
  direction: string;
  slope: number;
}

export interface PeakInfo {
  value: number;
  date: string;
}

export interface Metric {
  mean: number;
  peak: PeakInfo;
  trend: TrendInfo;
}

export interface RankingEntry {
  term: string;
  mean: number;
}

export interface MetricsPayload {
  category: string;
  region: string;
  terms: string[];
  metrics: Record<string, Metric>;
  ranking: RankingEntry[];
}

export interface OpportunityItem {
  term: string;
  level7: number;
  momentum: string;
  slope: number;
  volatility: number;
  opportunity_score: number;
  quadrant: string;
}

export interface ActionItem {
  term: string;
  action: string;
  reason: string;
}

export interface RecommendationPayload {
  items: OpportunityItem[];
  generated_for: string;
  strategy: string;
  actions: ActionItem[];
  source: string;
}

export interface DayContextPayload {
  term: string;
  date: string;
  weekday: string;
  value: number;
  is_peak: boolean;
  level?: string;
  zscore?: number;
  rank_today?: number;
  rank_total?: number;
}

export interface DayAnalysisPayload {
  term: string;
  date: string;
  context: DayContextPayload;
  explanation: string;
  factors: string[];
  source: string;
  cached: boolean;
}

export interface DaySelection {
  term: string;
  date: string;
  value: number;
}

export interface RelatedQuery {
  query: string;
  interest: number;
  increase_pct: number | null;
  breakout: boolean;
}

export interface RelatedQueriesPayload {
  term: string;
  top: RelatedQuery[];
  rising: RelatedQuery[];
}

export interface BrandFocus {
  brand: string;
  evidence: string[];
}

export interface InsightsPayload {
  term: string;
  brand_focus: BrandFocus[];
  retailer_focus: string[];
  recipe_demand: boolean;
  breakout_themes: string[];
  summary: string;
  source: string;
  cached: boolean;
}
