import { create } from 'zustand';
import { persist } from 'zustand/middleware';
import type { BriefingType } from '@/services/voiceService';

export type AudioPlaybackStatus = 'idle' | 'loading' | 'playing' | 'paused' | 'error';
export type AudioPlaybackMode = 'browser' | 'backend';

export function splitIntoSentences(text: string): string[] {
  const cleaned = text
    .replace(/```[\s\S]*?```/g, ' ')
    .replace(/`([^`]+)`/g, '$1')
    .replace(/[#*_~]+/g, '')
    .replace(/\s+/g, ' ')
    .trim();
  if (!cleaned) return [];
  const parts = cleaned.match(/[^.!?]+[.!?]+(?:\s|$)|[^.!?]+$/g) || [cleaned];
  return parts.map((s) => s.trim()).filter(Boolean);
}

interface AudioState {
  // Active playback session
  status: AudioPlaybackStatus;
  mode: AudioPlaybackMode;
  title: string;
  datasetId: number | null;
  datasetName: string;
  sourceKey: string;
  sentences: string[];
  currentSentenceIndex: number;
  audioBlobUrl: string | null;
  downloadUrl: string | null;
  currentTime: number;
  duration: number;
  expanded: boolean;
  notice: string | null;
  errorMessage: string | null;

  // Persistent user voice preferences
  rate: number;
  pitch: number;
  volume: number;
  muted: boolean;
  selectedVoiceURI: string;
  selectedBackendVoiceId: string;
  selectedLanguage: string;
  autoScroll: boolean;
  preferredBriefingType: BriefingType;

  // Actions
  startSession: (params: {
    title: string;
    datasetId?: number | null;
    datasetName?: string;
    sourceKey?: string;
    text: string;
    mode?: AudioPlaybackMode;
    audioBlobUrl?: string | null;
    downloadUrl?: string | null;
    notice?: string | null;
    startIndex?: number;
  }) => void;
  setStatus: (status: AudioPlaybackStatus) => void;
  setCurrentSentenceIndex: (index: number) => void;
  setTimeProgress: (currentTime: number, duration: number) => void;
  setExpanded: (expanded: boolean) => void;
  setError: (msg: string | null) => void;
  setNotice: (notice: string | null) => void;
  setRate: (rate: number) => void;
  setPitch: (pitch: number) => void;
  setVolume: (volume: number) => void;
  setMuted: (muted: boolean) => void;
  setSelectedVoiceURI: (uri: string) => void;
  setSelectedBackendVoiceId: (id: string) => void;
  setSelectedLanguage: (lang: string) => void;
  setAutoScroll: (autoScroll: boolean) => void;
  setPreferredBriefingType: (type: BriefingType) => void;
  stopAndReset: () => void;
}

export const useAudioStore = create<AudioState>()(
  persist(
    (set, get) => ({
      status: 'idle',
      mode: 'browser',
      title: '',
      datasetId: null,
      datasetName: '',
      sourceKey: '',
      sentences: [],
      currentSentenceIndex: 0,
      audioBlobUrl: null,
      downloadUrl: null,
      currentTime: 0,
      duration: 0,
      expanded: false,
      notice: null,
      errorMessage: null,

      rate: 1.0,
      pitch: 1.0,
      volume: 1.0,
      muted: false,
      selectedVoiceURI: '',
      selectedBackendVoiceId: '',
      selectedLanguage: 'en-US',
      autoScroll: true,
      preferredBriefingType: 'executive_briefing',

      startSession: ({
        title,
        datasetId = null,
        datasetName = '',
        sourceKey = '',
        text,
        mode = 'browser',
        audioBlobUrl = null,
        downloadUrl = null,
        notice = null,
        startIndex = 0,
      }) => {
        const prevBlob = get().audioBlobUrl;
        if (prevBlob && prevBlob.startsWith('blob:')) {
          window.URL.revokeObjectURL(prevBlob);
        }
        const sentences = splitIntoSentences(text);
        set({
          status: sentences.length > 0 || audioBlobUrl ? 'playing' : 'idle',
          mode,
          title,
          datasetId,
          datasetName,
          sourceKey,
          sentences,
          currentSentenceIndex: Math.max(0, Math.min(startIndex, Math.max(0, sentences.length - 1))),
          audioBlobUrl,
          downloadUrl,
          currentTime: 0,
          duration: 0,
          notice,
          errorMessage: null,
        });
      },

      setStatus: (status) => set({ status }),
      setCurrentSentenceIndex: (currentSentenceIndex) => set({ currentSentenceIndex }),
      setTimeProgress: (currentTime, duration) => set({ currentTime, duration }),
      setExpanded: (expanded) => set({ expanded }),
      setError: (errorMessage) => set({ errorMessage, status: errorMessage ? 'error' : get().status }),
      setNotice: (notice) => set({ notice }),
      setRate: (rate) => set({ rate }),
      setPitch: (pitch) => set({ pitch }),
      setVolume: (volume) => set({ volume }),
      setMuted: (muted) => set({ muted }),
      setSelectedVoiceURI: (selectedVoiceURI) => set({ selectedVoiceURI }),
      setSelectedBackendVoiceId: (selectedBackendVoiceId) => set({ selectedBackendVoiceId }),
      setSelectedLanguage: (selectedLanguage) => set({ selectedLanguage }),
      setAutoScroll: (autoScroll) => set({ autoScroll }),
      setPreferredBriefingType: (preferredBriefingType) => set({ preferredBriefingType }),

      stopAndReset: () => {
        const prevBlob = get().audioBlobUrl;
        if (prevBlob && prevBlob.startsWith('blob:')) {
          window.URL.revokeObjectURL(prevBlob);
        }
        if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
          window.speechSynthesis.cancel();
        }
        set({
          status: 'idle',
          title: '',
          datasetId: null,
          datasetName: '',
          sourceKey: '',
          sentences: [],
          currentSentenceIndex: 0,
          audioBlobUrl: null,
          downloadUrl: null,
          currentTime: 0,
          duration: 0,
          expanded: false,
          notice: null,
          errorMessage: null,
        });
      },
    }),
    {
      name: 'orion_voice_prefs',
      partialize: (state) => ({
        rate: state.rate,
        pitch: state.pitch,
        volume: state.volume,
        selectedVoiceURI: state.selectedVoiceURI,
        selectedBackendVoiceId: state.selectedBackendVoiceId,
        selectedLanguage: state.selectedLanguage,
        autoScroll: state.autoScroll,
        preferredBriefingType: state.preferredBriefingType,
      }),
    }
  )
);
