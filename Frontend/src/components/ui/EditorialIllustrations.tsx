import React from 'react';
import { motion } from 'framer-motion';

export type IllustrationKind =
  | 'datasets'
  | 'conversations'
  | 'reports'
  | 'history'
  | 'predictions'
  | 'analytics'
  | 'copilot'
  | 'storytelling'
  | 'comparisons';

export const EditorialIllustration: React.FC<{
  kind: IllustrationKind;
  className?: string;
}> = ({ kind, className = 'h-44 w-64' }) => {
  return (
    <div
      className={`relative flex items-center justify-center overflow-hidden rounded-2xl border border-line/70 bg-gradient-to-br from-indigo-50/70 via-white to-teal-50/60 p-4 shadow-soft dark:from-indigo-950/30 dark:via-slate-900/70 dark:to-teal-950/25 ${className}`}
      aria-hidden="true"
    >
      {kind === 'datasets' && (
        <svg viewBox="0 0 240 160" className="h-full w-full" fill="none">
          <rect x="28" y="34" width="184" height="102" rx="14" fill="currentColor" className="text-white dark:text-slate-800" stroke="#CBD5E1" strokeWidth="1.2" />
          <rect x="42" y="50" width="156" height="18" rx="6" fill="#EEF2FF" />
          <rect x="48" y="56" width="38" height="6" rx="3" fill="#4338CA" />
          <rect x="94" y="56" width="44" height="6" rx="3" fill="#6366F1" fillOpacity="0.6" />
          <rect x="146" y="56" width="38" height="6" rx="3" fill="#0D9488" fillOpacity="0.7" />
          {[78, 96, 114].map((y, idx) => (
            <g key={y}>
              <rect x="42" y={y} width="156" height="12" rx="4" fill={idx % 2 === 0 ? '#F8FAFC' : '#F1F5F9'} />
              <rect x="48" y={y + 3.5} width="32" height="5" rx="2.5" fill="#94A3B8" fillOpacity="0.65" />
              <rect x="94" y={y + 3.5} width="40" height="5" rx="2.5" fill="#6366F1" fillOpacity="0.35" />
              <rect x="146" y={y + 3.5} width="30" height="5" rx="2.5" fill="#0D9488" fillOpacity="0.45" />
            </g>
          ))}
          <motion.circle
            cx="196"
            cy="36"
            r="16"
            fill="#4338CA"
            initial={{ scale: 0.9 }}
            animate={{ scale: [0.95, 1.04, 0.95] }}
            transition={{ duration: 4, repeat: Infinity, ease: 'easeInOut' }}
          />
          <path d="M196 30v12M190 36h12" stroke="#FFFFFF" strokeWidth="2" strokeLinecap="round" />
        </svg>
      )}

      {kind === 'conversations' && (
        <svg viewBox="0 0 240 160" className="h-full w-full" fill="none">
          <motion.g
            animate={{ y: [0, -3, 0] }}
            transition={{ duration: 4.5, repeat: Infinity, ease: 'easeInOut' }}
          >
            <rect x="26" y="24" width="136" height="52" rx="14" fill="#FFFFFF" stroke="#E2E8F0" strokeWidth="1.3" />
            <circle cx="46" cy="44" r="9" fill="#EEF2FF" />
            <path d="M42 44h8M46 40v8" stroke="#4338CA" strokeWidth="1.6" strokeLinecap="round" />
            <rect x="64" y="37" width="80" height="6" rx="3" fill="#1E293B" fillOpacity="0.75" />
            <rect x="64" y="49" width="60" height="5" rx="2.5" fill="#64748B" fillOpacity="0.45" />
          </motion.g>
          <motion.g
            animate={{ y: [0, 3, 0] }}
            transition={{ duration: 4.5, repeat: Infinity, ease: 'easeInOut', delay: 0.4 }}
          >
            <rect x="76" y="84" width="138" height="54" rx="14" fill="#4338CA" />
            <rect x="92" y="99" width="96" height="6" rx="3" fill="#FFFFFF" fillOpacity="0.92" />
            <rect x="92" y="111" width="74" height="5" rx="2.5" fill="#C7D2FE" fillOpacity="0.8" />
            <rect x="92" y="122" width="44" height="5" rx="2.5" fill="#5EEAD4" />
          </motion.g>
        </svg>
      )}

      {kind === 'reports' && (
        <svg viewBox="0 0 240 160" className="h-full w-full" fill="none">
          <rect x="52" y="22" width="136" height="118" rx="12" fill="#F1F5F9" stroke="#CBD5E1" strokeWidth="1.2" transform="rotate(-4 120 80)" />
          <rect x="56" y="20" width="132" height="118" rx="12" fill="#FFFFFF" stroke="#CBD5E1" strokeWidth="1.3" />
          <rect x="72" y="36" width="56" height="7" rx="3.5" fill="#101828" />
          <rect x="72" y="48" width="92" height="4.5" rx="2.2" fill="#94A3B8" />
          <rect x="72" y="64" width="98" height="38" rx="8" fill="#EEF2FF" />
          <path d="M80 92L98 78L116 84L138 70L160 76" stroke="#4338CA" strokeWidth="2.4" strokeLinecap="round" strokeLinejoin="round" />
          <circle cx="138" cy="70" r="3.5" fill="#0D9488" />
          <rect x="72" y="112" width="84" height="5" rx="2.5" fill="#CBD5E1" />
          <rect x="72" y="121" width="60" height="5" rx="2.5" fill="#CBD5E1" />
        </svg>
      )}

      {kind === 'history' && (
        <svg viewBox="0 0 240 160" className="h-full w-full" fill="none">
          <line x1="56" y1="28" x2="56" y2="134" stroke="#CBD5E1" strokeWidth="2" strokeDasharray="4 4" />
          {[36, 76, 116].map((y, idx) => (
            <g key={y}>
              <circle cx="56" cy={y + 8} r="7" fill={idx === 0 ? '#4338CA' : idx === 1 ? '#0D9488' : '#A78BFA'} />
              <rect x="76" y={y - 4} width="128" height="26" rx="9" fill="#FFFFFF" stroke="#E2E8F0" strokeWidth="1.2" />
              <rect x="88" y={y + 3} width={78 - idx * 12} height="5.5" rx="2.75" fill="#1E293B" fillOpacity="0.8" />
              <rect x="88" y={y + 12} width="46" height="4" rx="2" fill="#94A3B8" />
            </g>
          ))}
        </svg>
      )}

      {(kind === 'predictions' || kind === 'analytics' || kind === 'storytelling' || kind === 'comparisons' || kind === 'copilot') && (
        <svg viewBox="0 0 240 160" className="h-full w-full" fill="none">
          <rect x="26" y="24" width="188" height="112" rx="14" fill="#FFFFFF" stroke="#E2E8F0" strokeWidth="1.2" />
          <path d="M44 108H196" stroke="#E2E8F0" strokeWidth="1.4" strokeLinecap="round" />
          <path d="M44 46V108" stroke="#E2E8F0" strokeWidth="1.4" strokeLinecap="round" />
          <path d="M48 96C68 94 78 72 102 76C124 80 132 54 152 56" stroke="#4338CA" strokeWidth="2.8" strokeLinecap="round" />
          <path d="M152 56C168 58 178 44 194 40" stroke="#0D9488" strokeWidth="2.8" strokeDasharray="5 5" strokeLinecap="round" />
          <path d="M152 56C168 58 178 44 194 40L194 64C178 68 168 72 152 56Z" fill="#0D9488" fillOpacity="0.16" />
          <circle cx="152" cy="56" r="4.5" fill="#4338CA" stroke="#FFFFFF" strokeWidth="1.5" />
          <circle cx="194" cy="40" r="4.5" fill="#0D9488" stroke="#FFFFFF" strokeWidth="1.5" />
          <rect x="52" y="34" width="48" height="6" rx="3" fill="#EEF2FF" />
          <rect x="108" y="34" width="36" height="6" rx="3" fill="#CCFBF1" />
        </svg>
      )}
    </div>
  );
};
