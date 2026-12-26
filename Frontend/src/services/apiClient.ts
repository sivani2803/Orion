import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios';
import type { ErrorResponse } from '@/types/api';

const RAW_BASE_URL = (import.meta.env.VITE_API_BASE_URL as string | undefined) || 'http://127.0.0.1:8000';
export const API_ORIGIN = RAW_BASE_URL.replace(/\/+$/, '').replace(/\/api\/v1$/, '');
export const API_BASE_URL = `${API_ORIGIN}/api/v1`;

// In-memory token store (mirrored optionally to sessionStorage so reloads within a tab keep auth safely without persisting forever)
const TOKEN_SESSION_KEY = 'orion_access_token';

let inMemoryToken: string | null =
  typeof window !== 'undefined' ? window.sessionStorage.getItem(TOKEN_SESSION_KEY) : null;

export function getAuthToken(): string | null {
  return inMemoryToken;
}

export function setAuthToken(token: string | null): void {
  inMemoryToken = token;
  if (typeof window !== 'undefined') {
    if (token) {
      window.sessionStorage.setItem(TOKEN_SESSION_KEY, token);
    } else {
      window.sessionStorage.removeItem(TOKEN_SESSION_KEY);
    }
  }
}

type UnauthorizedHandler = () => void;
let onUnauthorized: UnauthorizedHandler | null = null;

export function registerUnauthorizedHandler(handler: UnauthorizedHandler): void {
  onUnauthorized = handler;
}

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 120000,
  headers: {
    'Content-Type': 'application/json',
  },
});

apiClient.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  const token = getAuthToken();
  if (token && config.headers) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError<ErrorResponse>) => {
    const status = error.response?.status;
    const url = error.config?.url || '';
    if (
      status === 401 &&
      !url.includes('/auth/login') &&
      !url.includes('/auth/register') &&
      !url.includes('/health')
    ) {
      setAuthToken(null);
      if (onUnauthorized) {
        onUnauthorized();
      }
    }
    return Promise.reject(error);
  }
);

export function extractApiError(error: unknown, fallback = 'An unexpected error occurred.'): string {
  if (axios.isCancel(error)) {
    return 'Request cancelled.';
  }
  if (axios.isAxiosError(error)) {
    const data = error.response?.data as Partial<ErrorResponse> & { detail?: unknown } | undefined;
    if (data?.error?.message) {
      return data.error.message;
    }
    if (typeof data?.detail === 'string') {
      return data.detail;
    }
    if (Array.isArray(data?.detail)) {
      const first = data.detail[0] as { msg?: string } | undefined;
      if (first?.msg) return first.msg;
    }
    if (error.code === 'ECONNABORTED') {
      return 'The request timed out. Please try again with a smaller dataset or simpler query.';
    }
    if (!error.response) {
      return `Cannot reach ORION backend at ${API_ORIGIN}. Ensure the FastAPI server is running.`;
    }
    return error.message || fallback;
  }
  if (error instanceof Error) {
    return error.message;
  }
  return fallback;
}
