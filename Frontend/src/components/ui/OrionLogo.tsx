import React from 'react';
import { cn } from '@/utils/format';

interface OrionLogoProps {
  className?: string;
  showWordmark?: boolean;
  showTagline?: boolean;
  size?: 'sm' | 'md' | 'lg';
  inverted?: boolean;
}

export const OrionLogo: React.FC<OrionLogoProps> = ({
  className,
  showWordmark = true,
  showTagline = false,
  size = 'md',
  inverted = false,
}) => {
  const iconSize = size === 'sm' ? 'h-8 w-8' : size === 'lg' ? 'h-11 w-11' : 'h-9 w-9';
  const textSize = size === 'sm' ? 'text-base' : size === 'lg' ? 'text-2xl' : 'text-lg';

  return (
    <div className={cn('inline-flex items-center gap-2.5 select-none', className)}>
      <div
        className={cn(
          'relative flex shrink-0 items-center justify-center rounded-xl shadow-soft ring-1 ring-indigo-500/20',
          iconSize
        )}
        style={{
          background: 'linear-gradient(135deg, #101828 0%, #312E81 58%, #0D9488 100%)',
        }}
      >
        <svg viewBox="0 0 40 40" className="h-[78%] w-[78%]" fill="none" aria-hidden="true">
          <rect x="8.5" y="21" width="5" height="10.5" rx="2" fill="#E0E7FF" fillOpacity="0.88" />
          <rect x="17.5" y="14" width="5" height="17.5" rx="2" fill="#FFFFFF" />
          <rect x="26.5" y="8.5" width="5" height="23" rx="2" fill="#5EEAD4" />
          <path
            d="M9 17.5C13.5 17.5 15.5 11.5 20 11.5C24.5 11.5 26 7.5 31 7.5"
            stroke="#C4B5FD"
            strokeWidth="1.65"
            strokeLinecap="round"
          />
          <circle cx="31" cy="7.5" r="2" fill="#FFFFFF" />
        </svg>
      </div>
      {showWordmark && (
        <div className="flex flex-col leading-none">
          <span
            className={cn(
              'font-display font-bold tracking-[0.14em]',
              textSize,
              inverted ? 'text-white' : 'text-ink'
            )}
          >
            ORION
          </span>
          {showTagline && (
            <span
              className={cn(
                'mt-1 text-[10px] font-medium tracking-wide',
                inverted ? 'text-indigo-200/80' : 'text-ink-muted'
              )}
            >
              Analytical Intelligence
            </span>
          )}
        </div>
      )}
    </div>
  );
};
