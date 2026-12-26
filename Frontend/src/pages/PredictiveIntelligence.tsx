import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Loader2, Play, Trash2, TrendingUp } from 'lucide-react';
import { toast } from 'sonner';
import { PageTransition } from '@/components/animations/MotionPrimitives';
import { Badge, EmptyState, ErrorBanner, PageHeader } from '@/components/ui/Primitives';
import { OrionPlotlyChart } from '@/components/charts/OrionPlotlyChart';
import { useActiveDataset } from '@/hooks/useDatasets';
import { predictionService } from '@/services/intelligenceService';
import { extractApiError } from '@/services/apiClient';
import type { ForecastResponse, PredictionModelResponse } from '@/types/api';
import { safeCellDisplay } from '@/utils/format';
import predictiveTrajectories from '@/assets/images/predictive-trajectories.jpg';

export const PredictiveIntelligence: React.FC = () => {
  const queryClient = useQueryClient();
  const { activeDatasetId, activeVersionId, activeDataset, detail } = useActiveDataset();
  const [mode, setMode] = useState<'ml' | 'forecast'>('ml');

  // ML Training state
  const [targetCol, setTargetCol] = useState('');
  const [taskType, setTaskType] = useState<'auto' | 'regression' | 'classification'>('auto');
  const [algorithm, setAlgorithm] = useState('auto');
  const [trainedModel, setTrainedModel] = useState<PredictionModelResponse | null>(null);

  // Forecasting state
  const [dateCol, setDateCol] = useState('');
  const [forecastTarget, setForecastTarget] = useState('');
  const [horizon, setHorizon] = useState(6);
  const [forecastAgg, setForecastAgg] = useState<'sum' | 'mean' | 'median'>('sum');
  const [forecastAlgo, setForecastAlgo] = useState<'auto' | 'linear_trend' | 'exponential_smoothing' | 'arima'>('auto');
  const [forecastResult, setForecastResult] = useState<ForecastResponse | null>(null);

  const modelsQuery = useQuery({
    queryKey: ['prediction-models', activeDatasetId],
    queryFn: () => predictionService.listModels(activeDatasetId),
    enabled: activeDatasetId !== null,
  });

  const trainMutation = useMutation({
    mutationFn: () =>
      predictionService.train({
        dataset_id: activeDatasetId!,
        version_id: activeVersionId,
        target_column: targetCol,
        task_type: taskType,
        algorithm,
      }),
    onSuccess: (res) => {
      setTrainedModel(res);
      queryClient.invalidateQueries({ queryKey: ['prediction-models', activeDatasetId] });
      toast.success(`Trained ${res.model_name} (${res.algorithm})`);
    },
    onError: (err) => toast.error(extractApiError(err, 'Model training failed.')),
  });

  const forecastMutation = useMutation({
    mutationFn: () =>
      predictionService.forecast({
        dataset_id: activeDatasetId!,
        version_id: activeVersionId,
        date_column: dateCol,
        target_column: forecastTarget,
        horizon,
        aggregation: forecastAgg,
        algorithm: forecastAlgo,
        save_model: true,
      }),
    onSuccess: (res) => {
      setForecastResult(res);
      queryClient.invalidateQueries({ queryKey: ['prediction-models', activeDatasetId] });
      toast.success(`Forecast generated using ${res.best_display_name}`);
    },
    onError: (err) => toast.error(extractApiError(err, 'Forecast failed.')),
  });

  const deleteModelMutation = useMutation({
    mutationFn: (id: number) => predictionService.deleteModel(id),
    onSuccess: (_, id) => {
      if (trainedModel?.id === id) setTrainedModel(null);
      queryClient.invalidateQueries({ queryKey: ['prediction-models', activeDatasetId] });
      toast.success('Model deleted.');
    },
    onError: (err) => toast.error(extractApiError(err)),
  });

  if (!activeDatasetId) {
    return (
      <PageTransition>
        <PageHeader title="Predictive Intelligence" />
        <EmptyState
          imageSrc={predictiveTrajectories}
          title="Select a dataset to train models & forecast"
          description="ORION builds leakage-free regression, classification, and chronological forecasting pipelines."
          action={<Link to="/app/datasets" className="orion-btn-primary">Select Dataset</Link>}
        />
      </PageTransition>
    );
  }

  const columns = detail?.columns ?? [];
  const dateCols = columns.filter((c) => c.semantic_type === 'datetime');
  const numCols = columns.filter((c) => c.semantic_type === 'numerical');

  return (
    <PageTransition className="space-y-6">
      <PageHeader
        title="Predictive Intelligence"
        subtitle={`Train benchmarked ML models or run chronological forecasts on ${activeDataset?.name ?? 'dataset'}.`}
      />

      <div className="inline-flex gap-1.5 rounded-2xl border border-line bg-surface p-1.5 shadow-soft">
        <button
          type="button"
          onClick={() => setMode('ml')}
          className={`rounded-xl px-4 py-2 text-xs font-medium transition sm:text-sm ${
            mode === 'ml'
              ? 'bg-gradient-to-r from-indigo-cosmic to-indigo-electric text-white'
              : 'text-ink-secondary hover:text-ink'
          }`}
        >
          ML Regression & Classification
        </button>
        <button
          type="button"
          onClick={() => setMode('forecast')}
          className={`rounded-xl px-4 py-2 text-xs font-medium transition sm:text-sm ${
            mode === 'forecast'
              ? 'bg-gradient-to-r from-indigo-cosmic to-indigo-electric text-white'
              : 'text-ink-secondary hover:text-ink'
          }`}
        >
          Time-Series Forecasting
        </button>
      </div>

      {mode === 'ml' ? (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <div className="orion-card p-6 lg:col-span-4 space-y-4 h-fit">
            <h2 className="font-display text-base font-semibold text-ink">Configure Training</h2>
            <div>
              <label className="mb-1 block text-xs font-medium text-ink-muted">Target Column</label>
              <select value={targetCol} onChange={(e) => setTargetCol(e.target.value)} className="orion-input py-2 text-xs">
                <option value="">Select target…</option>
                {columns.map((c) => (
                  <option key={c.column_name} value={c.column_name}>
                    {c.column_name} ({c.semantic_type})
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-ink-muted">Task Type</label>
              <select value={taskType} onChange={(e) => setTaskType(e.target.value as typeof taskType)} className="orion-input py-2 text-xs">
                <option value="auto">Auto-detect</option>
                <option value="regression">Regression</option>
                <option value="classification">Classification</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-ink-muted">Algorithm</label>
              <select value={algorithm} onChange={(e) => setAlgorithm(e.target.value)} className="orion-input py-2 text-xs">
                <option value="auto">Auto (compare all candidates)</option>
                <option value="linear_regression">Linear Regression</option>
                <option value="random_forest_regressor">Random Forest Regressor</option>
                <option value="gradient_boosting_regressor">Gradient Boosting Regressor</option>
                <option value="logistic_regression">Logistic Regression</option>
                <option value="decision_tree_classifier">Decision Tree Classifier</option>
                <option value="random_forest_classifier">Random Forest Classifier</option>
              </select>
            </div>
            <button
              type="button"
              disabled={!targetCol || trainMutation.isPending}
              onClick={() => trainMutation.mutate()}
              className="orion-btn-primary w-full"
            >
              {trainMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Play className="h-4 w-4" />}
              Train & Benchmark
            </button>
            {trainMutation.isError && <ErrorBanner message={extractApiError(trainMutation.error)} />}
          </div>

          <div className="space-y-5 lg:col-span-8">
            {trainedModel ? (
              <div className="orion-card p-6 space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="font-display text-lg font-semibold text-ink">{trainedModel.model_name}</h2>
                    <p className="text-xs text-ink-muted capitalize">
                      {trainedModel.task_type} • {trainedModel.algorithm.replace(/_/g, ' ')} • Target: {trainedModel.target_column}
                    </p>
                  </div>
                  <Badge variant="emerald">Evaluated</Badge>
                </div>

                <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                  {Object.entries(trainedModel.metrics_json).slice(0, 4).map(([k, v]) => (
                    <div key={k} className="rounded-xl bg-surface-muted/50 p-3">
                      <p className="text-[11px] uppercase tracking-wider text-ink-muted">{k}</p>
                      <p className="mt-1 font-mono text-base font-bold text-ink">{safeCellDisplay(v)}</p>
                    </div>
                  ))}
                </div>

                <OrionPlotlyChart figure={trainedModel.performance_chart_json} height={360} title="Model Performance" />

                {trainedModel.feature_importance_json.length > 0 && (
                  <div>
                    <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-ink-muted">
                      Top Feature Importance
                    </h3>
                    <div className="space-y-1.5">
                      {trainedModel.feature_importance_json.slice(0, 6).map((fi, i) => {
                        const imp = Number(fi.importance ?? 0);
                        return (
                          <div key={i} className="flex items-center gap-3 text-xs">
                            <span className="w-36 truncate font-mono text-ink-secondary">{String(fi.feature)}</span>
                            <div className="h-2 flex-1 overflow-hidden rounded-full bg-surface-muted">
                              <div
                                className="h-full rounded-full bg-gradient-to-r from-indigo-cosmic to-emerald-orion"
                                style={{ width: `${Math.min(100, Math.abs(imp) * 100)}%` }}
                              />
                            </div>
                            <span className="w-12 text-right font-mono">{imp.toFixed(3)}</span>
                          </div>
                        );
                      })}
                    </div>
                  </div>
                )}

                {trainedModel.limitations && (
                  <p className="rounded-xl border border-amber-200 bg-amber-50/70 p-3 text-xs text-amber-900 dark:border-amber-900/50 dark:bg-amber-950/30 dark:text-amber-200">
                    {trainedModel.limitations}
                  </p>
                )}
              </div>
            ) : (
              <div className="orion-card flex h-[360px] flex-col items-center justify-center p-8 text-center">
                <img src={predictiveTrajectories} alt="" className="mb-4 h-36 rounded-2xl object-cover shadow-soft" />
                <p className="font-display text-base font-semibold text-ink">Ready to train</p>
                <p className="mt-1 max-w-sm text-xs text-ink-muted">
                  Pick a target column and ORION will evaluate multiple candidate models with honest holdout metrics.
                </p>
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          <div className="orion-card p-6 lg:col-span-4 space-y-4 h-fit">
            <h2 className="font-display text-base font-semibold text-ink">Configure Forecast</h2>
            <div>
              <label className="mb-1 block text-xs font-medium text-ink-muted">Date Column</label>
              <select value={dateCol} onChange={(e) => setDateCol(e.target.value)} className="orion-input py-2 text-xs">
                <option value="">Select date column…</option>
                {(dateCols.length > 0 ? dateCols : columns).map((c) => (
                  <option key={c.column_name} value={c.column_name}>{c.column_name}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-ink-muted">Target Metric</label>
              <select value={forecastTarget} onChange={(e) => setForecastTarget(e.target.value)} className="orion-input py-2 text-xs">
                <option value="">Select metric…</option>
                {numCols.map((c) => (
                  <option key={c.column_name} value={c.column_name}>{c.column_name}</option>
                ))}
              </select>
            </div>
            <div className="grid grid-cols-2 gap-3">
              <div>
                <label className="mb-1 block text-xs font-medium text-ink-muted">Horizon</label>
                <input
                  type="number"
                  min={1}
                  max={36}
                  value={horizon}
                  onChange={(e) => setHorizon(Math.max(1, Math.min(36, Number(e.target.value))))}
                  className="orion-input py-2 text-xs font-mono"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-ink-muted">Aggregation</label>
                <select value={forecastAgg} onChange={(e) => setForecastAgg(e.target.value as typeof forecastAgg)} className="orion-input py-2 text-xs">
                  <option value="sum">Sum</option>
                  <option value="mean">Mean</option>
                  <option value="median">Median</option>
                </select>
              </div>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-ink-muted">Forecasting Model</label>
              <select value={forecastAlgo} onChange={(e) => setForecastAlgo(e.target.value as typeof forecastAlgo)} className="orion-input py-2 text-xs">
                <option value="auto">Auto (compare Linear / ETS / ARIMA)</option>
                <option value="linear_trend">Linear Trend</option>
                <option value="exponential_smoothing">Exponential Smoothing</option>
                <option value="arima">ARIMA</option>
              </select>
            </div>
            <button
              type="button"
              disabled={!dateCol || !forecastTarget || forecastMutation.isPending}
              onClick={() => forecastMutation.mutate()}
              className="orion-btn-primary w-full"
            >
              {forecastMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <TrendingUp className="h-4 w-4" />}
              Run Forecast
            </button>
            {forecastMutation.isError && <ErrorBanner message={extractApiError(forecastMutation.error)} />}
          </div>

          <div className="space-y-5 lg:col-span-8">
            {forecastResult ? (
              <div className="orion-card p-6 space-y-5">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div>
                    <h2 className="font-display text-lg font-semibold text-ink">
                      {forecastResult.target_column} Forecast ({forecastResult.granularity})
                    </h2>
                    <p className="text-xs text-ink-muted">Best model: {forecastResult.best_display_name}</p>
                  </div>
                  <Badge variant="emerald">95% intervals</Badge>
                </div>
                <OrionPlotlyChart figure={forecastResult.performance_chart} height={380} title="Historical vs. Forecast" />
                {forecastResult.limitations && (
                  <p className="rounded-xl border border-amber-200 bg-amber-50/70 p-3 text-xs text-amber-900 dark:border-amber-900/50 dark:bg-amber-950/30 dark:text-amber-200">
                    {forecastResult.limitations}
                  </p>
                )}
              </div>
            ) : (
              <div className="orion-card flex h-[360px] flex-col items-center justify-center p-8 text-center">
                <img src={predictiveTrajectories} alt="" className="mb-4 h-36 rounded-2xl object-cover shadow-soft" />
                <p className="font-display text-base font-semibold text-ink">Chronological Forecasting</p>
                <p className="mt-1 max-w-sm text-xs text-ink-muted">
                  Choose a date column and numeric target to compare Linear Trend, Exponential Smoothing, and ARIMA.
                </p>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Saved Models Registry */}
      {(modelsQuery.data?.length ?? 0) > 0 && (
        <div className="orion-card p-6">
          <h3 className="mb-3 font-display text-base font-semibold text-ink">Saved Models</h3>
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-3">
            {modelsQuery.data!.map((m) => (
              <div
                key={m.id}
                onClick={() => {
                  setTrainedModel(m);
                  setMode('ml');
                }}
                className="flex cursor-pointer items-center justify-between gap-2 rounded-xl border border-line p-3.5 transition hover:border-indigo-electric/45"
              >
                <div className="min-w-0">
                  <p className="truncate text-xs font-semibold text-ink">{m.model_name}</p>
                  <p className="text-[11px] text-ink-muted capitalize">
                    {m.task_type} • {m.target_column}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={(e) => {
                    e.stopPropagation();
                    deleteModelMutation.mutate(m.id);
                  }}
                  aria-label="Delete model"
                  className="rounded-lg p-1.5 text-ink-muted hover:text-rose-600"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </div>
            ))}
          </div>
        </div>
      )}
    </PageTransition>
  );
};
