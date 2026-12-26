import React, { useState } from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import {
  Download,
  Headphones,
  Loader2,
  Minimize2,
  Pause,
  Play,
  RotateCcw,
  SkipBack,
  SkipForward,
  Sliders,
  Square,
  Volume2,
  VolumeX,
  X,
} from 'lucide-react';
import { useAudioStore } from '@/stores/audioStore';
import { useTextToSpeechEngine } from '@/hooks/useTextToSpeech';
import { VoiceVisualizer } from '@/components/voice/VoiceVisualizer';
import { VoiceSelector } from '@/components/voice/VoiceSelector';
import { voiceService } from '@/services/voiceService';
import { toast } from 'sonner';

function formatSecs(secs: number): string {
  if (!Number.isFinite(secs) || secs < 0) return '0:00';
  const m = Math.floor(secs / 60);
  const s = Math.floor(secs % 60);
  return `${m}:${s.toString().padStart(2, '0')}`;
}

export const VoicePlayer: React.FC = () => {
  const {
    status,
    mode,
    title,
    datasetName,
    sentences,
    currentSentenceIndex,
    downloadUrl,
    currentTime,
    duration,
    expanded,
    notice,
    errorMessage,
    rate,
    muted,
    setExpanded,
    setMuted,
    setRate,
  } = useAudioStore();

  const { pause, resume, stop, restart, skipForward, skipBackward, seekTime, speakSentenceAt } =
    useTextToSpeechEngine();

  const [showSettings, setShowSettings] = useState(false);

  if (status === 'idle' || !expanded) return null;

  const isPlaying = status === 'playing';
  const isLoading = status === 'loading';
  const totalSentences = sentences.length;
  const sentenceProgress =
    totalSentences > 0 ? ((currentSentenceIndex + 1) / totalSentences) * 100 : 0;
  const timeProgress = duration > 0 ? (currentTime / duration) * 100 : 0;
  const progressPct = mode === 'backend' && duration > 0 ? timeProgress : sentenceProgress;

  const handleDownload = async () => {
    if (!downloadUrl) return;
    try {
      await voiceService.downloadBriefing({ download_url: downloadUrl, title, id: 0 });
      toast.success('Audio briefing downloaded.');
    } catch {
      toast.error('Could not download audio file.');
    }
  };

  return (
    <AnimatePresence>
      <div
        className="fixed inset-0 z-50 flex items-center justify-center bg-midnight/50 p-4 backdrop-blur-sm"
        role="dialog"
        aria-modal="true"
        aria-label="ORION Voice Audio Player"
      >
        <motion.div
          initial={{ opacity: 0, scale: 0.96, y: 14 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.96, y: 10 }}
          transition={{ duration: 0.22, ease: [0.22, 1, 0.36, 1] }}
          className="orion-card flex max-h-[90vh] w-full max-w-2xl flex-col overflow-hidden shadow-glow"
        >
          {/* Header */}
          <div className="flex items-center justify-between border-b border-line px-5 py-4">
            <div className="flex items-center gap-3 min-w-0">
              <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-cosmic to-teal-muted text-white">
                <Headphones className="h-4.5 w-4.5" />
              </span>
              <div className="min-w-0">
                <p className="truncate font-display text-sm font-semibold text-ink">{title || 'ORION Voice'}</p>
                <p className="truncate text-[11px] text-ink-muted">
                  {datasetName ? `${datasetName} · ` : ''}
                  {mode === 'backend' ? 'Neural Audio' : 'Browser Web Speech'}
                </p>
              </div>
            </div>
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => setExpanded(false)}
                aria-label="Minimize player"
                className="rounded-lg p-1.5 text-ink-muted hover:bg-surface-muted hover:text-ink"
              >
                <Minimize2 className="h-4 w-4" />
              </button>
              <button
                type="button"
                onClick={stop}
                aria-label="Stop and close player"
                className="rounded-lg p-1.5 text-ink-muted hover:bg-rose-50 hover:text-rose-600 dark:hover:bg-rose-950/40"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>

          {/* Body */}
          <div className="flex-1 space-y-5 overflow-y-auto p-5 sm:p-6">
            {notice && (
              <div className="rounded-xl border border-indigo-200/80 bg-indigo-50/70 px-3.5 py-2 text-xs text-indigo-cosmic dark:border-indigo-800/50 dark:bg-indigo-950/40 dark:text-indigo-200">
                {notice}
              </div>
            )}
            {errorMessage && (
              <div className="rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2 text-xs text-rose-700 dark:border-rose-900/50 dark:bg-rose-950/40 dark:text-rose-300">
                {errorMessage}
              </div>
            )}

            {/* Animated Visualizer */}
            <div className="rounded-2xl border border-line bg-surface-muted/35 py-5 px-4">
              <VoiceVisualizer />
            </div>

            {/* Progress Bar (Timestamps for backend MP3; Sentence segment progress for browser speech) */}
            <div className="space-y-1.5">
              {mode === 'backend' && duration > 0 ? (
                <input
                  type="range"
                  min={0}
                  max={duration}
                  step={0.2}
                  value={currentTime}
                  onChange={(e) => seekTime(Number(e.target.value))}
                  aria-label="Seek audio position"
                  className="w-full accent-indigo-cosmic"
                />
              ) : (
                <div className="h-2 w-full overflow-hidden rounded-full bg-surface-muted">
                  <motion.div
                    className="h-full rounded-full bg-gradient-to-r from-indigo-cosmic to-teal-muted"
                    animate={{ width: `${progressPct}%` }}
                    transition={{ duration: 0.25 }}
                  />
                </div>
              )}
              <div className="flex items-center justify-between font-mono text-[11px] text-ink-muted">
                <span>
                  {mode === 'backend' && duration > 0
                    ? formatSecs(currentTime)
                    : `Sentence ${Math.min(currentSentenceIndex + 1, Math.max(1, totalSentences))} of ${totalSentences}`}
                </span>
                <span>
                  {mode === 'backend' && duration > 0
                    ? formatSecs(duration)
                    : `${Math.round(progressPct)}%`}
                </span>
              </div>
            </div>

            {/* Primary Transport Controls */}
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div className="flex items-center gap-1.5">
                <button
                  type="button"
                  onClick={() => setMuted(!muted)}
                  aria-label={muted ? 'Unmute' : 'Mute'}
                  className="rounded-xl border border-line bg-surface p-2 text-ink-secondary hover:text-ink"
                >
                  {muted ? <VolumeX className="h-4 w-4" /> : <Volume2 className="h-4 w-4" />}
                </button>
                <button
                  type="button"
                  onClick={() => {
                    const speeds = [0.75, 1.0, 1.25, 1.5, 2.0];
                    const next = speeds[(speeds.indexOf(rate) + 1) % speeds.length] ?? 1.0;
                    setRate(next);
                  }}
                  className="rounded-xl border border-line bg-surface px-2.5 py-1.5 font-mono text-xs font-medium text-ink-secondary hover:text-ink"
                  title="Cycle playback speed"
                >
                  {rate}×
                </button>
              </div>

              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={restart}
                  aria-label="Restart narration"
                  className="rounded-xl border border-line bg-surface p-2 text-ink-secondary hover:text-ink"
                >
                  <RotateCcw className="h-4 w-4" />
                </button>
                <button
                  type="button"
                  onClick={skipBackward}
                  aria-label={mode === 'backend' ? 'Skip back 10 seconds' : 'Previous sentence'}
                  className="rounded-xl border border-line bg-surface p-2 text-ink-secondary hover:text-ink"
                >
                  <SkipBack className="h-4 w-4" />
                </button>
                <button
                  type="button"
                  onClick={() => (isPlaying ? pause() : resume())}
                  disabled={isLoading}
                  aria-label={isPlaying ? 'Pause' : 'Play'}
                  className="orion-btn-primary h-11 w-11 rounded-full p-0"
                >
                  {isLoading ? (
                    <Loader2 className="h-5 w-5 animate-spin" />
                  ) : isPlaying ? (
                    <Pause className="h-5 w-5" />
                  ) : (
                    <Play className="h-5 w-5 translate-x-0.5" />
                  )}
                </button>
                <button
                  type="button"
                  onClick={skipForward}
                  aria-label={mode === 'backend' ? 'Skip forward 10 seconds' : 'Next sentence'}
                  className="rounded-xl border border-line bg-surface p-2 text-ink-secondary hover:text-ink"
                >
                  <SkipForward className="h-4 w-4" />
                </button>
                <button
                  type="button"
                  onClick={stop}
                  aria-label="Stop playback"
                  className="rounded-xl border border-line bg-surface p-2 text-rose-600 hover:bg-rose-50 dark:text-rose-400 dark:hover:bg-rose-950/40"
                >
                  <Square className="h-4 w-4 fill-current" />
                </button>
              </div>

              <div className="flex items-center gap-1.5">
                {downloadUrl && (
                  <button
                    type="button"
                    onClick={handleDownload}
                    aria-label="Download MP3"
                    className="orion-btn-secondary py-1.5 px-2.5 text-xs"
                  >
                    <Download className="h-3.5 w-3.5" />
                    MP3
                  </button>
                )}
                <button
                  type="button"
                  onClick={() => setShowSettings((p) => !p)}
                  aria-label="Voice settings"
                  className={`rounded-xl border p-2 transition ${
                    showSettings
                      ? 'border-indigo-electric bg-indigo-50 text-indigo-cosmic dark:bg-indigo-950/60 dark:text-indigo-200'
                      : 'border-line bg-surface text-ink-secondary hover:text-ink'
                  }`}
                >
                  <Sliders className="h-4 w-4" />
                </button>
              </div>
            </div>

            {showSettings && <VoiceSelector />}

            {/* Interactive Transcript (Click any sentence to jump) */}
            {sentences.length > 0 && (
              <div className="space-y-2 border-t border-line pt-4">
                <p className="text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
                  Interactive Transcript (click any sentence to play)
                </p>
                <div className="max-h-44 space-y-1.5 overflow-y-auto pr-1 text-xs leading-relaxed">
                  {sentences.map((s, idx) => {
                    const active = idx === currentSentenceIndex;
                    return (
                      <button
                        key={idx}
                        type="button"
                        onClick={() =>
                          mode === 'browser' ? speakSentenceAt(idx) : undefined
                        }
                        className={`block w-full rounded-lg px-2.5 py-1.5 text-left transition ${
                          active
                            ? 'bg-indigo-50 text-indigo-cosmic font-medium dark:bg-indigo-950/60 dark:text-indigo-200'
                            : 'text-ink-secondary hover:bg-surface-muted'
                        }`}
                      >
                        {s}
                      </button>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        </motion.div>
      </div>
    </AnimatePresence>
  );
};
