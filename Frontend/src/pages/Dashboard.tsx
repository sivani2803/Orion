import React from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  AlertTriangle,
  ArrowRight,
  BookOpenText,
  CheckCircle2,
  Database,
  FileText,
  Layers,
  Sparkles,
  TrendingUp,
  Upload,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { PageTransition, CountUpNumber } from '@/components/animations/MotionPrimitives';
import { Badge, DashboardSkeleton, EmptyState, ErrorBanner, PageHeader } from '@/components/ui/Primitives';
import { useActiveDataset } from '@/hooks/useDatasets';
import { datasetService } from '@/services/datasetService';
import { analyticsService } from '@/services/analyticsService';
import { historyService } from '@/services/intelligenceService';
import { extractApiError } from '@/services/apiClient';
import { formatCompactNumber, formatRelativeTime, qualityGradeColor } from '@/utils/format';
import datasetSurfaces from '@/assets/images/dataset-surfaces.jpg';

const CHART_COLORS = ['#4338CA', '#6366F1', '#A78BFA', '#10B981', '#0EA5E9', '#F59E0B'];

export const Dashboard: React.FC = () => {
  const { datasets, activeDatasetId, activeVersionId, activeDataset, listQuery } = useActiveDataset();

  const historyQuery = useQuery({
    queryKey: ['history', 'overview'],
    queryFn: () => historyService.get({ limit: 15 }),
    staleTime: 15000,
  });

  const profileQuery = useQuery({
    queryKey: ['dataset-profile', activeDatasetId, activeVersionId],
    queryFn: () => datasetService.getProfile(activeDatasetId!, activeVersionId),
    enabled: activeDatasetId !== null,
    staleTime: 20000,
  });

  const summaryQuery = useQuery({
    queryKey: ['analytics-summary', activeDatasetId, activeVersionId],
    queryFn: () => analyticsService.summary(activeDatasetId!, activeVersionId),
    enabled: activeDatasetId !== null,
    staleTime: 30000,
  });

  if (listQuery.isLoading) {
    return (
      <PageTransition>
        <PageHeader title="Analytical Overview" subtitle="Connecting your workspace telemetry…" />
        <DashboardSkeleton />
      </PageTransition>
    );
  }

  if (listQuery.isError) {
    return (
      <PageTransition>
        <PageHeader title="Analytical Overview" />
        <ErrorBanner message={extractApiError(listQuery.error)} onRetry={() => listQuery.refetch()} />
      </PageTransition>
    );
  }

  if (datasets.length === 0) {
    return (
      <PageTransition>
        <PageHeader
          title="Welcome to ORION"
          subtitle="Upload your first dataset or load one of the built-in synthetic datasets to unlock automated profiling, AI analysis, and editorial storytelling."
        />
        <EmptyState
          imageSrc={datasetSurfaces}
          title="Your analytical constellation is ready"
          description="No datasets have been uploaded yet. Head to Dataset Studio to upload a CSV, XLSX, JSON, or TSV file — or start with a sample dataset in one click."
          action={
            <Link to="/app/datasets" className="orion-btn-primary">
              <Upload className="h-4 w-4" />
              Open Dataset Studio
            </Link>
          }
        />
      </PageTransition>
    );
  }

  const profile = profileQuery.data;
  const summary = summaryQuery.data;
  const history = historyQuery.data;

  const missingTotal =
    profile?.missing_summary?.total_missing_cells ??
    profile?.missing_summary?.total_missing ??
    0;
  const duplicatesTotal =
    profile?.duplicate_records?.duplicate_count ??
    profile?.duplicate_records?.count ??
    0;
  const qualityScore = profile?.quality_assessment?.overall_score ?? activeDataset?.quality_score ?? 0;

  const totalRowsAll = datasets.reduce((acc, d) => acc + (d.row_count || 0), 0);
  const insightsCount = history?.counts?.insights ?? summary?.most_meaningful_discoveries?.length ?? 0;
  const reportsCount = history?.counts?.reports ?? 0;

  const qualityBreakdown = profile?.quality_assessment
    ? [
        { name: 'Completeness', value: Math.round(profile.quality_assessment.completeness_score) },
        { name: 'Uniqueness', value: Math.round(profile.quality_assessment.uniqueness_score) },
        { name: 'Consistency', value: Math.round(profile.quality_assessment.consistency_score) },
        { name: 'Validity', value: Math.round(profile.quality_assessment.validity_score) },
      ]
    : [];

  const columnTypeData = profile?.column_type_summary
    ? Object.entries(profile.column_type_summary)
        .filter(([, cols]) => Array.isArray(cols) && cols.length > 0)
        .map(([name, cols]) => ({
          name: name.charAt(0).toUpperCase() + name.slice(1),
          value: cols.length,
        }))
    : [];

  return (
    <PageTransition className="space-y-6">
      <PageHeader
        title="Analytical Command Center"
        subtitle={
          activeDataset
            ? `Active dataset: ${activeDataset.name} (v${profile?.version_number ?? activeDataset.current_version_number})`
            : 'Workspace metrics derived from live FastAPI analytics'
        }
        badge={profile?.quality_assessment?.grade ? `Grade ${profile.quality_assessment.grade}` : undefined}
        actions={
          <>
            <Link to="/app/copilot" className="orion-btn-secondary">
              <Sparkles className="h-4 w-4 text-indigo-cosmic dark:text-indigo-400" />
              Ask Copilot
            </Link>
            <Link to="/app/storytelling" className="orion-btn-primary">
              <BookOpenText className="h-4 w-4" />
              Generate Story
            </Link>
          </>
        }
      />

      {/* Primary KPI Row */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="orion-card p-5">
          <div className="flex items-center justify-between text-xs font-medium text-ink-muted">
            <span>Uploaded Datasets</span>
            <Database className="h-4 w-4 text-indigo-cosmic dark:text-indigo-400" />
          </div>
          <p className="mt-2 font-display text-3xl font-bold text-ink">
            <CountUpNumber value={datasets.length} />
          </p>
          <p className="mt-1 text-xs text-ink-secondary">
            {formatCompactNumber(totalRowsAll)} total records stored
          </p>
        </div>

        <div className="orion-card p-5">
          <div className="flex items-center justify-between text-xs font-medium text-ink-muted">
            <span>Active Records & Vars</span>
            <Layers className="h-4 w-4 text-indigo-electric" />
          </div>
          <p className="mt-2 font-display text-3xl font-bold text-ink">
            <CountUpNumber value={profile?.dimensions?.rows ?? activeDataset?.row_count ?? 0} />
          </p>
          <p className="mt-1 text-xs text-ink-secondary">
            {profile?.dimensions?.columns ?? activeDataset?.column_count ?? 0} variables detected
          </p>
        </div>

        <div className="orion-card p-5">
          <div className="flex items-center justify-between text-xs font-medium text-ink-muted">
            <span>Dataset Completeness</span>
            <CheckCircle2 className="h-4 w-4 text-emerald-orion" />
          </div>
          <div className="mt-2 flex items-baseline gap-2.5">
            <p className="font-display text-3xl font-bold text-ink">
              <CountUpNumber value={qualityScore} decimals={1} suffix="%" />
            </p>
            <span className={`rounded-full border px-2 py-0.5 text-[11px] font-semibold ${qualityGradeColor(qualityScore)}`}>
              {profile?.quality_assessment?.grade ?? '—'}
            </span>
          </div>
          <p className="mt-1 text-xs text-ink-secondary">
            {missingTotal} missing • {duplicatesTotal} duplicates
          </p>
        </div>

        <div className="orion-card p-5">
          <div className="flex items-center justify-between text-xs font-medium text-ink-muted">
            <span>Discoveries & Reports</span>
            <FileText className="h-4 w-4 text-lavender" />
          </div>
          <p className="mt-2 font-display text-3xl font-bold text-ink">
            <CountUpNumber value={insightsCount} />
          </p>
          <p className="mt-1 text-xs text-ink-secondary">
            {reportsCount} saved PDF report{reportsCount === 1 ? '' : 's'}
          </p>
        </div>
      </div>

      {/* Main Analytics Grid */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Data Quality Breakdown Chart */}
        <div className="orion-card p-6 lg:col-span-7">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="font-display text-lg font-semibold text-ink">Data Quality Dimensions</h2>
              <p className="text-xs text-ink-muted">
                Live scores calculated by the ORION backend profiling engine
              </p>
            </div>
            <Link to="/app/cleaning" className="text-xs font-medium text-indigo-cosmic hover:underline dark:text-indigo-400">
              Clean data →
            </Link>
          </div>
          {profileQuery.isLoading ? (
            <div className="orion-skeleton h-64 w-full" />
          ) : qualityBreakdown.length > 0 ? (
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={qualityBreakdown} margin={{ top: 10, right: 12, left: -14, bottom: 4 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="rgba(148,163,184,0.2)" vertical={false} />
                  <XAxis dataKey="name" tick={{ fontSize: 12, fill: '#64748B' }} axisLine={false} tickLine={false} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11, fill: '#64748B' }} axisLine={false} tickLine={false} />
                  <Tooltip
                    formatter={(val: number) => [`${val}%`, 'Score']}
                    contentStyle={{
                      borderRadius: '12px',
                      border: '1px solid rgba(99,102,241,0.2)',
                      fontSize: '12px',
                    }}
                  />
                  <Bar dataKey="value" radius={[8, 8, 0, 0]} maxBarSize={54}>
                    {qualityBreakdown.map((entry, idx) => (
                      <Cell key={entry.name} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : (
            <div className="flex h-64 items-center justify-center text-sm text-ink-muted">
              Quality profile unavailable for this dataset.
            </div>
          )}
          {profile?.quality_assessment?.explanation && (
            <p className="mt-3 rounded-xl bg-surface-muted/60 px-3.5 py-2.5 text-xs leading-relaxed text-ink-secondary">
              {profile.quality_assessment.explanation}
            </p>
          )}
        </div>

        {/* Column Type Distribution */}
        <div className="orion-card p-6 lg:col-span-5">
          <div className="mb-4">
            <h2 className="font-display text-lg font-semibold text-ink">Variable Composition</h2>
            <p className="text-xs text-ink-muted">Semantic data types inferred across active schema</p>
          </div>
          {profileQuery.isLoading ? (
            <div className="orion-skeleton h-56 w-full" />
          ) : columnTypeData.length > 0 ? (
            <div className="flex flex-col items-center">
              <div className="h-52 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={columnTypeData}
                      dataKey="value"
                      nameKey="name"
                      innerRadius={54}
                      outerRadius={82}
                      paddingAngle={4}
                    >
                      {columnTypeData.map((entry, idx) => (
                        <Cell key={entry.name} fill={CHART_COLORS[idx % CHART_COLORS.length]} />
                      ))}
                    </Pie>
                    <Tooltip
                      contentStyle={{
                        borderRadius: '12px',
                        border: '1px solid rgba(99,102,241,0.2)',
                        fontSize: '12px',
                      }}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              <div className="mt-2 flex flex-wrap justify-center gap-3">
                {columnTypeData.map((item, idx) => (
                  <div key={item.name} className="flex items-center gap-1.5 text-xs text-ink-secondary">
                    <span
                      className="h-2.5 w-2.5 rounded-full"
                      style={{ backgroundColor: CHART_COLORS[idx % CHART_COLORS.length] }}
                    />
                    <span>{item.name}</span>
                    <span className="font-mono font-semibold text-ink">{item.value}</span>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="flex h-56 items-center justify-center text-sm text-ink-muted">
              No column type metadata available.
            </div>
          )}
        </div>
      </div>

      {/* Bottom Row: Discoveries + Recent Activity */}
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Executive Summary & Important Discoveries */}
        <div className="orion-card p-6 lg:col-span-7">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="font-display text-lg font-semibold text-ink">Executive Discoveries</h2>
              <p className="text-xs text-ink-muted">Key statistical findings from automated analysis</p>
            </div>
            <Link to="/app/analytics" className="text-xs font-medium text-indigo-cosmic hover:underline dark:text-indigo-400">
              Open Analytics Lab →
            </Link>
          </div>

          {summaryQuery.isLoading ? (
            <div className="space-y-3">
              <div className="orion-skeleton h-14 w-full" />
              <div className="orion-skeleton h-14 w-full" />
              <div className="orion-skeleton h-14 w-full" />
            </div>
          ) : summary ? (
            <div className="space-y-3">
              {(summary.most_meaningful_discoveries || []).slice(0, 4).map((disc, i) => (
                <div
                  key={i}
                  className="flex items-start gap-3 rounded-xl border border-line/80 bg-surface-muted/35 p-3.5"
                >
                  <span className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-indigo-50 text-indigo-cosmic dark:bg-indigo-950/60 dark:text-indigo-300">
                    <TrendingUp className="h-3.5 w-3.5" />
                  </span>
                  <div className="min-w-0">
                    <p className="text-sm font-semibold text-ink">
                      {String(disc.title || disc.insight_type || `Finding ${i + 1}`)}
                    </p>
                    <p className="mt-0.5 text-xs leading-relaxed text-ink-secondary">
                      {String(disc.description || disc.summary || '')}
                    </p>
                  </div>
                </div>
              ))}
              {summary.important_statistical_observations?.slice(0, 2).map((obs, idx) => (
                <div key={`obs-${idx}`} className="flex items-start gap-2.5 text-xs text-ink-secondary px-1">
                  <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-500" />
                  <span>{obs}</span>
                </div>
              ))}
              <div className="pt-2">
                <Link
                  to="/app/storytelling"
                  className="inline-flex items-center gap-1.5 text-xs font-medium text-indigo-cosmic hover:underline dark:text-indigo-400"
                >
                  Transform into full editorial narrative
                  <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
            </div>
          ) : (
            <p className="text-sm text-ink-muted">Unable to generate executive summary for this dataset.</p>
          )}
        </div>

        {/* Recent Activity Timeline */}
        <div className="orion-card p-6 lg:col-span-5">
          <div className="mb-4 flex items-center justify-between">
            <div>
              <h2 className="font-display text-lg font-semibold text-ink">Recent Activity</h2>
              <p className="text-xs text-ink-muted">Persistent events across your workspace</p>
            </div>
            <Link to="/app/history" className="text-xs font-medium text-indigo-cosmic hover:underline dark:text-indigo-400">
              View all →
            </Link>
          </div>
          {historyQuery.isLoading ? (
            <div className="space-y-3">
              <div className="orion-skeleton h-10 w-full" />
              <div className="orion-skeleton h-10 w-full" />
              <div className="orion-skeleton h-10 w-full" />
            </div>
          ) : (history?.timeline?.length ?? 0) > 0 ? (
            <div className="space-y-2.5">
              {history!.timeline.slice(0, 6).map((item) => (
                <div
                  key={`${item.item_type}-${item.item_id}`}
                  className="flex items-start justify-between gap-3 rounded-xl border border-line/60 px-3 py-2.5"
                >
                  <div className="min-w-0">
                    <p className="truncate text-xs font-medium text-ink">{item.title}</p>
                    <div className="mt-1 flex items-center gap-2">
                      <Badge variant="default" className="px-1.5 py-0 text-[10px]">
                        {item.item_type.replace('_', ' ').replace('analysis:', '')}
                      </Badge>
                    </div>
                  </div>
                  <span className="shrink-0 text-[11px] text-ink-muted">
                    {formatRelativeTime(item.created_at)}
                  </span>
                </div>
              ))}
            </div>
          ) : (
            <p className="text-sm text-ink-muted">No recent events recorded yet.</p>
          )}
        </div>
      </div>
    </PageTransition>
  );
};
