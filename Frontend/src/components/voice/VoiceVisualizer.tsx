import React, { useEffect, useRef } from 'react';
import { motion } from 'framer-motion';
import { useAudioStore } from '@/stores/audioStore';
import { getSharedAnalyser } from '@/hooks/useTextToSpeech';
import { cn } from '@/utils/format';

interface VoiceVisualizerProps {
  compact?: boolean;
  className?: string;
}

const BAR_COUNT = 24;

export const VoiceVisualizer: React.FC<VoiceVisualizerProps> = ({
  compact = false,
  className,
}) => {
  const { status, mode } = useAudioStore();
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const isPlaying = status === 'playing';
  const isLoading = status === 'loading';

  const prefersReduced =
    typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // Real Web Audio API frequency visualization for backend-generated MP3 audio
  useEffect(() => {
    if (mode !== 'backend' || !isPlaying || prefersReduced) return;
    const analyser = getSharedAnalyser();
    const canvas = canvasRef.current;
    if (!analyser || !canvas) return;

    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const dataArray = new Uint8Array(analyser.frequencyBinCount);
    let rafId = 0;

    const draw = () => {
      analyser.getByteFrequencyData(dataArray);
      const { width, height } = canvas;
      ctx.clearRect(0, 0, width, height);

      const barW = Math.max(3, (width - (BAR_COUNT - 1) * 3) / BAR_COUNT);
      for (let i = 0; i < BAR_COUNT; i++) {
        const val = dataArray[i % dataArray.length] ?? 0;
        const barH = Math.max(4, (val / 255) * (height - 4));
        const x = i * (barW + 3);
        const y = (height - barH) / 2;

        const grad = ctx.createLinearGradient(0, y, 0, y + barH);
        grad.addColorStop(0, '#4338CA');
        grad.addColorStop(1, '#0D9488');
        ctx.fillStyle = grad;
        ctx.beginPath();
        ctx.roundRect(x, y, barW, barH, 3);
        ctx.fill();
      }
      rafId = requestAnimationFrame(draw);
    };

    rafId = requestAnimationFrame(draw);
    return () => cancelAnimationFrame(rafId);
  }, [mode, isPlaying, prefersReduced]);

  if (mode === 'backend' && !compact) {
    return (
      <div className={cn('flex flex-col items-center gap-1.5', className)}>
        <canvas
          ref={canvasRef}
          width={320}
          height={48}
          className="h-12 w-full max-w-xs"
          aria-hidden="true"
        />
        <span className="text-[10px] font-medium text-teal-muted">
          {isPlaying ? 'Live Web Audio spectrum' : isLoading ? 'Generating neural voice…' : 'Neural audio ready'}
        </span>
      </div>
    );
  }

  // Decorative speaking indicator for browser Web Speech API (explicitly not a measured waveform)
  const bars = compact ? 5 : 14;
  return (
    <div className={cn('flex flex-col items-center gap-1', className)}>
      <div
        className={cn(
          'flex items-center justify-center gap-1',
          compact ? 'h-5' : 'h-10'
        )}
        aria-hidden="true"
      >
        {Array.from({ length: bars }).map((_, idx) => {
          const baseHeight = compact ? 6 : 8;
          const peakHeight = compact ? 16 : 28 + ((idx * 7) % 12);
          return (
            <motion.span
              key={idx}
              animate={
                isPlaying && !prefersReduced
                  ? {
                      height: [baseHeight, peakHeight, baseHeight + 3, peakHeight * 0.7, baseHeight],
                    }
                  : isLoading && !prefersReduced
                  ? { opacity: [0.35, 1, 0.35], height: baseHeight + 4 }
                  : { height: baseHeight }
              }
              transition={
                isPlaying || isLoading
                  ? {
                      duration: 0.9 + (idx % 4) * 0.16,
                      repeat: Infinity,
                      ease: 'easeInOut',
                      delay: idx * 0.05,
                    }
                  : { duration: 0.2 }
              }
              className={cn(
                'w-1 rounded-full',
                idx % 2 === 0 ? 'bg-indigo-cosmic dark:bg-indigo-electric' : 'bg-teal-muted'
              )}
              style={{ height: baseHeight }}
            />
          );
        })}
      </div>
      {!compact && (
        <span className="text-[10px] font-medium text-ink-muted">
          {isLoading
            ? 'Preparing narration…'
            : isPlaying
            ? 'Speaking indicator · Browser Web Speech'
            : 'Paused'}
        </span>
      )}
    </div>
  );
};
