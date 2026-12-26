import React, { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Activity, AlertTriangle, GitCommitHorizontal, Lightbulb, Sparkles, TrendingUp } from 'lucide-react';
import { AnimatePresence, motion } from 'framer-motion';
import { PageTransition } from '@/components/animations/MotionPrimitives';
import { Badge, EmptyState, ErrorBanner, PageHeader } from '@/components/ui/Primitives';
import { ReadAloudButton } from '@/components/voice/ReadAloudButton';
import { OrionPlotlyChart } from '@/components/charts/OrionPlotlyChart';
import { useActiveDataset } from '@/hooks/useDatasets';
import { analyticsService } from '@/services/analyticsService';
import { extractApiError } from '@/services/apiClient';
import { safeCellDisplay } from '@/utils/format';

type LabTab = 'statistics' | 'correlations' | 'trends' | 'anomalies' | 'insights';

export const AnalyticsLab: React.FC = () => {
  const { activeDatasetId, activeVersionId, activeDataset, detail } = useActiveDataset();
  const [tab, setTab] = useState<LabTab>('statistics');
  const [groupBy, setGroupBy] = useState<string>('');
  const [metric, setMetric] = useState<string>('');

  const statsQuery = useQuery({
    queryKey: ['analytics-stats', activeDatasetId, activeVersionId, groupBy, metric],
    queryFn: () =>
      analyticsService.statistics(activeDatasetId!, {
        version_id: activeVersionId,
        group_by: groupBy || undefined,
        metric: metric || undefined,
      }),
    enabled: activeDatasetId !== null && tab === 'statistics',
  });

  const corrQuery = useQuery({
    queryKey: ['analytics-corr', activeDatasetId, activeVersionId],
    queryFn: () => analyticsService.correlations(activeDatasetId!, { version_id: activeVersionId }),
    enabled: activeDatasetId !== null && tab === 'correlations',
  });

  const trendsQuery = useQuery({
    queryKey: ['analytics-trends', activeDatasetId, activeVersionId],
    queryFn: () => analyticsService.trends(activeDatasetId!, { version_id: activeVersionId }),
    enabled: activeDatasetId !== null && tab === 'trends',
  });

  const anomaliesQuery = useQuery({
    queryKey: ['analytics-anomalies', activeDatasetId, activeVersionId],
    queryFn: () => analyticsService.anomalies(activeDatasetId!, { version_id: activeVersionId, max_examples: 20 }),
    enabled: activeDatasetId !== null && tab === 'anomalies',
  });

  const insightsQuery = useQuery({
    queryKey: ['analytics-insights', activeDatasetId, activeVersionId],
    queryFn: () => analyticsService.insights(activeDatasetId!, activeVersionId),
    enabled: activeDatasetId !== null && tab === 'insights',
  });

  const heatmapFigure = useMemo(() => {
    const corr = corrQuery.data;
    if (!corr || corr.columns.length === 0) return null;
    const z = corr.columns.map((rowCol) =>
      corr.columns.map((col) => corr.pearson_matrix?.[rowCol]?.[col] ?? 0)
    );
    return {
      data: [
        {
          type: 'heatmap',
          x: corr.columns,
          y: corr.columns,
          z,
          zmin: -1,
          zmax: 1,
          colorscale: [
            [0, '#4338CA'],
            [0.5, '#F8FAFC'],
            [1, '#10B981'],
          ],
          hovertemplate: '%{y} vs %{x}: %{z:.3f}<extra></extra>',
        },
      ],
      layout: { title: 'Pearson Correlation Matrix' },
    };
  }, [corrQuery.data]);

  if (!activeDatasetId) {
    return (
      <PageTransition>
        <PageHeader title="Analytics Lab" />
        <EmptyState
          illustration="analytics"
          title="No dataset selected"
          description="Choose a dataset to inspect descriptive statistics, correlations, anomalies, trends, and pattern discoveries."
          action={
            <Link to="/app/datasets" className="orion-btn-primary">
              Select Dataset
            </Link>
          }
        />
      </PageTransition>
    );
  }

  const catCols = detail?.columns?.filter((c) => c.semantic_type === 'categorical').map((c) => c.column_name) ?? [];
  const numCols = detail?.columns?.filter((c) => c.semantic_type === 'numerical' && !c.is_identifier).map((c) => c.column_name) ?? [];

  const tabs: { id: LabTab; label: string; icon: React.FC<{ className?: string }> }[] = [
    { id: 'statistics', label: 'Descriptive Statistics', icon: Activity },
    { id: 'correlations', label: 'Correlations', icon: GitCommitHorizontal },
    { id: 'trends', label: 'Trend Discovery', icon: TrendingUp },
    { id: 'anomalies', label: 'Anomaly Detection', icon: AlertTriangle },
    { id: 'insights', label: 'Pattern Insights', icon: Lightbulb },
  ];

  return (
    <PageTransition className="space-y-6">
      <PageHeader
        title="Analytics Lab"
        subtitle={`Statistical exploration and evidence-backed pattern discovery for ${activeDataset?.name ?? 'dataset'}.`}
      />

      {/* Tabs */}
      <div className="flex flex-wrap gap-2 rounded-2xl border border-line bg-surface p-1.5 shadow-soft">
        {tabs.map((t) => {
          const Icon = t.icon;
          const active = tab === t.id;
          return (
            <button
              key={t.id}
              type="button"
              onClick={() => setTab(t.id)}
              className={`relative inline-flex items-center gap-2 rounded-xl px-3.5 py-2 text-xs font-medium transition sm:text-sm ${
                active
                  ? 'text-white'
                  : 'text-ink-secondary hover:bg-surface-muted hover:text-ink'
              }`}
            >
              {active && (
                <motion.span
                  layoutId="lab-tab-pill"
                  className="absolute inset-0 rounded-xl bg-gradient-to-r from-indigo-cosmic to-teal-muted shadow-soft"
                  transition={{ type: 'spring', stiffness: 400, damping: 30 }}
                />
              )}
              <Icon className="relative z-10 h-4 w-4" />
              <span className="relative z-10">{t.label}</span>
            </button>
          );
        })}
      </div>

      {/* STATISTICS */}
      {tab === 'statistics' && (
        <div className="space-y-5">
          <div className="orion-card flex flex-wrap items-end gap-4 p-4">
            <div className="min-w-[180px]">
              <label className="mb-1 block text-xs font-medium text-ink-muted">Group By (optional)</label>
              <select value={groupBy} onChange={(e) => setGroupBy(e.target.value)} className="orion-input py-2 text-xs">
                <option value="">None</option>
                {catCols.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
            <div className="min-w-[180px]">
              <label className="mb-1 block text-xs font-medium text-ink-muted">Metric (optional)</label>
              <select value={metric} onChange={(e) => setMetric(e.target.value)} className="orion-input py-2 text-xs">
                <option value="">Auto</option>
                {numCols.map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
            </div>
          </div>

          {statsQuery.isLoading ? (
            <div className="orion-skeleton h-72 w-full" />
          ) : statsQuery.isError ? (
            <ErrorBanner message={extractApiError(statsQuery.error)} onRetry={() => statsQuery.refetch()} />
          ) : statsQuery.data ? (
            <div className="space-y-5">
              <div className="orion-card p-6 overflow-x-auto">
                <h2 className="mb-4 font-display text-lg font-semibold text-ink">Numerical Summary</h2>
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-line bg-surface-muted/60 text-ink-muted">
                    <tr>
                      <th className="px-3 py-2.5 font-medium">Variable</th>
                      <th className="px-3 py-2.5 font-medium">Mean</th>
                      <th className="px-3 py-2.5 font-medium">Median</th>
                      <th className="px-3 py-2.5 font-medium">Std Dev</th>
                      <th className="px-3 py-2.5 font-medium">Min</th>
                      <th className="px-3 py-2.5 font-medium">Max</th>
                      <th className="px-3 py-2.5 font-medium">Skew</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-line">
                    {Object.entries(statsQuery.data.numerical_statistics).map(([col, s]) => (
                      <tr key={col} className="hover:bg-surface-muted/30">
                        <td className="px-3 py-2 font-mono font-medium text-ink">{col}</td>
                        <td className="px-3 py-2 font-mono">{safeCellDisplay(s.mean)}</td>
                        <td className="px-3 py-2 font-mono">{safeCellDisplay(s.median)}</td>
                        <td className="px-3 py-2 font-mono">{safeCellDisplay(s.std)}</td>
                        <td className="px-3 py-2 font-mono">{safeCellDisplay(s.min)}</td>
                        <td className="px-3 py-2 font-mono">{safeCellDisplay(s.max)}</td>
                        <td className="px-3 py-2 font-mono">{safeCellDisplay(s.skewness)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {statsQuery.data.interpretations.length > 0 && (
                <div className="orion-card p-6">
                  <div className="mb-3 flex items-center justify-between gap-2">
                    <h3 className="font-display text-base font-semibold text-ink">Statistical Interpretations</h3>
                    <ReadAloudButton
                      title="Statistical Interpretations"
                      text={statsQuery.data.interpretations.join(' ')}
                      datasetId={activeDatasetId}
                      datasetName={activeDataset?.name}
                      sourceKey="analytics-stats"
                    />
                  </div>
                  <ul className="space-y-2 text-sm text-ink-secondary">
                    {statsQuery.data.interpretations.map((line, idx) => (
                      <li key={idx} className="flex items-start gap-2">
                        <Sparkles className="mt-1 h-3.5 w-3.5 shrink-0 text-indigo-cosmic" />
                        <span>{line}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {statsQuery.data.limitations.length > 0 && (
                <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-4 text-xs text-amber-900 dark:border-amber-900/50 dark:bg-amber-950/30 dark:text-amber-200">
                  <p className="font-semibold">Methodological Limitations</p>
                  <ul className="mt-1 list-disc pl-4 space-y-0.5">
                    {statsQuery.data.limitations.map((l, i) => <li key={i}>{l}</li>)}
                  </ul>
                </div>
              )}
            </div>
          ) : null}
        </div>
      )}

      {/* CORRELATIONS */}
      {tab === 'correlations' && (
        <div className="space-y-5">
          {corrQuery.isLoading ? (
            <div className="orion-skeleton h-80 w-full" />
          ) : corrQuery.isError ? (
            <ErrorBanner message={extractApiError(corrQuery.error)} onRetry={() => corrQuery.refetch()} />
          ) : corrQuery.data ? (
            <>
              <div className="orion-card p-6">
                <OrionPlotlyChart figure={heatmapFigure} height={420} title="Pearson Correlation Heatmap" />
                <p className="mt-3 text-xs text-ink-muted">{corrQuery.data.causation_disclaimer}</p>
              </div>
              <div className="orion-card p-6">
                <h3 className="mb-3 font-display text-base font-semibold text-ink">Top Variable Relationships</h3>
                <div className="space-y-2.5">
                  {corrQuery.data.top_relationships.map((pair, i) => (
                    <div key={i} className="rounded-xl border border-line bg-surface-muted/35 p-3.5">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <span className="font-mono text-xs font-semibold text-ink">
                          {pair.column_a} ↔ {pair.column_b}
                        </span>
                        <div className="flex items-center gap-2">
                          <Badge variant={pair.direction === 'positive' ? 'emerald' : 'indigo'}>
                            r = {pair.pearson_r?.toFixed(3) ?? '—'}
                          </Badge>
                          <Badge variant="default">{pair.strength}</Badge>
                        </div>
                      </div>
                      <p className="mt-1.5 text-xs text-ink-secondary">{pair.interpretation}</p>
                    </div>
                  ))}
                </div>
              </div>
            </>
          ) : null}
        </div>
      )}

      {/* TRENDS */}
      {tab === 'trends' && (
        <div className="space-y-5">
          {trendsQuery.isLoading ? (
            <div className="orion-skeleton h-72 w-full" />
          ) : trendsQuery.isError ? (
            <ErrorBanner message={extractApiError(trendsQuery.error)} onRetry={() => trendsQuery.refetch()} />
          ) : trendsQuery.data ? (
            trendsQuery.data.trends.length === 0 ? (
              <EmptyState
                icon={<TrendingUp className="h-6 w-6" />}
                title="No temporal trends detected"
                description={trendsQuery.data.summary || 'Ensure the dataset contains a valid date column and numerical metric.'}
              />
            ) : (
              <div className="space-y-5">
                {trendsQuery.data.trends.map((tr, i) => {
                  const fig = {
                    data: [
                      {
                        type: 'scatter',
                        mode: 'lines+markers',
                        name: tr.metric_column,
                        x: tr.time_series.map((p) => p.period || p.date),
                        y: tr.time_series.map((p) => p.value),
                        line: { color: '#4338CA', width: 2.5 },
                      },
                    ],
                    layout: { title: `${tr.metric_column} over ${tr.date_column} (${tr.granularity})` },
                  };
                  return (
                    <div key={i} className="orion-card p-6">
                      <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                        <h3 className="font-display text-base font-semibold text-ink">
                          {tr.metric_column} by {tr.date_column}
                        </h3>
                        <Badge variant={tr.direction === 'increasing' ? 'emerald' : 'indigo'}>
                          {tr.direction} • R² {tr.r_squared.toFixed(2)}
                        </Badge>
                      </div>
                      <OrionPlotlyChart figure={fig} height={320} />
                      <p className="mt-3 text-xs leading-relaxed text-ink-secondary">{tr.interpretation}</p>
                    </div>
                  );
                })}
              </div>
            )
          ) : null}
        </div>
      )}

      {/* ANOMALIES */}
      {tab === 'anomalies' && (
        <div className="space-y-5">
          {anomaliesQuery.isLoading ? (
            <div className="orion-skeleton h-72 w-full" />
          ) : anomaliesQuery.isError ? (
            <ErrorBanner message={extractApiError(anomaliesQuery.error)} onRetry={() => anomaliesQuery.refetch()} />
          ) : anomaliesQuery.data ? (
            <>
              <div className="orion-card p-6">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <h2 className="font-display text-lg font-semibold text-ink">Consensus Anomaly Summary</h2>
                  <div className="flex items-center gap-2">
                    <ReadAloudButton
                      title="Anomaly Summary"
                      text={anomaliesQuery.data.summary}
                      datasetId={activeDatasetId}
                      datasetName={activeDataset?.name}
                      sourceKey="analytics-anomalies"
                    />
                    <Badge variant="amber">{anomaliesQuery.data.methods_applied.join(' • ')}</Badge>
                  </div>
                </div>
                <p className="mt-2 text-sm text-ink-secondary">{anomaliesQuery.data.summary}</p>
              </div>
              {anomaliesQuery.data.consensus_anomaly_rows.length > 0 && (
                <div className="orion-card p-6 overflow-x-auto">
                  <h3 className="mb-3 font-display text-base font-semibold text-ink">Flagged Records</h3>
                  <table className="w-full text-left text-xs">
                    <thead className="border-b border-line bg-surface-muted/60 text-ink-muted">
                      <tr>
                        {Object.keys(anomaliesQuery.data.consensus_anomaly_rows[0]).slice(0, 7).map((k) => (
                          <th key={k} className="px-3 py-2 font-mono font-medium">{k}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-line">
                      {anomaliesQuery.data.consensus_anomaly_rows.map((row, idx) => (
                        <tr key={idx} className="hover:bg-amber-50/40 dark:hover:bg-amber-950/20">
                          {Object.keys(anomaliesQuery.data!.consensus_anomaly_rows[0]).slice(0, 7).map((k) => (
                            <td key={k} className="whitespace-nowrap px-3 py-2 font-mono text-[11px]">
                              {safeCellDisplay(row[k])}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </>
          ) : null}
        </div>
      )}

      {/* INSIGHTS */}
      {tab === 'insights' && (
        <div className="space-y-4">
          {insightsQuery.isLoading ? (
            <div className="orion-skeleton h-72 w-full" />
          ) : insightsQuery.isError ? (
            <ErrorBanner message={extractApiError(insightsQuery.error)} onRetry={() => insightsQuery.refetch()} />
          ) : insightsQuery.data ? (
            <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
              {insightsQuery.data.insights.map((ins, i) => (
                <div key={ins.id ?? i} className="orion-card p-5 space-y-2.5">
                  <div className="flex items-start justify-between gap-2">
                    <h3 className="font-display text-sm font-semibold text-ink">{ins.title}</h3>
                    <div className="flex items-center gap-1.5">
                      <ReadAloudButton
                        variant="compact"
                        title={ins.title}
                        text={`${ins.title}. ${ins.description}`}
                        datasetId={activeDatasetId}
                        datasetName={activeDataset?.name}
                        sourceKey={`analytics-insight-${ins.id ?? i}`}
                      />
                      <Badge variant="indigo">Score {ins.significance_score.toFixed(2)}</Badge>
                    </div>
                  </div>
                  <p className="text-xs leading-relaxed text-ink-secondary">{ins.description}</p>
                  <div className="flex flex-wrap gap-1.5">
                    {ins.relevant_columns.map((c) => (
                      <Badge key={c} variant="default" className="font-mono text-[10px]">{c}</Badge>
                    ))}
                  </div>
                  <p className="text-[11px] text-ink-muted">
                    <strong>Method:</strong> {ins.methodology}
                  </p>
                </div>
              ))}
            </div>
          ) : null}
        </div>
      )}
    </PageTransition>
  );
};
