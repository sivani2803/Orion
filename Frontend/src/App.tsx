import React, { Suspense, lazy, useEffect } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Toaster } from 'sonner';
import { AppShell } from '@/components/layout/AppShell';
import { ProtectedRoute } from '@/routes/ProtectedRoute';
import { useAuthStore } from '@/stores/authStore';
import { applyThemeClass, useWorkspaceStore } from '@/stores/workspaceStore';
import { OrionLogo } from '@/components/ui/OrionLogo';
import { Analytics } from "@vercel/analytics/react";

const Landing = lazy(() => import('@/pages/Landing').then((m) => ({ default: m.Landing })));
const Login = lazy(() => import('@/pages/Login').then((m) => ({ default: m.Login })));
const Register = lazy(() => import('@/pages/Register').then((m) => ({ default: m.Register })));
const Dashboard = lazy(() => import('@/pages/Dashboard').then((m) => ({ default: m.Dashboard })));
const DatasetStudio = lazy(() => import('@/pages/DatasetStudio').then((m) => ({ default: m.DatasetStudio })));
const DataCleaning = lazy(() => import('@/pages/DataCleaning').then((m) => ({ default: m.DataCleaning })));
const AnalyticsLab = lazy(() => import('@/pages/AnalyticsLab').then((m) => ({ default: m.AnalyticsLab })));
const VisualExplorer = lazy(() => import('@/pages/VisualExplorer').then((m) => ({ default: m.VisualExplorer })));
const OrionCopilot = lazy(() => import('@/pages/OrionCopilot').then((m) => ({ default: m.OrionCopilot })));
const StorytellingStudio = lazy(() => import('@/pages/StorytellingStudio').then((m) => ({ default: m.StorytellingStudio })));
const PredictiveIntelligence = lazy(() => import('@/pages/PredictiveIntelligence').then((m) => ({ default: m.PredictiveIntelligence })));
const Comparisons = lazy(() => import('@/pages/Comparisons').then((m) => ({ default: m.Comparisons })));
const Reports = lazy(() => import('@/pages/Reports').then((m) => ({ default: m.Reports })));
const AnalysisHistory = lazy(() => import('@/pages/AnalysisHistory').then((m) => ({ default: m.AnalysisHistory })));
const Settings = lazy(() => import('@/pages/Settings').then((m) => ({ default: m.Settings })));

const RouteFallback: React.FC = () => (
  <div className="flex min-h-[60vh] flex-col items-center justify-center gap-3">
    <div className="animate-pulse">
      <OrionLogo size="md" showWordmark={false} />
    </div>
    <p className="text-xs font-medium text-ink-muted">Loading module…</p>
  </div>
);

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
    },
  },
});

export const App: React.FC = () => {
  const initialize = useAuthStore((s) => s.initialize);
  const theme = useWorkspaceStore((s) => s.theme);

  useEffect(() => {
    void initialize();
  }, [initialize]);

  useEffect(() => {
    applyThemeClass(theme);
  }, [theme]);

  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Suspense fallback={<RouteFallback />}>
          <Routes>
            <Route path="/" element={<Landing />} />
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route
              path="/app"
              element={
                <ProtectedRoute>
                  <AppShell />
                </ProtectedRoute>
              }
            >
              <Route index element={<Navigate to="dashboard" replace />} />
              <Route path="dashboard" element={<Dashboard />} />
              <Route path="datasets" element={<DatasetStudio />} />
              <Route path="cleaning" element={<DataCleaning />} />
              <Route path="analytics" element={<AnalyticsLab />} />
              <Route path="visual-explorer" element={<VisualExplorer />} />
              <Route path="copilot" element={<OrionCopilot />} />
              <Route path="storytelling" element={<StorytellingStudio />} />
              <Route path="predictions" element={<PredictiveIntelligence />} />
              <Route path="comparisons" element={<Comparisons />} />
              <Route path="reports" element={<Reports />} />
              <Route path="history" element={<AnalysisHistory />} />
              <Route path="settings" element={<Settings />} />
            </Route>
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
                </Suspense>

        <Analytics />

      </BrowserRouter>
      <Toaster
        position="top-right"
        richColors
        closeButton
        toastOptions={{
          className: 'font-sans',
        }}
      />
    </QueryClientProvider>
  );
};
