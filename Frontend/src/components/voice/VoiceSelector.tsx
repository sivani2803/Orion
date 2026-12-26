import React from 'react';
import { useQuery } from '@tanstack/react-query';
import { Globe, ShieldCheck, Sliders, Volume2 } from 'lucide-react';
import { useAudioStore } from '@/stores/audioStore';
import { useBrowserVoices } from '@/hooks/useTextToSpeech';
import { voiceService } from '@/services/voiceService';
import { AnimatedSwitch } from '@/components/ui/Primitives';

const SPEED_OPTIONS = [0.75, 1.0, 1.25, 1.5, 2.0];

const DEFAULT_LANGUAGES = [
  { code: 'en-US', label: 'English (US)', native_label: 'English' },
  { code: 'en-IN', label: 'English (India)', native_label: 'English (IN)' },
  { code: 'te-IN', label: 'Telugu', native_label: 'తెలుగు' },
  { code: 'hi-IN', label: 'Hindi', native_label: 'हिन्दी' },
  { code: 'ta-IN', label: 'Tamil', native_label: 'தமிழ்' },
];

export const VoiceSelector: React.FC = () => {
  const {
    rate,
    pitch,
    volume,
    selectedVoiceURI,
    selectedBackendVoiceId,
    selectedLanguage,
    autoScroll,
    setRate,
    setPitch,
    setVolume,
    setSelectedVoiceURI,
    setSelectedBackendVoiceId,
    setSelectedLanguage,
    setAutoScroll,
  } = useAudioStore();

  const { voices: browserVoices, supported: browserSupported } = useBrowserVoices();

  const capsQuery = useQuery({
    queryKey: ['voice', 'capabilities'],
    queryFn: () => voiceService.capabilities(),
    staleTime: 60000,
  });

  const backendVoicesQuery = useQuery({
    queryKey: ['voice', 'voices'],
    queryFn: () => voiceService.voices(),
    enabled: !!capsQuery.data?.backend_tts_available,
    staleTime: 60000,
  });

  const backendAvailable = capsQuery.data?.backend_tts_available ?? false;
  const languages = capsQuery.data?.supported_languages ?? DEFAULT_LANGUAGES;
  const langPrefix = selectedLanguage.split('-')[0].toLowerCase();

  const filteredBrowserVoices = browserVoices.filter((v) =>
    v.lang.toLowerCase().startsWith(langPrefix)
  );
  const displayedBrowserVoices =
    filteredBrowserVoices.length > 0 ? filteredBrowserVoices : browserVoices;

  const backendVoices = backendVoicesQuery.data ?? [];

  return (
    <div className="space-y-4 rounded-2xl border border-line bg-surface-muted/40 p-4 text-xs">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-line pb-2.5">
        <div className="flex items-center gap-2 font-semibold text-ink">
          <Sliders className="h-3.5 w-3.5 text-indigo-cosmic dark:text-indigo-400" />
          <span>Voice & Narration Settings</span>
        </div>
        <span className="text-[11px] text-teal-muted font-medium">
          {capsQuery.data?.provider_display_name ?? 'Browser Web Speech API'}
        </span>
      </div>

      <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
        {/* Language Selection */}
        <div>
          <label className="mb-1 flex items-center gap-1.5 font-medium text-ink-secondary">
            <Globe className="h-3.5 w-3.5" /> Voice Language
          </label>
          <select
            value={selectedLanguage}
            onChange={(e) => setSelectedLanguage(e.target.value)}
            className="orion-input py-1.5 text-xs"
            aria-label="Voice language"
          >
            {languages.map((l) => (
              <option key={l.code} value={l.code}>
                {l.label} ({l.native_label})
              </option>
            ))}
          </select>
          <p className="mt-1 text-[10px] text-ink-muted">
            Selects voice pronunciation; does not translate English text.
          </p>
        </div>

        {/* Voice Selection */}
        <div>
          <label className="mb-1 flex items-center gap-1.5 font-medium text-ink-secondary">
            <Volume2 className="h-3.5 w-3.5" /> Narration Voice
          </label>
          {backendAvailable && backendVoices.length > 0 ? (
            <select
              value={selectedBackendVoiceId}
              onChange={(e) => setSelectedBackendVoiceId(e.target.value)}
              className="orion-input py-1.5 text-xs"
              aria-label="Neural narration voice"
            >
              <option value="">Auto-match language</option>
              {backendVoices.map((v) => (
                <option key={v.id} value={v.id}>
                  {v.name} · {v.language_label} ({v.gender})
                </option>
              ))}
            </select>
          ) : browserSupported ? (
            <select
              value={selectedVoiceURI}
              onChange={(e) => setSelectedVoiceURI(e.target.value)}
              className="orion-input py-1.5 text-xs"
              aria-label="Browser narration voice"
            >
              <option value="">System Default ({selectedLanguage})</option>
              {displayedBrowserVoices.map((v) => (
                <option key={v.voiceURI} value={v.voiceURI}>
                  {v.name} ({v.lang})
                </option>
              ))}
            </select>
          ) : (
            <p className="text-[11px] text-rose-600">Web Speech API not supported in this browser.</p>
          )}
        </div>
      </div>

      {/* Speed Presets */}
      <div>
        <span className="mb-1.5 block font-medium text-ink-secondary">Playback Speed</span>
        <div className="flex flex-wrap gap-1.5">
          {SPEED_OPTIONS.map((spd) => (
            <button
              key={spd}
              type="button"
              onClick={() => setRate(spd)}
              className={`rounded-lg border px-2.5 py-1 font-mono text-[11px] font-medium transition ${
                rate === spd
                  ? 'border-indigo-electric bg-indigo-50 text-indigo-cosmic dark:bg-indigo-950/60 dark:text-indigo-200'
                  : 'border-line bg-surface text-ink-secondary hover:border-indigo-electric/40'
              }`}
            >
              {spd.toFixed(2).replace(/\.00$/, '.0')}×
            </button>
          ))}
        </div>
      </div>

      {/* Pitch & Volume */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        {!backendAvailable && (
          <div>
            <div className="mb-1 flex justify-between text-[11px] text-ink-secondary">
              <span>Pitch</span>
              <span className="font-mono">{pitch.toFixed(1)}</span>
            </div>
            <input
              type="range"
              min={0.7}
              max={1.4}
              step={0.1}
              value={pitch}
              onChange={(e) => setPitch(Number(e.target.value))}
              aria-label="Voice pitch"
              className="w-full accent-indigo-cosmic"
            />
          </div>
        )}
        <div>
          <div className="mb-1 flex justify-between text-[11px] text-ink-secondary">
            <span>Volume</span>
            <span className="font-mono">{Math.round(volume * 100)}%</span>
          </div>
          <input
            type="range"
            min={0}
            max={1}
            step={0.05}
            value={volume}
            onChange={(e) => setVolume(Number(e.target.value))}
            aria-label="Playback volume"
            className="w-full accent-indigo-cosmic"
          />
        </div>
      </div>

      {/* Auto-Scroll & Privacy Notice */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-t border-line pt-3">
        <label className="flex items-center gap-2.5 text-ink-secondary">
          <AnimatedSwitch checked={autoScroll} onChange={setAutoScroll} label="Auto-scroll transcript" />
          <span>Auto-scroll to active sentence</span>
        </label>
        <span className="inline-flex items-center gap-1.5 text-[10px] text-ink-muted">
          <ShieldCheck className="h-3.5 w-3.5 text-teal-muted" />
          {capsQuery.data?.privacy_notice ??
            'Narration runs locally in your browser via Web Speech API.'}
        </span>
      </div>
    </div>
  );
};
