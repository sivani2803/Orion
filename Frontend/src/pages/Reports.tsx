import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Download, FileText, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { PageTransition } from '@/components/animations/MotionPrimitives';
import { Badge, EmptyState, ErrorBanner, PageHeader } from '@/components/ui/Primitives';
import { useActiveDataset } from '@/hooks/useDatasets';
import { reportService } from '@/services/intelligenceService';
import { extractApiError } from '@/services/apiClient';
import type { NarrativeStyle, ReportResponse } from '@/types/api';
import { formatBytes, formatDateTime, NARRATIVE_STYLES } from '@/utils/format';

export const Reports: React.FC = () => {
  const queryClient = useQueryClient();
  const { activeDatasetId, activeVersionId, activeDataset, datasets } = useActiveDataset();
  const [style, setStyle] = useState<NarrativeStyle>('business_executive');
  const [title, setTitle] = useState('');
  const [includeCharts, setIncludeCharts] = useState(true);
  const [scope, setScope] = useState<'active' | 'all'>('active');
  const [downloadingId, setDownloadingId] = useState<number | null>(null);

  const reportsQuery = useQuery({
    queryKey: ['reports', scope, activeDatasetId],
    queryFn: () => reportService.list(scope === 'active' ? activeDatasetId : null),
  });

  const generateMutation = useMutation({
    mutationFn: () =>
      reportService.generate(activeDatasetId!, {
        version_id: activeVersionId,
        title: title.trim() || null,
        narrative_style: style,
        include_charts: includeCharts,
      }),
    onSuccess: async (report) => {
      toast.success('Report ready — starting download.');
      queryClient.invalidateQueries({ queryKey: ['reports'] });
      queryClient.invalidateQueries({ queryKey: ['history'] });
      await downloadReport(report);
    },
    onError: (err) => toast.error(extractApiError(err, 'Report generation failed.')),
  });

  const downloadReport = async (report: ReportResponse) => {
    setDownloadingId(report.id);
    try {
      await reportService.download(report);
    } catch (err) {
      toast.error(extractApiError(err, 'Could not download the PDF.'));
    } finally {
      setDownloadingId(null);
    }
  };

  const datasetName = (datasetId: number) => datasets.find((ds) => ds.id === datasetId)?.name ?? `Dataset #${datasetId}`;

  return (
    <PageTransition className="space-y-6">
      <PageHeader
        title="Reports"
        subtitle="Generate an editorial PDF from the active dataset version, then reopen any report from this library."
      />

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        <div className="orion-card space-y-4 p-6 lg:col-span-4 h-fit">
          <h2 className="font-display text-base font-semibold text-ink">New report</h2>
          {!activeDatasetId ? (
            <p className="text-sm text-ink-secondary">
              Upload or select a dataset before generating a report.{' '}
              <Link to="/app/datasets" className="font-medium text-indigo-cosmic">
                Open Dataset Studio
              </Link>
            </p>
          ) : (
            <>
              <p className="text-xs text-ink-muted">
                Source: {activeDataset?.name}
                {activeVersionId ? ` · version #${activeVersionId}` : ''}
              </p>
              <div>
                <label className="mb-1 block text-xs font-medium text-ink-muted">Title</label>
                <input
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder={`${activeDataset?.name ?? 'ORION'} intelligence report`}
                  className="orion-input py-2 text-xs"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-ink-muted">Narrative style</label>
                <select
                  value={style}
                  onChange={(e) => setStyle(e.target.value as NarrativeStyle)}
                  className="orion-input py-2 text-xs"
                >
                  {NARRATIVE_STYLES.map((item) => (
                    <option key={item.value} value={item.value}>
                      {item.label}
                    </option>
                  ))}
                </select>
              </div>
              <label className="flex items-center gap-2 text-xs text-ink">
                <input type="checkbox" checked={includeCharts} onChange={(e) => setIncludeCharts(e.target.checked)} />
                Embed charts in the PDF
              </label>
              <button
                type="button"
                disabled={generateMutation.isPending}
                onClick={() => generateMutation.mutate()}
                className="orion-btn-primary w-full"
              >
                {generateMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileText className="h-4 w-4" />}
                Generate PDF
              </button>
            </>
          )}
        </div>

        <div className="space-y-4 lg:col-span-8">
          <div className="flex items-center justify-between gap-3">
            <h2 className="font-display text-base font-semibold text-ink">Library</h2>
            <div className="inline-flex rounded-xl border border-line bg-surface p-1">
              <button
                type="button"
                onClick={() => setScope('active')}
                className={`rounded-lg px-3 py-1.5 text-xs font-medium ${scope === 'active' ? 'bg-indigo-50 text-indigo-cosmic dark:bg-indigo-950/60 dark:text-indigo-200' : 'text-ink-secondary'}`}
              >
                Active dataset
              </button>
              <button
                type="button"
                onClick={() => setScope('all')}
                className={`rounded-lg px-3 py-1.5 text-xs font-medium ${scope === 'all' ? 'bg-indigo-50 text-indigo-cosmic dark:bg-indigo-950/60 dark:text-indigo-200' : 'text-ink-secondary'}`}
              >
                All reports
              </button>
            </div>
          </div>

          {reportsQuery.isError && (
            <ErrorBanner message={extractApiError(reportsQuery.error)} onRetry={() => reportsQuery.refetch()} />
          )}

          {reportsQuery.isLoading && (
            <div className="orion-card space-y-3 p-6">
              <div className="orion-skeleton h-5 w-1/3" />
              <div className="orion-skeleton h-16 w-full" />
              <div className="orion-skeleton h-16 w-full" />
            </div>
          )}

          {!reportsQuery.isLoading && (reportsQuery.data?.length ?? 0) === 0 && (
            <EmptyState
              icon={<FileText className="h-6 w-6" />}
              title="No reports yet"
              description="Generated PDFs appear here with their narrative style, size, and a direct download."
            />
          )}

          <ul className="space-y-3">
            {(reportsQuery.data ?? []).map((report) => (
              <li key={report.id} className="orion-card flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
                <div className="min-w-0">
                  <p className="truncate font-medium text-ink">{report.title}</p>
                  <p className="mt-1 text-xs text-ink-muted">
                    {datasetName(report.dataset_id)} · {formatDateTime(report.created_at)} · {formatBytes(report.file_size_bytes)}
                  </p>
                  <div className="mt-2 flex flex-wrap gap-1.5">
                    <Badge variant="indigo" className="capitalize">
                      {report.narrative_style.replace(/_/g, ' ')}
                    </Badge>
                    {report.sections_included_json.slice(0, 3).map((section) => (
                      <Badge key={section} variant="default">
                        {section}
                      </Badge>
                    ))}
                  </div>
                </div>
                <button
                  type="button"
                  disabled={downloadingId === report.id}
                  onClick={() => downloadReport(report)}
                  className="orion-btn-secondary shrink-0"
                >
                  {downloadingId === report.id ? <Loader2 className="h-4 w-4 animate-spin" /> : <Download className="h-4 w-4" />}
                  Download
                </button>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </PageTransition>
  );
};
