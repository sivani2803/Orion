import React, { useEffect, useRef, useState } from 'react';
import { Link } from 'react-router-dom';
import { AnimatePresence, motion } from 'framer-motion';
import gsap from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';
import Lenis from 'lenis';
import {
  ArrowRight,
  BarChart3,
  BookOpenText,
  CheckCircle2,
  Database,
  FileText,
  Layers,
  Moon,
  ShieldCheck,
  Sparkles,
  Sun,
  TrendingUp,
  Upload,
  Wand2,
} from 'lucide-react';
import { OrionLogo } from '@/components/ui/OrionLogo';
import {
  AnimatedHeadline,
  MagneticButton,
  StaggerReveal,
  TiltCard,
} from '@/components/animations/MotionPrimitives';
import { EditorialIllustration } from '@/components/ui/EditorialIllustrations';
import { DataPrismCanvas } from '@/components/three/DataPrismCanvas';
import { useWorkspaceStore } from '@/stores/workspaceStore';
import { useAuthStore } from '@/stores/authStore';
import landingHero from '@/assets/images/landing-hero.webp';
import datasetStudioImg from '@/assets/images/dataset-studio.webp';
import dataCleaningImg from '@/assets/images/data-cleaning.webp';

gsap.registerPlugin(ScrollTrigger);

interface StoryStage {
  id: string;
  step: string;
  title: string;
  headline: string;
  description: string;
  metricLabel: string;
  metricValue: string;
  accent: string;
  icon: React.FC<{ className?: string }>;
  image?: string;
  illustration?: 'analytics' | 'copilot' | 'predictions' | 'reports';
  previewLines: string[];
}

const STORY_STAGES: StoryStage[] = [
  {
    id: 'upload',
    step: '01',
    title: 'Upload Data',
    headline: 'Drop any structured file and inspect its anatomy immediately.',
    description:
      'CSV, Excel, JSON, or TSV files receive an immutable v1 snapshot, automated semantic type inference, and a transparent 0–100 quality score.',
    metricLabel: 'Schema Detection',
    metricValue: 'Instant v1',
    accent: 'from-indigo-cosmic to-indigo-electric',
    icon: Upload,
    image: datasetStudioImg,
    previewLines: ['revenue_usd · numerical · 0% missing', 'order_date · datetime · ISO-8601', 'region · categorical · 5 unique'],
  },
  {
    id: 'clean',
    step: '02',
    title: 'Clean Data',
    headline: 'Transform messy spreadsheets into versioned analytical clarity.',
    description:
      'Preview deduplication, outlier treatment, imputation, and date normalization side-by-side before committing a clean v2 snapshot.',
    metricLabel: 'Cleaning Operations',
    metricValue: '16 Pipelines',
    accent: 'from-teal-muted to-emerald-orion',
    icon: Wand2,
    image: dataCleaningImg,
    previewLines: ['Removed 142 duplicate rows', 'Imputed median on unit_price', 'Quality score: 74% → 98.4%'],
  },
  {
    id: 'discover',
    step: '03',
    title: 'Discover Insights',
    headline: 'Surface statistically verified patterns, correlations, and anomalies.',
    description:
      'Automated Pearson & Spearman matrices, IQR and Isolation Forest consensus anomalies, and seasonality decomposition reveal what matters.',
    metricLabel: 'Chart Engine',
    metricValue: '12 Plotly Types',
    accent: 'from-indigo-electric to-lavender',
    icon: Database,
    illustration: 'analytics',
    previewLines: ['Strong correlation: ad_spend ↔ conversions (r = 0.84)', '3 consensus anomaly clusters flagged', 'Q4 seasonal uplift +28.4%'],
  },
  {
    id: 'ask',
    step: '04',
    title: 'Ask AI',
    headline: 'Converse with your data through grounded, auditable computation.',
    description:
      'Ask questions in plain language. ORION plans a validated Pydantic execution step, computes exact Pandas results, and renders interactive charts.',
    metricLabel: 'Execution Safety',
    metricValue: 'Zero Hallucination',
    accent: 'from-indigo-cosmic to-teal-muted',
    icon: Sparkles,
    illustration: 'copilot',
    previewLines: ['Intent: grouped_aggregation', 'Computed exact mean margin by region', 'Attached interactive bar figure'],
  },
  {
    id: 'predict',
    step: '05',
    title: 'Predict',
    headline: 'Benchmark regression, classification, and time-series forecasts.',
    description:
      'Train leakage-free scikit-learn pipelines and compare Linear Trend, Exponential Smoothing, and ARIMA with honest confidence intervals.',
    metricLabel: 'Forecast Horizon',
    metricValue: '95% Bands',
    accent: 'from-teal-muted to-indigo-electric',
    icon: TrendingUp,
    illustration: 'predictions',
    previewLines: ['Best model: Exponential Smoothing (RMSE 4.12)', '12-period horizon projected', 'Feature importance ranked'],
  },
  {
    id: 'report',
    step: '06',
    title: 'Generate Reports',
    headline: 'Publish editorial narratives and executive-ready PDF briefs.',
    description:
      'Synthesize observations, interpretations, recommendations, and limitations into a publication-grade story and exportable PDF report.',
    metricLabel: 'Narrative Voices',
    metricValue: '5 Editorial Styles',
    accent: 'from-indigo-cosmic to-lavender',
    icon: FileText,
    illustration: 'reports',
    previewLines: ['Style: Business Executive', 'Embedded 4 verified Plotly figures', 'Exported PDF brief (1.4 MB)'],
  },
];

const CAPABILITIES = [
  {
    id: 'analysis',
    title: 'Intelligent Dataset Analysis',
    eyebrow: 'Profiling & Cleaning',
    description:
      'Every upload receives an immutable v1 snapshot, transparent 0–100 quality breakdown, semantic type detection, and a previewable versioned cleaning pipeline before a single row changes.',
    metrics: ['Versioned v1 → vN', 'IQR & Isolation Forest', '16 Cleaning Ops'],
    image: datasetStudioImg,
    icon: Layers,
  },
  {
    id: 'copilot',
    title: 'Conversational AI Copilot',
    eyebrow: 'Grounded Reasoning',
    description:
      'Ask complex analytical questions naturally. ORION plans a strictly validated Pydantic query, executes verified Pandas computations, renders Plotly visuals, and explains results via Groq or deterministic fallback.',
    metrics: ['Zero Hallucinated SQL', 'Follow-up Context', 'Embedded Charts'],
    illustration: 'copilot' as const,
    icon: Sparkles,
  },
  {
    id: 'predict',
    title: 'Predictive Intelligence',
    eyebrow: 'ML & Forecasting',
    description:
      'Train leakage-free scikit-learn pipelines and chronological time-series forecasts with Linear Trend, Exponential Smoothing, and ARIMA — complete with confidence intervals and honest limitations.',
    metrics: ['Model Benchmarking', '95% Forecast Bands', 'Feature Importance'],
    illustration: 'predictions' as const,
    icon: TrendingUp,
  },
];

export const Landing: React.FC = () => {
  const { theme, toggleTheme } = useWorkspaceStore();
  const user = useAuthStore((s) => s.user);
  const [activeTab, setActiveTab] = useState<'analysis' | 'copilot' | 'predict'>('analysis');
  const [activeStage, setActiveStage] = useState(0);
  const [pointer, setPointer] = useState({ x: 0, y: 0 });
  const heroImgRef = useRef<HTMLDivElement>(null);
  const storySectionRef = useRef<HTMLDivElement>(null);
  const stageRefs = useRef<(HTMLDivElement | null)[]>([]);

  const currentCap = CAPABILITIES.find((c) => c.id === activeTab) || CAPABILITIES[0];
  const currentStage = STORY_STAGES[activeStage] || STORY_STAGES[0];

  // Lenis smooth scroll + GSAP ScrollTrigger integration
  useEffect(() => {
    const prefersReduced =
      typeof window !== 'undefined' && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (prefersReduced) return;

    const lenis = new Lenis({
      duration: 1.15,
      easing: (t) => Math.min(1, 1.001 - Math.pow(2, -10 * t)),
      smoothWheel: true,
    });

    const onTick = (time: number) => {
      lenis.raf(time * 1000);
    };
    gsap.ticker.add(onTick);
    gsap.ticker.lagSmoothing(0);
    lenis.on('scroll', ScrollTrigger.update);

    const ctx = gsap.context(() => {
      if (heroImgRef.current) {
        gsap.to(heroImgRef.current, {
          yPercent: 8,
          scale: 1.03,
          ease: 'none',
          scrollTrigger: {
            trigger: heroImgRef.current,
            start: 'top 20%',
            end: 'bottom top',
            scrub: true,
          },
        });
      }

      stageRefs.current.forEach((el, idx) => {
        if (!el) return;
        ScrollTrigger.create({
          trigger: el,
          start: 'top 55%',
          end: 'bottom 45%',
          onEnter: () => setActiveStage(idx),
          onEnterBack: () => setActiveStage(idx),
        });
      });
    });

    return () => {
      ctx.revert();
      gsap.ticker.remove(onTick);
      lenis.destroy();
    };
  }, []);

  const handleHeroPointer = (e: React.MouseEvent<HTMLElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    setPointer({
      x: ((e.clientX - rect.left) / rect.width - 0.5) * 14,
      y: ((e.clientY - rect.top) / rect.height - 0.5) * 14,
    });
  };

  return (
    <div className="relative min-h-screen overflow-x-hidden bg-surface-canvas text-ink">
      {/* Subtle Architectural Grid Backdrop */}
      <div className="pointer-events-none fixed inset-0 z-0 editorial-grid-bg opacity-65" />

      {/* Header */}
      <header className="sticky top-0 z-40 border-b border-line/70 bg-surface-canvas/85 backdrop-blur-xl">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          <Link to="/" aria-label="ORION home">
            <OrionLogo size="sm" showTagline />
          </Link>
          <nav className="hidden items-center gap-7 text-sm font-medium text-ink-secondary md:flex">
            <a href="#workflow" className="transition hover:text-indigo-cosmic">
              Workflow
            </a>
            <a href="#capabilities" className="transition hover:text-indigo-cosmic">
              Capabilities
            </a>
            <a href="#storytelling" className="transition hover:text-indigo-cosmic">
              Editorial Studio
            </a>
          </nav>
          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={toggleTheme}
              aria-label="Toggle theme"
              className="inline-flex h-9 w-9 items-center justify-center rounded-xl border border-line bg-surface/80 text-ink-secondary transition hover:text-ink active:scale-95"
            >
              {theme === 'light' ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
            </button>
            {user ? (
              <Link to="/app/dashboard" className="orion-btn-primary py-2 text-xs sm:text-sm">
                Open Workspace
                <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link
                  to="/login"
                  className="hidden px-2 text-sm font-medium text-ink-secondary hover:text-ink sm:inline-block"
                >
                  Sign in
                </Link>
                <Link to="/register" className="orion-btn-primary py-2 text-xs sm:text-sm">
                  Launch Workspace
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Cinematic Full-Width Hero Section */}
      <section
        onMouseMove={handleHeroPointer}
        className="relative z-10 overflow-hidden bg-orion-mesh pt-14 pb-24 sm:pt-20 sm:pb-32"
      >
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="grid items-center gap-12 lg:grid-cols-12">
            <div className="lg:col-span-6">
              <motion.div
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.5 }}
                className="mb-5 inline-flex items-center gap-2 rounded-full border border-indigo-200/80 bg-white/85 px-3.5 py-1.5 text-xs font-medium text-indigo-cosmic shadow-soft backdrop-blur dark:border-indigo-800/50 dark:bg-indigo-950/50 dark:text-indigo-200"
              >
                <Sparkles className="h-3.5 w-3.5 text-teal-muted" />
                Human-Centric Analytical Intelligence
              </motion.div>

              <h1 className="font-display text-4xl font-bold leading-[1.06] tracking-tight text-ink sm:text-5xl lg:text-[3.75rem]">
                <AnimatedHeadline text="Data has a story." delay={0.05} />
                <br />
                <span className="text-gradient-orion">
                  <AnimatedHeadline text="Let's discover it." delay={0.32} />
                </span>
              </h1>

              <motion.p
                initial={{ opacity: 0, y: 14 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.55, delay: 0.45 }}
                className="mt-6 max-w-xl text-base leading-relaxed text-ink-secondary sm:text-lg"
              >
                ORION empowers analysts and teams to clean complex datasets, uncover verified statistical
                patterns, ask natural-language questions, and craft publication-grade narratives.
              </motion.p>

              <motion.div
                initial={{ opacity: 0, y: 14 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.55, delay: 0.58 }}
                className="mt-8 flex flex-wrap items-center gap-4"
              >
                <MagneticButton>
                  <Link
                    to={user ? '/app/dashboard' : '/register'}
                    className="orion-btn-primary px-6 py-3.5 text-sm sm:text-base"
                  >
                    Launch Workspace
                    <ArrowRight className="h-4 w-4" />
                  </Link>
                </MagneticButton>
                <MagneticButton strength={0.18}>
                  <a href="#workflow" className="orion-btn-secondary px-6 py-3.5 text-sm sm:text-base">
                    See How It Works
                  </a>
                </MagneticButton>
              </motion.div>

              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                transition={{ duration: 0.6, delay: 0.72 }}
                className="mt-10 grid max-w-lg grid-cols-3 gap-4 border-t border-line/80 pt-6"
              >
                <div>
                  <p className="font-display text-2xl font-bold text-ink">12</p>
                  <p className="text-xs text-ink-muted">Interactive Chart Types</p>
                </div>
                <div>
                  <p className="font-display text-2xl font-bold text-ink">16</p>
                  <p className="text-xs text-ink-muted">Versioned Clean Ops</p>
                </div>
                <div>
                  <p className="font-display text-2xl font-bold text-ink">5</p>
                  <p className="text-xs text-ink-muted">Editorial Voices</p>
                </div>
              </motion.div>
            </div>

            {/* Hero Visual with Mask Reveal, Layered Parallax & Floating Analytical Previews */}
            <div className="relative lg:col-span-6">
              <motion.div
                ref={heroImgRef}
                initial={{ clipPath: 'inset(12% 0% 12% 0% round 24px)', opacity: 0, scale: 0.96 }}
                animate={{ clipPath: 'inset(0% 0% 0% 0% round 24px)', opacity: 1, scale: 1 }}
                transition={{ duration: 0.9, delay: 0.15, ease: [0.22, 1, 0.36, 1] }}
                className="relative overflow-hidden rounded-3xl border border-white/80 bg-white/75 p-2 shadow-glow backdrop-blur dark:border-indigo-500/20 dark:bg-slate-900/55"
              >
                <img
                  src={landingHero}
                  alt="Analysts collaborating over interactive ORION data dashboards in a sunlit modern workspace"
                  className="aspect-[16/10] w-full rounded-2xl object-cover"
                />

                {/* Cursor-responsive floating analytical KPI card */}
                <motion.div
                  style={{
                    transform: `translate3d(${pointer.x * 0.4}px, ${pointer.y * 0.4}px, 0)`,
                  }}
                  className="glass-panel absolute bottom-5 left-5 hidden rounded-2xl px-4 py-3 shadow-card sm:flex sm:items-center sm:gap-3"
                >
                  <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-teal-muted/15 text-teal-muted">
                    <ShieldCheck className="h-5 w-5" />
                  </span>
                  <div>
                    <p className="text-xs font-semibold text-ink">Verified Analytics Engine</p>
                    <p className="text-[11px] text-ink-muted">Zero fabricated stats • FastAPI powered</p>
                  </div>
                </motion.div>

                {/* Cursor-responsive floating trend preview */}
                <motion.div
                  style={{
                    transform: `translate3d(${-pointer.x * 0.35}px, ${-pointer.y * 0.35}px, 0)`,
                  }}
                  className="glass-panel absolute right-5 top-5 hidden rounded-2xl px-3.5 py-2.5 shadow-card sm:block"
                >
                  <p className="text-[10px] font-semibold uppercase tracking-wider text-ink-muted">
                    Live Quality Score
                  </p>
                  <div className="mt-0.5 flex items-baseline gap-2">
                    <span className="font-display text-lg font-bold text-indigo-cosmic dark:text-indigo-300">
                      98.4%
                    </span>
                    <span className="text-[11px] font-medium text-emerald-orion">+14.2% clean</span>
                  </div>
                </motion.div>
              </motion.div>
            </div>
          </div>
        </div>
      </section>

      {/* Scroll-Driven Visual Storytelling Pipeline (6 Stages) */}
      <section
        id="workflow"
        ref={storySectionRef}
        className="relative z-10 border-t border-line/70 bg-surface/80 py-20 backdrop-blur-sm sm:py-28"
      >
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <StaggerReveal className="max-w-2xl">
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-teal-muted">
              Scroll-Driven Workflow
            </p>
            <h2 className="mt-2 font-display text-3xl font-bold tracking-tight text-ink sm:text-4xl">
              From raw tables to actionable intelligence
            </h2>
            <p className="mt-3 text-sm text-ink-secondary sm:text-base">
              Follow how ORION guides every dataset through six transparent, auditable stages.
            </p>
          </StaggerReveal>

          <div className="mt-14 grid gap-10 lg:grid-cols-12 lg:items-start">
            {/* Left Scrollable Stage Narrative Steps */}
            <div className="space-y-6 lg:col-span-5">
              {STORY_STAGES.map((stage, idx) => {
                const Icon = stage.icon;
                const isActive = idx === activeStage;
                return (
                  <div
                    key={stage.id}
                    ref={(el) => {
                      stageRefs.current[idx] = el;
                    }}
                    onClick={() => setActiveStage(idx)}
                    className={`cursor-pointer rounded-2xl border p-6 transition-all duration-300 ${
                      isActive
                        ? 'border-indigo-electric/45 bg-surface shadow-glow'
                        : 'border-line/70 bg-surface-muted/35 opacity-75 hover:opacity-100'
                    }`}
                  >
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-3">
                        <span
                          className={`flex h-9 w-9 items-center justify-center rounded-xl ${
                            isActive
                              ? 'bg-indigo-cosmic text-white'
                              : 'bg-indigo-50 text-indigo-cosmic dark:bg-indigo-950/60 dark:text-indigo-300'
                          }`}
                        >
                          <Icon className="h-4 w-4" />
                        </span>
                        <span className="font-mono text-xs font-semibold text-ink-muted">
                          STAGE {stage.step}
                        </span>
                      </div>
                      <span className="text-xs font-medium text-teal-muted">{stage.title}</span>
                    </div>
                    <h3 className="mt-4 font-display text-lg font-semibold text-ink">{stage.headline}</h3>
                    <p className="mt-2 text-sm leading-relaxed text-ink-secondary">{stage.description}</p>
                  </div>
                );
              })}
            </div>

            {/* Right Sticky Visual & Live Stage Preview */}
            <div className="lg:sticky lg:top-24 lg:col-span-7">
              <div className="orion-card overflow-hidden p-5 sm:p-7 shadow-glow">
                {/* Progress Strip */}
                <div className="mb-5 flex items-center justify-between gap-3">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-semibold text-indigo-cosmic dark:text-indigo-300">
                      {currentStage.step} / 06
                    </span>
                    <span className="text-sm font-semibold text-ink">{currentStage.title}</span>
                  </div>
                  <div className="flex gap-1.5">
                    {STORY_STAGES.map((s, i) => (
                      <button
                        key={s.id}
                        type="button"
                        aria-label={`Jump to ${s.title}`}
                        onClick={() => setActiveStage(i)}
                        className={`h-1.5 rounded-full transition-all duration-300 ${
                          i === activeStage
                            ? 'w-8 bg-indigo-cosmic dark:bg-indigo-electric'
                            : 'w-2.5 bg-line hover:bg-indigo-electric/40'
                        }`}
                      />
                    ))}
                  </div>
                </div>

                <AnimatePresence mode="wait">
                  <motion.div
                    key={currentStage.id}
                    initial={{ opacity: 0, y: 10 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -10 }}
                    transition={{ duration: 0.28, ease: [0.22, 1, 0.36, 1] }}
                    className="space-y-5"
                  >
                    {currentStage.image ? (
                      <div className="overflow-hidden rounded-2xl border border-line/70">
                        <img
                          src={currentStage.image}
                          alt={currentStage.title}
                          loading="lazy"
                          className="aspect-[16/10] w-full object-cover"
                        />
                      </div>
                    ) : (
                      <EditorialIllustration
                        kind={currentStage.illustration || 'analytics'}
                        className="aspect-[16/10] w-full"
                      />
                    )}

                    <div className="grid gap-3 rounded-2xl border border-line bg-surface-muted/45 p-4 sm:grid-cols-12 sm:items-center">
                      <div className="sm:col-span-4 border-b border-line pb-3 sm:border-b-0 sm:border-r sm:pb-0 sm:pr-4">
                        <p className="text-[11px] font-semibold uppercase tracking-wider text-ink-muted">
                          {currentStage.metricLabel}
                        </p>
                        <p className="mt-1 font-display text-xl font-bold text-indigo-cosmic dark:text-indigo-300">
                          {currentStage.metricValue}
                        </p>
                      </div>
                      <div className="space-y-1.5 sm:col-span-8 sm:pl-2">
                        {currentStage.previewLines.map((line) => (
                          <div key={line} className="flex items-center gap-2 text-xs text-ink-secondary">
                            <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-teal-muted" />
                            <span className="truncate font-mono text-[11px]">{line}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  </motion.div>
                </AnimatePresence>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Interactive Capability Studio + Selective 3D Architectural Prism */}
      <section id="capabilities" className="relative z-10 py-20 sm:py-28">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="grid items-center gap-10 lg:grid-cols-12">
            <div className="lg:col-span-7">
              <StaggerReveal>
                <p className="text-xs font-semibold uppercase tracking-[0.2em] text-indigo-cosmic dark:text-indigo-400">
                  Core Intelligence Modules
                </p>
                <h2 className="mt-2 font-display text-3xl font-bold tracking-tight text-ink sm:text-4xl">
                  Built for clarity, rigor, and discovery
                </h2>
              </StaggerReveal>
            </div>
            <div className="lg:col-span-5 flex lg:justify-end">
              <div className="inline-flex flex-wrap gap-1.5 rounded-2xl border border-line bg-surface p-1.5 shadow-soft">
                {CAPABILITIES.map((cap) => {
                  const active = cap.id === activeTab;
                  return (
                    <button
                      key={cap.id}
                      type="button"
                      onClick={() => setActiveTab(cap.id as 'analysis' | 'copilot' | 'predict')}
                      className={`relative rounded-xl px-4 py-2 text-xs font-medium transition sm:text-sm ${
                        active ? 'text-white' : 'text-ink-secondary hover:text-ink'
                      }`}
                    >
                      {active && (
                        <motion.span
                          layoutId="landing-cap-pill"
                          className="absolute inset-0 rounded-xl bg-gradient-to-r from-indigo-cosmic to-teal-muted"
                          transition={{ type: 'spring', stiffness: 400, damping: 30 }}
                        />
                      )}
                      <span className="relative z-10">{cap.title.split(' ')[0]}</span>
                    </button>
                  );
                })}
              </div>
            </div>
          </div>

          <motion.div
            key={currentCap.id}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3 }}
            className="orion-card mt-8 grid overflow-hidden lg:grid-cols-12"
          >
            <div className="flex flex-col justify-center p-8 sm:p-10 lg:col-span-6">
              <span className="text-xs font-semibold uppercase tracking-widest text-teal-muted">
                {currentCap.eyebrow}
              </span>
              <h3 className="mt-2 font-display text-2xl font-bold text-ink sm:text-3xl">
                {currentCap.title}
              </h3>
              <p className="mt-4 text-sm leading-relaxed text-ink-secondary sm:text-base">
                {currentCap.description}
              </p>
              <div className="mt-6 flex flex-wrap gap-2">
                {currentCap.metrics.map((m) => (
                  <span
                    key={m}
                    className="rounded-full border border-indigo-200/70 bg-indigo-50/70 px-3 py-1 text-xs font-medium text-indigo-cosmic dark:border-indigo-800/50 dark:bg-indigo-950/50 dark:text-indigo-200"
                  >
                    {m}
                  </span>
                ))}
              </div>
              <div className="mt-8">
                <Link to={user ? '/app/dashboard' : '/register'} className="orion-btn-primary">
                  Try in Workspace
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </div>
            </div>
            <div className="flex items-center justify-center bg-surface-muted/40 p-6 lg:col-span-6 lg:p-8">
              {currentCap.image ? (
                <img
                  src={currentCap.image}
                  alt={currentCap.title}
                  loading="lazy"
                  className="max-h-[380px] w-full rounded-2xl border border-line/70 object-cover shadow-soft"
                />
              ) : (
                <EditorialIllustration
                  kind={currentCap.illustration || 'copilot'}
                  className="h-[320px] w-full"
                />
              )}
            </div>
          </motion.div>
        </div>
      </section>

      {/* Asymmetric Editorial Storytelling & 3D Depth Showcase */}
      <section id="storytelling" className="relative z-10 border-t border-line/70 bg-surface/65 py-20 backdrop-blur-sm">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="grid items-center gap-8 lg:grid-cols-12">
            <div className="lg:col-span-5">
              <div className="orion-card relative h-[320px] overflow-hidden bg-gradient-to-br from-indigo-50/70 via-white to-teal-50/60 dark:from-slate-900 dark:via-indigo-950/30 dark:to-slate-900">
                <DataPrismCanvas className="h-full w-full" />
                <div className="pointer-events-none absolute bottom-4 left-4 right-4 flex items-center justify-between rounded-xl bg-surface/80 px-3.5 py-2 text-xs backdrop-blur">
                  <span className="font-medium text-ink">Interactive 3D Analytical Prism</span>
                  <span className="font-mono text-[11px] text-teal-muted">Move pointer</span>
                </div>
              </div>
            </div>

            <div className="grid gap-5 sm:grid-cols-2 lg:col-span-7">
              {[
                {
                  icon: BarChart3,
                  title: 'Automated Visualizations',
                  desc: 'Smart Plotly chart recommendations, custom aggregations, drill-downs, fullscreen inspection, and PNG exports.',
                },
                {
                  icon: BookOpenText,
                  title: 'Editorial Data Storytelling',
                  desc: 'Structured narratives separated into observations, interpretations, predictions, recommendations, and limitations.',
                },
                {
                  icon: FileText,
                  title: 'Executive PDF Reports',
                  desc: 'Generate ReportLab PDF briefs containing dataset quality profiles, statistical charts, and saved analytical history.',
                },
                {
                  icon: Wand2,
                  title: 'Versioned Data Cleaning',
                  desc: 'Inspect before-and-after metrics and sample rows before creating a new clean dataset version.',
                },
              ].map((item, idx) => {
                const Icon = item.icon;
                return (
                  <StaggerReveal key={item.title} delay={idx * 0.06}>
                    <TiltCard maxTilt={4}>
                      <div className="orion-card orion-card-hover h-full p-6">
                        <span className="inline-flex h-10 w-10 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-50 to-teal-50 text-indigo-cosmic dark:from-indigo-950/60 dark:to-teal-950/40 dark:text-indigo-300 ring-1 ring-indigo-500/15">
                          <Icon className="h-5 w-5" />
                        </span>
                        <h3 className="mt-4 font-display text-base font-semibold text-ink">{item.title}</h3>
                        <p className="mt-1.5 text-xs leading-relaxed text-ink-secondary">{item.desc}</p>
                      </div>
                    </TiltCard>
                  </StaggerReveal>
                );
              })}
            </div>
          </div>
        </div>
      </section>

      {/* Final Call to Action */}
      <section className="relative z-10 py-20 sm:py-24">
        <div className="mx-auto max-w-5xl px-4 sm:px-6 lg:px-8">
          <div
            className="relative overflow-hidden rounded-3xl px-8 py-14 text-center text-white shadow-glow sm:px-14"
            style={{
              background: 'linear-gradient(135deg, #101828 0%, #312E81 55%, #0D9488 100%)',
            }}
          >
            <div className="pointer-events-none absolute -right-24 -top-24 h-64 w-64 rounded-full bg-lavender/20 blur-3xl" />
            <div className="pointer-events-none absolute -bottom-24 -left-24 h-64 w-64 rounded-full bg-teal-soft/20 blur-3xl" />
            <h2 className="relative font-display text-3xl font-bold tracking-tight sm:text-4xl">
              Data has a story. Let&apos;s discover it.
            </h2>
            <p className="relative mx-auto mt-3 max-w-xl text-sm text-indigo-100/85 sm:text-base">
              Upload your own CSV, Excel, or JSON datasets or explore five built-in synthetic datasets in minutes.
            </p>
            <div className="relative mt-8 flex flex-wrap justify-center gap-3">
              <MagneticButton>
                <Link
                  to={user ? '/app/dashboard' : '/register'}
                  className="inline-flex items-center gap-2 rounded-xl bg-white px-6 py-3 text-sm font-semibold text-midnight shadow-soft transition hover:bg-indigo-50"
                >
                  Create Free Workspace
                  <ArrowRight className="h-4 w-4" />
                </Link>
              </MagneticButton>
              <Link
                to="/login"
                className="inline-flex items-center gap-2 rounded-xl border border-white/25 bg-white/10 px-6 py-3 text-sm font-medium text-white backdrop-blur transition hover:bg-white/20"
              >
                Sign In
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="relative z-10 border-t border-line bg-surface/80 py-8">
        <div className="mx-auto flex max-w-7xl flex-col items-center justify-between gap-4 px-4 sm:flex-row sm:px-6 lg:px-8">
          <OrionLogo size="sm" />
          <p className="text-xs text-ink-muted">
            ORION — AI-Powered Data Storytelling & Analytical Intelligence Platform.
          </p>
        </div>
      </footer>
    </div>
  );
};
