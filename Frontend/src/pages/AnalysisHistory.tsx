import React, { useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  Activity,
  BookOpenText,
  Database,
  FileText,
  GitCompareArrows,
  History,
  Sparkles,
  TrendingUp,
  Wand2,
} from 'lucide-react';
import { motion } from 'framer-motion';
import { PageTransition } from '@/components/animations/MotionPrimitives';
import { Badge, EmptyState, ErrorBanner, PageHeader } from '@/components/ui/Primitives';
import { useActiveDataset } from '@/hooks/useDatasets';
import { historyService } from '@/services/intelligenceService';
import { extractApiError } from '@/services/apiClient';
import { useWorkspaceStore } from '@/stores/workspaceStore';
import type { HistoryTimelineItem } from '@/types/api';
import { formatDateTime, formatRelativeTime } from '@/utils/format';

const FILTERS = [
  { id: 'all', label: 'All' },
  { id: 'dataset_upload', label: 'Uploads' },
  { id: 'cleaning', label: 'Cleaning' },
  { id: 'analysis', label: 'Analytics' },
  { id: 'visualization', label: 'Charts' },
  { id: 'conversation', label: 'Copilot' },
  { id: 'prediction_model', label: 'Models' },
  { id: 'comparison', label: 'Comparisons' },
  { id: 'report', label: 'Reports' },
] as const;

function destinationFor(item: HistoryTimelineItem): string {
  if (item.item_type.startsWith('analysis')) return '/app/analytics';
  switch (item.item_type) {
    case 'dataset_upload':
      return '/app/datasets';
    case 'cleaning':
      return '/app/cleaning';
    case 'visualization':
      return '/app/visual-explorer';
    case 'conversation':
      return '/app/copilot';
    case 'prediction_model':
      return '/app/predictions';
    case 'comparison':
      return '/app/comparisons';
    case 'report':
      return '/app/reports';
    default:
      return '/app/dashboard';
  }
}

function iconFor(itemType: string) {
  if (itemType.startsWith('analysis')) return Activity;
  switch (itemType) {
    case 'dataset_upload':
      return Database;
    case 'cleaning':
      return Wand2;
    case 'visualization':
      return BookOpenText;
    case 'conversation':
      return Sparkles;
    case 'prediction_model':
      return TrendingUp;
    case 'comparison':
      return GitCompareArrows;
    case 'report':
      return FileText;
    default:
      return History;
  }
}

export const AnalysisHistory: React.FC = () => {
  const navigate = useNavigate();
  const { activeDatasetId, setActiveDataset } = useActiveDataset();
  const globalSearch = useWorkspaceStore((s) => s.globalSearch);
  const [filter, setFilter] = useState<(typeof FILTERS)[number]['id']>('all');
  const [scoped, setScoped] = useState(false);

  const historyQuery = useQuery({
    queryKey: ['history', scoped ? activeDatasetId : 'all'],
    queryFn: () => historyService.get({ dataset_id: scoped ? activeDatasetId : null, limit: 100 }),
  });

  const timeline = useMemo(() => {
    const items = historyQuery.data?.timeline ?? [];
    const query = globalSearch.trim().toLowerCase();
    return items.filter((item) => {
      const typeMatch =
        filter === 'all' ||
        item.item_type === filter ||
        (filter === 'analysis' && item.item_type.startsWith('analysis'));
      const searchMatch = !query || item.title.toLowerCase().includes(query) || item.item_type.includes(query);
      return typeMatch && searchMatch;
    });
  }, [historyQuery.data, filter, globalSearch]);

  const openItem = (item: HistoryTimelineItem) => {
    if (item.dataset_id) {
      setActiveDataset(item.dataset_id, item.version_id ?? null);
    }
    navigate(destinationFor(item));
  };

  const counts = historyQuery.data?.counts ?? {};

  return (
    <PageTransition className="space-y-6">
      <PageHeader
        title="Analysis History"
        subtitle="Every upload, cleaning run, chart, conversation, model, comparison, and report saved for this workspace."
        actions={
          <button
            type="button"
            onClick={() => setScoped((value) => !value)}
            disabled={!activeDatasetId}
            className={scoped ? 'orion-btn-primary' : 'orion-btn-secondary'}
          >
            {scoped ? 'Showing active dataset' : 'Show all datasets'}
          </button>
        }
      />

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 xl:grid-cols-5">
        {Object.entries(counts).map(([key, value]) => (
          <div key={key} className="orion-card px-4 py-3">
            <p className="text-[11px] font-medium uppercase tracking-wide text-ink-muted">{key.replace(/_/g, ' ')}</p>
            <p className="mt-1 font-display text-2xl font-bold text-ink">{value}</p>
          </div>
        ))}
      </div>

      <div className="flex flex-wrap gap-1.5">
        {FILTERS.map((item) => (
          <button
            key={item.id}
            type="button"
            onClick={() => setFilter(item.id)}
            className={`rounded-full border px-3 py-1.5 text-xs font-medium ${
              filter === item.id
                ? 'border-indigo-electric bg-indigo-50 text-indigo-cosmic dark:bg-indigo-950/60 dark:text-indigo-200'
                : 'border-line bg-surface text-ink-secondary'
            }`}
          >
            {item.label}
          </button>
        ))}
      </div>

      {historyQuery.isError && (
        <ErrorBanner message={extractApiError(historyQuery.error)} onRetry={() => historyQuery.refetch()} />
      )}

      {historyQuery.isLoading && (
        <div className="orion-card space-y-3 p-6">
          {Array.from({ length: 5 }).map((_, index) => (
            <div key={index} className="orion-skeleton h-14 w-full" />
          ))}
        </div>
      )}

      {!historyQuery.isLoading && timeline.length === 0 && (
        <EmptyState
          illustration="history"
          title="Nothing in this view"
          description="Activity appears here as you upload data, clean it, ask Copilot, train models, and export reports."
        />
      )}

      <ol className="relative space-y-2.5 before:absolute before:left-5 before:top-4 before:bottom-4 before:w-px before:bg-line">
        {timeline.map((item, idx) => {
          const Icon = iconFor(item.item_type);
          return (
            <motion.li
              key={`${item.item_type}-${item.item_id}-${item.created_at}`}
              initial={{ opacity: 0, x: -8 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ duration: 0.2, delay: Math.min(idx * 0.025, 0.3) }}
              className="relative pl-1"
            >
              <button
                type="button"
                onClick={() => openItem(item)}
                className="orion-card orion-card-hover flex w-full items-center gap-3 p-4 text-left transition"
              >
                <span className="relative z-10 flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-indigo-50 text-indigo-cosmic dark:bg-indigo-950/60 dark:text-indigo-300 ring-4 ring-surface-canvas">
                  <Icon className="h-4 w-4" />
                </span>
                <span className="min-w-0 flex-1">
                  <span className="block truncate text-sm font-medium text-ink">{item.title}</span>
                  <span className="mt-0.5 block text-xs text-ink-muted">{formatDateTime(item.created_at)}</span>
                </span>
                <Badge variant="default" className="hidden capitalize sm:inline-flex">
                  {item.item_type.replace(/_/g, ' ').replace(':', ' · ')}
                </Badge>
                <span className="shrink-0 text-xs text-ink-muted">{formatRelativeTime(item.created_at)}</span>
              </button>
            </motion.li>
          );
        })}
      </ol>
    </PageTransition>
  );
};
