import React, { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { motion } from 'framer-motion';
import { Download, FileText, Headphones, Loader2, Play, Search, Trash2 } from 'lucide-react';
import { toast } from 'sonner';
import { PageTransition } from '@/components/animations/MotionPrimitives';
import { Badge, EmptyState, ErrorBanner, PageHeader } from '@/components/ui/Primitives';
import { ReadAloudButton } from '@/components/voice/ReadAloudButton';
import { useActiveDataset } from '@/hooks/useDatasets';
import { reportService } from '@/services/intelligenceService';
import { voiceService, type AudioBriefingItem } from '@/services/voiceService';
import { useAudioStore } from '@/stores/audioStore';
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
  const [libraryTab, setLibraryTab] = useState<'pdf' | 'audio'>('pdf');
  const [search, setSearch] = useState('');
  const [sortBy, setSortBy] = useState<'newest' | 'title' | 'size'>('newest');
  const [downloadingId, setDownloadingId] = useState<number | null>(null);

  const reportsQuery = useQuery({
    queryKey: ['reports', scope, activeDatasetId],
    queryFn: () => reportService.list(scope === 'active' ? activeDatasetId : null),
  });

  const audioHistoryQuery = useQuery({
    queryKey: ['voice-history', scope, activeDatasetId],
    queryFn: () => voiceService.history(scope === 'active' ? activeDatasetId : null),
  });

  const deleteAudioMutation = useMutation({
    mutationFn: (id: number) => voiceService.deleteBriefing(id),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['voice-history'] });
      toast.success('Audio briefing deleted.');
    },
    onError: (err) => toast.error(extractApiError(err, 'Could not delete audio briefing.')),
  });

  const replayAudioBriefing = async (item: AudioBriefingItem) => {
    try {
      const blobUrl = await voiceService.fetchAudioBlobUrl(item.audio_url);
      useAudioStore.getState().startSession({
        title: item.title,
        datasetId: item.dataset_id,
        datasetName: item.dataset_id ? datasetName(item.dataset_id) : '',
        text: item.title,
        mode: 'backend',
        audioBlobUrl: blobUrl,
        downloadUrl: item.download_url,
      });
      useAudioStore.getState().setExpanded(true);
    } catch (err) {
      toast.error(extractApiError(err, 'Could not load audio briefing.'));
    }
  };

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

  const filteredReports = useMemo(() => {
    const q = search.trim().toLowerCase();
    return (reportsQuery.data ?? [])
      .filter((r) => !q || r.title.toLowerCase().includes(q) || r.narrative_style.toLowerCase().includes(q))
      .sort((a, b) => {
        if (sortBy === 'title') return a.title.localeCompare(b.title);
        if (sortBy === 'size') return b.file_size_bytes - a.file_size_bytes;
        return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
      });
  }, [reportsQuery.data, search, sortBy]);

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
              <ReadAloudButton
                title={`${activeDataset?.name ?? 'Dataset'} — Report Conclusion`}
                datasetId={activeDatasetId}
                versionId={activeVersionId}
                datasetName={activeDataset?.name}
                sourceKey="reports-conclusion"
                variant="summary"
                enableBriefingMenu
                className="w-full"
              />
            </>
          )}
        </div>

        <div className="space-y-4 lg:col-span-8">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div className="inline-flex rounded-xl border border-line bg-surface p-1">
              <button
                type="button"
                onClick={() => setLibraryTab('pdf')}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1 text-xs font-medium ${libraryTab === 'pdf' ? 'bg-indigo-50 text-indigo-cosmic dark:bg-indigo-950/60 dark:text-indigo-200' : 'text-ink-secondary'}`}
              >
                <FileText className="h-3.5 w-3.5" />
                PDF Reports ({filteredReports.length})
              </button>
              <button
                type="button"
                onClick={() => setLibraryTab('audio')}
                className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1 text-xs font-medium ${libraryTab === 'audio' ? 'bg-indigo-50 text-indigo-cosmic dark:bg-indigo-950/60 dark:text-indigo-200' : 'text-ink-secondary'}`}
              >
                <Headphones className="h-3.5 w-3.5" />
                Audio Briefings ({audioHistoryQuery.data?.length ?? 0})
              </button>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <div className="relative">
                <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-ink-muted" />
                <input
                  type="search"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search reports…"
                  className="orion-input w-40 py-1.5 pl-8 text-xs"
                />
              </div>
              <select
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value as typeof sortBy)}
                aria-label="Sort reports"
                className="h-8 rounded-xl border border-line bg-surface px-2.5 text-xs text-ink"
              >
                <option value="newest">Newest</option>
                <option value="title">Title</option>
                <option value="size">Size</option>
              </select>
              <div className="inline-flex rounded-xl border border-line bg-surface p-1">
                <button
                  type="button"
                  onClick={() => setScope('active')}
                  className={`rounded-lg px-3 py-1 text-xs font-medium ${scope === 'active' ? 'bg-indigo-50 text-indigo-cosmic dark:bg-indigo-950/60 dark:text-indigo-200' : 'text-ink-secondary'}`}
                >
                  Active dataset
                </button>
                <button
                  type="button"
                  onClick={() => setScope('all')}
                  className={`rounded-lg px-3 py-1 text-xs font-medium ${scope === 'all' ? 'bg-indigo-50 text-indigo-cosmic dark:bg-indigo-950/60 dark:text-indigo-200' : 'text-ink-secondary'}`}
                >
                  All reports
                </button>
              </div>
            </div>
          </div>

          {libraryTab === 'pdf' ? (
            <>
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

              {!reportsQuery.isLoading && filteredReports.length === 0 && (
                <EmptyState
                  illustration="reports"
                  title="No reports yet"
                  description="Generated PDFs appear here with their narrative style, size, and a direct download."
                />
              )}

              <ul className="space-y-3">
                {filteredReports.map((report, idx) => (
                  <motion.li
                    key={report.id}
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ duration: 0.22, delay: idx * 0.03 }}
                    className="orion-card orion-card-hover flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between"
                  >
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
                  </motion.li>
                ))}
              </ul>
            </>
          ) : (
            <div className="space-y-3">
              {audioHistoryQuery.isLoading ? (
                <div className="orion-card space-y-3 p-6">
                  <div className="orion-skeleton h-16 w-full" />
                  <div className="orion-skeleton h-16 w-full" />
                </div>
              ) : (audioHistoryQuery.data?.length ?? 0) === 0 ? (
                <EmptyState
                  illustration="reports"
                  title="No saved audio briefings yet"
                  description="When a backend neural voice provider (Azure Speech or ElevenLabs) is configured, generated MP3 briefings appear here for replay and download."
                />
              ) : (
                <ul className="space-y-3">
                  {audioHistoryQuery.data!.map((item) => (
                    <li
                      key={item.id}
                      className="orion-card orion-card-hover flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between"
                    >
                      <div className="min-w-0">
                        <p className="truncate font-medium text-ink">{item.title}</p>
                        <p className="mt-1 text-xs text-ink-muted">
                          {item.voice_name} · {item.language} · {Math.round(item.duration_seconds)}s · {formatBytes(item.file_size_bytes)} · {formatDateTime(item.created_at)}
                        </p>
                      </div>
                      <div className="flex items-center gap-2">
                        <button
                          type="button"
                          onClick={() => replayAudioBriefing(item)}
                          className="orion-btn-secondary py-1.5 px-3 text-xs"
                        >
                          <Play className="h-3.5 w-3.5" /> Play
                        </button>
                        <button
                          type="button"
                          onClick={() => voiceService.downloadBriefing(item)}
                          className="orion-btn-secondary py-1.5 px-3 text-xs"
                        >
                          <Download className="h-3.5 w-3.5" /> MP3
                        </button>
                        <button
                          type="button"
                          onClick={() => deleteAudioMutation.mutate(item.id)}
                          aria-label="Delete audio briefing"
                          className="rounded-lg p-1.5 text-ink-muted hover:text-rose-600"
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </div>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </div>
      </div>
    </PageTransition>
  );
};
