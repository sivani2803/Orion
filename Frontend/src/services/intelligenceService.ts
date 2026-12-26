import { apiClient, API_ORIGIN } from './apiClient';
import type {
  AssistantChatRequest,
  AssistantChatResponse,
  ComparisonRequest,
  ComparisonResponse,
  ConversationDetail,
  ConversationSummary,
  ForecastRequest,
  ForecastResponse,
  MessageResponse,
  PredictionModelResponse,
  PredictRequest,
  PredictResponse,
  ReportGenerateRequest,
  ReportResponse,
  StorytellingRequest,
  StorytellingResponse,
  TrainModelRequest,
  WorkspaceHistoryResponse,
} from '@/types/api';

export const assistantService = {
  async chat(payload: AssistantChatRequest, signal?: AbortSignal): Promise<AssistantChatResponse> {
    const { data } = await apiClient.post<AssistantChatResponse>('/assistant/chat', payload, { signal });
    return data;
  },
  async listConversations(): Promise<ConversationSummary[]> {
    const { data } = await apiClient.get<ConversationSummary[]>('/assistant/conversations');
    return data;
  },
  async getConversation(conversationId: number): Promise<ConversationDetail> {
    const { data } = await apiClient.get<ConversationDetail>(`/assistant/conversations/${conversationId}`);
    return data;
  },
  async deleteConversation(conversationId: number): Promise<MessageResponse> {
    const { data } = await apiClient.delete<MessageResponse>(`/assistant/conversations/${conversationId}`);
    return data;
  },
};

export const storytellingService = {
  async generate(
    datasetId: number,
    payload: StorytellingRequest,
    signal?: AbortSignal
  ): Promise<StorytellingResponse> {
    const { data } = await apiClient.post<StorytellingResponse>(
      `/storytelling/${datasetId}/generate`,
      payload,
      { signal }
    );
    return data;
  },
};

export const predictionService = {
  async train(payload: TrainModelRequest, signal?: AbortSignal): Promise<PredictionModelResponse> {
    const { data } = await apiClient.post<PredictionModelResponse>('/predictions/train', payload, { signal });
    return data;
  },
  async predict(payload: PredictRequest): Promise<PredictResponse> {
    const { data } = await apiClient.post<PredictResponse>('/predictions/predict', payload);
    return data;
  },
  async forecast(payload: ForecastRequest, signal?: AbortSignal): Promise<ForecastResponse> {
    const { data } = await apiClient.post<ForecastResponse>('/predictions/forecast', payload, { signal });
    return data;
  },
  async listModels(datasetId?: number | null): Promise<PredictionModelResponse[]> {
    const { data } = await apiClient.get<PredictionModelResponse[]>('/predictions/models', {
      params: datasetId ? { dataset_id: datasetId } : undefined,
    });
    return data;
  },
  async getModel(modelId: number): Promise<PredictionModelResponse> {
    const { data } = await apiClient.get<PredictionModelResponse>(`/predictions/models/${modelId}`);
    return data;
  },
  async deleteModel(modelId: number): Promise<MessageResponse> {
    const { data } = await apiClient.delete<MessageResponse>(`/predictions/models/${modelId}`);
    return data;
  },
};

export const comparisonService = {
  async generate(payload: ComparisonRequest): Promise<ComparisonResponse> {
    const { data } = await apiClient.post<ComparisonResponse>('/comparisons/generate', payload);
    return data;
  },
  async list(): Promise<ComparisonResponse[]> {
    const { data } = await apiClient.get<ComparisonResponse[]>('/comparisons');
    return data;
  },
};

export const reportService = {
  async generate(datasetId: number, payload: ReportGenerateRequest): Promise<ReportResponse> {
    const { data } = await apiClient.post<ReportResponse>(`/reports/${datasetId}/generate`, payload);
    return data;
  },
  async list(datasetId?: number | null): Promise<ReportResponse[]> {
    const { data } = await apiClient.get<ReportResponse[]>('/reports', {
      params: datasetId ? { dataset_id: datasetId } : undefined,
    });
    return data;
  },
  async download(report: ReportResponse): Promise<void> {
    // Handle relative download_url from backend safely via authenticated Axios blob request
    const url = report.download_url.startsWith('http')
      ? report.download_url
      : `${API_ORIGIN}${report.download_url.startsWith('/') ? '' : '/'}${report.download_url}`;
    const response = await apiClient.get<Blob>(url, { responseType: 'blob' });
    const blobUrl = window.URL.createObjectURL(new Blob([response.data], { type: 'application/pdf' }));
    const link = document.createElement('a');
    link.href = blobUrl;
    const safeTitle = report.title.replace(/[^a-zA-Z0-9_-]+/g, '_').slice(0, 60) || `orion_report_${report.id}`;
    link.setAttribute('download', `${safeTitle}.pdf`);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(blobUrl);
  },
};

export const historyService = {
  async get(params?: { dataset_id?: number | null; limit?: number }): Promise<WorkspaceHistoryResponse> {
    const query: Record<string, number> = {};
    if (params?.dataset_id) query.dataset_id = params.dataset_id;
    if (params?.limit) query.limit = params.limit;
    const { data } = await apiClient.get<WorkspaceHistoryResponse>('/history', { params: query });
    return data;
  },
};
