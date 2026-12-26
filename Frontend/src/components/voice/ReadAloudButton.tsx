import React, { useState } from 'react';
import { ChevronDown, Headphones, Loader2, Pause, Play, Volume2 } from 'lucide-react';
import { AnimatePresence, motion } from 'framer-motion';
import { useAudioStore } from '@/stores/audioStore';
import { useTextToSpeechEngine } from '@/hooks/useTextToSpeech';
import type { BriefingType } from '@/services/voiceService';
import { cn } from '@/utils/format';

interface ReadAloudButtonProps {
  text?: string;
  title: string;
  sourceKey: string;
  datasetId?: number | null;
  versionId?: number | null;
  datasetName?: string;
  variant?: 'summary' | 'story' | 'compact';
  enableBriefingMenu?: boolean;
  className?: string;
}

const BRIEFING_OPTIONS: { type: BriefingType; label: string; desc: string }[] = [
  { type: 'quick_briefing', label: 'Quick Briefing', desc: 'Concise key findings' },
  { type: 'executive_briefing', label: 'Executive Briefing', desc: 'Business summary' },
  { type: 'complete_story', label: 'Complete Data Story', desc: 'Detailed narrative' },
  { type: 'student_friendly', label: 'Student-Friendly', desc: 'Simplified explanation' },
];

export const ReadAloudButton: React.FC<ReadAloudButtonProps> = ({
  text,
  title,
  sourceKey,
  datasetId = null,
  versionId = null,
  datasetName = '',
  variant = 'summary',
  enableBriefingMenu = false,
  className,
}) => {
  const { status, sourceKey: activeKey, setExpanded } = useAudioStore();
  const { playText, playBriefingFromBackend, pause, resume } = useTextToSpeechEngine();
  const [menuOpen, setMenuOpen] = useState(false);

  const isThisActive = activeKey === sourceKey && status !== 'idle';
  const isPlaying = isThisActive && status === 'playing';
  const isLoading = isThisActive && status === 'loading';

  const handlePrimaryClick = () => {
    if (isLoading) return;
    if (isPlaying) {
      pause();
      return;
    }
    if (isThisActive && status === 'paused') {
      resume();
      return;
    }
    if (text && text.trim()) {
      playText({
        title,
        text,
        datasetId,
        datasetName,
        sourceKey,
      });
    } else if (datasetId) {
      void playBriefingFromBackend({
        title,
        datasetId,
        versionId,
        datasetName,
        sourceKey,
        saveToHistory: true,
      });
    }
  };

  if (variant === 'compact') {
    return (
      <button
        type="button"
        onClick={handlePrimaryClick}
        title={isPlaying ? 'Pause narration' : 'Listen to this response'}
        aria-label={isPlaying ? `Pause ${title}` : `Listen to ${title}`}
        className={cn(
          'inline-flex h-7 w-7 items-center justify-center rounded-lg border transition active:scale-95',
          isPlaying
            ? 'border-indigo-electric bg-indigo-50 text-indigo-cosmic dark:bg-indigo-950/60 dark:text-indigo-300'
            : 'border-line bg-surface text-ink-muted hover:border-indigo-electric/40 hover:text-indigo-cosmic',
          className
        )}
      >
        {isLoading ? (
          <Loader2 className="h-3.5 w-3.5 animate-spin" />
        ) : isPlaying ? (
          <Pause className="h-3.5 w-3.5" />
        ) : (
          <Volume2 className="h-3.5 w-3.5" />
        )}
      </button>
    );
  }

  const label =
    isPlaying
      ? 'Pause Audio'
      : isThisActive && status === 'paused'
      ? 'Resume Audio'
      : variant === 'story'
      ? 'Play Audio Story'
      : 'Listen to Summary';

  return (
    <div className={cn('relative inline-flex items-center', className)}>
      <button
        type="button"
        onClick={handlePrimaryClick}
        onDoubleClick={() => isThisActive && setExpanded(true)}
        className={cn(
          'inline-flex items-center gap-2 rounded-xl border px-3.5 py-2 text-xs font-medium transition active:scale-[0.98]',
          isPlaying
            ? 'border-teal-muted/50 bg-teal-50 text-teal-700 dark:bg-teal-950/40 dark:text-teal-300'
            : 'border-indigo-200/80 bg-indigo-50/75 text-indigo-cosmic hover:bg-indigo-100/80 dark:border-indigo-800/50 dark:bg-indigo-950/50 dark:text-indigo-200',
          enableBriefingMenu && datasetId ? 'rounded-r-none border-r-0' : ''
        )}
      >
        {isLoading ? (
          <Loader2 className="h-3.5 w-3.5 animate-spin" />
        ) : isPlaying ? (
          <Pause className="h-3.5 w-3.5" />
        ) : variant === 'story' ? (
          <Play className="h-3.5 w-3.5" />
        ) : (
          <Headphones className="h-3.5 w-3.5" />
        )}
        <span>{label}</span>
      </button>

      {enableBriefingMenu && datasetId && (
        <>
          <button
            type="button"
            onClick={() => setMenuOpen((p) => !p)}
            aria-label="Choose audio briefing format"
            className="inline-flex h-full items-center rounded-r-xl border border-indigo-200/80 bg-indigo-50/75 px-2 py-2 text-indigo-cosmic hover:bg-indigo-100/80 dark:border-indigo-800/50 dark:bg-indigo-950/50 dark:text-indigo-200"
          >
            <ChevronDown className="h-3.5 w-3.5" />
          </button>

          <AnimatePresence>
            {menuOpen && (
              <>
                <div className="fixed inset-0 z-20" onClick={() => setMenuOpen(false)} />
                <motion.div
                  initial={{ opacity: 0, y: 6, scale: 0.97 }}
                  animate={{ opacity: 1, y: 0, scale: 1 }}
                  exit={{ opacity: 0, y: 4, scale: 0.97 }}
                  transition={{ duration: 0.14 }}
                  className="orion-card absolute right-0 top-full z-30 mt-2 w-60 p-1.5 shadow-glow"
                >
                  <p className="px-2.5 py-1.5 text-[10px] font-semibold uppercase tracking-wider text-ink-muted">
                    ORION Voice Briefings
                  </p>
                  {BRIEFING_OPTIONS.map((opt) => (
                    <button
                      key={opt.type}
                      type="button"
                      onClick={() => {
                        setMenuOpen(false);
                        void playBriefingFromBackend({
                          title: `${datasetName || 'Dataset'} — ${opt.label}`,
                          datasetId,
                          versionId,
                          datasetName,
                          briefingType: opt.type,
                          sourceKey,
                          saveToHistory: true,
                        });
                      }}
                      className="flex w-full flex-col rounded-lg px-2.5 py-2 text-left transition hover:bg-surface-muted"
                    >
                      <span className="text-xs font-medium text-ink">{opt.label}</span>
                      <span className="text-[11px] text-ink-muted">{opt.desc}</span>
                    </button>
                  ))}
                </motion.div>
              </>
            )}
          </AnimatePresence>
        </>
      )}
    </div>
  );
};
