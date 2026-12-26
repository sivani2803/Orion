import { useCallback, useEffect, useRef, useState } from 'react';
import { useAudioStore } from '@/stores/audioStore';
import { voiceService, type BriefingType } from '@/services/voiceService';
import { extractApiError } from '@/services/apiClient';

export interface BrowserVoiceInfo {
  voiceURI: string;
  name: string;
  lang: string;
  localService: boolean;
}

// Singleton references so navigation between pages never creates overlapping audio
let sharedAudioEl: HTMLAudioElement | null = null;
let sharedAudioCtx: AudioContext | null = null;
let sharedAnalyser: AnalyserNode | null = null;
let sharedSourceConnected = false;

export function getSharedAnalyser(): AnalyserNode | null {
  return sharedAnalyser;
}

export function useBrowserVoices() {
  const [voices, setVoices] = useState<BrowserVoiceInfo[]>([]);
  const supported = typeof window !== 'undefined' && 'speechSynthesis' in window;

  useEffect(() => {
    if (!supported) return;
    const load = () => {
      const list = window.speechSynthesis.getVoices().map((v) => ({
        voiceURI: v.voiceURI,
        name: v.name,
        lang: v.lang,
        localService: v.localService,
      }));
      setVoices(list);
    };
    load();
    window.speechSynthesis.addEventListener('voiceschanged', load);
    return () => {
      window.speechSynthesis.removeEventListener('voiceschanged', load);
    };
  }, [supported]);

  return { voices, supported };
}

export function useTextToSpeechEngine() {
  const store = useAudioStore();
  const utteranceRef = useRef<SpeechSynthesisUtterance | null>(null);
  const cancelledRef = useRef(false);

  const stopAllHardware = useCallback(() => {
    cancelledRef.current = true;
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    if (sharedAudioEl) {
      sharedAudioEl.pause();
      sharedAudioEl.currentTime = 0;
    }
  }, []);

  const speakSentenceAt = useCallback(
    (index: number) => {
      const state = useAudioStore.getState();
      if (typeof window === 'undefined' || !('speechSynthesis' in window)) {
        state.setError('Browser Web Speech API is not supported in this browser.');
        return;
      }
      if (index < 0 || index >= state.sentences.length) {
        state.setStatus('idle');
        state.setCurrentSentenceIndex(0);
        return;
      }

      cancelledRef.current = false;
      window.speechSynthesis.cancel();

      const sentence = state.sentences[index];
      const utterance = new SpeechSynthesisUtterance(sentence);
      utterance.rate = state.rate;
      utterance.pitch = state.pitch;
      utterance.volume = state.muted ? 0 : state.volume;
      utterance.lang = state.selectedLanguage || 'en-US';

      const allVoices = window.speechSynthesis.getVoices();
      const matchedVoice =
        allVoices.find((v) => v.voiceURI === state.selectedVoiceURI) ||
        allVoices.find((v) => v.lang.toLowerCase().startsWith(state.selectedLanguage.split('-')[0].toLowerCase()));
      if (matchedVoice) {
        utterance.voice = matchedVoice;
      }

      utterance.onstart = () => {
        useAudioStore.getState().setCurrentSentenceIndex(index);
        useAudioStore.getState().setStatus('playing');
      };

      utterance.onend = () => {
        if (cancelledRef.current) return;
        const latest = useAudioStore.getState();
        if (latest.status !== 'playing') return;
        if (index + 1 < latest.sentences.length) {
          speakSentenceAt(index + 1);
        } else {
          latest.setStatus('idle');
          latest.setCurrentSentenceIndex(0);
        }
      };

      utterance.onerror = (evt) => {
        if (evt.error === 'interrupted' || evt.error === 'canceled') return;
        useAudioStore.getState().setError(`Speech synthesis error: ${evt.error}`);
      };

      utteranceRef.current = utterance;
      window.speechSynthesis.speak(utterance);
    },
    []
  );

  const playText = useCallback(
    (params: {
      title: string;
      text: string;
      datasetId?: number | null;
      datasetName?: string;
      sourceKey?: string;
      startIndex?: number;
      notice?: string | null;
    }) => {
      stopAllHardware();
      store.startSession({
        ...params,
        mode: 'browser',
      });
      // Slight defer so Zustand state is committed before speaking
      setTimeout(() => {
        speakSentenceAt(params.startIndex ?? 0);
      }, 20);
    },
    [stopAllHardware, store, speakSentenceAt]
  );

  const playBriefingFromBackend = useCallback(
    async (params: {
      title: string;
      datasetId?: number | null;
      versionId?: number | null;
      datasetName?: string;
      briefingType?: BriefingType;
      text?: string;
      sourceKey?: string;
      saveToHistory?: boolean;
    }) => {
      stopAllHardware();
      store.setStatus('loading');
      try {
        const state = useAudioStore.getState();
        const resp = await voiceService.generate({
          dataset_id: params.datasetId ?? undefined,
          version_id: params.versionId ?? undefined,
          briefing_type: params.briefingType ?? state.preferredBriefingType,
          title: params.title,
          text: params.text ?? undefined,
          language: state.selectedLanguage,
          voice_id: state.selectedBackendVoiceId || undefined,
          speed: state.rate,
          save_to_history: params.saveToHistory ?? false,
        });

        if (resp.mode === 'backend_audio' && resp.audio_url) {
          const blobUrl = await voiceService.fetchAudioBlobUrl(resp.audio_url);
          store.startSession({
            title: resp.title,
            datasetId: params.datasetId ?? null,
            datasetName: params.datasetName ?? '',
            sourceKey: params.sourceKey ?? '',
            text: resp.script_text,
            mode: 'backend',
            audioBlobUrl: blobUrl,
            downloadUrl: resp.download_url,
            notice: resp.notice,
          });
          if (!sharedAudioEl) {
            sharedAudioEl = new Audio();
          }
          sharedAudioEl.src = blobUrl;
          sharedAudioEl.playbackRate = state.rate;
          sharedAudioEl.volume = state.muted ? 0 : state.volume;

          if (!sharedSourceConnected && typeof window !== 'undefined') {
            try {
              const AudioCtx = window.AudioContext || (window as unknown as { webkitAudioContext: typeof AudioContext }).webkitAudioContext;
              sharedAudioCtx = new AudioCtx();
              const source = sharedAudioCtx.createMediaElementSource(sharedAudioEl);
              sharedAnalyser = sharedAudioCtx.createAnalyser();
              sharedAnalyser.fftSize = 64;
              source.connect(sharedAnalyser);
              sharedAnalyser.connect(sharedAudioCtx.destination);
              sharedSourceConnected = true;
            } catch {
              // Web Audio analyser optional
            }
          }

          sharedAudioEl.ontimeupdate = () => {
            if (!sharedAudioEl) return;
            const d = Number.isFinite(sharedAudioEl.duration) ? sharedAudioEl.duration : 0;
            const t = sharedAudioEl.currentTime;
            const st = useAudioStore.getState();
            st.setTimeProgress(t, d);
            if (d > 0 && st.sentences.length > 0) {
              const approxIdx = Math.min(
                st.sentences.length - 1,
                Math.floor((t / d) * st.sentences.length)
              );
              st.setCurrentSentenceIndex(approxIdx);
            }
          };
          sharedAudioEl.onended = () => {
            useAudioStore.getState().setStatus('idle');
            useAudioStore.getState().setCurrentSentenceIndex(0);
          };
          await sharedAudioEl.play();
        } else {
          playText({
            title: resp.title,
            text: resp.script_text,
            datasetId: params.datasetId ?? null,
            datasetName: params.datasetName ?? '',
            sourceKey: params.sourceKey ?? '',
            notice: resp.notice,
          });
        }
      } catch (err) {
        if (params.text) {
          playText({
            title: params.title,
            text: params.text,
            datasetId: params.datasetId ?? null,
            datasetName: params.datasetName ?? '',
            sourceKey: params.sourceKey ?? '',
            notice: 'Using browser speech synthesis.',
          });
        } else {
          store.setError(extractApiError(err, 'Could not generate audio briefing.'));
        }
      }
    },
    [stopAllHardware, store, playText]
  );

  const pause = useCallback(() => {
    const state = useAudioStore.getState();
    if (state.mode === 'backend' && sharedAudioEl) {
      sharedAudioEl.pause();
      state.setStatus('paused');
    } else if ('speechSynthesis' in window) {
      cancelledRef.current = true;
      window.speechSynthesis.cancel();
      state.setStatus('paused');
    }
  }, []);

  const resume = useCallback(() => {
    const state = useAudioStore.getState();
    if (state.mode === 'backend' && sharedAudioEl) {
      void sharedAudioEl.play();
      state.setStatus('playing');
    } else {
      speakSentenceAt(state.currentSentenceIndex);
    }
  }, [speakSentenceAt]);

  const stop = useCallback(() => {
    stopAllHardware();
    useAudioStore.getState().stopAndReset();
  }, [stopAllHardware]);

  const restart = useCallback(() => {
    const state = useAudioStore.getState();
    if (state.mode === 'backend' && sharedAudioEl) {
      sharedAudioEl.currentTime = 0;
      void sharedAudioEl.play();
      state.setStatus('playing');
    } else {
      speakSentenceAt(0);
    }
  }, [speakSentenceAt]);

  const skipForward = useCallback(() => {
    const state = useAudioStore.getState();
    if (state.mode === 'backend' && sharedAudioEl) {
      sharedAudioEl.currentTime = Math.min(sharedAudioEl.duration || 0, sharedAudioEl.currentTime + 10);
    } else {
      const next = Math.min(state.sentences.length - 1, state.currentSentenceIndex + 1);
      speakSentenceAt(next);
    }
  }, [speakSentenceAt]);

  const skipBackward = useCallback(() => {
    const state = useAudioStore.getState();
    if (state.mode === 'backend' && sharedAudioEl) {
      sharedAudioEl.currentTime = Math.max(0, sharedAudioEl.currentTime - 10);
    } else {
      const prev = Math.max(0, state.currentSentenceIndex - 1);
      speakSentenceAt(prev);
    }
  }, [speakSentenceAt]);

  const seekTime = useCallback((seconds: number) => {
    const state = useAudioStore.getState();
    if (state.mode === 'backend' && sharedAudioEl) {
      sharedAudioEl.currentTime = seconds;
    }
  }, []);

  // Sync live volume/rate changes to active backend audio element
  useEffect(() => {
    if (sharedAudioEl) {
      sharedAudioEl.volume = store.muted ? 0 : store.volume;
      sharedAudioEl.playbackRate = store.rate;
    }
  }, [store.volume, store.muted, store.rate]);

  return {
    playText,
    playBriefingFromBackend,
    speakSentenceAt,
    pause,
    resume,
    stop,
    restart,
    skipForward,
    skipBackward,
    seekTime,
  };
}
