import React, { useEffect, useMemo, useRef } from 'react';
import { splitIntoSentences, useAudioStore } from '@/stores/audioStore';
import { useTextToSpeechEngine } from '@/hooks/useTextToSpeech';
import { cn } from '@/utils/format';

interface SynchronizedTextProps {
  text: string;
  sourceKey: string;
  title: string;
  datasetId?: number | null;
  datasetName?: string;
  className?: string;
}

export const SynchronizedText: React.FC<SynchronizedTextProps> = ({
  text,
  sourceKey,
  title,
  datasetId = null,
  datasetName = '',
  className,
}) => {
  const { status, sourceKey: activeKey, currentSentenceIndex, autoScroll } = useAudioStore();
  const { playText, speakSentenceAt } = useTextToSpeechEngine();
  const activeRef = useRef<HTMLSpanElement | null>(null);

  const sentences = useMemo(() => splitIntoSentences(text), [text]);
  const isThisPlaying = status !== 'idle' && activeKey === sourceKey;

  useEffect(() => {
    if (!isThisPlaying || !autoScroll || !activeRef.current) return;
    activeRef.current.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
  }, [isThisPlaying, autoScroll, currentSentenceIndex]);

  if (sentences.length === 0) {
    return <p className={className}>{text}</p>;
  }

  const handleSentenceClick = (idx: number) => {
    if (isThisPlaying) {
      speakSentenceAt(idx);
    } else {
      playText({
        title,
        text,
        datasetId,
        datasetName,
        sourceKey,
        startIndex: idx,
      });
    }
  };

  return (
    <p className={cn('leading-relaxed', className)}>
      {sentences.map((sentence, idx) => {
        const isCurrent = isThisPlaying && idx === currentSentenceIndex;
        return (
          <React.Fragment key={idx}>
            <span
              ref={isCurrent ? activeRef : undefined}
              onClick={() => handleSentenceClick(idx)}
              title="Click to narrate from this sentence"
              className={cn(
                'cursor-pointer rounded-md px-0.5 transition-colors duration-200 hover:bg-indigo-50/70 dark:hover:bg-indigo-950/40',
                isCurrent &&
                  'bg-indigo-100/90 text-indigo-cosmic font-medium ring-1 ring-indigo-300/60 dark:bg-indigo-900/60 dark:text-indigo-100 dark:ring-indigo-600/50'
              )}
            >
              {sentence}
            </span>
            {idx < sentences.length - 1 ? ' ' : ''}
          </React.Fragment>
        );
      })}
    </p>
  );
};
