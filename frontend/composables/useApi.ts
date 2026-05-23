// Typsicheres Wrapper um $fetch fuer die beiden Backend-Services.
import type {
  DayAnalysisPayload,
  InsightsPayload,
  MetricsPayload,
  RecommendationPayload,
  RelatedQueriesPayload,
  SeriesPayload,
} from "../types/api";

export function useApi() {
  const config = useRuntimeConfig();
  const dataApi = config.public.dataApi as string;
  const aiApi = config.public.aiApi as string;

  return {
    fetchSeries: () => $fetch<SeriesPayload>(`${dataApi}/series`),
    fetchMetrics: () => $fetch<MetricsPayload>(`${dataApi}/metrics`),
    fetchRecommendation: () => $fetch<RecommendationPayload>(`${aiApi}/recommendation`),
    fetchDayAnalysis: (term: string, date: string) =>
      $fetch<DayAnalysisPayload>(
        `${aiApi}/day-analysis?term=${encodeURIComponent(term)}&date=${date}`,
      ),
    fetchRelated: (term: string) =>
      $fetch<RelatedQueriesPayload>(
        `${dataApi}/related?term=${encodeURIComponent(term)}`,
      ),
    fetchInsights: (term: string) =>
      $fetch<InsightsPayload>(
        `${aiApi}/insights?term=${encodeURIComponent(term)}`,
      ),
  };
}
