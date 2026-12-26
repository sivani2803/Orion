import React, { useMemo, useState } from 'react';
import createPlotlyComponent from 'react-plotly.js/factory';
import Plotly from 'plotly.js-dist-min';
import type { Config, Data, Layout } from 'plotly.js';
import { Maximize2, Minimize2, X } from 'lucide-react';
import { useWorkspaceStore } from '@/stores/workspaceStore';
import type { PlotlyFigure } from '@/types/api';
import { cn } from '@/utils/format';

const Plot = createPlotlyComponent(Plotly);

interface OrionPlotlyChartProps {
  figure?: PlotlyFigure | Record<string, unknown> | null;
  height?: number;
  className?: string;
  title?: string;
  allowFullscreen?: boolean;
  onPointClick?: (event: unknown) => void;
}

const ORION_COLORWAY = ['#4338CA', '#6366F1', '#A78BFA', '#10B981', '#0EA5E9', '#F59E0B', '#EC4899'];

export const OrionPlotlyChart: React.FC<OrionPlotlyChartProps> = ({
  figure,
  height = 360,
  className,
  title,
  allowFullscreen = true,
  onPointClick,
}) => {
  const theme = useWorkspaceStore((s) => s.theme);
  const [expanded, setExpanded] = useState(false);

  const normalized = useMemo(() => {
    const raw = figure as PlotlyFigure | null | undefined;
    if (!raw || !Array.isArray(raw.data) || raw.data.length === 0) return null;

    const isDark = theme === 'dark';
    const textColor = isDark ? '#E2E8F0' : '#101828';
    const mutedText = isDark ? '#94A3B8' : '#475467';
    const gridColor = isDark ? 'rgba(148, 163, 184, 0.14)' : 'rgba(16, 24, 40, 0.08)';
    const bg = 'rgba(0,0,0,0)';

    const baseLayout = (raw.layout || {}) as Record<string, unknown>;
    const existingXaxis = (baseLayout.xaxis || {}) as Record<string, unknown>;
    const existingYaxis = (baseLayout.yaxis || {}) as Record<string, unknown>;

    const mergedLayout: Record<string, unknown> = {
      ...baseLayout,
      autosize: true,
      paper_bgcolor: bg,
      plot_bgcolor: bg,
      colorway: baseLayout.colorway || ORION_COLORWAY,
      font: {
        family: 'Inter, system-ui, sans-serif',
        color: textColor,
        size: 12,
        ...((baseLayout.font as Record<string, unknown>) || {}),
      },
      title: title ? { text: title, font: { family: 'Space Grotesk, Inter, sans-serif', size: 15, color: textColor } } : baseLayout.title,
      margin: {
        l: 52,
        r: 24,
        t: baseLayout.title || title ? 48 : 26,
        b: 52,
        ...((baseLayout.margin as Record<string, unknown>) || {}),
      },
      xaxis: {
        ...existingXaxis,
        gridcolor: gridColor,
        zerolinecolor: gridColor,
        tickfont: { color: mutedText, size: 11, ...((existingXaxis.tickfont as Record<string, unknown>) || {}) },
        automargin: true,
      },
      yaxis: {
        ...existingYaxis,
        gridcolor: gridColor,
        zerolinecolor: gridColor,
        tickfont: { color: mutedText, size: 11, ...((existingYaxis.tickfont as Record<string, unknown>) || {}) },
        automargin: true,
      },
      legend: {
        orientation: 'h',
        yanchor: 'bottom',
        y: -0.22,
        xanchor: 'center',
        x: 0.5,
        font: { color: mutedText, size: 11 },
        ...((baseLayout.legend as Record<string, unknown>) || {}),
      },
      hoverlabel: {
        bgcolor: isDark ? '#0F172A' : '#FFFFFF',
        bordercolor: isDark ? '#4338CA' : '#E0E7FF',
        font: { family: 'Inter, sans-serif', color: textColor, size: 12 },
      },
    };

    return {
      data: raw.data as Data[],
      layout: mergedLayout as Partial<Layout>,
    };
  }, [figure, theme, title]);

  if (!normalized) {
    return (
      <div
        className={cn(
          'flex items-center justify-center rounded-xl border border-dashed border-line bg-surface-muted/30 p-6 text-sm text-ink-muted',
          className
        )}
        style={{ height }}
      >
        No chart figure available for this configuration.
      </div>
    );
  }

  const plotConfig: Partial<Config> = {
    responsive: true,
    displaylogo: false,
    modeBarButtonsToRemove: ['lasso2d', 'select2d'],
    toImageButtonOptions: {
      format: 'png',
      filename: (title || 'orion_chart').toLowerCase().replace(/[^a-z0-9]+/g, '_'),
      scale: 2,
    },
  };

  return (
    <>
      <div className={cn('group relative w-full', className)} style={{ height }}>
        {allowFullscreen && (
          <button
            type="button"
            onClick={() => setExpanded(true)}
            aria-label="Expand chart fullscreen"
            className="absolute right-2 top-2 z-10 flex h-8 w-8 items-center justify-center rounded-lg border border-line bg-surface/90 text-ink-muted opacity-0 shadow-sm transition hover:text-indigo-cosmic group-hover:opacity-100 focus:opacity-100"
          >
            <Maximize2 className="h-3.5 w-3.5" />
          </button>
        )}
        <Plot
          data={normalized.data}
          layout={normalized.layout}
          config={plotConfig}
          useResizeHandler
          style={{ width: '100%', height: '100%' }}
          onClick={onPointClick}
        />
      </div>

      {expanded && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-midnight/60 p-4 backdrop-blur-sm sm:p-8"
          role="dialog"
          aria-modal="true"
        >
          <div className="orion-card flex h-[85vh] w-full max-w-6xl flex-col overflow-hidden p-5 shadow-glow">
            <div className="mb-3 flex items-center justify-between border-b border-line pb-3">
              <h3 className="font-display text-lg font-semibold text-ink">{title || 'Expanded Visualization'}</h3>
              <button
                type="button"
                onClick={() => setExpanded(false)}
                className="inline-flex h-9 w-9 items-center justify-center rounded-lg border border-line bg-surface text-ink-secondary hover:bg-surface-muted hover:text-ink"
                aria-label="Close fullscreen chart"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="min-h-0 flex-1">
              <Plot
                data={normalized.data}
                layout={normalized.layout}
                config={{ ...plotConfig, displayModeBar: true }}
                useResizeHandler
                style={{ width: '100%', height: '100%' }}
              />
            </div>
            <div className="mt-2 flex justify-end">
              <button type="button" onClick={() => setExpanded(false)} className="orion-btn-secondary py-1.5 text-xs">
                <Minimize2 className="h-3.5 w-3.5" />
                Exit Fullscreen
              </button>
            </div>
          </div>
        </div>
      )}
    </>
  );
};
