import React from 'react';
import { AnimatePresence, motion } from 'framer-motion';
import { AlertCircle, RefreshCw } from 'lucide-react';
import { cn } from '@/utils/format';
import { EditorialIllustration, type IllustrationKind } from '@/components/ui/EditorialIllustrations';

export const SkeletonBlock: React.FC<{ className?: string }> = ({ className }) => (
  <div className={cn('orion-skeleton h-4 w-full', className)} />
);

export const DashboardSkeleton: React.FC = () => (
  <div className="space-y-6">
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {Array.from({ length: 4 }).map((_, i) => (
        <div key={i} className="orion-card p-5 space-y-3">
          <SkeletonBlock className="h-3.5 w-24" />
          <SkeletonBlock className="h-8 w-28" />
          <SkeletonBlock className="h-3 w-36" />
        </div>
      ))}
    </div>
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
      <div className="orion-card p-6 lg:col-span-8 space-y-4">
        <SkeletonBlock className="h-5 w-48" />
        <SkeletonBlock className="h-64 w-full" />
      </div>
      <div className="orion-card p-6 lg:col-span-4 space-y-4">
        <SkeletonBlock className="h-5 w-40" />
        <SkeletonBlock className="h-64 w-full" />
      </div>
    </div>
  </div>
);

interface EmptyStateProps {
  icon?: React.ReactNode;
  imageSrc?: string;
  illustration?: IllustrationKind;
  title: string;
  description: string;
  action?: React.ReactNode;
  className?: string;
}

export const EmptyState: React.FC<EmptyStateProps> = ({
  icon,
  imageSrc,
  illustration,
  title,
  description,
  action,
  className,
}) => (
  <motion.div
    initial={{ opacity: 0, y: 8 }}
    animate={{ opacity: 1, y: 0 }}
    transition={{ duration: 0.32, ease: [0.22, 1, 0.36, 1] }}
    className={cn(
      'orion-card flex flex-col items-center justify-center px-6 py-14 text-center',
      className
    )}
  >
    {imageSrc ? (
      <div className="mb-5 overflow-hidden rounded-2xl border border-line/70 bg-surface-muted/40 shadow-soft">
        <img src={imageSrc} alt="" loading="lazy" className="h-44 w-64 object-cover" />
      </div>
    ) : illustration ? (
      <div className="mb-5">
        <EditorialIllustration kind={illustration} />
      </div>
    ) : icon ? (
      <div className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-cosmic dark:bg-indigo-950/60 dark:text-indigo-300 ring-1 ring-indigo-500/15">
        {icon}
      </div>
    ) : null}
    <h3 className="font-display text-lg font-semibold text-ink">{title}</h3>
    <p className="mt-1.5 max-w-md text-sm leading-relaxed text-ink-secondary">{description}</p>
    {action && <div className="mt-6 flex flex-wrap items-center justify-center gap-3">{action}</div>}
  </motion.div>
);

interface ErrorBannerProps {
  message: string;
  onRetry?: () => void;
  title?: string;
}

export const ErrorBanner: React.FC<ErrorBannerProps> = ({
  message,
  onRetry,
  title = 'Unable to load data',
}) => (
  <motion.div
    initial={{ opacity: 0, y: -4 }}
    animate={{ opacity: 1, y: 0 }}
    role="alert"
    className="flex flex-col gap-3 rounded-2xl border border-rose-200 bg-rose-50/90 p-5 text-rose-900 dark:border-rose-900/60 dark:bg-rose-950/35 dark:text-rose-200 sm:flex-row sm:items-center sm:justify-between"
  >
    <div className="flex items-start gap-3">
      <AlertCircle className="mt-0.5 h-5 w-5 shrink-0 text-rose-600 dark:text-rose-400" />
      <div>
        <p className="text-sm font-semibold">{title}</p>
        <p className="mt-0.5 text-sm text-rose-700 dark:text-rose-300/90">{message}</p>
      </div>
    </div>
    {onRetry && (
      <button type="button" onClick={onRetry} className="orion-btn-secondary shrink-0 py-2 text-xs">
        <RefreshCw className="h-3.5 w-3.5" />
        Retry
      </button>
    )}
  </motion.div>
);

interface BadgeProps {
  children: React.ReactNode;
  variant?: 'default' | 'indigo' | 'emerald' | 'amber' | 'rose' | 'lavender' | 'teal';
  className?: string;
}

const badgeStyles: Record<NonNullable<BadgeProps['variant']>, string> = {
  default: 'bg-surface-muted text-ink-secondary border-line',
  indigo: 'bg-indigo-50 text-indigo-cosmic border-indigo-200/80 dark:bg-indigo-950/60 dark:text-indigo-300 dark:border-indigo-800/50',
  teal: 'bg-teal-50 text-teal-700 border-teal-200/80 dark:bg-teal-950/50 dark:text-teal-300 dark:border-teal-800/50',
  emerald: 'bg-emerald-50 text-emerald-700 border-emerald-200/80 dark:bg-emerald-950/50 dark:text-emerald-300 dark:border-emerald-800/50',
  amber: 'bg-amber-50 text-amber-800 border-amber-200/80 dark:bg-amber-950/50 dark:text-amber-300 dark:border-amber-800/50',
  rose: 'bg-rose-50 text-rose-700 border-rose-200/80 dark:bg-rose-950/50 dark:text-rose-300 dark:border-rose-800/50',
  lavender: 'bg-violet-50 text-violet-700 border-violet-200/80 dark:bg-violet-950/50 dark:text-violet-300 dark:border-violet-800/50',
};

export const Badge: React.FC<BadgeProps> = ({ children, variant = 'default', className }) => (
  <span
    className={cn(
      'inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium',
      badgeStyles[variant],
      className
    )}
  >
    {children}
  </span>
);

interface ConfirmDialogProps {
  open: boolean;
  title: string;
  description: string;
  confirmLabel?: string;
  destructive?: boolean;
  loading?: boolean;
  onConfirm: () => void;
  onCancel: () => void;
}

export const ConfirmDialog: React.FC<ConfirmDialogProps> = ({
  open,
  title,
  description,
  confirmLabel = 'Confirm',
  destructive = false,
  loading = false,
  onConfirm,
  onCancel,
}) => (
  <AnimatePresence>
    {open && (
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        className="fixed inset-0 z-50 flex items-center justify-center bg-midnight/45 p-4 backdrop-blur-sm"
        role="dialog"
        aria-modal="true"
        aria-labelledby="confirm-dialog-title"
      >
        <motion.div
          initial={{ opacity: 0, scale: 0.95, y: 10 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          exit={{ opacity: 0, scale: 0.95, y: 6 }}
          transition={{ duration: 0.18, ease: [0.22, 1, 0.36, 1] }}
          className="orion-card w-full max-w-md p-6 shadow-glow"
        >
          <h3 id="confirm-dialog-title" className="font-display text-lg font-semibold text-ink">
            {title}
          </h3>
          <p className="mt-2 text-sm leading-relaxed text-ink-secondary">{description}</p>
          <div className="mt-6 flex items-center justify-end gap-3">
            <button type="button" onClick={onCancel} disabled={loading} className="orion-btn-secondary">
              Cancel
            </button>
            <button
              type="button"
              onClick={onConfirm}
              disabled={loading}
              className={cn(
                destructive
                  ? 'inline-flex items-center justify-center gap-2 rounded-xl bg-rose-600 px-4 py-2.5 text-sm font-medium text-white shadow-soft hover:bg-rose-700 disabled:opacity-55'
                  : 'orion-btn-primary'
              )}
            >
              {loading ? 'Processing…' : confirmLabel}
            </button>
          </div>
        </motion.div>
      </motion.div>
    )}
  </AnimatePresence>
);

export const AnimatedSwitch: React.FC<{
  checked: boolean;
  onChange: (checked: boolean) => void;
  label?: string;
  disabled?: boolean;
}> = ({ checked, onChange, label, disabled = false }) => (
  <button
    type="button"
    role="switch"
    aria-checked={checked}
    aria-label={label}
    disabled={disabled}
    onClick={() => onChange(!checked)}
    className={cn(
      'relative inline-flex h-6 w-11 shrink-0 cursor-pointer items-center rounded-full border border-transparent transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-electric',
      checked ? 'bg-indigo-cosmic' : 'bg-slate-300 dark:bg-slate-700',
      disabled && 'cursor-not-allowed opacity-50'
    )}
  >
    <motion.span
      layout
      transition={{ type: 'spring', stiffness: 500, damping: 32 }}
      className={cn(
        'pointer-events-none inline-block h-4.5 w-4.5 rounded-full bg-white shadow-sm',
        checked ? 'translate-x-5.5' : 'translate-x-0.5'
      )}
    />
  </button>
);

export const PageHeader: React.FC<{
  title: string;
  subtitle?: string;
  badge?: string;
  actions?: React.ReactNode;
}> = ({ title, subtitle, badge, actions }) => (
  <div className="mb-6 flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
    <div>
      <div className="flex flex-wrap items-center gap-2.5">
        <h1 className="font-display text-2xl font-bold tracking-tight text-ink sm:text-3xl">{title}</h1>
        {badge && <Badge variant="indigo">{badge}</Badge>}
      </div>
      {subtitle && <p className="mt-1.5 max-w-2xl text-sm text-ink-secondary">{subtitle}</p>}
    </div>
    {actions && <div className="flex flex-wrap items-center gap-2.5">{actions}</div>}
  </div>
);
