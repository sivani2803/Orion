import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { motion } from 'framer-motion';
import {
  ArrowRight,
  BarChart3,
  BookOpenText,
  Database,
  FileText,
  Layers,
  Moon,
  ShieldCheck,
  Sparkles,
  Sun,
  TrendingUp,
  Upload,
} from 'lucide-react';
import { OrionLogo } from '@/components/ui/OrionLogo';
import { ConstellationCanvas } from '@/components/animations/ConstellationCanvas';
import { StaggerReveal } from '@/components/animations/MotionPrimitives';
import { useWorkspaceStore } from '@/stores/workspaceStore';
import { useAuthStore } from '@/stores/authStore';
import heroCelestial from '@/assets/images/hero-celestial.jpg';
import copilotOrb from '@/assets/images/copilot-orb.jpg';
import datasetSurfaces from '@/assets/images/dataset-surfaces.jpg';
import predictiveTrajectories from '@/assets/images/predictive-trajectories.jpg';

const WORKFLOW_STEPS = [
  { num: '01', title: 'Upload', desc: 'Drop CSV, XLSX, JSON, or TSV files with instant schema & quality scoring.', icon: Upload },
  { num: '02', title: 'Discover', desc: 'Surface statistics, correlations, seasonality, and consensus anomalies.', icon: Database },
  { num: '03', title: 'Understand', desc: 'Ask ORION Copilot questions in plain language with grounded Plotly charts.', icon: Sparkles },
  { num: '04', title: 'Predict', desc: 'Compare regression, classification, and time-series forecast models.', icon: TrendingUp },
  { num: '05', title: 'Narrate', desc: 'Synthesize editorial stories and export client-ready PDF reports.', icon: BookOpenText },
];

const CAPABILITIES = [
  {
    id: 'analysis',
    title: 'Intelligent Dataset Analysis',
    eyebrow: 'Profiling & Cleaning',
    description:
      'Every upload receives an immutable v1 snapshot, transparent 0–100 quality breakdown, semantic type detection, and a previewable versioned cleaning pipeline before a single row changes.',
    metrics: ['Versioned v1 → vN', 'IQR & Isolation Forest', '16 Cleaning Ops'],
    image: datasetSurfaces,
    icon: Layers,
  },
  {
    id: 'copilot',
    title: 'Conversational AI Copilot',
    eyebrow: 'Grounded Reasoning',
    description:
      'Ask complex analytical questions naturally. ORION plans a strictly validated Pydantic query, executes verified Pandas computations, renders Plotly visuals, and explains results via Groq or deterministic fallback.',
    metrics: ['Zero Hallucinated SQL', 'Follow-up Context', 'Embedded Charts'],
    image: copilotOrb,
    icon: Sparkles,
  },
  {
    id: 'predict',
    title: 'Predictive Intelligence',
    eyebrow: 'ML & Forecasting',
    description:
      'Train leakage-free scikit-learn pipelines and chronological time-series forecasts with Linear Trend, Exponential Smoothing, and ARIMA — complete with confidence intervals and honest limitations.',
    metrics: ['Model Benchmarking', '95% Forecast Bands', 'Feature Importance'],
    image: predictiveTrajectories,
    icon: TrendingUp,
  },
];

export const Landing: React.FC = () => {
  const { theme, toggleTheme } = useWorkspaceStore();
  const user = useAuthStore((s) => s.user);
  const [activeTab, setActiveTab] = useState<'analysis' | 'copilot' | 'predict'>('analysis');
  const currentCap = CAPABILITIES.find((c) => c.id === activeTab) || CAPABILITIES[0];

  return (
    <div className="relative min-h-screen overflow-x-hidden bg-surface-canvas text-ink">
      {/* Subtle interactive constellation background */}
      <div className="pointer-events-none fixed inset-0 z-0 opacity-75">
        <ConstellationCanvas density={58} interactive />
      </div>

      {/* Header */}
      <header className="sticky top-0 z-30 border-b border-line/70 bg-surface-canvas/80 backdrop-blur-xl">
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
              Storytelling
            </a>
          </nav>
          <div className="flex items-center gap-2.5">
            <button
              type="button"
              onClick={toggleTheme}
              aria-label="Toggle theme"
              className="inline-flex h-9 w-9 items-center justify-center rounded-xl border border-line bg-surface/80 text-ink-secondary hover:text-ink"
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
                <Link to="/login" className="hidden text-sm font-medium text-ink-secondary hover:text-ink sm:inline-block px-2">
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

      {/* Hero Section */}
      <section className="relative z-10 overflow-hidden bg-orion-mesh pt-14 pb-20 sm:pt-20 sm:pb-28">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <div className="grid items-center gap-12 lg:grid-cols-12">
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1] }}
              className="lg:col-span-6"
            >
              <div className="mb-5 inline-flex items-center gap-2 rounded-full border border-indigo-200/80 bg-white/80 px-3.5 py-1.5 text-xs font-medium text-indigo-cosmic shadow-soft backdrop-blur dark:border-indigo-800/50 dark:bg-indigo-950/50 dark:text-indigo-200">
                <Sparkles className="h-3.5 w-3.5" />
                Connecting the dots. Revealing the unseen.
              </div>

              <h1 className="font-display text-4xl font-bold leading-[1.08] tracking-tight text-ink sm:text-5xl lg:text-[3.5rem]">
                Every dataset holds a <span className="text-gradient-orion">universe of stories.</span>
              </h1>

              <p className="mt-5 max-w-xl text-base leading-relaxed text-ink-secondary sm:text-lg">
                Discover hidden patterns, ask questions, explore possibilities and transform complex data
                into meaningful narratives with ORION.
              </p>

              <div className="mt-8 flex flex-wrap items-center gap-3.5">
                <Link to={user ? '/app/dashboard' : '/register'} className="orion-btn-primary px-6 py-3 text-sm sm:text-base">
                  Launch Workspace
                  <ArrowRight className="h-4 w-4" />
                </Link>
                <a href="#workflow" className="orion-btn-secondary px-6 py-3 text-sm sm:text-base">
                  Explore ORION
                </a>
              </div>

              <div className="mt-10 grid max-w-lg grid-cols-3 gap-4 border-t border-line/80 pt-6">
                <div>
                  <p className="font-display text-xl font-bold text-ink">12</p>
                  <p className="text-xs text-ink-muted">Analytical Chart Types</p>
                </div>
                <div>
                  <p className="font-display text-xl font-bold text-ink">16</p>
                  <p className="text-xs text-ink-muted">Versioned Clean Ops</p>
                </div>
                <div>
                  <p className="font-display text-xl font-bold text-ink">5</p>
                  <p className="text-xs text-ink-muted">Narrative Voices</p>
                </div>
              </div>
            </motion.div>

            {/* Hero Artwork */}
            <motion.div
              initial={{ opacity: 0, scale: 0.96, y: 16 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              transition={{ duration: 0.75, delay: 0.12, ease: [0.22, 1, 0.36, 1] }}
              className="relative lg:col-span-6"
            >
              <div className="relative overflow-hidden rounded-3xl border border-white/80 bg-white/70 p-2 shadow-glow backdrop-blur dark:border-indigo-500/20 dark:bg-slate-900/50">
                <img
                  src={heroCelestial}
                  alt="ORION celestial constellation data network illustration"
                  className="aspect-[16/10] w-full rounded-2xl object-cover object-right"
                />
                {/* Floating refined status glass chips */}
                <motion.div
                  animate={{ y: [0, -6, 0] }}
                  transition={{ duration: 5.5, repeat: Infinity, ease: 'easeInOut' }}
                  className="glass-panel absolute bottom-5 left-5 hidden rounded-2xl px-4 py-3 shadow-soft sm:flex sm:items-center sm:gap-3"
                >
                  <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-emerald-orion/15 text-emerald-orion">
                    <ShieldCheck className="h-5 w-5" />
                  </span>
                  <div>
                    <p className="text-xs font-semibold text-ink">Verified Analytics Engine</p>
                    <p className="text-[11px] text-ink-muted">Zero fabricated statistics • FastAPI powered</p>
                  </div>
                </motion.div>
              </div>
            </motion.div>
          </div>
        </div>
      </section>

      {/* 5-Stage Constellation Workflow */}
      <section id="workflow" className="relative z-10 border-t border-line/70 bg-surface/65 py-20 backdrop-blur-sm">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <StaggerReveal className="mx-auto max-w-2xl text-center">
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-indigo-cosmic dark:text-indigo-400">
              The Constellation Pipeline
            </p>
            <h2 className="mt-2 font-display text-3xl font-bold tracking-tight text-ink sm:text-4xl">
              From raw files to living narratives
            </h2>
            <p className="mt-3 text-sm text-ink-secondary sm:text-base">
              Five tightly integrated stages connect scattered columns into verifiable decisions.
            </p>
          </StaggerReveal>

          <div className="mt-12 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-5">
            {WORKFLOW_STEPS.map((step, idx) => {
              const Icon = step.icon;
              return (
                <StaggerReveal key={step.num} delay={idx * 0.06}>
                  <div className="orion-card orion-card-hover relative flex h-full flex-col p-5">
                    <div className="flex items-center justify-between">
                      <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-indigo-50 text-indigo-cosmic dark:bg-indigo-950/60 dark:text-indigo-300">
                        <Icon className="h-5 w-5" />
                      </span>
                      <span className="font-mono text-xs font-medium text-ink-muted">{step.num}</span>
                    </div>
                    <h3 className="mt-4 font-display text-base font-semibold text-ink">{step.title}</h3>
                    <p className="mt-1.5 text-xs leading-relaxed text-ink-secondary">{step.desc}</p>
                  </div>
                </StaggerReveal>
              );
            })}
          </div>
        </div>
      </section>

      {/* Interactive Capability Showcase */}
      <section id="capabilities" className="relative z-10 py-20 sm:py-24">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
          <StaggerReveal className="flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
            <div className="max-w-xl">
              <p className="text-xs font-semibold uppercase tracking-[0.2em] text-indigo-cosmic dark:text-indigo-400">
                Analytical Suites
              </p>
              <h2 className="mt-2 font-display text-3xl font-bold tracking-tight text-ink sm:text-4xl">
                Built for clarity, rigor, and discovery
              </h2>
            </div>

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
                        className="absolute inset-0 rounded-xl bg-gradient-to-r from-indigo-cosmic to-indigo-electric"
                        transition={{ type: 'spring', stiffness: 400, damping: 30 }}
                      />
                    )}
                    <span className="relative z-10">{cap.title.split(' ')[0]}</span>
                  </button>
                );
              })}
            </div>
          </StaggerReveal>

          <motion.div
            key={currentCap.id}
            initial={{ opacity: 0, y: 12 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.3 }}
            className="orion-card mt-8 grid overflow-hidden lg:grid-cols-12"
          >
            <div className="flex flex-col justify-center p-8 sm:p-10 lg:col-span-6">
              <span className="text-xs font-semibold uppercase tracking-widest text-indigo-cosmic dark:text-indigo-400">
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
            <div className="bg-surface-muted/40 p-6 lg:col-span-6 lg:p-8 flex items-center justify-center">
              <img
                src={currentCap.image}
                alt={currentCap.title}
                className="max-h-[380px] w-full rounded-2xl border border-line/70 object-cover shadow-soft"
              />
            </div>
          </motion.div>
        </div>
      </section>

      {/* Storytelling & Reporting Feature Strip */}
      <section id="storytelling" className="relative z-10 border-t border-line/70 bg-surface/60 py-20 backdrop-blur-sm">
        <div className="mx-auto grid max-w-7xl gap-6 px-4 sm:px-6 md:grid-cols-3 lg:px-8">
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
          ].map((item, idx) => {
            const Icon = item.icon;
            return (
              <StaggerReveal key={item.title} delay={idx * 0.08}>
                <div className="orion-card orion-card-hover h-full p-7">
                  <span className="inline-flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-indigo-50 to-violet-50 text-indigo-cosmic dark:from-indigo-950/60 dark:to-violet-950/50 dark:text-indigo-300 ring-1 ring-indigo-500/15">
                    <Icon className="h-5 w-5" />
                  </span>
                  <h3 className="mt-5 font-display text-lg font-semibold text-ink">{item.title}</h3>
                  <p className="mt-2 text-sm leading-relaxed text-ink-secondary">{item.desc}</p>
                </div>
              </StaggerReveal>
            );
          })}
        </div>
      </section>

      {/* Final Call to Action */}
      <section className="relative z-10 py-20 sm:py-24">
        <div className="mx-auto max-w-5xl px-4 sm:px-6 lg:px-8">
          <div
            className="relative overflow-hidden rounded-3xl px-8 py-14 text-center text-white shadow-glow sm:px-14"
            style={{
              background: 'linear-gradient(135deg, #101828 0%, #312E81 52%, #4338CA 100%)',
            }}
          >
            <div className="pointer-events-none absolute -right-24 -top-24 h-64 w-64 rounded-full bg-lavender/25 blur-3xl" />
            <div className="pointer-events-none absolute -bottom-24 -left-24 h-64 w-64 rounded-full bg-emerald-orion/20 blur-3xl" />
            <h2 className="relative font-display text-3xl font-bold tracking-tight sm:text-4xl">
              Connect your dots. Reveal the unseen.
            </h2>
            <p className="relative mx-auto mt-3 max-w-xl text-sm text-indigo-100/85 sm:text-base">
              Upload one of your datasets or explore five built-in synthetic datasets in minutes.
            </p>
            <div className="relative mt-8 flex flex-wrap justify-center gap-3">
              <Link
                to={user ? '/app/dashboard' : '/register'}
                className="inline-flex items-center gap-2 rounded-xl bg-white px-6 py-3 text-sm font-semibold text-midnight shadow-soft transition hover:bg-indigo-50"
              >
                Create Free Workspace
                <ArrowRight className="h-4 w-4" />
              </Link>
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
            ORION — AI-Powered Data Storytelling & Analytical Intelligence Agent.
          </p>
        </div>
      </footer>
    </div>
  );
};
