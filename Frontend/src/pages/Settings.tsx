import React, { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Loader2, Moon, Sun } from 'lucide-react';
import { toast } from 'sonner';
import { PageTransition } from '@/components/animations/MotionPrimitives';
import { ErrorBanner, PageHeader } from '@/components/ui/Primitives';
import { authService } from '@/services/authService';
import { extractApiError } from '@/services/apiClient';
import { useAuthStore } from '@/stores/authStore';
import { useWorkspaceStore } from '@/stores/workspaceStore';
import type { DetailLevel, NarrativeStyle, UserPreferences } from '@/types/api';
import { DETAIL_LEVELS, NARRATIVE_STYLES } from '@/utils/format';

const DEFAULT_PREFS: UserPreferences = {
  default_narrative_style: 'business_executive',
  default_detail_level: 'standard',
  preferred_chart_theme: 'orion_indigo',
  allow_ai_sample_rows: false,
  default_forecast_horizon: 6,
  preferences_json: {},
};

export const Settings: React.FC = () => {
  const queryClient = useQueryClient();
  const user = useAuthStore((s) => s.user);
  const setUser = useAuthStore((s) => s.setUser);
  const theme = useWorkspaceStore((s) => s.theme);
  const toggleTheme = useWorkspaceStore((s) => s.toggleTheme);

  const [fullName, setFullName] = useState(user?.full_name ?? '');
  const [username, setUsername] = useState(user?.username ?? '');
  const [currentPassword, setCurrentPassword] = useState('');
  const [newPassword, setNewPassword] = useState('');
  const [prefs, setPrefs] = useState<UserPreferences>(user?.preferences ?? DEFAULT_PREFS);

  const prefsQuery = useQuery({
    queryKey: ['user-preferences'],
    queryFn: () => authService.getPreferences(),
  });

  useEffect(() => {
    if (prefsQuery.data) setPrefs(prefsQuery.data);
  }, [prefsQuery.data]);

  useEffect(() => {
    setFullName(user?.full_name ?? '');
    setUsername(user?.username ?? '');
  }, [user?.full_name, user?.username]);

  const profileMutation = useMutation({
    mutationFn: () => authService.updateProfile({ full_name: fullName.trim(), username: username.trim() }),
    onSuccess: (updated) => {
      setUser(updated);
      toast.success('Profile updated.');
    },
    onError: (err) => toast.error(extractApiError(err, 'Could not update profile.')),
  });

  const passwordMutation = useMutation({
    mutationFn: () => authService.changePassword({ current_password: currentPassword, new_password: newPassword }),
    onSuccess: () => {
      setCurrentPassword('');
      setNewPassword('');
      toast.success('Password updated.');
    },
    onError: (err) => toast.error(extractApiError(err, 'Could not change password.')),
  });

  const prefsMutation = useMutation({
    mutationFn: () => authService.updatePreferences(prefs),
    onSuccess: (updated) => {
      setPrefs(updated);
      queryClient.invalidateQueries({ queryKey: ['user-preferences'] });
      toast.success('Preferences saved.');
    },
    onError: (err) => toast.error(extractApiError(err, 'Could not save preferences.')),
  });

  const passwordValid = /[A-Za-z]/.test(newPassword) && /\d/.test(newPassword) && newPassword.length >= 8;

  return (
    <PageTransition className="space-y-6">
      <PageHeader
        title="Settings"
        subtitle="Manage your profile, password, appearance, and the defaults ORION uses for stories and forecasts."
      />

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-2">
        <section className="orion-card space-y-4 p-6">
          <h2 className="font-display text-base font-semibold text-ink">Profile</h2>
          <div>
            <label className="mb-1 block text-xs font-medium text-ink-muted">Email</label>
            <input value={user?.email ?? ''} readOnly className="orion-input py-2 text-xs opacity-70" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-ink-muted">Full name</label>
            <input value={fullName} onChange={(e) => setFullName(e.target.value)} className="orion-input py-2 text-xs" />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-ink-muted">Username</label>
            <input value={username} onChange={(e) => setUsername(e.target.value)} className="orion-input py-2 text-xs" />
          </div>
          <button
            type="button"
            disabled={profileMutation.isPending || username.trim().length < 3}
            onClick={() => profileMutation.mutate()}
            className="orion-btn-primary"
          >
            {profileMutation.isPending && <Loader2 className="h-4 w-4 animate-spin" />}
            Save profile
          </button>
        </section>

        <section className="orion-card space-y-4 p-6">
          <h2 className="font-display text-base font-semibold text-ink">Password</h2>
          <div>
            <label className="mb-1 block text-xs font-medium text-ink-muted">Current password</label>
            <input
              type="password"
              autoComplete="current-password"
              value={currentPassword}
              onChange={(e) => setCurrentPassword(e.target.value)}
              className="orion-input py-2 text-xs"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-ink-muted">New password</label>
            <input
              type="password"
              autoComplete="new-password"
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="orion-input py-2 text-xs"
            />
            <p className="mt-1 text-[11px] text-ink-muted">At least 8 characters, with one letter and one digit.</p>
          </div>
          <button
            type="button"
            disabled={passwordMutation.isPending || !currentPassword || !passwordValid}
            onClick={() => passwordMutation.mutate()}
            className="orion-btn-secondary"
          >
            {passwordMutation.isPending && <Loader2 className="h-4 w-4 animate-spin" />}
            Update password
          </button>
        </section>

        <section className="orion-card space-y-4 p-6">
          <div className="flex items-center justify-between gap-3">
            <div>
              <h2 className="font-display text-base font-semibold text-ink">Appearance</h2>
              <p className="mt-1 text-xs text-ink-muted">Stored on this device and applied across the workspace.</p>
            </div>
            <button type="button" onClick={toggleTheme} className="orion-btn-secondary">
              {theme === 'light' ? <Moon className="h-4 w-4" /> : <Sun className="h-4 w-4" />}
              {theme === 'light' ? 'Dark mode' : 'Light mode'}
            </button>
          </div>
        </section>

        <section className="orion-card space-y-4 p-6">
          <h2 className="font-display text-base font-semibold text-ink">Analytical defaults</h2>
          {prefsQuery.isError && (
            <ErrorBanner message={extractApiError(prefsQuery.error)} onRetry={() => prefsQuery.refetch()} />
          )}
          <div>
            <label className="mb-1 block text-xs font-medium text-ink-muted">Narrative style</label>
            <select
              value={prefs.default_narrative_style}
              onChange={(e) => setPrefs({ ...prefs, default_narrative_style: e.target.value as NarrativeStyle })}
              className="orion-input py-2 text-xs"
            >
              {NARRATIVE_STYLES.map((item) => (
                <option key={item.value} value={item.value}>
                  {item.label}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-ink-muted">Detail level</label>
            <select
              value={prefs.default_detail_level}
              onChange={(e) => setPrefs({ ...prefs, default_detail_level: e.target.value as DetailLevel })}
              className="orion-input py-2 text-xs"
            >
              {DETAIL_LEVELS.map((item) => (
                <option key={item.value} value={item.value}>
                  {item.label}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-ink-muted">Chart theme</label>
            <select
              value={prefs.preferred_chart_theme}
              onChange={(e) => setPrefs({ ...prefs, preferred_chart_theme: e.target.value })}
              className="orion-input py-2 text-xs"
            >
              <option value="orion_indigo">ORION Indigo</option>
              <option value="plotly_white">Studio White</option>
              <option value="plotly_dark">Night</option>
            </select>
          </div>
          <div>
            <label className="mb-1 block text-xs font-medium text-ink-muted">Default forecast horizon</label>
            <input
              type="number"
              min={1}
              max={60}
              value={prefs.default_forecast_horizon}
              onChange={(e) =>
                setPrefs({
                  ...prefs,
                  default_forecast_horizon: Math.min(60, Math.max(1, Number(e.target.value) || 1)),
                })
              }
              className="orion-input py-2 text-xs"
            />
          </div>
          <label className="flex items-center gap-2 text-xs text-ink">
            <input
              type="checkbox"
              checked={prefs.allow_ai_sample_rows}
              onChange={(e) => setPrefs({ ...prefs, allow_ai_sample_rows: e.target.checked })}
            />
            Allow sample rows to be sent with AI prompts
          </label>
          <button
            type="button"
            disabled={prefsMutation.isPending || prefsQuery.isLoading}
            onClick={() => prefsMutation.mutate()}
            className="orion-btn-primary"
          >
            {prefsMutation.isPending && <Loader2 className="h-4 w-4 animate-spin" />}
            Save preferences
          </button>
        </section>
      </div>
    </PageTransition>
  );
};
