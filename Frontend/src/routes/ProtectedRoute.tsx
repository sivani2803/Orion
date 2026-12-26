import React from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useAuthStore } from '@/stores/authStore';
import { OrionLogo } from '@/components/ui/OrionLogo';

export const ProtectedRoute: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, token, isInitialized } = useAuthStore();
  const location = useLocation();

  if (!isInitialized) {
    return (
      <div className="flex min-h-screen flex-col items-center justify-center bg-surface-canvas">
        <div className="animate-pulse">
          <OrionLogo size="lg" showTagline />
        </div>
        <p className="mt-4 text-sm text-ink-muted">Initializing workspace…</p>
      </div>
    );
  }

  if (!token || !user) {
    return <Navigate to="/login" state={{ from: location.pathname }} replace />;
  }

  return <>{children}</>;
};
