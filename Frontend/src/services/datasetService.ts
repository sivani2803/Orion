import { apiClient } from './apiClient';
import type {
  CleaningApplyResponse,
  CleaningHistoryItem,
  CleaningPipelineRequest,
  CleaningPreviewResponse,
  CleaningRecommendation,
  Dataset,
  DatasetDetail,
  DatasetPreview,
  DatasetProfile,
  DatasetVersion,
  MessageResponse,
  PaginatedResponse,
  PreviewFilterCondition,
} from '@/types/api';

export const datasetService = {
  async list(params?: { page?: number; page_size?: number; search?: string }): Promise<PaginatedResponse<Dataset>> {
    const { data } = await apiClient.get<PaginatedResponse<Dataset>>('/datasets', { params });
    return data;
  },
  async get(datasetId: number, versionId?: number | null): Promise<DatasetDetail> {
    const { data } = await apiClient.get<DatasetDetail>(`/datasets/${datasetId}`, {
      params: versionId ? { version_id: versionId } : undefined,
    });
    return data;
  },
  async upload(
    file: File,
    options?: {
      name?: string;
      description?: string;
      onProgress?: (percent: number) => void;
      signal?: AbortSignal;
    }
  ): Promise<DatasetDetail> {
    const formData = new FormData();
    formData.append('file', file);
    if (options?.name) formData.append('name', options.name);
    if (options?.description !== undefined) formData.append('description', options.description);

    const { data } = await apiClient.post<DatasetDetail>('/datasets/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
      signal: options?.signal,
      onUploadProgress: (evt) => {
        if (options?.onProgress && evt.total) {
          options.onProgress(Math.round((evt.loaded * 100) / evt.total));
        }
      },
    });
    return data;
  },
  async update(datasetId: number, payload: { name?: string; description?: string }): Promise<Dataset> {
    const { data } = await apiClient.patch<Dataset>(`/datasets/${datasetId}`, payload);
    return data;
  },
  async remove(datasetId: number): Promise<MessageResponse> {
    const { data } = await apiClient.delete<MessageResponse>(`/datasets/${datasetId}`);
    return data;
  },
  async getProfile(datasetId: number, versionId?: number | null): Promise<DatasetProfile> {
    const { data } = await apiClient.get<DatasetProfile>(`/datasets/${datasetId}/profile`, {
      params: versionId ? { version_id: versionId } : undefined,
    });
    return data;
  },
  async preview(
    datasetId: number,
    params?: {
      version_id?: number | null;
      page?: number;
      page_size?: number;
      search?: string;
      sort_by?: string;
      sort_order?: 'asc' | 'desc';
      filters?: PreviewFilterCondition[];
    }
  ): Promise<DatasetPreview> {
    const query: Record<string, string | number> = {};
    if (params?.version_id) query.version_id = params.version_id;
    if (params?.page) query.page = params.page;
    if (params?.page_size) query.page_size = params.page_size;
    if (params?.search) query.search = params.search;
    if (params?.sort_by) query.sort_by = params.sort_by;
    if (params?.sort_order) query.sort_order = params.sort_order;
    if (params?.filters && params.filters.length > 0) {
      query.filters = JSON.stringify(params.filters);
    }
    const { data } = await apiClient.get<DatasetPreview>(`/datasets/${datasetId}/preview`, { params: query });
    return data;
  },
  async download(datasetId: number, filename: string, versionId?: number | null): Promise<void> {
    const response = await apiClient.get<Blob>(`/datasets/${datasetId}/download`, {
      params: versionId ? { version_id: versionId } : undefined,
      responseType: 'blob',
    });
    const url = window.URL.createObjectURL(response.data);
    const link = document.createElement('a');
    link.href = url;
    link.setAttribute('download', filename);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(url);
  },
  async getVersions(datasetId: number): Promise<DatasetVersion[]> {
    const { data } = await apiClient.get<DatasetVersion[]>(`/datasets/${datasetId}/versions`);
    return data;
  },
};

export const cleaningService = {
  async getRecommendations(datasetId: number, versionId?: number | null): Promise<CleaningRecommendation[]> {
    const { data } = await apiClient.get<CleaningRecommendation[]>(
      `/datasets/${datasetId}/clean/recommendations`,
      { params: versionId ? { version_id: versionId } : undefined }
    );
    return data;
  },
  async preview(datasetId: number, payload: CleaningPipelineRequest): Promise<CleaningPreviewResponse> {
    const { data } = await apiClient.post<CleaningPreviewResponse>(
      `/datasets/${datasetId}/clean/preview`,
      payload
    );
    return data;
  },
  async apply(datasetId: number, payload: CleaningPipelineRequest): Promise<CleaningApplyResponse> {
    const { data } = await apiClient.post<CleaningApplyResponse>(
      `/datasets/${datasetId}/clean/apply`,
      payload
    );
    return data;
  },
  async getHistory(datasetId: number): Promise<CleaningHistoryItem[]> {
    const { data } = await apiClient.get<CleaningHistoryItem[]>(`/datasets/${datasetId}/clean/history`);
    return data;
  },
};
