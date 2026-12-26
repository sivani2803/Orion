import React, { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  Database,
  Download,
  FileSpreadsheet,
  Grid2x2,
  List,
  Loader2,
  Search,
  Sparkles,
  Trash2,
  UploadCloud,
} from 'lucide-react';
import { toast } from 'sonner';
import { PageTransition } from '@/components/animations/MotionPrimitives';
import { Badge, ConfirmDialog, EmptyState, ErrorBanner, PageHeader } from '@/components/ui/Primitives';
import { useActiveDataset } from '@/hooks/useDatasets';
import { datasetService } from '@/services/datasetService';
import { extractApiError } from '@/services/apiClient';
import { useWorkspaceStore } from '@/stores/workspaceStore';
import type { Dataset } from '@/types/api';
import {
  formatBytes,
  formatDateTime,
  qualityGradeColor,
  safeCellDisplay,
  SAMPLE_DATASETS,
} from '@/utils/format';

export const DatasetStudio: React.FC = () => {
  const queryClient = useQueryClient();
  const { globalSearch } = useWorkspaceStore();
  const { datasets, listQuery, activeDatasetId, activeVersionId, setActiveDataset } = useActiveDataset();

  const [viewMode, setViewMode] = useState<'grid' | 'table'>('grid');
  const [search, setSearch] = useState(globalSearch);
  const [sortBy, setSortBy] = useState<'newest' | 'name' | 'rows' | 'quality'>('newest');
  const [uploadProgress, setUploadProgress] = useState<number | null>(null);
  const [loadingSample, setLoadingSample] = useState<string | null>(null);
  const [deleteTarget, setDeleteTarget] = useState<Dataset | null>(null);

  // Preview state
  const [previewPage, setPreviewPage] = useState(1);
  const [previewSearch, setPreviewSearch] = useState('');
  const [previewSort, setPreviewSort] = useState<{ column: string; order: 'asc' | 'desc' } | null>(null);

  const profileQuery = useQuery({
    queryKey: ['dataset-profile', activeDatasetId, activeVersionId],
    queryFn: () => datasetService.getProfile(activeDatasetId!, activeVersionId),
    enabled: activeDatasetId !== null,
  });

  const previewQuery = useQuery({
    queryKey: ['dataset-preview', activeDatasetId, activeVersionId, previewPage, previewSearch, previewSort],
    queryFn: () =>
      datasetService.preview(activeDatasetId!, {
        version_id: activeVersionId,
        page: previewPage,
        page_size: 15,
        search: previewSearch || undefined,
        sort_by: previewSort?.column,
        sort_order: previewSort?.order,
      }),
    enabled: activeDatasetId !== null,
  });

  const uploadMutation = useMutation({
    mutationFn: ({ file, name, description }: { file: File; name?: string; description?: string }) =>
      datasetService.upload(file, {
        name,
        description,
        onProgress: (pct) => setUploadProgress(pct),
      }),
    onSuccess: (created) => {
      setUploadProgress(null);
      queryClient.invalidateQueries({ queryKey: ['datasets'] });
      setActiveDataset(created.id, created.current_version_id);
      toast.success(`Uploaded "${created.name}" (${created.row_count} rows, quality ${created.quality_score.toFixed(1)}%)`);
    },
    onError: (err) => {
      setUploadProgress(null);
      toast.error(extractApiError(err, 'Dataset upload failed.'));
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (id: number) => datasetService.remove(id),
    onSuccess: (_, id) => {
      toast.success('Dataset deleted successfully.');
      setDeleteTarget(null);
      if (activeDatasetId === id) {
        setActiveDataset(null, null);
      }
      queryClient.invalidateQueries({ queryKey: ['datasets'] });
      queryClient.invalidateQueries({ queryKey: ['history'] });
    },
    onError: (err) => toast.error(extractApiError(err, 'Could not delete dataset.')),
  });

  const onDrop = useCallback(
    (acceptedFiles: File[]) => {
      if (acceptedFiles.length === 0) return;
      const file = acceptedFiles[0];
      uploadMutation.mutate({ file, name: file.name.replace(/\.[^.]+$/, '') });
    },
    [uploadMutation]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    multiple: false,
    maxSize: 20 * 1024 * 1024,
    accept: {
      'text/csv': ['.csv'],
      'text/tab-separated-values': ['.tsv'],
      'application/json': ['.json'],
      'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': ['.xlsx'],
    },
    onDropRejected: () => {
      toast.error('Please upload a valid .csv, .xlsx, .json, or .tsv file (max 20 MB).');
    },
  });

  const handleLoadSample = async (sample: (typeof SAMPLE_DATASETS)[number]) => {
    setLoadingSample(sample.filename);
    try {
      const resp = await fetch(`/samples/${sample.filename}`);
      if (!resp.ok) throw new Error('Sample file not found in public/samples.');
      const blob = await resp.blob();
      const file = new File([blob], sample.filename, { type: 'text/csv' });
      await uploadMutation.mutateAsync({
        file,
        name: sample.title,
        description: `Synthetic sample dataset: ${sample.description}`,
      });
    } catch (err) {
      toast.error(extractApiError(err, 'Failed to load sample dataset.'));
    } finally {
      setLoadingSample(null);
    }
  };

  const filteredDatasets = datasets
    .filter((d) => {
      const q = search.trim().toLowerCase();
      if (!q) return true;
      return (
        d.name.toLowerCase().includes(q) ||
        d.original_filename.toLowerCase().includes(q) ||
        d.description.toLowerCase().includes(q)
      );
    })
    .sort((a, b) => {
      if (sortBy === 'name') return a.name.localeCompare(b.name);
      if (sortBy === 'rows') return b.row_count - a.row_count;
      if (sortBy === 'quality') return b.quality_score - a.quality_score;
      return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
    });

  return (
    <PageTransition className="space-y-6">
      <PageHeader
        title="Dataset Studio"
        subtitle="Upload, inspect, profile, download, and manage versioned datasets across CSV, XLSX, JSON, and TSV formats."
        badge={`${datasets.length} dataset${datasets.length === 1 ? '' : 's'}`}
      />

      {/* Upload Dropzone */}
      <div
        {...getRootProps()}
        className={`orion-card cursor-pointer border-2 border-dashed p-7 text-center transition-all ${
          isDragActive
            ? 'border-indigo-electric bg-indigo-50/70 dark:bg-indigo-950/40 scale-[1.005]'
            : 'border-indigo-200/80 hover:border-indigo-electric/60 dark:border-indigo-800/60'
        }`}
      >
        <input {...getInputProps()} aria-label="Upload dataset file" />
        <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-indigo-50 text-indigo-cosmic dark:bg-indigo-950/70 dark:text-indigo-300">
          {uploadMutation.isPending ? (
            <Loader2 className="h-6 w-6 animate-spin" />
          ) : (
            <UploadCloud className="h-6 w-6" />
          )}
        </div>
        <h2 className="mt-3 font-display text-base font-semibold text-ink">
          {isDragActive ? 'Drop your file to analyze' : 'Drag & drop a dataset, or click to browse'}
        </h2>
        <p className="mt-1 text-xs text-ink-muted">
          Supports CSV, XLSX, JSON, and TSV up to 20 MB • Original v1 is preserved immutably
        </p>

        {uploadProgress !== null && (
          <div className="mx-auto mt-4 max-w-sm">
            <div className="h-2 overflow-hidden rounded-full bg-surface-muted">
              <div
                className="h-full rounded-full bg-gradient-to-r from-indigo-cosmic to-emerald-orion transition-all duration-200"
                style={{ width: `${uploadProgress}%` }}
              />
            </div>
            <p className="mt-1 font-mono text-[11px] text-ink-muted">Uploading & profiling… {uploadProgress}%</p>
          </div>
        )}
      </div>

      {/* Built-in Synthetic Sample Datasets */}
      <section>
        <div className="mb-3 flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-indigo-cosmic dark:text-indigo-400" />
          <h2 className="font-display text-sm font-semibold text-ink">Quick-Start Sample Datasets</h2>
          <span className="text-xs text-ink-muted">(synthetic CSVs uploaded through FastAPI)</span>
        </div>
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-5">
          {SAMPLE_DATASETS.map((s) => (
            <button
              key={s.filename}
              type="button"
              disabled={loadingSample !== null}
              onClick={() => handleLoadSample(s)}
              className="orion-card orion-card-hover flex flex-col items-start p-3.5 text-left disabled:opacity-60"
            >
              <Badge variant="lavender" className="text-[10px]">
                {s.category}
              </Badge>
              <p className="mt-2 text-xs font-semibold text-ink">{s.title}</p>
              <p className="mt-1 line-clamp-2 text-[11px] leading-relaxed text-ink-muted">{s.description}</p>
              <span className="mt-3 inline-flex items-center gap-1 text-[11px] font-medium text-indigo-cosmic dark:text-indigo-400">
                {loadingSample === s.filename ? (
                  <>
                    <Loader2 className="h-3 w-3 animate-spin" /> Loading…
                  </>
                ) : (
                  <>Load dataset →</>
                )}
              </span>
            </button>
          ))}
        </div>
      </section>

      {/* Toolbar: Search, Sort, View Switcher */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="relative w-full sm:max-w-xs">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-ink-muted" />
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Filter datasets…"
            className="orion-input pl-9 py-2"
          />
        </div>
        <div className="flex items-center gap-2">
          <select
            value={sortBy}
            onChange={(e) => setSortBy(e.target.value as typeof sortBy)}
            aria-label="Sort datasets"
            className="h-9 rounded-xl border border-line bg-surface px-3 text-xs font-medium text-ink"
          >
            <option value="newest">Newest first</option>
            <option value="name">Name (A–Z)</option>
            <option value="rows">Most rows</option>
            <option value="quality">Highest quality</option>
          </select>
          <div className="inline-flex rounded-xl border border-line bg-surface p-0.5">
            <button
              type="button"
              onClick={() => setViewMode('grid')}
              aria-label="Grid view"
              className={`rounded-lg p-1.5 ${viewMode === 'grid' ? 'bg-indigo-50 text-indigo-cosmic dark:bg-indigo-950/70 dark:text-indigo-300' : 'text-ink-muted'}`}
            >
              <Grid2x2 className="h-4 w-4" />
            </button>
            <button
              type="button"
              onClick={() => setViewMode('table')}
              aria-label="Table view"
              className={`rounded-lg p-1.5 ${viewMode === 'table' ? 'bg-indigo-50 text-indigo-cosmic dark:bg-indigo-950/70 dark:text-indigo-300' : 'text-ink-muted'}`}
            >
              <List className="h-4 w-4" />
            </button>
          </div>
        </div>
      </div>

      {/* Dataset List */}
      {listQuery.isError ? (
        <ErrorBanner message={extractApiError(listQuery.error)} onRetry={() => listQuery.refetch()} />
      ) : filteredDatasets.length === 0 ? (
        <EmptyState
          icon={<Database className="h-6 w-6" />}
          title="No matching datasets"
          description="Upload a file above or click any quick-start sample dataset to begin."
        />
      ) : viewMode === 'grid' ? (
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-3">
          {filteredDatasets.map((ds) => {
            const isSelected = ds.id === activeDatasetId;
            return (
              <div
                key={ds.id}
                onClick={() => {
                  setActiveDataset(ds.id, ds.current_version_id);
                  setPreviewPage(1);
                }}
                className={`orion-card orion-card-hover cursor-pointer p-5 ${
                  isSelected ? 'ring-2 ring-indigo-electric border-indigo-electric' : ''
                }`}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="flex items-center gap-2.5 min-w-0">
                    <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-indigo-50 text-indigo-cosmic dark:bg-indigo-950/60 dark:text-indigo-300">
                      <FileSpreadsheet className="h-4.5 w-4.5" />
                    </span>
                    <div className="min-w-0">
                      <h3 className="truncate font-display text-sm font-semibold text-ink">{ds.name}</h3>
                      <p className="truncate font-mono text-[11px] text-ink-muted">{ds.original_filename}</p>
                    </div>
                  </div>
                  <span className={`shrink-0 rounded-full border px-2 py-0.5 text-[11px] font-semibold ${qualityGradeColor(ds.quality_score)}`}>
                    {ds.quality_score.toFixed(0)}%
                  </span>
                </div>

                <div className="mt-4 grid grid-cols-3 gap-2 rounded-xl bg-surface-muted/55 p-2.5 text-center">
                  <div>
                    <p className="font-mono text-xs font-semibold text-ink">{ds.row_count.toLocaleString()}</p>
                    <p className="text-[10px] text-ink-muted">Rows</p>
                  </div>
                  <div>
                    <p className="font-mono text-xs font-semibold text-ink">{ds.column_count}</p>
                    <p className="text-[10px] text-ink-muted">Cols</p>
                  </div>
                  <div>
                    <p className="font-mono text-xs font-semibold text-ink">v{ds.current_version_number}</p>
                    <p className="text-[10px] text-ink-muted">{formatBytes(ds.file_size_bytes)}</p>
                  </div>
                </div>

                <div className="mt-4 flex items-center justify-between text-[11px] text-ink-muted">
                  <span className="inline-flex items-center gap-1">
                    {isSelected && <CheckCircle2 className="h-3.5 w-3.5 text-emerald-orion" />}
                    {isSelected ? 'Selected' : formatDateTime(ds.created_at)}
                  </span>
                  <div className="flex items-center gap-1" onClick={(e) => e.stopPropagation()}>
                    <button
                      type="button"
                      onClick={() => datasetService.download(ds.id, ds.original_filename, ds.current_version_id)}
                      aria-label={`Download ${ds.name}`}
                      className="rounded-lg p-1.5 text-ink-muted hover:bg-surface-muted hover:text-indigo-cosmic"
                    >
                      <Download className="h-3.5 w-3.5" />
                    </button>
                    <button
                      type="button"
                      onClick={() => setDeleteTarget(ds)}
                      aria-label={`Delete ${ds.name}`}
                      className="rounded-lg p-1.5 text-ink-muted hover:bg-rose-50 hover:text-rose-600 dark:hover:bg-rose-950/40"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      ) : (
        <div className="orion-card overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-line bg-surface-muted/60 text-ink-muted">
              <tr>
                <th className="px-4 py-3 font-medium">Dataset</th>
                <th className="px-4 py-3 font-medium">Format</th>
                <th className="px-4 py-3 font-medium">Rows</th>
                <th className="px-4 py-3 font-medium">Columns</th>
                <th className="px-4 py-3 font-medium">Quality</th>
                <th className="px-4 py-3 font-medium">Version</th>
                <th className="px-4 py-3 font-medium text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-line">
              {filteredDatasets.map((ds) => (
                <tr
                  key={ds.id}
                  onClick={() => {
                    setActiveDataset(ds.id, ds.current_version_id);
                    setPreviewPage(1);
                  }}
                  className={`cursor-pointer transition hover:bg-surface-muted/40 ${
                    ds.id === activeDatasetId ? 'bg-indigo-50/40 dark:bg-indigo-950/20' : ''
                  }`}
                >
                  <td className="px-4 py-3 font-medium text-ink">{ds.name}</td>
                  <td className="px-4 py-3 font-mono uppercase text-ink-secondary">{ds.file_format}</td>
                  <td className="px-4 py-3 font-mono">{ds.row_count.toLocaleString()}</td>
                  <td className="px-4 py-3 font-mono">{ds.column_count}</td>
                  <td className="px-4 py-3">
                    <span className={`rounded-full border px-2 py-0.5 text-[11px] font-medium ${qualityGradeColor(ds.quality_score)}`}>
                      {ds.quality_score.toFixed(1)}%
                    </span>
                  </td>
                  <td className="px-4 py-3 font-mono">v{ds.current_version_number}</td>
                  <td className="px-4 py-3 text-right" onClick={(e) => e.stopPropagation()}>
                    <button
                      type="button"
                      onClick={() => datasetService.download(ds.id, ds.original_filename, ds.current_version_id)}
                      className="mr-1 rounded-lg p-1.5 text-ink-muted hover:text-indigo-cosmic"
                      aria-label="Download"
                    >
                      <Download className="h-3.5 w-3.5" />
                    </button>
                    <button
                      type="button"
                      onClick={() => setDeleteTarget(ds)}
                      className="rounded-lg p-1.5 text-ink-muted hover:text-rose-600"
                      aria-label="Delete"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {/* Active Dataset Schema & Data Preview */}
      {activeDatasetId !== null && (
        <div className="space-y-6">
          {/* Schema Profiling */}
          <div className="orion-card p-6">
            <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="font-display text-lg font-semibold text-ink">
                  Schema & Column Profile {profileQuery.data ? `— ${profileQuery.data.dataset_name}` : ''}
                </h2>
                <p className="text-xs text-ink-muted">Semantic types, missingness, uniqueness, and identifier flags</p>
              </div>
              {profileQuery.data && (
                <Badge variant="indigo">
                  Quality {profileQuery.data.quality_assessment.overall_score.toFixed(1)}% ({profileQuery.data.quality_assessment.grade})
                </Badge>
              )}
            </div>
            {profileQuery.isLoading ? (
              <div className="orion-skeleton h-40 w-full" />
            ) : profileQuery.data ? (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-line bg-surface-muted/60 text-ink-muted">
                    <tr>
                      <th className="px-3 py-2.5 font-medium">Column</th>
                      <th className="px-3 py-2.5 font-medium">Semantic Type</th>
                      <th className="px-3 py-2.5 font-medium">Raw Dtype</th>
                      <th className="px-3 py-2.5 font-medium">Unique</th>
                      <th className="px-3 py-2.5 font-medium">Missing</th>
                      <th className="px-3 py-2.5 font-medium">Flags</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-line">
                    {profileQuery.data.columns.map((col) => (
                      <tr key={col.id} className="hover:bg-surface-muted/30">
                        <td className="px-3 py-2 font-mono font-medium text-ink">{col.column_name}</td>
                        <td className="px-3 py-2">
                          <Badge
                            variant={
                              col.semantic_type === 'numerical'
                                ? 'indigo'
                                : col.semantic_type === 'datetime'
                                ? 'emerald'
                                : col.semantic_type === 'boolean'
                                ? 'amber'
                                : 'lavender'
                            }
                          >
                            {col.semantic_type}
                          </Badge>
                        </td>
                        <td className="px-3 py-2 font-mono text-ink-muted">{col.raw_dtype}</td>
                        <td className="px-3 py-2 font-mono">{col.unique_count.toLocaleString()}</td>
                        <td className="px-3 py-2 font-mono">
                          {col.missing_count} ({col.missing_percentage.toFixed(1)}%)
                        </td>
                        <td className="px-3 py-2">
                          {col.is_identifier && <Badge variant="amber">ID</Badge>}
                          {col.invalid_count > 0 && (
                            <Badge variant="rose" className="ml-1">
                              {col.invalid_count} invalid
                            </Badge>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : null}
          </div>

          {/* Interactive Paginated Data Preview */}
          <div className="orion-card p-6">
            <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <h2 className="font-display text-lg font-semibold text-ink">Data Preview</h2>
                <p className="text-xs text-ink-muted">
                  {previewQuery.data
                    ? `Showing page ${previewQuery.data.page} of ${previewQuery.data.total_pages} (${previewQuery.data.filtered_rows.toLocaleString()} matching rows)`
                    : 'Paginated inspection directly from backend'}
                </p>
              </div>
              <input
                type="search"
                value={previewSearch}
                onChange={(e) => {
                  setPreviewSearch(e.target.value);
                  setPreviewPage(1);
                }}
                placeholder="Search rows…"
                className="orion-input sm:w-56 py-1.5 text-xs"
              />
            </div>

            {previewQuery.isLoading ? (
              <div className="orion-skeleton h-64 w-full" />
            ) : previewQuery.data && previewQuery.data.rows.length > 0 ? (
              <>
                <div className="overflow-x-auto rounded-xl border border-line">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-surface-muted/70 text-ink-secondary">
                      <tr>
                        {previewQuery.data.columns.map((col) => (
                          <th
                            key={col}
                            onClick={() =>
                              setPreviewSort((prev) =>
                                prev?.column === col
                                  ? { column: col, order: prev.order === 'asc' ? 'desc' : 'asc' }
                                  : { column: col, order: 'asc' }
                              )
                            }
                            className="cursor-pointer whitespace-nowrap border-b border-line px-3 py-2.5 font-mono font-medium hover:text-indigo-cosmic"
                          >
                            {col}
                            {previewSort?.column === col ? (previewSort.order === 'asc' ? ' ↑' : ' ↓') : ''}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-line">
                      {previewQuery.data.rows.map((row, idx) => (
                        <tr key={idx} className="hover:bg-surface-muted/30">
                          {previewQuery.data!.columns.map((col) => (
                            <td key={col} className="whitespace-nowrap px-3 py-2 font-mono text-[11px] text-ink-secondary">
                              {safeCellDisplay(row[col])}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>

                <div className="mt-4 flex items-center justify-between text-xs text-ink-muted">
                  <span>
                    Page {previewQuery.data.page} of {previewQuery.data.total_pages}
                  </span>
                  <div className="flex items-center gap-2">
                    <button
                      type="button"
                      disabled={previewPage <= 1}
                      onClick={() => setPreviewPage((p) => Math.max(1, p - 1))}
                      className="orion-btn-secondary py-1.5 px-2.5 text-xs"
                    >
                      <ChevronLeft className="h-3.5 w-3.5" /> Prev
                    </button>
                    <button
                      type="button"
                      disabled={previewPage >= previewQuery.data.total_pages}
                      onClick={() => setPreviewPage((p) => p + 1)}
                      className="orion-btn-secondary py-1.5 px-2.5 text-xs"
                    >
                      Next <ChevronRight className="h-3.5 w-3.5" />
                    </button>
                  </div>
                </div>
              </>
            ) : (
              <p className="text-sm text-ink-muted">No rows match the current filter.</p>
            )}
          </div>
        </div>
      )}

      <ConfirmDialog
        open={deleteTarget !== null}
        title="Delete dataset?"
        description={`This permanently removes "${deleteTarget?.name}" along with all cleaned versions and associated artifacts. This action cannot be undone.`}
        confirmLabel="Delete Dataset"
        destructive
        loading={deleteMutation.isPending}
        onConfirm={() => deleteTarget && deleteMutation.mutate(deleteTarget.id)}
        onCancel={() => setDeleteTarget(null)}
      />
    </PageTransition>
  );
};
