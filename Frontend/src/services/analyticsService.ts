import { apiClient } from './apiClient';
import type {
  AnomalyResponse,
  CorrelationResponse,
  ExecutiveSummaryResponse,
  InsightsResponse,
  JobStatusResponse,
  StatisticsResponse,
  TrendResponse,
  VisualizationGenerateRequest,
  VisualizationRecommendationsResponse,
  VisualizationResponse,
} from '@/types/api';

export const analyticsService = {
  async summary(datasetId: number, versionId?: number | null): Promise<ExecutiveSummaryResponse> {
    const { data } = await apiClient.get<ExecutiveSummaryResponse>(`/analytics/${datasetId}/summary`, {
      params: versionId ? { version_id: versionId } : undefined,
    });
    return data;
  },
  async statistics(
    datasetId: number,
    params?: { version_id?: number | null; group_by?: string; metric?: string }
  ): Promise<StatisticsResponse> {
    const query: Record<string, string | number> = {};
    if (params?.version_id) query.version_id = params.version_id;
    if (params?.group_by) query.group_by = params.group_by;
    if (params?.metric) query.metric = params.metric;
    const { data } = await apiClient.get<StatisticsResponse>(`/analytics/${datasetId}/statistics`, {
      params: query,
    });
    return data;
  },
  async correlations(
    datasetId: number,
    params?: { version_id?: number | null; include_identifiers?: boolean }
  ): Promise<CorrelationResponse> {
    const query: Record<string, string | number | boolean> = {};
    if (params?.version_id) query.version_id = params.version_id;
    if (params?.include_identifiers !== undefined) query.include_identifiers = params.include_identifiers;
    const { data } = await apiClient.get<CorrelationResponse>(`/analytics/${datasetId}/correlations`, {
      params: query,
    });
    return data;
  },
  async anomalies(
    datasetId: number,
    params?: { version_id?: number | null; max_examples?: number }
  ): Promise<AnomalyResponse> {
    const query: Record<string, string | number> = {};
    if (params?.version_id) query.version_id = params.version_id;
    if (params?.max_examples) query.max_examples = params.max_examples;
    const { data } = await apiClient.get<AnomalyResponse>(`/analytics/${datasetId}/anomalies`, {
      params: query,
    });
    return data;
  },
  async trends(
    datasetId: number,
    params?: { version_id?: number | null; date_column?: string; metric_column?: string }
  ): Promise<TrendResponse> {
    const query: Record<string, string | number> = {};
    if (params?.version_id) query.version_id = params.version_id;
    if (params?.date_column) query.date_column = params.date_column;
    if (params?.metric_column) query.metric_column = params.metric_column;
    const { data } = await apiClient.get<TrendResponse>(`/analytics/${datasetId}/trends`, { params: query });
    return data;
  },
  async insights(datasetId: number, versionId?: number | null): Promise<InsightsResponse> {
    const { data } = await apiClient.get<InsightsResponse>(`/analytics/${datasetId}/insights`, {
      params: versionId ? { version_id: versionId } : undefined,
    });
    return data;
  },
  async launchAsyncInsights(datasetId: number, versionId?: number | null): Promise<JobStatusResponse> {
    const { data } = await apiClient.post<JobStatusResponse>(`/analytics/${datasetId}/jobs/insights`, null, {
      params: versionId ? { version_id: versionId } : undefined,
    });
    return data;
  },
};

export const visualizationService = {
  async recommendations(
    datasetId: number,
    versionId?: number | null
  ): Promise<VisualizationRecommendationsResponse> {
    const { data } = await apiClient.get<VisualizationRecommendationsResponse>(
      `/visualizations/${datasetId}/recommendations`,
      { params: versionId ? { version_id: versionId } : undefined }
    );
    return data;
  },
  async generate(datasetId: number, payload: VisualizationGenerateRequest): Promise<VisualizationResponse> {
    const { data } = await apiClient.post<VisualizationResponse>(
      `/visualizations/${datasetId}/generate`,
      payload
    );
    return data;
  },
  async listSaved(datasetId: number): Promise<VisualizationResponse[]> {
    const { data } = await apiClient.get<VisualizationResponse[]>(`/visualizations/${datasetId}`);
    return data;
  },
};
