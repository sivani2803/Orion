import { apiClient, API_ORIGIN } from './apiClient';

export type BriefingType =
  | 'quick_briefing'
  | 'executive_briefing'
  | 'complete_story'
  | 'student_friendly'
  | 'custom_text';

export interface LanguageOption {
  code: string;
  label: string;
  native_label: string;
}

export interface VoiceOption {
  id: string;
  name: string;
  language: string;
  language_label: string;
  gender: string;
  style: string;
  provider: string;
}

export interface VoiceCapabilitiesResponse {
  backend_tts_available: boolean;
  active_provider: string;
  provider_display_name: string;
  browser_fallback_supported: boolean;
  supports_download: boolean;
  max_text_length: number;
  supported_languages: LanguageOption[];
  privacy_notice: string;
}

export interface VoiceGenerateRequest {
  dataset_id?: number | null;
  version_id?: number | null;
  briefing_type?: BriefingType;
  title?: string | null;
  text?: string | null;
  language?: string;
  voice_id?: string | null;
  speed?: number;
  save_to_history?: boolean;
}

export interface VoiceGenerateResponse {
  id: number | null;
  title: string;
  briefing_type: string;
  language: string;
  voice_id: string;
  voice_name: string;
  provider: string;
  mode: 'backend_audio' | 'browser_fallback';
  script_text: string;
  duration_seconds: number | null;
  audio_url: string | null;
  download_url: string | null;
  saved: boolean;
  notice: string | null;
  created_at: string;
}

export interface AudioBriefingItem {
  id: number;
  dataset_id: number | null;
  version_id: number | null;
  title: string;
  briefing_type: string;
  narrative_style: string;
  language: string;
  voice_id: string;
  voice_name: string;
  provider: string;
  speed: number;
  duration_seconds: number;
  file_size_bytes: number;
  audio_url: string;
  download_url: string;
  created_at: string;
}

function resolveOriginUrl(pathOrUrl: string): string {
  if (pathOrUrl.startsWith('http')) return pathOrUrl;
  return `${API_ORIGIN}${pathOrUrl.startsWith('/') ? '' : '/'}${pathOrUrl}`;
}

export const voiceService = {
  async capabilities(): Promise<VoiceCapabilitiesResponse> {
    const { data } = await apiClient.get<VoiceCapabilitiesResponse>('/voice/capabilities');
    return data;
  },
  async voices(): Promise<VoiceOption[]> {
    const { data } = await apiClient.get<VoiceOption[]>('/voice/voices');
    return data;
  },
  async generate(payload: VoiceGenerateRequest): Promise<VoiceGenerateResponse> {
    const { data } = await apiClient.post<VoiceGenerateResponse>('/voice/generate', payload);
    return data;
  },
  async history(datasetId?: number | null): Promise<AudioBriefingItem[]> {
    const { data } = await apiClient.get<AudioBriefingItem[]>('/voice/history', {
      params: datasetId ? { dataset_id: datasetId } : undefined,
    });
    return data;
  },
  async fetchAudioBlobUrl(audioUrl: string): Promise<string> {
    const response = await apiClient.get<Blob>(resolveOriginUrl(audioUrl), {
      responseType: 'blob',
    });
    return window.URL.createObjectURL(new Blob([response.data], { type: 'audio/mpeg' }));
  },
  async downloadBriefing(item: { download_url: string; title: string; id: number }): Promise<void> {
    const response = await apiClient.get<Blob>(resolveOriginUrl(item.download_url), {
      responseType: 'blob',
    });
    const blobUrl = window.URL.createObjectURL(new Blob([response.data], { type: 'audio/mpeg' }));
    const link = document.createElement('a');
    link.href = blobUrl;
    const safeTitle =
      item.title.replace(/[^a-zA-Z0-9_-]+/g, '_').slice(0, 60) || `orion_voice_${item.id}`;
    link.setAttribute('download', `${safeTitle}.mp3`);
    document.body.appendChild(link);
    link.click();
    link.remove();
    window.URL.revokeObjectURL(blobUrl);
  },
  async deleteBriefing(id: number): Promise<void> {
    await apiClient.delete(`/voice/${id}`);
  },
};
