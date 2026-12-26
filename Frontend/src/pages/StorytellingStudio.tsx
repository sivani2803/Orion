import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useMutation } from '@tanstack/react-query';
import { AnimatePresence, motion } from 'framer-motion';
import { Check, ChevronDown, Copy, FileText, Loader2, RefreshCw, Sparkles } from 'lucide-react';
import { toast } from 'sonner';
import { CountUpNumber, PageTransition, StaggerReveal } from '@/components/animations/MotionPrimitives';
import { Badge, EmptyState, ErrorBanner, PageHeader } from '@/components/ui/Primitives';
import { ReadAloudButton } from '@/components/voice/ReadAloudButton';
import { SynchronizedText } from '@/components/voice/SynchronizedText';
import { useActiveDataset } from '@/hooks/useDatasets';
import { reportService, storytellingService } from '@/services/intelligenceService';
import { extractApiError } from '@/services/apiClient';
import type { DetailLevel, NarrativeStyle, StorytellingResponse } from '@/types/api';
import { DETAIL_LEVELS, NARRATIVE_STYLES } from '@/utils/format';
import landingHero from '@/assets/images/landing-hero.webp';

const EPISTEMIC_BADGE: Record<string, 'indigo' | 'teal' | 'lavender' | 'amber' | 'rose' | 'default'> = {
  observation: 'indigo',
  interpretation: 'lavender',
  prediction: 'teal',
  recommendation: 'amber',
  limitation: 'rose',
  synthesis: 'default',
};

export const StorytellingStudio: React.FC = () => {
  const { activeDatasetId, activeVersionId, activeDataset } = useActiveDataset();

  const [style, setStyle] = useState<NarrativeStyle>('business_executive');
  const [detailLevel, setDetailLevel] = useState<DetailLevel>('standard');
  const [focusTopic, setFocusTopic] = useState('');
  const [story, setStory] = useState<StorytellingResponse | null>(null);
  const [copied, setCopied] = useState(false);
  const [expandedEvidence, setExpandedEvidence] = useState(false);

  const storyMutation = useMutation({
    mutationFn: () =>
      storytellingService.generate(activeDatasetId!, {
        version_id: activeVersionId,
        narrative_style: style,
        detail_level: detailLevel,
        focus_topic: focusTopic.trim() || undefined,
      }),
    onSuccess: (res) => {
      setStory(res);
      toast.success('Analytical story synthesized.');
    },
    onError: (err) => toast.error(extractApiError(err, 'Story generation failed.')),
  });

  const exportReportMutation = useMutation({
    mutationFn: () =>
      reportService.generate(activeDatasetId!, {
        version_id: activeVersionId,
        title: story?.title || `${activeDataset?.name ?? 'ORION'} Story Report`,
        narrative_style: style,
        include_charts: true,
      }),
    onSuccess: async (report) => {
      toast.success('PDF report generated — downloading…');
      await reportService.download(report);
    },
    onError: (err) => toast.error(extractApiError(err, 'Could not export PDF report.')),
  });

  const handleCopy = async () => {
    if (!story) return;
    await navigator.clipboard.writeText(story.full_narrative || story.executive_summary);
    setCopied(true);
    toast.success('Narrative copied to clipboard.');
    setTimeout(() => setCopied(false), 1800);
  };

  if (!activeDatasetId) {
    return (
      <PageTransition>
        <PageHeader title="Storytelling Studio" />
        <EmptyState
          illustration="storytelling"
          title="Select a dataset to craft its story"
          description="ORION transforms verified statistical findings into cohesive editorial narratives tailored to your audience."
          action={<Link to="/app/datasets" className="orion-btn-primary">Select Dataset</Link>}
        />
      </PageTransition>
    );
  }

  return (
    <PageTransition className="space-y-6">
      <PageHeader
        title="Storytelling Studio"
        subtitle={`Turn verified findings from ${activeDataset?.name ?? 'dataset'} into an editorial data publication.`}
        actions={
          story && (
            <>
              <ReadAloudButton
                title={story.title}
                text={story.full_narrative || `${story.title}. ${story.executive_summary}`}
                datasetId={activeDatasetId}
                versionId={activeVersionId}
                datasetName={activeDataset?.name}
                sourceKey="storytelling-full"
                variant="story"
                enableBriefingMenu
              />
              <button type="button" onClick={handleCopy} className="orion-btn-secondary">
                {copied ? <Check className="h-4 w-4 text-emerald-orion" /> : <Copy className="h-4 w-4" />}
                {copied ? 'Copied' : 'Copy Narrative'}
              </button>
              <button
                type="button"
                disabled={exportReportMutation.isPending}
                onClick={() => exportReportMutation.mutate()}
                className="orion-btn-primary"
              >
                {exportReportMutation.isPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <FileText className="h-4 w-4" />}
                Export PDF Report
              </button>
            </>
          )
        }
      />

      {/* Story Configuration Bar */}
      <div className="orion-card p-5 space-y-4">
        <div className="grid grid-cols-1 gap-4 lg:grid-cols-12">
          <div className="lg:col-span-5">
            <label className="mb-1.5 block text-xs font-medium text-ink-muted">Narrative Audience Voice</label>
            <div className="flex flex-wrap gap-1.5">
              {NARRATIVE_STYLES.map((ns) => (
                <button
                  key={ns.value}
                  type="button"
                  onClick={() => setStyle(ns.value)}
                  className={`rounded-xl border px-3 py-1.5 text-xs font-medium transition ${
                    style === ns.value
                      ? 'border-indigo-electric bg-indigo-50 text-indigo-cosmic dark:bg-indigo-950/60 dark:text-indigo-200'
                      : 'border-line bg-surface text-ink-secondary hover:border-indigo-electric/40'
                  }`}
                >
                  {ns.label}
                </button>
              ))}
            </div>
          </div>

          <div className="lg:col-span-3">
            <label className="mb-1.5 block text-xs font-medium text-ink-muted">Depth</label>
            <div className="flex gap-1.5">
              {DETAIL_LEVELS.map((dl) => (
                <button
                  key={dl.value}
                  type="button"
                  onClick={() => setDetailLevel(dl.value)}
                  className={`flex-1 rounded-xl border px-2.5 py-1.5 text-xs font-medium transition ${
                    detailLevel === dl.value
                      ? 'border-indigo-electric bg-indigo-50 text-indigo-cosmic dark:bg-indigo-950/60 dark:text-indigo-200'
                      : 'border-line bg-surface text-ink-secondary hover:border-indigo-electric/40'
                  }`}
                >
                  {dl.label}
                </button>
              ))}
            </div>
          </div>

          <div className="lg:col-span-4 flex flex-col justify-end gap-2 sm:flex-row sm:items-end">
            <div className="flex-1">
              <label className="mb-1.5 block text-xs font-medium text-ink-muted">Focus Topic (optional)</label>
              <input
                type="text"
                value={focusTopic}
                onChange={(e) => setFocusTopic(e.target.value)}
                placeholder="e.g., Revenue drivers & outliers"
                className="orion-input py-2 text-xs"
              />
            </div>
            <button
              type="button"
              disabled={storyMutation.isPending}
              onClick={() => storyMutation.mutate()}
              className="orion-btn-primary shrink-0"
            >
              {storyMutation.isPending ? (
                <Loader2 className="h-4 w-4 animate-spin" />
              ) : story ? (
                <RefreshCw className="h-4 w-4" />
              ) : (
                <Sparkles className="h-4 w-4" />
              )}
              {story ? 'Regenerate' : 'Generate Story'}
            </button>
          </div>
        </div>
      </div>

      {storyMutation.isError && <ErrorBanner message={extractApiError(storyMutation.error)} />}

      {storyMutation.isPending && (
        <div className="orion-card p-8 space-y-4">
          <div className="orion-skeleton h-8 w-2/3" />
          <div className="orion-skeleton h-4 w-full" />
          <div className="orion-skeleton h-4 w-11/12" />
          <div className="orion-skeleton h-4 w-4/5" />
        </div>
      )}

      {story && !storyMutation.isPending && (
        <article className="mx-auto max-w-4xl space-y-8">
          {/* Editorial Cover Publication Header */}
          <motion.div
            initial={{ opacity: 0, y: 14 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.4 }}
            className="orion-card overflow-hidden"
          >
            <div className="relative h-48 sm:h-56">
              <img
                src={landingHero}
                alt="Editorial analytical workspace"
                className="h-full w-full object-cover"
              />
              <div className="absolute inset-0 bg-gradient-to-t from-midnight/90 via-midnight/45 to-midnight/15" />
              <div className="absolute bottom-5 left-6 right-6 flex flex-wrap items-center gap-2">
                <Badge variant="indigo" className="capitalize">
                  {story.narrative_style.replace(/_/g, ' ')}
                </Badge>
                <Badge variant="default" className="capitalize">{story.detail_level}</Badge>
                <Badge variant={story.used_ai_enhancement ? 'teal' : 'amber'}>
                  {story.used_ai_enhancement ? `AI Enhanced (${story.model_name})` : 'Deterministic Narrative'}
                </Badge>
              </div>
            </div>

            <div className="p-8 sm:p-10">
              <h2 className="font-display text-3xl font-bold leading-tight text-ink sm:text-4xl">
                {story.title}
              </h2>
              <SynchronizedText
                text={story.executive_summary}
                sourceKey="storytelling-exec"
                title={`${story.title} — Executive Summary`}
                datasetId={activeDatasetId}
                datasetName={activeDataset?.name}
                className="mt-4 text-base text-ink-secondary"
              />

              {/* Large Numerical Highlights Strip */}
              {activeDataset && (
                <div className="mt-7 grid grid-cols-3 gap-4 border-t border-line pt-6">
                  <div>
                    <p className="text-[11px] font-semibold uppercase tracking-wider text-ink-muted">Records Analyzed</p>
                    <p className="mt-1 font-display text-2xl font-bold text-ink">
                      <CountUpNumber value={activeDataset.row_count} />
                    </p>
                  </div>
                  <div>
                    <p className="text-[11px] font-semibold uppercase tracking-wider text-ink-muted">Variables</p>
                    <p className="mt-1 font-display text-2xl font-bold text-ink">
                      <CountUpNumber value={activeDataset.column_count} />
                    </p>
                  </div>
                  <div>
                    <p className="text-[11px] font-semibold uppercase tracking-wider text-ink-muted">Quality Score</p>
                    <p className="mt-1 font-display text-2xl font-bold text-teal-muted">
                      <CountUpNumber value={activeDataset.quality_score} decimals={1} suffix="%" />
                    </p>
                  </div>
                </div>
              )}
            </div>
          </motion.div>

          {/* Scroll-Linked Epistemic Narrative Sections */}
          <div className="space-y-5">
            {story.sections.map((sec, idx) => (
              <StaggerReveal key={idx} delay={idx * 0.04}>
                <section className="orion-card p-6 sm:p-8">
                  <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-3">
                      <span className="font-mono text-xs font-semibold text-indigo-cosmic dark:text-indigo-400">
                        0{idx + 1}
                      </span>
                      <h3 className="font-display text-xl font-semibold text-ink">{sec.heading}</h3>
                    </div>
                    <div className="flex items-center gap-2">
                      <ReadAloudButton
                        variant="compact"
                        title={sec.heading}
                        text={sec.content}
                        datasetId={activeDatasetId}
                        datasetName={activeDataset?.name}
                        sourceKey={`storytelling-sec-${idx}`}
                      />
                      <Badge variant={EPISTEMIC_BADGE[sec.epistemic_label] || 'default'} className="capitalize">
                        {sec.epistemic_label}
                      </Badge>
                    </div>
                  </div>
                  <SynchronizedText
                    text={sec.content}
                    sourceKey={`storytelling-sec-${idx}`}
                    title={sec.heading}
                    datasetId={activeDatasetId}
                    datasetName={activeDataset?.name}
                    className="whitespace-pre-line text-sm leading-7 text-ink-secondary"
                  />
                </section>
              </StaggerReveal>
            ))}
          </div>

          {/* Expandable Supporting Evidence */}
          {story.supporting_evidence.length > 0 && (
            <div className="orion-card overflow-hidden">
              <button
                type="button"
                onClick={() => setExpandedEvidence((p) => !p)}
                className="flex w-full items-center justify-between px-6 py-4 text-left"
              >
                <span className="font-display text-sm font-semibold text-ink">
                  Supporting Statistical Evidence ({story.supporting_evidence.length} items)
                </span>
                <ChevronDown
                  className={`h-4 w-4 text-ink-muted transition-transform ${expandedEvidence ? 'rotate-180' : ''}`}
                />
              </button>
              <AnimatePresence initial={false}>
                {expandedEvidence && (
                  <motion.div
                    initial={{ height: 0, opacity: 0 }}
                    animate={{ height: 'auto', opacity: 1 }}
                    exit={{ height: 0, opacity: 0 }}
                    className="overflow-hidden border-t border-line"
                  >
                    <div className="grid gap-3 p-6 sm:grid-cols-2">
                      {story.supporting_evidence.map((ev, i) => (
                        <pre
                          key={i}
                          className="overflow-x-auto rounded-xl bg-surface-muted/60 p-3 font-mono text-[11px] text-ink-secondary"
                        >
                          {JSON.stringify(ev, null, 2)}
                        </pre>
                      ))}
                    </div>
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          )}

          {/* Discoveries & Recommendations Grid */}
          <div className="grid grid-cols-1 gap-5 md:grid-cols-2">
            <div className="orion-card p-6">
              <h3 className="font-display text-base font-semibold text-ink">Key Discoveries</h3>
              <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-ink-secondary">
                {story.important_discoveries.map((d, i) => <li key={i}>{d}</li>)}
              </ul>
            </div>
            <div className="orion-card p-6">
              <h3 className="font-display text-base font-semibold text-ink">Practical Recommendations</h3>
              <ul className="mt-3 list-disc space-y-2 pl-5 text-sm text-ink-secondary">
                {story.practical_recommendations.map((r, i) => <li key={i}>{r}</li>)}
              </ul>
            </div>
          </div>

          {story.analytical_limitations.length > 0 && (
            <div className="rounded-2xl border border-amber-200 bg-amber-50/70 p-5 text-xs text-amber-900 dark:border-amber-900/50 dark:bg-amber-950/30 dark:text-amber-200">
              <h3 className="font-semibold">Analytical Limitations</h3>
              <ul className="mt-1.5 list-disc space-y-1 pl-4">
                {story.analytical_limitations.map((l, i) => <li key={i}>{l}</li>)}
              </ul>
            </div>
          )}

          {story.final_conclusion && (
            <div className="orion-card border-indigo-electric/30 bg-indigo-50/40 p-6 dark:bg-indigo-950/20">
              <h3 className="font-display text-base font-semibold text-ink">Conclusion</h3>
              <p className="mt-2 text-sm leading-relaxed text-ink-secondary">{story.final_conclusion}</p>
            </div>
          )}
        </article>
      )}
    </PageTransition>
  );
};
