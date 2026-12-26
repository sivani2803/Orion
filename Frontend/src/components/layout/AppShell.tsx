import React, { useEffect, useMemo, useState } from 'react';
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { AnimatePresence, motion } from 'framer-motion';
import {
  Activity,
  BarChart3,
  BookOpenText,
  ChevronDown,
  ChevronRight,
  Command,
  Database,
  FileText,
  GitCompareArrows,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  Search,
  Settings,
  Sparkles,
  Sun,
  TrendingUp,
  Wand2,
  X,
} from 'lucide-react';
import { OrionLogo } from '@/components/ui/OrionLogo';
import { CommandPalette } from '@/components/layout/CommandPalette';
import { FloatingAudioPlayer } from '@/components/voice/FloatingAudioPlayer';
import { useAuthStore } from '@/stores/authStore';
import { useAudioStore } from '@/stores/audioStore';
import { useWorkspaceStore } from '@/stores/workspaceStore';
import { useActiveDataset, useBackendHealth } from '@/hooks/useDatasets';
import { cn } from '@/utils/format';

interface NavItem {
  to: string;
  label: string;
  description: string;
  icon: React.FC<{ className?: string }>;
  group: 'core' | 'intelligence' | 'library';
}

const NAV_ITEMS: NavItem[] = [
  { to: '/app/dashboard', label: 'Overview', description: 'Workspace pulse & quality KPIs', icon: LayoutDashboard, group: 'core' },
  { to: '/app/datasets', label: 'Dataset Studio', description: 'Upload, inspect & schema profile', icon: Database, group: 'core' },
  { to: '/app/cleaning', label: 'Data Cleaning', description: 'Versioned transform pipeline', icon: Wand2, group: 'core' },
  { to: '/app/analytics', label: 'Analytics Lab', description: 'Stats, correlations & anomalies', icon: Activity, group: 'core' },
  { to: '/app/visual-explorer', label: 'Visual Explorer', description: 'Interactive Plotly studio', icon: BarChart3, group: 'intelligence' },
  { to: '/app/copilot', label: 'ORION Copilot', description: 'Grounded conversational AI', icon: Sparkles, group: 'intelligence' },
  { to: '/app/storytelling', label: 'Storytelling Studio', description: 'Editorial data narratives', icon: BookOpenText, group: 'intelligence' },
  { to: '/app/predictions', label: 'Predictive Intelligence', description: 'ML models & time forecasts', icon: TrendingUp, group: 'intelligence' },
  { to: '/app/comparisons', label: 'Comparisons', description: 'Side-by-side outcome diffs', icon: GitCompareArrows, group: 'intelligence' },
  { to: '/app/reports', label: 'Reports', description: 'Exported PDF brief library', icon: FileText, group: 'library' },
  { to: '/app/history', label: 'Analysis History', description: 'Auditable workspace timeline', icon: History, group: 'library' },
  { to: '/app/settings', label: 'Settings', description: 'Profile, theme & AI defaults', icon: Settings, group: 'library' },
];

const GROUP_LABELS: Record<NavItem['group'], string> = {
  core: 'Workspace',
  intelligence: 'Intelligence',
  library: 'Library',
};

export const AppShell: React.FC = () => {
  const location = useLocation();
  const navigate = useNavigate();
  const user = useAuthStore((s) => s.user);
  const logout = useAuthStore((s) => s.logout);
  const {
    sidebarCollapsed,
    toggleSidebar,
    mobileMenuOpen,
    setMobileMenuOpen,
    theme,
    toggleTheme,
    globalSearch,
    setGlobalSearch,
    resetWorkspace,
  } = useWorkspaceStore();

  const { datasets, activeDatasetId, activeVersionId, detail, setActiveDataset, setActiveVersion } =
    useActiveDataset();
  const healthQuery = useBackendHealth();
  const [profileOpen, setProfileOpen] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [hoveredNav, setHoveredNav] = useState<string | null>(null);
  const [collapsedGroups, setCollapsedGroups] = useState<Record<string, boolean>>({});

  // Global Ctrl+K / Cmd+K shortcut for command palette
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') {
        e.preventDefault();
        setPaletteOpen((prev) => !prev);
      }
    };
    window.addEventListener('keydown', onKey);
    return () => window.removeEventListener('keydown', onKey);
  }, []);

  const currentNav = useMemo(
    () => NAV_ITEMS.find((item) => location.pathname.startsWith(item.to)) || NAV_ITEMS[0],
    [location.pathname]
  );

  const isHealthy = healthQuery.data?.status === 'ok';
  const groqConfigured = healthQuery.data?.groq_configured ?? false;

  const handleLogout = () => {
    useAudioStore.getState().stopAndReset();
    logout();
    resetWorkspace();
    navigate('/login');
  };

  const toggleGroup = (group: string) => {
    setCollapsedGroups((prev) => ({ ...prev, [group]: !prev[group] }));
  };

  const renderNavLinks = (collapsed: boolean, onSelect?: () => void) => (
    <nav className="flex-1 space-y-4 overflow-y-auto px-3 py-4" aria-label="Primary navigation">
      {(['core', 'intelligence', 'library'] as const).map((group) => {
        const isGroupCollapsed = !collapsed && collapsedGroups[group];
        const groupItems = NAV_ITEMS.filter((i) => i.group === group);
        return (
          <div key={group}>
            {!collapsed && (
              <button
                type="button"
                onClick={() => toggleGroup(group)}
                className="mb-1.5 flex w-full items-center justify-between px-2.5 text-[11px] font-semibold uppercase tracking-wider text-ink-muted hover:text-ink"
              >
                <span>{GROUP_LABELS[group]}</span>
                <ChevronDown
                  className={cn('h-3 w-3 transition-transform duration-200', isGroupCollapsed && '-rotate-90')}
                />
              </button>
            )}
            <AnimatePresence initial={false}>
              {!isGroupCollapsed && (
                <motion.div
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: 'auto' }}
                  exit={{ opacity: 0, height: 0 }}
                  transition={{ duration: 0.2 }}
                  className="space-y-0.5 overflow-hidden"
                >
                  {groupItems.map((item) => {
                    const Icon = item.icon;
                    return (
                      <div
                        key={item.to}
                        className="relative"
                        onMouseEnter={() => setHoveredNav(item.to)}
                        onMouseLeave={() => setHoveredNav(null)}
                      >
                        <NavLink
                          to={item.to}
                          onClick={onSelect}
                          className={({ isActive }) =>
                            cn(
                              'group relative flex items-center gap-3 rounded-xl px-2.5 py-2 text-sm font-medium transition-all duration-150',
                              collapsed && 'justify-center px-2',
                              isActive
                                ? 'bg-indigo-50 text-indigo-cosmic dark:bg-indigo-950/60 dark:text-indigo-200'
                                : 'text-ink-secondary hover:bg-surface-muted hover:text-ink'
                            )
                          }
                        >
                          {({ isActive }) => (
                            <>
                              {isActive && (
                                <motion.span
                                  layoutId="orion-sidebar-active"
                                  className="absolute left-0 top-1.5 bottom-1.5 w-[3px] rounded-full bg-indigo-cosmic dark:bg-indigo-electric"
                                  transition={{ type: 'spring', stiffness: 420, damping: 32 }}
                                />
                              )}
                              <Icon
                                className={cn(
                                  'h-[18px] w-[18px] shrink-0 transition-transform duration-150 group-hover:scale-105',
                                  isActive ? 'text-indigo-cosmic dark:text-indigo-300' : 'text-ink-muted group-hover:text-ink'
                                )}
                              />
                              {!collapsed && <span className="truncate">{item.label}</span>}
                            </>
                          )}
                        </NavLink>

                        {/* Hover-triggered contextual label when collapsed */}
                        <AnimatePresence>
                          {collapsed && hoveredNav === item.to && (
                            <motion.div
                              initial={{ opacity: 0, x: -6 }}
                              animate={{ opacity: 1, x: 0 }}
                              exit={{ opacity: 0, x: -4 }}
                              transition={{ duration: 0.14 }}
                              className="pointer-events-none fixed left-[82px] z-50 -mt-9 rounded-xl border border-line bg-surface px-3 py-2 shadow-glow"
                            >
                              <p className="text-xs font-semibold text-ink">{item.label}</p>
                              <p className="text-[11px] text-ink-muted">{item.description}</p>
                            </motion.div>
                          )}
                        </AnimatePresence>
                      </div>
                    );
                  })}
                </motion.div>
              )}
            </AnimatePresence>
          </div>
        );
      })}
    </nav>
  );

  return (
    <div className="flex min-h-screen w-full bg-surface-canvas text-ink">
      {/* Desktop Collapsible Sidebar */}
      <motion.aside
        animate={{ width: sidebarCollapsed ? 76 : 258 }}
        transition={{ type: 'spring', stiffness: 320, damping: 32 }}
        className="hidden shrink-0 border-r border-line bg-surface lg:flex lg:flex-col sticky top-0 h-screen"
      >
        <div
          className={cn(
            'flex h-16 shrink-0 items-center border-b border-line px-4',
            sidebarCollapsed ? 'justify-center' : 'justify-between'
          )}
        >
          <Link to="/app/dashboard" className="min-w-0">
            <OrionLogo size="sm" showWordmark={!sidebarCollapsed} showTagline={!sidebarCollapsed} />
          </Link>
          {!sidebarCollapsed && (
            <button
              type="button"
              onClick={toggleSidebar}
              aria-label="Collapse sidebar"
              className="rounded-lg p-1.5 text-ink-muted transition hover:bg-surface-muted hover:text-ink"
            >
              <PanelLeftClose className="h-4 w-4" />
            </button>
          )}
        </div>

        {renderNavLinks(sidebarCollapsed)}

        <div className="border-t border-line p-3">
          {sidebarCollapsed ? (
            <button
              type="button"
              onClick={toggleSidebar}
              aria-label="Expand sidebar"
              className="flex w-full items-center justify-center rounded-xl py-2 text-ink-muted hover:bg-surface-muted hover:text-ink"
            >
              <PanelLeftOpen className="h-4 w-4" />
            </button>
          ) : (
            <div className="rounded-xl border border-line bg-surface-muted/55 p-3">
              <div className="flex items-center justify-between text-xs">
                <span className="font-medium text-ink-secondary">API Engine</span>
                <span className="inline-flex items-center gap-1.5 font-medium">
                  <span
                    className={cn(
                      'h-2 w-2 rounded-full',
                      isHealthy ? 'bg-emerald-orion' : healthQuery.isLoading ? 'bg-amber-400 animate-pulse' : 'bg-rose-500'
                    )}
                  />
                  <span className={isHealthy ? 'text-emerald-700 dark:text-emerald-400' : 'text-ink-muted'}>
                    {isHealthy ? 'Connected' : healthQuery.isLoading ? 'Checking' : 'Offline'}
                  </span>
                </span>
              </div>
              <p className="mt-1.5 text-[11px] text-ink-muted truncate">
                {groqConfigured
                  ? `Groq: ${healthQuery.data?.groq_model}`
                  : 'Local analytical fallback active'}
              </p>
            </div>
          )}
        </div>
      </motion.aside>

      {/* Mobile Navigation Drawer */}
      <AnimatePresence>
        {mobileMenuOpen && (
          <>
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              onClick={() => setMobileMenuOpen(false)}
              className="fixed inset-0 z-40 bg-midnight/45 backdrop-blur-xs lg:hidden"
            />
            <motion.aside
              initial={{ x: -280 }}
              animate={{ x: 0 }}
              exit={{ x: -280 }}
              transition={{ type: 'spring', damping: 30, stiffness: 320 }}
              className="fixed inset-y-0 left-0 z-50 flex w-[272px] flex-col border-r border-line bg-surface shadow-glow lg:hidden"
            >
              <div className="flex h-16 items-center justify-between border-b border-line px-4">
                <OrionLogo size="sm" showTagline />
                <button
                  type="button"
                  onClick={() => setMobileMenuOpen(false)}
                  aria-label="Close navigation menu"
                  className="rounded-lg p-1.5 text-ink-muted hover:bg-surface-muted hover:text-ink"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>
              {renderNavLinks(false, () => setMobileMenuOpen(false))}
            </motion.aside>
          </>
        )}
      </AnimatePresence>

      {/* Main Content Area */}
      <div className="flex min-w-0 flex-1 flex-col">
        {/* Top Navigation Bar */}
        <header className="sticky top-0 z-30 flex h-16 shrink-0 items-center justify-between gap-3 border-b border-line bg-surface/85 px-4 backdrop-blur-xl sm:px-6">
          <div className="flex min-w-0 items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(true)}
              aria-label="Open navigation menu"
              className="inline-flex h-9 w-9 items-center justify-center rounded-xl border border-line bg-surface text-ink-secondary lg:hidden"
            >
              <Menu className="h-4.5 w-4.5" />
            </button>

            {/* Breadcrumb */}
            <div className="hidden items-center gap-1.5 text-sm md:flex">
              <Link to="/app/dashboard" className="text-ink-muted hover:text-ink">
                ORION
              </Link>
              <ChevronRight className="h-3.5 w-3.5 text-ink-muted/70" />
              <span className="font-medium text-ink truncate">{currentNav.label}</span>
            </div>

            {/* Active Dataset & Version Selector */}
            <div className="flex items-center gap-2">
              <div className="relative flex items-center">
                <Database className="pointer-events-none absolute left-2.5 h-3.5 w-3.5 text-indigo-cosmic dark:text-indigo-400" />
                <select
                  aria-label="Active dataset"
                  value={activeDatasetId ?? ''}
                  onChange={(e) => {
                    const val = e.target.value ? Number(e.target.value) : null;
                    const found = datasets.find((d) => d.id === val);
                    setActiveDataset(val, found?.current_version_id ?? null);
                  }}
                  className="h-9 max-w-[180px] sm:max-w-[220px] truncate rounded-xl border border-line bg-surface pl-8 pr-7 text-xs font-medium text-ink transition hover:border-indigo-electric/40 focus:border-indigo-electric focus:outline-none focus:ring-2 focus:ring-indigo-electric/15"
                >
                  {datasets.length === 0 ? (
                    <option value="">No datasets uploaded</option>
                  ) : (
                    datasets.map((ds) => (
                      <option key={ds.id} value={ds.id}>
                        {ds.name} ({ds.row_count} rows)
                      </option>
                    ))
                  )}
                </select>
              </div>

              {detail && detail.versions && detail.versions.length > 0 && (
                <select
                  aria-label="Active dataset version"
                  value={activeVersionId ?? detail.current_version_id ?? ''}
                  onChange={(e) => setActiveVersion(e.target.value ? Number(e.target.value) : null)}
                  className="hidden h-9 rounded-xl border border-line bg-surface px-2.5 text-xs font-mono font-medium text-ink-secondary sm:block focus:border-indigo-electric focus:outline-none"
                >
                  {detail.versions.map((v) => (
                    <option key={v.id} value={v.id}>
                      v{v.version_number} {v.is_original ? '(orig)' : '(clean)'}
                    </option>
                  ))}
                </select>
              )}
            </div>
          </div>

          <div className="flex items-center gap-2">
            {/* Command Palette Trigger */}
            <button
              type="button"
              onClick={() => setPaletteOpen(true)}
              aria-label="Open command palette (Ctrl+K)"
              className="hidden h-9 items-center gap-2 rounded-xl border border-line bg-surface-muted/50 px-3 text-xs text-ink-muted transition hover:border-indigo-electric/40 hover:bg-surface hover:text-ink sm:inline-flex"
            >
              <Command className="h-3.5 w-3.5" />
              <span>Quick jump</span>
              <kbd className="rounded border border-line bg-surface px-1.5 py-0.5 font-mono text-[10px] text-ink-secondary">
                Ctrl K
              </kbd>
            </button>

            {/* Global Search */}
            <form
              onSubmit={(e) => {
                e.preventDefault();
                if (globalSearch.trim()) {
                  navigate('/app/datasets');
                }
              }}
              className="relative hidden xl:block"
            >
              <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-ink-muted" />
              <input
                type="search"
                value={globalSearch}
                onChange={(e) => setGlobalSearch(e.target.value)}
                placeholder="Search datasets…"
                aria-label="Search datasets"
                className="h-9 w-44 rounded-xl border border-line bg-surface-muted/50 pl-8 pr-3 text-xs text-ink placeholder:text-ink-muted transition focus:w-56 focus:border-indigo-electric focus:bg-surface focus:outline-none"
              />
            </form>

            {/* Theme Switcher */}
            <button
              type="button"
              onClick={toggleTheme}
              aria-label={`Switch to ${theme === 'light' ? 'dark' : 'light'} mode`}
              className="inline-flex h-9 w-9 items-center justify-center rounded-xl border border-line bg-surface text-ink-secondary transition hover:bg-surface-muted hover:text-ink active:scale-95"
            >
              {theme === 'light' ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
            </button>

            {/* Profile Dropdown */}
            <div className="relative">
              <button
                type="button"
                onClick={() => setProfileOpen((p) => !p)}
                className="flex items-center gap-2 rounded-xl border border-line bg-surface py-1 pl-1.5 pr-2.5 text-sm transition hover:bg-surface-muted"
                aria-expanded={profileOpen}
              >
                <span className="flex h-7 w-7 items-center justify-center rounded-lg bg-gradient-to-br from-indigo-cosmic to-teal-muted text-xs font-semibold text-white">
                  {(user?.full_name || user?.username || 'U').slice(0, 1).toUpperCase()}
                </span>
                <span className="hidden max-w-[110px] truncate text-xs font-medium text-ink sm:inline">
                  {user?.full_name || user?.username}
                </span>
                <ChevronDown className="h-3.5 w-3.5 text-ink-muted" />
              </button>

              <AnimatePresence>
                {profileOpen && (
                  <>
                    <div className="fixed inset-0 z-10" onClick={() => setProfileOpen(false)} />
                    <motion.div
                      initial={{ opacity: 0, y: 6, scale: 0.98 }}
                      animate={{ opacity: 1, y: 0, scale: 1 }}
                      exit={{ opacity: 0, y: 4, scale: 0.98 }}
                      transition={{ duration: 0.14 }}
                      className="orion-card absolute right-0 z-20 mt-2 w-56 p-1.5 shadow-glow"
                    >
                      <div className="border-b border-line px-3 py-2">
                        <p className="truncate text-sm font-semibold text-ink">
                          {user?.full_name || user?.username}
                        </p>
                        <p className="truncate text-xs text-ink-muted">{user?.email}</p>
                      </div>
                      <Link
                        to="/app/settings"
                        onClick={() => setProfileOpen(false)}
                        className="mt-1 flex items-center gap-2 rounded-lg px-3 py-2 text-xs font-medium text-ink-secondary hover:bg-surface-muted hover:text-ink"
                      >
                        <Settings className="h-3.5 w-3.5" />
                        Settings & Preferences
                      </Link>
                      <button
                        type="button"
                        onClick={handleLogout}
                        className="flex w-full items-center gap-2 rounded-lg px-3 py-2 text-xs font-medium text-rose-600 hover:bg-rose-50 dark:text-rose-400 dark:hover:bg-rose-950/40"
                      >
                        <LogOut className="h-3.5 w-3.5" />
                        Sign out
                      </button>
                    </motion.div>
                  </>
                )}
              </AnimatePresence>
            </div>
          </div>
        </header>

        {/* Active Page Outlet with Coordinated Route Transitions */}
        <main className="mx-auto w-full max-w-[1440px] flex-1 px-4 py-6 sm:px-6 lg:px-8">
          <AnimatePresence mode="wait">
            <motion.div
              key={location.pathname}
              initial={{ opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -6 }}
              transition={{ duration: 0.22, ease: [0.22, 1, 0.36, 1] }}
            >
              <Outlet />
            </motion.div>
          </AnimatePresence>
        </main>
      </div>

      <CommandPalette open={paletteOpen} onClose={() => setPaletteOpen(false)} />
      <FloatingAudioPlayer />
    </div>
  );
};
