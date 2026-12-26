import React from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { Loader2, Maximize2, Pause, Play, Square } from 'lucide-react';
import { useAudioStore } from '@/stores/audioStore';
import { useTextToSpeechEngine } from '@/hooks/useTextToSpeech';
import { VoiceVisualizer } from '@/components/voice/VoiceVisualizer';
import { VoicePlayer } from '@/components/voice/VoicePlayer';

export const FloatingAudioPlayer: React.FC = () => {
  const {
    status,
    title,
    datasetName,
    sentences,
    currentSentenceIndex,
    expanded,
    setExpanded,
  } = useAudioStore();

  const { pause, resume, stop } = useTextToSpeechEngine();

  const isVisible = status !== 'idle';
  const isPlaying = status === 'playing';
  const isLoading = status === 'loading';
  const progress =
    sentences.length > 0 ? ((currentSentenceIndex + 1) / sentences.length) * 100 : 0;

  return (
    <>
      <AnimatePresence>
        {isVisible && !expanded && (
          <motion.aside
            initial={{ opacity: 0, y: 24, scale: 0.96 }}
            animate={{ opacity: 1, y: 0, scale: 1 }}
            exit={{ opacity: 0, y: 20, scale: 0.96 }}
            transition={{ type: 'spring', stiffness: 360, damping: 28 }}
            aria-label="ORION Voice mini player"
            className="glass-panel fixed bottom-4 right-4 z-40 w-[calc(100%-2rem)] max-w-sm overflow-hidden rounded-2xl shadow-glow sm:bottom-6 sm:right-6"
          >
            {/* Top slim progress strip */}
            <div className="h-1 w-full bg-surface-muted">
              <motion.div
                className="h-full bg-gradient-to-r from-indigo-cosmic to-teal-muted"
                animate={{ width: `${progress}%` }}
                transition={{ duration: 0.25 }}
              />
            </div>

            <div className="flex items-center justify-between gap-3 px-4 py-3">
              <div className="flex min-w-0 items-center gap-3">
                <VoiceVisualizer compact />
                <div className="min-w-0">
                  <p className="truncate text-xs font-semibold text-ink">{title || 'ORION Voice'}</p>
                  <p className="truncate text-[11px] text-ink-muted">
                    {datasetName || 'Audio briefing'}
                  </p>
                </div>
              </div>

              <div className="flex shrink-0 items-center gap-1">
                <button
                  type="button"
                  onClick={() => (isPlaying ? pause() : resume())}
                  disabled={isLoading}
                  aria-label={isPlaying ? 'Pause narration' : 'Resume narration'}
                  className="inline-flex h-8 w-8 items-center justify-center rounded-xl bg-indigo-cosmic text-white transition hover:bg-indigo-electric"
                >
                  {isLoading ? (
                    <Loader2 className="h-3.5 w-3.5 animate-spin" />
                  ) : isPlaying ? (
                    <Pause className="h-3.5 w-3.5" />
                  ) : (
                    <Play className="h-3.5 w-3.5 translate-x-0.5" />
                  )}
                </button>
                <button
                  type="button"
                  onClick={stop}
                  aria-label="Stop narration"
                  className="inline-flex h-8 w-8 items-center justify-center rounded-xl border border-line bg-surface text-ink-secondary hover:text-rose-600"
                >
                  <Square className="h-3.5 w-3.5 fill-current" />
                </button>
                <button
                  type="button"
                  onClick={() => setExpanded(true)}
                  aria-label="Expand audio player"
                  className="inline-flex h-8 w-8 items-center justify-center rounded-xl border border-line bg-surface text-ink-secondary hover:text-indigo-cosmic"
                >
                  <Maximize2 className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          </motion.aside>
        )}
      </AnimatePresence>

      <VoicePlayer />
    </>
  );
};
