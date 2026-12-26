import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { AnimatePresence, motion } from 'framer-motion';
import {
  ArrowRight,
  CheckCircle2,
  Download,
  Eye,
  History,
  Loader2,
  Plus,
  Sparkles,
  Trash2,
} from 'lucide-react';
import { toast } from 'sonner';
import { CountUpNumber, PageTransition } from '@/components/animations/MotionPrimitives';
import { Badge, EmptyState, PageHeader } from '@/components/ui/Primitives';
import { useActiveDataset } from '@/hooks/useDatasets';
import { cleaningService, datasetService } from '@/services/datasetService';
import { extractApiError } from '@/services/apiClient';
import type { CleaningOpType, CleaningOperation, CleaningPreviewResponse } from '@/types/api';
import { formatDateTime, safeCellDisplay } from '@/utils/format';
import dataCleaningImg from '@/assets/images/data-cleaning.webp';

const CLEANING_OPS: { op: CleaningOpType; label: string; desc: string }[] = [
  { op: 'remove_duplicates', label: 'Remove Duplicates', desc: 'Drop exact duplicate rows' },
  { op: 'trim_whitespace', label: 'Trim Whitespace', desc: 'Clean leading/trailing spaces' },
  { op: 'impute_mean', label: 'Impute Mean', desc: 'Fill missing numbers with mean' },
  { op: 'impute_median', label: 'Impute Median', desc: 'Fill missing numbers with median' },
  { op: 'impute_mode', label: 'Impute Mode', desc: 'Fill missing values with mode' },
  { op: 'drop_missing_rows', label: 'Drop Missing Rows', desc: 'Remove rows containing nulls' },
  { op: 'normalize_categorical', label: 'Normalize Categories', desc: 'Standardize text casing & labels' },
  { op: 'normalize_dates', label: 'Normalize Dates', desc: 'Parse consistent ISO date strings' },
  { op: 'correct_dtypes', label: 'Correct Data Types', desc: 'Infer optimal numeric/date types' },
  { op: 'treat_outliers', label: 'Treat Outliers (IQR)', desc: 'Cap extreme numerical outliers' },
  { op: 'scale_numerical', label: 'Scale Numerical', desc: 'Standardize numerical ranges' },
];

export const DataCleaning: React.FC = () => {
  const queryClient = useQueryClient();
  const { activeDatasetId, activeVersionId, activeDataset, detail, setActiveVersion } = useActiveDataset();

  const [pipeline, setPipeline] = useState<CleaningOperation[]>([]);
  const [selectedOp, setSelectedOp] = useState<CleaningOpType>('remove_duplicates');
  const [selectedCols, setSelectedCols] = useState<string[]>([]);
  const [summaryNote, setSummaryNote] = useState('');
  const [preview, setPreview] = useState<CleaningPreviewResponse | null>(null);

  const recsQuery = useQuery({
    queryKey: ['cleaning-recs', activeDatasetId, activeVersionId],
    queryFn: () => cleaningService.getRecommendations(activeDatasetId!, activeVersionId),
    enabled: activeDatasetId !== null,
  });

  const historyQuery = useQuery({
    queryKey: ['cleaning-history', activeDatasetId],
    queryFn: () => cleaningService.getHistory(activeDatasetId!),
    enabled: activeDatasetId !== null,
  });

  const previewMutation = useMutation({
    mutationFn: () =>
      cleaningService.preview(activeDatasetId!, {
        version_id: activeVersionId,
        operations: pipeline,
        summary_note: summaryNote,
      }),
    onSuccess: (res) => {
      setPreview(res);
      toast.success('Preview generated — review before/after deltas below.');
    },
    onError: (err) => toast.error(extractApiError(err, 'Preview failed.')),
  });

  const applyMutation = useMutation({
    mutationFn: () =>
      cleaningService.apply(activeDatasetId!, {
        version_id: activeVersionId,
        operations: pipeline,
        summary_note: summaryNote,
      }),
    onSuccess: (res) => {
      toast.success(
        `Saved new version v${res.new_version_number} (quality ${res.quality_score_before.toFixed(1)}% → ${res.quality_score_after.toFixed(1)}%)`
      );
      setActiveVersion(res.new_version_id);
      setPipeline([]);
      setPreview(null);
      setSummaryNote('');
      queryClient.invalidateQueries({ queryKey: ['dataset'] });
      queryClient.invalidateQueries({ queryKey: ['datasets'] });
      queryClient.invalidateQueries({ queryKey: ['dataset-profile'] });
      queryClient.invalidateQueries({ queryKey: ['cleaning-history', activeDatasetId] });
      queryClient.invalidateQueries({ queryKey: ['cleaning-recs', activeDatasetId] });
    },
    onError: (err) => toast.error(extractApiError(err, 'Failed to apply cleaning pipeline.')),
  });

  if (!activeDatasetId) {
    return (
      <PageTransition>
        <PageHeader title="Data Cleaning Studio" />
        <EmptyState
          imageSrc={dataCleaningImg}
          title="Select a dataset to start cleaning"
          description="Upload or choose a dataset in Dataset Studio to build a versioned preprocessing pipeline."
          action={
            <Link to="/app/datasets" className="orion-btn-primary">
              Go to Dataset Studio
            </Link>
          }
        />
      </PageTransition>
    );
  }

  const columns = detail?.columns?.map((c) => c.column_name) ?? [];

  const addOperation = (op?: CleaningOpType, cols?: string[]) => {
    const targetOp = op || selectedOp;
    const targetCols = cols ?? (selectedCols.length > 0 ? [...selectedCols] : undefined);
    setPipeline((prev) => [...prev, { op: targetOp, columns: targetCols, params: {} }]);
    setPreview(null);
  };

  return (
    <PageTransition className="space-y-6">
      <PageHeader
        title="Data Cleaning Studio"
        subtitle={`Configure immutable transformations for ${activeDataset?.name ?? 'dataset'}. Original v1 is always preserved.`}
        badge={`Active v${detail?.versions?.find((v) => v.id === activeVersionId)?.version_number ?? activeDataset?.current_version_number ?? 1}`}
        actions={
          <button
            type="button"
            onClick={() =>
              activeDataset &&
              datasetService.download(activeDataset.id, `cleaned_${activeDataset.original_filename}`, activeVersionId)
            }
            className="orion-btn-secondary"
          >
            <Download className="h-4 w-4" />
            Download Version
          </button>
        }
      />

      {/* Visual Transformation Pipeline Banner */}
      <div className="orion-card overflow-hidden">
        <div className="grid items-center lg:grid-cols-12">
          <div className="p-6 lg:col-span-7">
            <Badge variant="teal">Versioned Transformation Pipeline</Badge>
            <h2 className="mt-2.5 font-display text-lg font-semibold text-ink">
              Original Condition → Previewed Delta → Clean Snapshot
            </h2>
            <p className="mt-1 text-xs leading-relaxed text-ink-secondary">
              Every operation runs as a verifiable dry-run first. Metrics and sample rows update only from real FastAPI computation results.
            </p>
            <div className="mt-4 flex flex-wrap items-center gap-3 text-xs">
              <span className="rounded-lg bg-surface-muted px-3 py-1.5 font-mono text-ink">
                Rows: {activeDataset?.row_count.toLocaleString()}
              </span>
              <span className="rounded-lg bg-surface-muted px-3 py-1.5 font-mono text-ink">
                Cols: {activeDataset?.column_count}
              </span>
              <span className="rounded-lg bg-teal-50 px-3 py-1.5 font-mono text-teal-700 dark:bg-teal-950/40 dark:text-teal-300">
                Quality: {activeDataset?.quality_score.toFixed(1)}%
              </span>
            </div>
          </div>
          <div className="relative hidden h-44 lg:col-span-5 lg:block">
            <img
              src={dataCleaningImg}
              alt="Disorganized documents transforming into structured data blocks"
              className="h-full w-full object-cover"
            />
            <div className="absolute inset-0 bg-gradient-to-r from-surface via-surface/20 to-transparent" />
          </div>
        </div>
      </div>

      {/* Automated Recommendations */}
      {(recsQuery.data?.length ?? 0) > 0 && (
        <div className="orion-card p-5">
          <div className="mb-3 flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-indigo-cosmic dark:text-indigo-400" />
            <h2 className="font-display text-sm font-semibold text-ink">Recommended Cleaning Steps</h2>
          </div>
          <div className="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
            {recsQuery.data!.map((rec, idx) => {
              const opName = (rec.op || rec.operation || '') as CleaningOpType;
              const isValidOp = CLEANING_OPS.some((o) => o.op === opName);
              return (
                <div key={idx} className="flex flex-col justify-between rounded-xl border border-line bg-surface-muted/40 p-3.5 transition hover:border-indigo-electric/35">
                  <div>
                    <div className="flex items-center justify-between gap-2">
                      <span className="text-xs font-semibold text-ink">
                        {String(rec.title || opName.replace(/_/g, ' ') || 'Recommendation')}
                      </span>
                      {(rec.priority || rec.severity) && (
                        <Badge variant="amber" className="text-[10px]">
                          {String(rec.priority || rec.severity)}
                        </Badge>
                      )}
                    </div>
                    <p className="mt-1 text-[11px] leading-relaxed text-ink-secondary">
                      {String(rec.reason || rec.description || '')}
                    </p>
                  </div>
                  {isValidOp && (
                    <button
                      type="button"
                      onClick={() => addOperation(opName, Array.isArray(rec.columns) ? rec.columns : undefined)}
                      className="mt-3 inline-flex items-center gap-1 self-start text-[11px] font-medium text-indigo-cosmic hover:underline dark:text-indigo-400"
                    >
                      <Plus className="h-3 w-3" /> Add to pipeline
                    </button>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Pipeline Builder Grid */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="orion-card p-6 lg:col-span-5 space-y-4">
          <h2 className="font-display text-lg font-semibold text-ink">Add Transformation Step</h2>
          <div>
            <label className="mb-1.5 block text-xs font-medium text-ink-secondary">Operation</label>
            <select
              value={selectedOp}
              onChange={(e) => setSelectedOp(e.target.value as CleaningOpType)}
              className="orion-input"
            >
              {CLEANING_OPS.map((o) => (
                <option key={o.op} value={o.op}>
                  {o.label} — {o.desc}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="mb-1.5 block text-xs font-medium text-ink-secondary">
              Target Columns (optional — leave unchecked for all applicable)
            </label>
            <div className="max-h-40 overflow-y-auto rounded-xl border border-line bg-surface-muted/30 p-2.5 flex flex-wrap gap-1.5">
              {columns.map((col) => {
                const active = selectedCols.includes(col);
                return (
                  <button
                    key={col}
                    type="button"
                    onClick={() =>
                      setSelectedCols((prev) =>
                        prev.includes(col) ? prev.filter((c) => c !== col) : [...prev, col]
                      )
                    }
                    className={`rounded-lg border px-2.5 py-1 font-mono text-[11px] transition ${
                      active
                        ? 'border-indigo-electric bg-indigo-50 text-indigo-cosmic dark:bg-indigo-950/70 dark:text-indigo-200'
                        : 'border-line bg-surface text-ink-secondary hover:border-indigo-electric/40'
                    }`}
                  >
                    {col}
                  </button>
                );
              })}
            </div>
          </div>

          <button type="button" onClick={() => addOperation()} className="orion-btn-secondary w-full">
            <Plus className="h-4 w-4" />
            Append Step to Pipeline
          </button>
        </div>

        {/* Active Pipeline Queue */}
        <div className="orion-card p-6 lg:col-span-7 flex flex-col justify-between">
          <div>
            <div className="mb-4 flex items-center justify-between">
              <h2 className="font-display text-lg font-semibold text-ink">
                Pipeline Queue ({pipeline.length})
              </h2>
              {pipeline.length > 0 && (
                <button
                  type="button"
                  onClick={() => {
                    setPipeline([]);
                    setPreview(null);
                  }}
                  className="text-xs text-rose-600 hover:underline dark:text-rose-400"
                >
                  Clear all
                </button>
              )}
            </div>

            {pipeline.length === 0 ? (
              <div className="rounded-xl border border-dashed border-line bg-surface-muted/30 py-10 text-center text-sm text-ink-muted">
                No transformation steps queued yet. Add a step on the left or click a recommendation above.
              </div>
            ) : (
              <div className="space-y-2.5">
                <AnimatePresence initial={false}>
                  {pipeline.map((step, idx) => (
                    <motion.div
                      layout
                      key={`${step.op}-${idx}`}
                      initial={{ opacity: 0, x: -12 }}
                      animate={{ opacity: 1, x: 0 }}
                      exit={{ opacity: 0, x: 12 }}
                      transition={{ duration: 0.2 }}
                      className="flex items-center justify-between gap-3 rounded-xl border border-line bg-surface-muted/40 px-4 py-3"
                    >
                      <div className="flex items-center gap-3 min-w-0">
                        <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-indigo-cosmic text-[11px] font-bold text-white">
                          {idx + 1}
                        </span>
                        <div className="min-w-0">
                          <p className="text-sm font-medium text-ink capitalize">{step.op.replace(/_/g, ' ')}</p>
                          <p className="truncate font-mono text-[11px] text-ink-muted">
                            {step.columns && step.columns.length > 0 ? step.columns.join(', ') : 'All applicable columns'}
                          </p>
                        </div>
                      </div>
                      <button
                        type="button"
                        onClick={() => {
                          setPipeline((prev) => prev.filter((_, i) => i !== idx));
                          setPreview(null);
                        }}
                        className="rounded-lg p-1.5 text-ink-muted hover:text-rose-600"
                        aria-label="Remove step"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </motion.div>
                  ))}
                </AnimatePresence>
              </div>
            )}
          </div>

          <div className="mt-5 space-y-3 border-t border-line pt-4">
            <input
              type="text"
              value={summaryNote}
              onChange={(e) => setSummaryNote(e.target.value)}
              placeholder="Optional version note (e.g., Imputed missing prices and removed duplicates)"
              className="orion-input py-2 text-xs"
            />
            <div className="flex flex-wrap items-center gap-2.5">
              <button
                type="button"
                disabled={pipeline.length === 0 || previewMutation.isPending}
                onClick={() => previewMutation.mutate()}
                className="orion-btn-secondary"
              >
                {previewMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Eye className="h-4 w-4" />}
                Preview Changes
              </button>
              <button
                type="button"
                disabled={pipeline.length === 0 || applyMutation.isPending}
                onClick={() => applyMutation.mutate()}
                className="orion-btn-primary"
              >
                {applyMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <CheckCircle2 className="h-4 w-4" />}
                Apply & Save New Version
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Before / After Preview (Animated only after real backend results) */}
      <AnimatePresence>
        {preview && (
          <motion.div
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.3 }}
            className="orion-card p-6 space-y-5 border-teal-muted/40"
          >
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-display text-lg font-semibold text-ink">Before vs. After Preview</h2>
              <Badge variant="teal">Verified dry run</Badge>
            </div>

            <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
              <div className="rounded-xl bg-surface-muted/50 p-4">
                <p className="text-xs text-ink-muted">Row Count</p>
                <p className="mt-1 flex items-center gap-2 font-mono text-lg font-bold text-ink">
                  {preview.rows_before} <ArrowRight className="h-4 w-4 text-ink-muted" />{' '}
                  <CountUpNumber value={preview.rows_after} />
                </p>
              </div>
              <div className="rounded-xl bg-surface-muted/50 p-4">
                <p className="text-xs text-ink-muted">Columns</p>
                <p className="mt-1 flex items-center gap-2 font-mono text-lg font-bold text-ink">
                  {preview.columns_before} <ArrowRight className="h-4 w-4 text-ink-muted" />{' '}
                  <CountUpNumber value={preview.columns_after} />
                </p>
              </div>
              <div className="rounded-xl bg-teal-50/70 dark:bg-teal-950/30 p-4">
                <p className="text-xs text-teal-700 dark:text-teal-300">Quality Score</p>
                <p className="mt-1 flex items-center gap-2 font-mono text-lg font-bold text-teal-700 dark:text-teal-300">
                  {preview.quality_score_before.toFixed(1)}% <ArrowRight className="h-4 w-4" />{' '}
                  <CountUpNumber value={preview.quality_score_after} decimals={1} suffix="%" />
                </p>
              </div>
            </div>

            <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
              <div>
                <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-ink-muted">Before (Sample)</p>
                <div className="overflow-x-auto rounded-xl border border-line">
                  <table className="w-full text-left text-[11px]">
                    <thead className="bg-surface-muted/70">
                      <tr>
                        {Object.keys(preview.sample_rows_before[0] || {}).slice(0, 6).map((k) => (
                          <th key={k} className="px-2.5 py-2 font-mono font-medium">{k}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-line">
                      {preview.sample_rows_before.slice(0, 5).map((r, i) => (
                        <tr key={i}>
                          {Object.keys(preview.sample_rows_before[0] || {}).slice(0, 6).map((k) => (
                            <td key={k} className="whitespace-nowrap px-2.5 py-1.5 font-mono text-ink-secondary">
                              {safeCellDisplay(r[k])}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
              <div>
                <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-teal-700 dark:text-teal-400">After (Sample)</p>
                <div className="overflow-x-auto rounded-xl border border-teal-200 dark:border-teal-900/50">
                  <table className="w-full text-left text-[11px]">
                    <thead className="bg-teal-50/70 dark:bg-teal-950/30">
                      <tr>
                        {Object.keys(preview.sample_rows_after[0] || {}).slice(0, 6).map((k) => (
                          <th key={k} className="px-2.5 py-2 font-mono font-medium">{k}</th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-line">
                      {preview.sample_rows_after.slice(0, 5).map((r, i) => (
                        <tr key={i}>
                          {Object.keys(preview.sample_rows_after[0] || {}).slice(0, 6).map((k) => (
                            <td key={k} className="whitespace-nowrap px-2.5 py-1.5 font-mono text-ink-secondary">
                              {safeCellDisplay(r[k])}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Transformation History */}
      <div className="orion-card p-6">
        <div className="mb-4 flex items-center gap-2">
          <History className="h-4 w-4 text-indigo-cosmic dark:text-indigo-400" />
          <h2 className="font-display text-lg font-semibold text-ink">Transformation History</h2>
        </div>
        {(historyQuery.data?.length ?? 0) === 0 ? (
          <p className="text-sm text-ink-muted">No cleaning transformations have been applied to this dataset yet.</p>
        ) : (
          <div className="space-y-2.5">
            {historyQuery.data!.map((h) => (
              <div key={h.id} className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-line px-4 py-3 text-xs">
                <div>
                  <p className="font-medium text-ink capitalize">
                    {h.operations_json.map((o) => o.op.replace(/_/g, ' ')).join(' → ')}
                  </p>
                  <p className="mt-0.5 text-ink-muted">
                    Rows: {h.rows_before} → {h.rows_after} • Cols: {h.columns_before} → {h.columns_after}
                  </p>
                </div>
                <span className="text-ink-muted">{formatDateTime(h.created_at)}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </PageTransition>
  );
};
