import React, { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery } from '@tanstack/react-query';
import { GitCompareArrows, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { motion } from 'framer-motion';
import { PageTransition } from '@/components/animations/MotionPrimitives';
import { Badge, EmptyState, ErrorBanner, PageHeader } from '@/components/ui/Primitives';
import { ReadAloudButton } from '@/components/voice/ReadAloudButton';
import { SynchronizedText } from '@/components/voice/SynchronizedText';
import { OrionPlotlyChart } from '@/components/charts/OrionPlotlyChart';
import { useActiveDataset } from '@/hooks/useDatasets';
import { comparisonService } from '@/services/intelligenceService';
import { extractApiError } from '@/services/apiClient';
import type { ComparisonMode, ComparisonRequest, ComparisonResponse, PlotlyFigure } from '@/types/api';
import { formatDateTime, formatNumber, safeCellDisplay } from '@/utils/format';

const MODES: { value: ComparisonMode; label: string; hint: string }[] = [
  { value: 'categories', label: 'Categories', hint: 'Compare groups inside one column' },
  { value: 'regions', label: 'Regions', hint: 'Same comparison, aimed at a region field' },
  { value: 'time_periods', label: 'Time periods', hint: 'Compare two slices of a date column' },
  { value: 'variables', label: 'Variables', hint: 'Compare numerical columns side by side' },
  { value: 'datasets', label: 'Datasets', hint: 'Compare shared metrics across two datasets' },
];

function isPlotlyFigure(value: unknown): value is PlotlyFigure {
  return !!value && typeof value === 'object' && Array.isArray((value as PlotlyFigure).data);
}

function rankingColumns(rows: Record<string, unknown>[]): string[] {
  const keys = new Set<string>();
  rows.slice(0, 12).forEach((row) => Object.keys(row).forEach((key) => keys.add(key)));
  return Array.from(keys);
}

export const Comparisons: React.FC = () => {
  const { datasets, activeDatasetId, activeVersionId, activeDataset, detail } = useActiveDataset();
  const [mode, setMode] = useState<ComparisonMode>('categories');
  const [secondaryDatasetId, setSecondaryDatasetId] = useState<number | ''>('');
  const [metricColumn, setMetricColumn] = useState('');
  const [secondaryMetricColumn, setSecondaryMetricColumn] = useState('');
  const [dimensionColumn, setDimensionColumn] = useState('');
  const [dateColumn, setDateColumn] = useState('');
  const [periodGranularity, setPeriodGranularity] = useState<'year' | 'month'>('year');
  const [periodA, setPeriodA] = useState('');
  const [periodB, setPeriodB] = useState('');
  const [groupA, setGroupA] = useState('');
  const [groupB, setGroupB] = useState('');
  const [variables, setVariables] = useState<string[]>([]);
  const [result, setResult] = useState<ComparisonResponse | null>(null);

  const historyQuery = useQuery({
    queryKey: ['comparisons'],
    queryFn: () => comparisonService.list(),
  });

  const columns = detail?.columns ?? [];
  const numericColumns = columns.filter((c) => c.semantic_type === 'numerical');
  const categoricalColumns = columns.filter((c) => c.semantic_type === 'categorical' || c.semantic_type === 'boolean');
  const dateColumns = columns.filter((c) => c.semantic_type === 'datetime');

  const generateMutation = useMutation({
    mutationFn: (payload: ComparisonRequest) => comparisonService.generate(payload),
    onSuccess: (res) => {
      setResult(res);
      toast.success('Comparison complete.');
      void historyQuery.refetch();
    },
    onError: (err) => toast.error(extractApiError(err, 'Comparison failed.')),
  });

  const canRun = useMemo(() => {
    if (!activeDatasetId) return false;
    if (mode === 'datasets') return secondaryDatasetId !== '' && secondaryDatasetId !== activeDatasetId;
    if (mode === 'time_periods') return Boolean(dateColumn && metricColumn);
    if (mode === 'variables') return variables.length >= 2 || Boolean(metricColumn && secondaryMetricColumn);
    return Boolean(dimensionColumn && metricColumn);
  }, [activeDatasetId, mode, secondaryDatasetId, dateColumn, metricColumn, secondaryMetricColumn, dimensionColumn, variables]);

  const runComparison = () => {
    if (!activeDatasetId) return;
    const payload: ComparisonRequest = {
      primary_dataset_id: activeDatasetId,
      primary_version_id: activeVersionId,
      comparison_mode: mode,
      metric_column: metricColumn || null,
      secondary_metric_column: secondaryMetricColumn || null,
      dimension_column: dimensionColumn || null,
      date_column: dateColumn || null,
      period_granularity: periodGranularity,
      period_a: periodA.trim() || null,
      period_b: periodB.trim() || null,
      group_a: groupA.trim() || null,
      group_b: groupB.trim() || null,
      variables,
    };
    if (mode === 'datasets' && secondaryDatasetId !== '') {
      const secondary = datasets.find((d) => d.id === secondaryDatasetId);
      payload.secondary_dataset_id = secondaryDatasetId;
      payload.secondary_version_id = secondary?.current_version_id ?? null;
    }
    generateMutation.mutate(payload);
  };

  const toggleVariable = (name: string) => {
    setVariables((current) =>
      current.includes(name) ? current.filter((item) => item !== name) : [...current, name]
    );
  };

  if (!activeDatasetId) {
    return (
      <PageTransition>
        <PageHeader title="Comparisons" />
        <EmptyState
          illustration="comparisons"
          title="Select a dataset to compare"
          description="ORION compares datasets, time periods, categories, regions, and variables with charts and a grounded narrative."
          action={
            <Link to="/app/datasets" className="orion-btn-primary">
              Select Dataset
            </Link>
          }
        />
      </PageTransition>
    );
  }

  const rankingRows = result?.rankings ?? [];
  const rankingKeys = rankingColumns(rankingRows);
  const charts = (result?.charts ?? []).filter(isPlotlyFigure);

  return (
    <PageTransition className="space-y-6">
      <PageHeader
        title="Comparisons"
        subtitle={`Contrast patterns in ${activeDataset?.name ?? 'the active dataset'} across groups, periods, variables, or a second dataset.`}
      />

      <div className="inline-flex flex-wrap gap-1.5 rounded-2xl border border-line bg-surface p-1.5 shadow-soft">
        {MODES.map((item) => {
          const active = mode === item.value;
          return (
            <button
              key={item.value}
              type="button"
              onClick={() => setMode(item.value)}
              className={`relative rounded-xl px-3.5 py-2 text-left text-xs font-medium transition sm:text-sm ${
                active ? 'text-white' : 'text-ink-secondary hover:text-ink'
              }`}
            >
              {active && (
                <motion.span
                  layoutId="compare-mode-pill"
                  className="absolute inset-0 rounded-xl bg-gradient-to-r from-indigo-cosmic to-teal-muted"
                  transition={{ type: 'spring', stiffness: 400, damping: 30 }}
                />
              )}
              <span className="relative z-10">{item.label}</span>
            </button>
          );
        })}
      </div>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="orion-card space-y-4 p-6 lg:col-span-5">
          <div>
            <h2 className="font-display text-base font-semibold text-ink">Configure comparison</h2>
            <p className="mt-1 text-xs text-ink-muted">{MODES.find((item) => item.value === mode)?.hint}</p>
          </div>

          {mode === 'datasets' && (
            <div>
              <label className="mb-1 block text-xs font-medium text-ink-muted">Secondary dataset</label>
              <select
                value={secondaryDatasetId}
                onChange={(e) => setSecondaryDatasetId(e.target.value ? Number(e.target.value) : '')}
                className="orion-input py-2 text-xs"
              >
                <option value="">Select dataset…</option>
                {datasets
                  .filter((ds) => ds.id !== activeDatasetId)
                  .map((ds) => (
                    <option key={ds.id} value={ds.id}>
                      {ds.name}
                    </option>
                  ))}
              </select>
            </div>
          )}

          {(mode === 'categories' || mode === 'regions' || mode === 'time_periods') && (
            <div>
              <label className="mb-1 block text-xs font-medium text-ink-muted">Metric column</label>
              <select value={metricColumn} onChange={(e) => setMetricColumn(e.target.value)} className="orion-input py-2 text-xs">
                <option value="">Select numerical column…</option>
                {numericColumns.map((col) => (
                  <option key={col.column_name} value={col.column_name}>
                    {col.column_name}
                  </option>
                ))}
              </select>
            </div>
          )}

          {(mode === 'categories' || mode === 'regions') && (
            <>
              <div>
                <label className="mb-1 block text-xs font-medium text-ink-muted">
                  {mode === 'regions' ? 'Region column' : 'Category column'}
                </label>
                <select
                  value={dimensionColumn}
                  onChange={(e) => setDimensionColumn(e.target.value)}
                  className="orion-input py-2 text-xs"
                >
                  <option value="">Select column…</option>
                  {(categoricalColumns.length ? categoricalColumns : columns).map((col) => (
                    <option key={col.column_name} value={col.column_name}>
                      {col.column_name}
                    </option>
                  ))}
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block text-xs font-medium text-ink-muted">Group A (optional)</label>
                  <input value={groupA} onChange={(e) => setGroupA(e.target.value)} className="orion-input py-2 text-xs" placeholder="North" />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-ink-muted">Group B (optional)</label>
                  <input value={groupB} onChange={(e) => setGroupB(e.target.value)} className="orion-input py-2 text-xs" placeholder="South" />
                </div>
              </div>
            </>
          )}

          {mode === 'time_periods' && (
            <>
              <div>
                <label className="mb-1 block text-xs font-medium text-ink-muted">Date column</label>
                <select value={dateColumn} onChange={(e) => setDateColumn(e.target.value)} className="orion-input py-2 text-xs">
                  <option value="">Select datetime column…</option>
                  {dateColumns.map((col) => (
                    <option key={col.column_name} value={col.column_name}>
                      {col.column_name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-ink-muted">Granularity</label>
                <select
                  value={periodGranularity}
                  onChange={(e) => setPeriodGranularity(e.target.value as 'year' | 'month')}
                  className="orion-input py-2 text-xs"
                >
                  <option value="year">Year (2023)</option>
                  <option value="month">Month (2024-03)</option>
                </select>
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block text-xs font-medium text-ink-muted">Period A</label>
                  <input value={periodA} onChange={(e) => setPeriodA(e.target.value)} className="orion-input py-2 text-xs" placeholder="2023" />
                </div>
                <div>
                  <label className="mb-1 block text-xs font-medium text-ink-muted">Period B</label>
                  <input value={periodB} onChange={(e) => setPeriodB(e.target.value)} className="orion-input py-2 text-xs" placeholder="2024" />
                </div>
              </div>
            </>
          )}

          {mode === 'variables' && (
            <div>
              <label className="mb-1 block text-xs font-medium text-ink-muted">Numerical variables (pick at least two)</label>
              <div className="max-h-48 space-y-1 overflow-y-auto rounded-xl border border-line p-2">
                {numericColumns.map((col) => (
                  <label key={col.column_name} className="flex items-center gap-2 rounded-lg px-2 py-1.5 text-xs text-ink hover:bg-surface-muted">
                    <input
                      type="checkbox"
                      checked={variables.includes(col.column_name)}
                      onChange={() => toggleVariable(col.column_name)}
                    />
                    {col.column_name}
                  </label>
                ))}
                {numericColumns.length === 0 && <p className="px-2 py-2 text-xs text-ink-muted">No numerical columns detected.</p>}
              </div>
            </div>
          )}

          <button type="button" disabled={!canRun || generateMutation.isPending} onClick={runComparison} className="orion-btn-primary w-full">
            {generateMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <GitCompareArrows className="h-4 w-4" />}
            Run comparison
          </button>
        </div>

        <div className="space-y-4 lg:col-span-7">
          {generateMutation.isError && <ErrorBanner message={extractApiError(generateMutation.error)} />}

          {!result && !generateMutation.isPending && (
            <EmptyState
              illustration="comparisons"
              title="No comparison yet"
              description="Choose a mode, set the columns ORION should contrast, and run the comparison. Results stay in your workspace history."
            />
          )}

          {generateMutation.isPending && (
            <div className="orion-card space-y-3 p-6">
              <div className="orion-skeleton h-6 w-1/2" />
              <div className="orion-skeleton h-48 w-full" />
            </div>
          )}

          {result && !generateMutation.isPending && (
            <>
              <article className="orion-card space-y-3 p-6">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge variant="indigo" className="capitalize">
                      {result.comparison_mode.replace(/_/g, ' ')}
                    </Badge>
                    <Badge variant={result.used_ai ? 'emerald' : 'amber'}>
                      {result.used_ai ? 'AI narrative' : 'Deterministic narrative'}
                    </Badge>
                  </div>
                  <ReadAloudButton
                    title="Comparison Summary"
                    text={result.narrative}
                    datasetId={activeDatasetId}
                    datasetName={activeDataset?.name}
                    sourceKey={`comparison-${result.id}`}
                  />
                </div>
                <SynchronizedText
                  text={result.narrative}
                  sourceKey={`comparison-${result.id}`}
                  title="Comparison Summary"
                  datasetId={activeDatasetId}
                  datasetName={activeDataset?.name}
                  className="text-sm text-ink-secondary"
                />
                {result.limitations.length > 0 && (
                  <ul className="list-disc space-y-1 pl-4 text-xs text-ink-muted">
                    {result.limitations.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                )}
              </article>

              {charts.map((figure, index) => (
                <div key={index} className="orion-card p-4">
                  <OrionPlotlyChart figure={figure} height={360} />
                </div>
              ))}

              {rankingRows.length > 0 && (
                <div className="orion-card overflow-hidden">
                  <div className="border-b border-line px-5 py-3">
                    <h3 className="font-display text-sm font-semibold text-ink">Rankings</h3>
                  </div>
                  <div className="overflow-x-auto">
                    <table className="min-w-full text-left text-xs">
                      <thead className="bg-surface-muted/60 text-ink-muted">
                        <tr>
                          {rankingKeys.map((key) => (
                            <th key={key} className="px-4 py-2 font-medium capitalize">
                              {key.replace(/_/g, ' ')}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody>
                        {rankingRows.slice(0, 20).map((row, index) => (
                          <tr key={index} className="border-t border-line">
                            {rankingKeys.map((key) => (
                              <td key={key} className="px-4 py-2 text-ink">
                                {typeof row[key] === 'number' ? formatNumber(row[key], 2) : safeCellDisplay(row[key])}
                              </td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      </div>

      {(historyQuery.data?.length ?? 0) > 0 && (
        <section className="orion-card p-5">
          <h3 className="font-display text-sm font-semibold text-ink">Recent comparisons</h3>
          <ul className="mt-3 divide-y divide-line">
            {historyQuery.data!.slice(0, 6).map((item) => (
              <li key={item.id} className="flex items-center justify-between gap-3 py-2.5 text-xs">
                <button type="button" onClick={() => setResult(item)} className="text-left font-medium text-ink hover:text-indigo-cosmic">
                  <span className="capitalize">{item.comparison_mode.replace(/_/g, ' ')}</span>
                  <span className="ml-2 text-ink-muted">dataset #{item.primary_dataset_id}</span>
                </button>
                <span className="text-ink-muted">{formatDateTime(item.created_at)}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </PageTransition>
  );
};
