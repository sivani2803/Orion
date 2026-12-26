import React, { useEffect, useRef } from 'react';
import { useWorkspaceStore } from '@/stores/workspaceStore';

interface ConstellationCanvasProps {
  className?: string;
  density?: number;
  interactive?: boolean;
}

/**
 * Lightweight, GPU-friendly interactive Orion constellation starfield rendered on HTML5 Canvas.
 * Gently responds to cursor movement and respects prefers-reduced-motion.
 */
export const ConstellationCanvas: React.FC<ConstellationCanvasProps> = ({
  className = '',
  density = 64,
  interactive = true,
}) => {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const theme = useWorkspaceStore((s) => s.theme);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    const prefersReduced =
      typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

    let animId = 0;
    let width = 0;
    let height = 0;
    const pointer = { x: -9999, y: -9999, active: false };

    interface Star {
      x: number;
      y: number;
      vx: number;
      vy: number;
      r: number;
      alpha: number;
      color: string;
    }

    const lightPalette = ['#4338CA', '#6366F1', '#A78BFA', '#10B981', '#818CF8'];
    const darkPalette = ['#C7D2FE', '#A78BFA', '#818CF8', '#34D399', '#FFFFFF'];
    const palette = theme === 'dark' ? darkPalette : lightPalette;

    let stars: Star[] = [];

    const resize = () => {
      const parent = canvas.parentElement;
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      width = parent ? parent.clientWidth : window.innerWidth;
      height = parent ? parent.clientHeight : window.innerHeight;
      canvas.width = Math.max(1, width * dpr);
      canvas.height = Math.max(1, height * dpr);
      canvas.style.width = `${width}px`;
      canvas.style.height = `${height}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

      stars = Array.from({ length: density }, (_, idx) => ({
        x: Math.random() * width,
        y: Math.random() * height,
        vx: (Math.random() - 0.5) * 0.22,
        vy: (Math.random() - 0.5) * 0.22,
        r: idx % 9 === 0 ? 2.6 : 1.1 + Math.random() * 1.4,
        alpha: 0.28 + Math.random() * 0.45,
        color: palette[idx % palette.length],
      }));
    };

    const draw = () => {
      ctx.clearRect(0, 0, width, height);

      // Update positions gently
      if (!prefersReduced) {
        for (const s of stars) {
          s.x += s.vx;
          s.y += s.vy;
          if (s.x < 0 || s.x > width) s.vx *= -1;
          if (s.y < 0 || s.y > height) s.vy *= -1;

          if (interactive && pointer.active) {
            const dx = pointer.x - s.x;
            const dy = pointer.y - s.y;
            const dist = Math.hypot(dx, dy);
            if (dist < 170 && dist > 1) {
              s.x += (dx / dist) * 0.14;
              s.y += (dy / dist) * 0.14;
            }
          }
        }
      }

      // Draw fine constellation filaments
      const maxDist = 135;
      for (let i = 0; i < stars.length; i++) {
        for (let j = i + 1; j < stars.length; j++) {
          const a = stars[i];
          const b = stars[j];
          const dist = Math.hypot(a.x - b.x, a.y - b.y);
          if (dist < maxDist) {
            const opacity = (1 - dist / maxDist) * (theme === 'dark' ? 0.22 : 0.13);
            ctx.beginPath();
            ctx.strokeStyle =
              theme === 'dark'
                ? `rgba(167, 139, 250, ${opacity})`
                : `rgba(67, 56, 202, ${opacity})`;
            ctx.lineWidth = 0.8;
            ctx.moveTo(a.x, a.y);
            ctx.lineTo(b.x, b.y);
            ctx.stroke();
          }
        }
      }

      // Draw cursor proximity links
      if (interactive && pointer.active) {
        for (const s of stars) {
          const dist = Math.hypot(pointer.x - s.x, pointer.y - s.y);
          if (dist < 175) {
            const opacity = (1 - dist / 175) * (theme === 'dark' ? 0.35 : 0.24);
            ctx.beginPath();
            ctx.strokeStyle =
              theme === 'dark'
                ? `rgba(99, 102, 241, ${opacity})`
                : `rgba(99, 102, 241, ${opacity})`;
            ctx.lineWidth = 0.9;
            ctx.moveTo(pointer.x, pointer.y);
            ctx.lineTo(s.x, s.y);
            ctx.stroke();
          }
        }
      }

      // Draw stars
      for (const s of stars) {
        ctx.beginPath();
        ctx.globalAlpha = s.alpha;
        ctx.fillStyle = s.color;
        ctx.arc(s.x, s.y, s.r, 0, Math.PI * 2);
        ctx.fill();
      }
      ctx.globalAlpha = 1;

      if (!prefersReduced) {
        animId = window.requestAnimationFrame(draw);
      }
    };

    const handleMove = (e: MouseEvent) => {
      const rect = canvas.getBoundingClientRect();
      pointer.x = e.clientX - rect.left;
      pointer.y = e.clientY - rect.top;
      pointer.active = true;
    };

    const handleLeave = () => {
      pointer.active = false;
    };

    resize();
    draw();

    window.addEventListener('resize', resize);
    if (interactive) {
      window.addEventListener('mousemove', handleMove, { passive: true });
      window.addEventListener('mouseleave', handleLeave);
    }

    return () => {
      window.cancelAnimationFrame(animId);
      window.removeEventListener('resize', resize);
      if (interactive) {
        window.removeEventListener('mousemove', handleMove);
        window.removeEventListener('mouseleave', handleLeave);
      }
    };
  }, [density, interactive, theme]);

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      className={`pointer-events-none block h-full w-full ${className}`}
    />
  );
};
