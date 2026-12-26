import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AnimatePresence, motion } from 'framer-motion';
import {
  Activity,
  BarChart3,
  BookOpenText,
  Command,
  Database,
  FileText,
  GitCompareArrows,
  History,
  LayoutDashboard,
  Moon,
  Search,
  Settings,
  Sparkles,
  Sun,
  TrendingUp,
  Wand2,
  X,
} from 'lucide-react';
import { useWorkspaceStore } from '@/stores/workspaceStore';
import { useActiveDataset } from '@/hooks/useDatasets';
import { cn } from '@/utils/format';

interface CommandAction {
  id: string;
  label: string;
  category: 'Navigation' | 'Datasets' | 'Actions';
  keywords: string;
  icon: React.FC<{ className?: string }>;
  onSelect: () => void;
}

export const CommandPalette: React.FC<{
  open: boolean;
  onClose: () => void;
}> = ({ open, onClose }) => {
  const navigate = useNavigate();
  const { theme, toggleTheme, toggleSidebar } = useWorkspaceStore();
  const { datasets, activeDatasetId, setActiveDataset } = useActiveDataset();
  const [query, setQuery] = useState('');
  const [activeIndex, setActiveIndex] = useState(0);

  useEffect(() => {
    if (open) {
      setQuery('');
      setActiveIndex(0);
    }
  }, [open]);

  const actions = useMemo<CommandAction[]>(() => {
    const navItems: CommandAction[] = [
      { id: 'nav-dashboard', label: 'Overview Command Center', category: 'Navigation', keywords: 'home dashboard kpi', icon: LayoutDashboard, onSelect: () => navigate('/app/dashboard') },
      { id: 'nav-datasets', label: 'Dataset Studio', category: 'Navigation', keywords: 'upload csv excel schema preview', icon: Database, onSelect: () => navigate('/app/datasets') },
      { id: 'nav-cleaning', label: 'Data Cleaning Pipeline', category: 'Navigation', keywords: 'clean impute outliers duplicates', icon: Wand2, onSelect: () => navigate('/app/cleaning') },
      { id: 'nav-analytics', label: 'Analytics Lab', category: 'Navigation', keywords: 'statistics correlations anomalies trends', icon: Activity, onSelect: () => navigate('/app/analytics') },
      { id: 'nav-visuals', label: 'Visual Explorer', category: 'Navigation', keywords: 'charts plotly graphs', icon: BarChart3, onSelect: () => navigate('/app/visual-explorer') },
      { id: 'nav-copilot', label: 'ORION Copilot', category: 'Navigation', keywords: 'ai chat assistant ask questions', icon: Sparkles, onSelect: () => navigate('/app/copilot') },
      { id: 'nav-story', label: 'Storytelling Studio', category: 'Navigation', keywords: 'narrative editorial publication', icon: BookOpenText, onSelect: () => navigate('/app/storytelling') },
      { id: 'nav-predict', label: 'Predictive Intelligence', category: 'Navigation', keywords: 'forecast ml regression classification', icon: TrendingUp, onSelect: () => navigate('/app/predictions') },
      { id: 'nav-compare', label: 'Comparative Analytics', category: 'Navigation', keywords: 'compare datasets periods regions', icon: GitCompareArrows, onSelect: () => navigate('/app/comparisons') },
      { id: 'nav-reports', label: 'Reports Center', category: 'Navigation', keywords: 'pdf export report library', icon: FileText, onSelect: () => navigate('/app/reports') },
      { id: 'nav-history', label: 'Analysis History', category: 'Navigation', keywords: 'timeline audit logs', icon: History, onSelect: () => navigate('/app/history') },
      { id: 'nav-settings', label: 'Settings & Preferences', category: 'Navigation', keywords: 'profile theme password', icon: Settings, onSelect: () => navigate('/app/settings') },
    ];

    const datasetActions: CommandAction[] = datasets.slice(0, 8).map((ds) => ({
      id: `ds-${ds.id}`,
      label: `Switch dataset: ${ds.name}${ds.id === activeDatasetId ? ' (Active)' : ''}`,
      category: 'Datasets',
      keywords: `dataset ${ds.name} ${ds.original_filename}`,
      icon: Database,
      onSelect: () => setActiveDataset(ds.id, ds.current_version_id),
    }));

    const quickActions: CommandAction[] = [
      {
        id: 'act-theme',
        label: `Switch to ${theme === 'light' ? 'Dark' : 'Light'} Mode`,
        category: 'Actions',
        keywords: 'theme dark light appearance',
        icon: theme === 'light' ? Moon : Sun,
        onSelect: () => toggleTheme(),
      },
      {
        id: 'act-sidebar',
        label: 'Toggle Sidebar Width',
        category: 'Actions',
        keywords: 'sidebar collapse expand',
        icon: Command,
        onSelect: () => toggleSidebar(),
      },
    ];

    return [...navItems, ...datasetActions, ...quickActions];
  }, [datasets, activeDatasetId, theme, navigate, setActiveDataset, toggleTheme, toggleSidebar]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return actions;
    return actions.filter(
      (a) => a.label.toLowerCase().includes(q) || a.keywords.toLowerCase().includes(q) || a.category.toLowerCase().includes(q)
    );
  }, [actions, query]);

  useEffect(() => {
    setActiveIndex(0);
  }, [query]);

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'ArrowDown') {
      e.preventDefault();
      setActiveIndex((prev) => (filtered.length ? (prev + 1) % filtered.length : 0));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setActiveIndex((prev) => (filtered.length ? (prev - 1 + filtered.length) % filtered.length : 0));
    } else if (e.key === 'Enter' && filtered[activeIndex]) {
      e.preventDefault();
      filtered[activeIndex].onSelect();
      onClose();
    } else if (e.key === 'Escape') {
      onClose();
    }
  };

  return (
    <AnimatePresence>
      {open && (
        <div className="fixed inset-0 z-50 flex items-start justify-center px-4 pt-[12vh]" role="dialog" aria-modal="true" aria-label="Command palette">
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 bg-midnight/45 backdrop-blur-xs"
          />
          <motion.div
            initial={{ opacity: 0, scale: 0.96, y: -10 }}
            animate={{ opacity: 1, scale: 1, y: 0 }}
            exit={{ opacity: 0, scale: 0.96, y: -8 }}
            transition={{ duration: 0.16, ease: [0.22, 1, 0.36, 1] }}
            className="orion-card relative z-10 w-full max-w-xl overflow-hidden shadow-glow"
            onKeyDown={handleKeyDown}
          >
            <div className="flex items-center gap-3 border-b border-line px-4 py-3.5">
              <Search className="h-4 w-4 shrink-0 text-indigo-cosmic dark:text-indigo-400" />
              <input
                type="text"
                autoFocus
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Jump to module, switch dataset, or run action…"
                className="w-full bg-transparent text-sm text-ink placeholder:text-ink-muted focus:outline-none"
              />
              <button
                type="button"
                onClick={onClose}
                aria-label="Close command palette"
                className="rounded-lg p-1 text-ink-muted hover:bg-surface-muted hover:text-ink"
              >
                <X className="h-4 w-4" />
              </button>
            </div>

            <div className="max-h-[340px] overflow-y-auto p-2">
              {filtered.length === 0 ? (
                <p className="py-10 text-center text-sm text-ink-muted">No matching commands found.</p>
              ) : (
                filtered.map((item, idx) => {
                  const Icon = item.icon;
                  const selected = idx === activeIndex;
                  return (
                    <button
                      key={item.id}
                      type="button"
                      onMouseEnter={() => setActiveIndex(idx)}
                      onClick={() => {
                        item.onSelect();
                        onClose();
                      }}
                      className={cn(
                        'flex w-full items-center justify-between rounded-xl px-3 py-2.5 text-left text-sm transition',
                        selected
                          ? 'bg-indigo-50 text-indigo-cosmic dark:bg-indigo-950/70 dark:text-indigo-200'
                          : 'text-ink-secondary hover:bg-surface-muted'
                      )}
                    >
                      <span className="flex items-center gap-3 min-w-0">
                        <Icon className="h-4 w-4 shrink-0" />
                        <span className="truncate font-medium">{item.label}</span>
                      </span>
                      <span className="ml-3 shrink-0 rounded-md border border-line bg-surface px-1.5 py-0.5 text-[10px] font-medium text-ink-muted">
                        {item.category}
                      </span>
                    </button>
                  );
                })
              )}
            </div>

            <div className="flex items-center justify-between border-t border-line bg-surface-muted/50 px-4 py-2 text-[11px] text-ink-muted">
              <span>↑↓ Navigate · ↵ Select · Esc Close</span>
              <span className="font-mono">Ctrl + K</span>
            </div>
          </motion.div>
        </div>
      )}
    </AnimatePresence>
  );
};
