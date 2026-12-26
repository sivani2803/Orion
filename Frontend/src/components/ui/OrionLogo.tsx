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
          background: 'linear-gradient(135deg, #101828 0%, #312E81 58%, #4338CA 100%)',
        }}
      >
        <svg viewBox="0 0 40 40" className="h-[78%] w-[78%]" fill="none" aria-hidden="true">
          <path
            d="M11 7.5L29 10.5L23.5 19.5L16.5 19.5L11 7.5Z"
            stroke="#C7D2FE"
            strokeOpacity="0.72"
            strokeWidth="1.4"
            strokeLinejoin="round"
          />
          <path
            d="M16.5 19.5L9.5 32.5L30.5 31L23.5 19.5"
            stroke="#A78BFA"
            strokeOpacity="0.78"
            strokeWidth="1.4"
            strokeLinejoin="round"
          />
          <path
            d="M14.5 20.5L20 19.5L25.5 18.5"
            stroke="#FFFFFF"
            strokeOpacity="0.92"
            strokeWidth="1.5"
            strokeLinecap="round"
          />
          <circle cx="11" cy="7.5" r="2.4" fill="#FFFFFF" />
          <circle cx="29" cy="10.5" r="2" fill="#C4B5FD" />
          <circle cx="14.5" cy="20.5" r="1.7" fill="#FFFFFF" />
          <circle cx="20" cy="19.5" r="2.1" fill="#6366F1" stroke="#FFFFFF" strokeWidth="1" />
          <circle cx="25.5" cy="18.5" r="1.7" fill="#FFFFFF" />
          <circle cx="9.5" cy="32.5" r="2.2" fill="#10B981" />
          <circle cx="30.5" cy="31" r="2" fill="#E0E7FF" />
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
