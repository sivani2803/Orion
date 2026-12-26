import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { BarChart3, Loader2, Sparkles } from 'lucide-react';
import { toast } from 'sonner';
import { PageTransition } from '@/components/animations/MotionPrimitives';
import { Badge, EmptyState, ErrorBanner, PageHeader } from '@/components/ui/Primitives';
import { ReadAloudButton } from '@/components/voice/ReadAloudButton';
import { SynchronizedText } from '@/components/voice/SynchronizedText';
import { OrionPlotlyChart } from '@/components/charts/OrionPlotlyChart';
import { useActiveDataset } from '@/hooks/useDatasets';
import { visualizationService } from '@/services/analyticsService';
import { extractApiError } from '@/services/apiClient';
import type {
  ChartRecommendationItem,
  SupportedAggregation,
  SupportedChartType,
  VisualizationResponse,
} from '@/types/api';

const CHART_TYPES: { value: SupportedChartType; label: string }[] = [
  { value: 'bar', label: 'Bar' },
  { value: 'line', label: 'Line' },
  { value: 'area', label: 'Area' },
  { value: 'pie', label: 'Pie' },
  { value: 'donut', label: 'Donut' },
  { value: 'histogram', label: 'Histogram' },
  { value: 'scatter', label: 'Scatter' },
  { value: 'box', label: 'Box Plot' },
  { value: 'heatmap', label: 'Heatmap' },
  { value: 'grouped_bar', label: 'Grouped Bar' },
  { value: 'stacked_bar', label: 'Stacked Bar' },
  { value: 'bubble', label: 'Bubble' },
];

const AGGREGATIONS: SupportedAggregation[] = ['sum', 'mean', 'median', 'count', 'min', 'max', 'none'];

export const VisualExplorer: React.FC = () => {
  const queryClient = useQueryClient();
  const { activeDatasetId, activeVersionId, activeDataset, detail } = useActiveDataset();

  const [chartType, setChartType] = useState<SupportedChartType>('bar');
  const [xAxis, setXAxis] = useState('');
  const [yAxis, setYAxis] = useState('');
  const [colorBy, setColorBy] = useState('');
  const [sizeBy, setSizeBy] = useState('');
  const [aggregation, setAggregation] = useState<SupportedAggregation>('sum');
  const [limit, setLimit] = useState(25);
  const [title, setTitle] = useState('');
  const [currentViz, setCurrentViz] = useState<VisualizationResponse | null>(null);

  const recsQuery = useQuery({
    queryKey: ['viz-recs', activeDatasetId, activeVersionId],
    queryFn: () => visualizationService.recommendations(activeDatasetId!, activeVersionId),
    enabled: activeDatasetId !== null,
  });

  const savedQuery = useQuery({
    queryKey: ['viz-saved', activeDatasetId],
    queryFn: () => visualizationService.listSaved(activeDatasetId!),
    enabled: activeDatasetId !== null,
  });

  const generateMutation = useMutation({
    mutationFn: (override?: Partial<ChartRecommendationItem>) =>
      visualizationService.generate(activeDatasetId!, {
        version_id: activeVersionId,
        chart_type: override?.chart_type || chartType,
        title: override?.title || title || undefined,
        x_axis: (override?.x_axis !== undefined ? override.x_axis : xAxis) || undefined,
        y_axis: (override?.y_axis !== undefined ? override.y_axis : yAxis) || undefined,
        color_by: (override?.color_by !== undefined ? override.color_by : colorBy) || undefined,
        size_by: (override?.size_by !== undefined ? override.size_by : sizeBy) || undefined,
        aggregation: override?.aggregation || aggregation,
        limit,
        sort_by: 'y',
        sort_order: 'desc',
        save_to_history: true,
      }),
    onSuccess: (res) => {
      setCurrentViz(res);
      queryClient.invalidateQueries({ queryKey: ['viz-saved', activeDatasetId] });
      toast.success(`Generated ${res.chart_title}`);
    },
    onError: (err) => toast.error(extractApiError(err, 'Could not generate chart.')),
  });

  if (!activeDatasetId) {
    return (
      <PageTransition>
        <PageHeader title="Visual Explorer" />
        <EmptyState
          icon={<BarChart3 className="h-6 w-6" />}
          title="Select a dataset to build visualizations"
          description="Choose a dataset to access smart chart recommendations and interactive Plotly builders."
          action={<Link to="/app/datasets" className="orion-btn-primary">Select Dataset</Link>}
        />
      </PageTransition>
    );
  }

  const columns = detail?.columns ?? [];

  const applyRecommendation = (rec: ChartRecommendationItem) => {
    setChartType(rec.chart_type);
    setXAxis(rec.x_axis || '');
    setYAxis(rec.y_axis || '');
    setColorBy(rec.color_by || '');
    setSizeBy(rec.size_by || '');
    setAggregation(rec.aggregation || 'sum');
    setTitle(rec.title);
    generateMutation.mutate(rec);
  };

  return (
    <PageTransition className="space-y-6">
      <PageHeader
        title="Visual Explorer"
        subtitle={`Build interactive Plotly charts and explore smart recommendations for ${activeDataset?.name ?? 'dataset'}.`}
      />

      {/* Smart Recommendations */}
      {(recsQuery.data?.recommendations?.length ?? 0) > 0 && (
        <div className="orion-card p-5">
          <div className="mb-3 flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-indigo-cosmic dark:text-indigo-400" />
            <h2 className="font-display text-sm font-semibold text-ink">Recommended Visualizations</h2>
          </div>
          <div className="flex gap-3 overflow-x-auto pb-1">
            {recsQuery.data!.recommendations.slice(0, 6).map((rec, i) => (
              <button
                key={i}
                type="button"
                onClick={() => applyRecommendation(rec)}
                className="min-w-[230px] shrink-0 rounded-xl border border-line bg-surface-muted/40 p-3.5 text-left transition hover:border-indigo-electric/50 hover:bg-indigo-50/40 dark:hover:bg-indigo-950/30"
              >
                <Badge variant="indigo" className="text-[10px] capitalize">
                  {rec.chart_type.replace('_', ' ')}
                </Badge>
                <p className="mt-2 line-clamp-1 text-xs font-semibold text-ink">{rec.title}</p>
                <p className="mt-1 line-clamp-2 text-[11px] text-ink-muted">{rec.rationale}</p>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Builder Layout */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="orion-card p-5 lg:col-span-4 space-y-4 h-fit">
          <h2 className="font-display text-base font-semibold text-ink">Chart Configuration</h2>

          <div>
            <label className="mb-1 block text-xs font-medium text-ink-muted">Chart Type</label>
            <select
              value={chartType}
              onChange={(e) => setChartType(e.target.value as SupportedChartType)}
              className="orion-input py-2 text-xs"
            >
              {CHART_TYPES.map((ct) => (
                <option key={ct.value} value={ct.value}>{ct.label}</option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-ink-muted">X-Axis / Category</label>
            <select value={xAxis} onChange={(e) => setXAxis(e.target.value)} className="orion-input py-2 text-xs">
              <option value="">Auto / None</option>
              {columns.map((c) => (
                <option key={c.column_name} value={c.column_name}>
                  {c.column_name} ({c.semantic_type})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1 block text-xs font-medium text-ink-muted">Y-Axis / Metric</label>
            <select value={yAxis} onChange={(e) => setYAxis(e.target.value)} className="orion-input py-2 text-xs">
              <option value="">Auto / None</option>
              {columns.map((c) => (
                <option key={c.column_name} value={c.column_name}>
                  {c.column_name} ({c.semantic_type})
                </option>
              ))}
            </select>
          </div>

          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="mb-1 block text-xs font-medium text-ink-muted">Color By</label>
              <select value={colorBy} onChange={(e) => setColorBy(e.target.value)} className="orion-input py-2 text-xs">
                <option value="">None</option>
                {columns.map((c) => <option key={c.column_name} value={c.column_name}>{c.column_name}</option>)}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-ink-muted">Aggregation</label>
              <select
                value={aggregation}
                onChange={(e) => setAggregation(e.target.value as SupportedAggregation)}
                className="orion-input py-2 text-xs"
              >
                {AGGREGATIONS.map((a) => <option key={a} value={a}>{a}</option>)}
              </select>
            </div>
          </div>

          {chartType === 'bubble' && (
            <div>
              <label className="mb-1 block text-xs font-medium text-ink-muted">Bubble Size By</label>
              <select value={sizeBy} onChange={(e) => setSizeBy(e.target.value)} className="orion-input py-2 text-xs">
                <option value="">None</option>
                {columns.map((c) => <option key={c.column_name} value={c.column_name}>{c.column_name}</option>)}
              </select>
            </div>
          )}

          <div>
            <label className="mb-1 block text-xs font-medium text-ink-muted">Custom Title (optional)</label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="e.g., Revenue by Region"
              className="orion-input py-2 text-xs"
            />
          </div>

          <div>
            <label className="mb-1 flex justify-between text-xs font-medium text-ink-muted">
              <span>Max Categories / Points</span>
              <span className="font-mono">{limit}</span>
            </label>
            <input
              type="range"
              min={5}
              max={100}
              value={limit}
              onChange={(e) => setLimit(Number(e.target.value))}
              className="w-full accent-indigo-cosmic"
            />
          </div>

          <button
            type="button"
            disabled={generateMutation.isPending}
            onClick={() => generateMutation.mutate(undefined)}
            className="orion-btn-primary w-full"
          >
            {generateMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <BarChart3 className="h-4 w-4" />}
            Generate Visualization
          </button>
        </div>

        {/* Chart Canvas */}
        <div className="space-y-5 lg:col-span-8">
          <div className="orion-card p-6">
            {currentViz ? (
              <>
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="font-display text-lg font-semibold text-ink">{currentViz.chart_title}</h2>
                    <p className="text-xs text-ink-muted capitalize">
                      {currentViz.chart_type.replace('_', ' ')} • aggregation: {currentViz.aggregation_method}
                    </p>
                  </div>
                  {currentViz.chart_explanation && (
                    <ReadAloudButton
                      title={currentViz.chart_title}
                      text={`${currentViz.chart_explanation} ${(currentViz.key_observations || []).join(' ')}`}
                      datasetId={activeDatasetId}
                      datasetName={activeDataset?.name}
                      sourceKey={`viz-${currentViz.id ?? currentViz.chart_title}`}
                      variant="summary"
                    />
                  )}
                </div>
                <OrionPlotlyChart figure={currentViz.plotly_figure} height={420} title={currentViz.chart_title} />
                {currentViz.chart_explanation && (
                  <div className="mt-4 rounded-xl bg-surface-muted/55 p-3.5 text-xs text-ink-secondary">
                    <SynchronizedText
                      text={currentViz.chart_explanation}
                      sourceKey={`viz-${currentViz.id ?? currentViz.chart_title}`}
                      title={currentViz.chart_title}
                      datasetId={activeDatasetId}
                      datasetName={activeDataset?.name}
                    />
                  </div>
                )}
                {currentViz.key_observations?.length > 0 && (
                  <ul className="mt-3 list-disc space-y-1 pl-5 text-xs text-ink-secondary">
                    {currentViz.key_observations.map((obs, i) => <li key={i}>{obs}</li>)}
                  </ul>
                )}
              </>
            ) : (
              <div className="flex h-[420px] flex-col items-center justify-center text-center">
                <BarChart3 className="h-10 w-10 text-indigo-300" />
                <p className="mt-3 font-display text-base font-semibold text-ink">
                  Configure axes or click a recommendation
                </p>
                <p className="mt-1 max-w-sm text-xs text-ink-muted">
                  ORION renders interactive Plotly figures with hover tooltips, zoom, pan, PNG download, and fullscreen expansion.
                </p>
              </div>
            )}
          </div>

          {generateMutation.isError && (
            <ErrorBanner message={extractApiError(generateMutation.error)} />
          )}

          {/* Saved Charts Gallery */}
          {(savedQuery.data?.length ?? 0) > 0 && (
            <div className="orion-card p-5">
              <h3 className="mb-3 font-display text-sm font-semibold text-ink">Saved Visualizations</h3>
              <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
                {savedQuery.data!.slice(0, 8).map((v, i) => (
                  <button
                    key={v.id ?? i}
                    type="button"
                    onClick={() => setCurrentViz(v)}
                    className="flex items-center justify-between gap-2 rounded-xl border border-line px-3.5 py-2.5 text-left transition hover:border-indigo-electric/40"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-xs font-medium text-ink">{v.chart_title}</p>
                      <p className="text-[10px] capitalize text-ink-muted">{v.chart_type.replace('_', ' ')}</p>
                    </div>
                    <Badge variant="default" className="text-[10px]">Open</Badge>
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </PageTransition>
  );
};
