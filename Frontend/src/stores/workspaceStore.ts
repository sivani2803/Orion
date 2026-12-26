import { create } from 'zustand';
import { persist } from 'zustand/middleware';

export type ThemeMode = 'light' | 'dark';

interface WorkspaceState {
  activeDatasetId: number | null;
  activeVersionId: number | null;
  sidebarCollapsed: boolean;
  mobileMenuOpen: boolean;
  theme: ThemeMode;
  globalSearch: string;
  setActiveDataset: (datasetId: number | null, versionId?: number | null) => void;
  setActiveVersion: (versionId: number | null) => void;
  toggleSidebar: () => void;
  setSidebarCollapsed: (collapsed: boolean) => void;
  setMobileMenuOpen: (open: boolean) => void;
  setTheme: (theme: ThemeMode) => void;
  toggleTheme: () => void;
  setGlobalSearch: (query: string) => void;
  resetWorkspace: () => void;
}

export function applyThemeClass(theme: ThemeMode): void {
  if (typeof document === 'undefined') return;
  const root = document.documentElement;
  if (theme === 'dark') {
    root.classList.add('dark');
  } else {
    root.classList.remove('dark');
  }
}

export const useWorkspaceStore = create<WorkspaceState>()(
  persist(
    (set, get) => ({
      activeDatasetId: null,
      activeVersionId: null,
      sidebarCollapsed: false,
      mobileMenuOpen: false,
      theme: 'light',
      globalSearch: '',

      setActiveDataset: (datasetId, versionId = null) =>
        set({ activeDatasetId: datasetId, activeVersionId: versionId }),

      setActiveVersion: (versionId) => set({ activeVersionId: versionId }),

      toggleSidebar: () => set({ sidebarCollapsed: !get().sidebarCollapsed }),

      setSidebarCollapsed: (collapsed) => set({ sidebarCollapsed: collapsed }),

      setMobileMenuOpen: (open) => set({ mobileMenuOpen: open }),

      setTheme: (theme) => {
        applyThemeClass(theme);
        set({ theme });
      },

      toggleTheme: () => {
        const next: ThemeMode = get().theme === 'light' ? 'dark' : 'light';
        applyThemeClass(next);
        set({ theme: next });
      },

      setGlobalSearch: (globalSearch) => set({ globalSearch }),

      resetWorkspace: () =>
        set({ activeDatasetId: null, activeVersionId: null, globalSearch: '', mobileMenuOpen: false }),
    }),
    {
      name: 'orion_workspace_prefs',
      partialize: (state) => ({
        activeDatasetId: state.activeDatasetId,
        activeVersionId: state.activeVersionId,
        sidebarCollapsed: state.sidebarCollapsed,
        theme: state.theme,
      }),
      onRehydrateStorage: () => (state) => {
        if (state?.theme) applyThemeClass(state.theme);
      },
    }
  )
);
