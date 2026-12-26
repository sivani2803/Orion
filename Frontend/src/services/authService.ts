import { apiClient, API_ORIGIN } from './apiClient';
import type {
  HealthResponse,
  JobStatusResponse,
  LoginPayload,
  MessageResponse,
  RegisterPayload,
  TokenResponse,
  UserPreferences,
  UserResponse,
} from '@/types/api';

export const systemService = {
  async health(signal?: AbortSignal): Promise<HealthResponse> {
    const { data } = await apiClient.get<HealthResponse>('/health', { signal, timeout: 8000 });
    return data;
  },
  async getJobStatus(jobId: string, signal?: AbortSignal): Promise<JobStatusResponse> {
    const { data } = await apiClient.get<JobStatusResponse>(`/jobs/${jobId}`, { signal });
    return data;
  },
  apiOrigin: API_ORIGIN,
};

export const authService = {
  async register(payload: RegisterPayload): Promise<TokenResponse> {
    const { data } = await apiClient.post<TokenResponse>('/auth/register', payload);
    return data;
  },
  async login(payload: LoginPayload): Promise<TokenResponse> {
    const { data } = await apiClient.post<TokenResponse>('/auth/login', payload);
    return data;
  },
  async me(): Promise<UserResponse> {
    const { data } = await apiClient.get<UserResponse>('/auth/me');
    return data;
  },
  async updateProfile(payload: { full_name?: string; username?: string }): Promise<UserResponse> {
    const { data } = await apiClient.patch<UserResponse>('/users/me', payload);
    return data;
  },
  async changePassword(payload: { current_password: string; new_password: string }): Promise<MessageResponse> {
    const { data } = await apiClient.put<MessageResponse>('/users/me/password', payload);
    return data;
  },
  async getPreferences(): Promise<UserPreferences> {
    const { data } = await apiClient.get<UserPreferences>('/users/me/preferences');
    return data;
  },
  async updatePreferences(payload: UserPreferences): Promise<UserPreferences> {
    const { data } = await apiClient.put<UserPreferences>('/users/me/preferences', payload);
    return data;
  },
};
