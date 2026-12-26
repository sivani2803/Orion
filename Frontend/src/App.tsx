import React, { useEffect } from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Toaster } from 'sonner';
import { AppShell } from '@/components/layout/AppShell';
import { ProtectedRoute } from '@/routes/ProtectedRoute';
import { useAuthStore } from '@/stores/authStore';
import { applyThemeClass, useWorkspaceStore } from '@/stores/workspaceStore';
import { Landing } from '@/pages/Landing';
import { Login } from '@/pages/Login';
import { Register } from '@/pages/Register';
import { Dashboard } from '@/pages/Dashboard';
import { DatasetStudio } from '@/pages/DatasetStudio';
import { DataCleaning } from '@/pages/DataCleaning';
import { AnalyticsLab } from '@/pages/AnalyticsLab';
import { VisualExplorer } from '@/pages/VisualExplorer';
import { OrionCopilot } from '@/pages/OrionCopilot';
import { StorytellingStudio } from '@/pages/StorytellingStudio';
import { PredictiveIntelligence } from '@/pages/PredictiveIntelligence';
import { Comparisons } from '@/pages/Comparisons';
import { Reports } from '@/pages/Reports';
import { AnalysisHistory } from '@/pages/AnalysisHistory';
import { Settings } from '@/pages/Settings';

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
