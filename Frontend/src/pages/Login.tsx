import React, { useState } from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { motion } from 'framer-motion';
import { ArrowRight, Eye, EyeOff, Loader2, ShieldCheck } from 'lucide-react';
import { toast } from 'sonner';
import { OrionLogo } from '@/components/ui/OrionLogo';
import { useAuthStore } from '@/stores/authStore';
import { extractApiError } from '@/services/apiClient';
import authWorkspace from '@/assets/images/auth-workspace.webp';

const loginSchema = z.object({
  identifier: z.string().min(3, 'Enter your email address or username.'),
  password: z.string().min(1, 'Password is required.'),
});

type LoginFormValues = z.infer<typeof loginSchema>;

export const Login: React.FC = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const login = useAuthStore((s) => s.login);
  const [showPassword, setShowPassword] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);

  const from = (location.state as { from?: string } | null)?.from || '/app/dashboard';

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
  });

  const onSubmit = async (values: LoginFormValues) => {
    setServerError(null);
    try {
      const user = await login(values);
      toast.success(`Welcome back, ${user.full_name || user.username}`);
      navigate(from, { replace: true });
    } catch (err) {
      setServerError(extractApiError(err, 'Invalid credentials. Please try again.'));
    }
  };

  return (
    <div className="grid min-h-screen bg-surface-canvas lg:grid-cols-12">
      {/* Left Studio Photography Panel */}
      <div className="relative hidden overflow-hidden lg:col-span-6 lg:block">
        <motion.img
          initial={{ scale: 1.06, opacity: 0.85 }}
          animate={{ scale: 1, opacity: 1 }}
          transition={{ duration: 0.9, ease: [0.22, 1, 0.36, 1] }}
          src={authWorkspace}
          alt="Contemporary ORION data intelligence studio workspace"
          className="h-full w-full object-cover"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-midnight/90 via-midnight/40 to-midnight/20" />
        <div className="absolute inset-0 flex flex-col justify-between p-10 text-white">
          <Link to="/">
            <OrionLogo size="md" inverted showTagline />
          </Link>
          <motion.div
            initial={{ opacity: 0, y: 16 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.55, delay: 0.15 }}
            className="max-w-md"
          >
            <p className="font-display text-3xl font-bold leading-tight">
              Return to your analytical workspace.
            </p>
            <p className="mt-3 text-sm leading-relaxed text-indigo-100/85">
              Every dataset version, saved Plotly figure, trained ML model, conversation thread, and
              PDF report stays securely isolated inside your workspace.
            </p>
            <div className="mt-6 flex items-center gap-2 text-xs text-teal-300">
              <ShieldCheck className="h-4 w-4" />
              Argon2id hashing • JWT Bearer isolation
            </div>
          </motion.div>
        </div>
      </div>

      {/* Right Form Panel */}
      <div className="flex flex-col justify-center px-6 py-12 sm:px-12 lg:col-span-6">
        <motion.div
          initial={{ opacity: 0, y: 14 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.35 }}
          className="mx-auto w-full max-w-md"
        >
          <div className="mb-8 lg:hidden">
            <Link to="/">
              <OrionLogo size="md" showTagline />
            </Link>
          </div>

          <h1 className="font-display text-3xl font-bold text-ink">Sign in to ORION</h1>
          <p className="mt-2 text-sm text-ink-secondary">
            New here?{' '}
            <Link to="/register" className="font-medium text-indigo-cosmic hover:underline dark:text-indigo-400">
              Create your workspace
            </Link>
          </p>

          {serverError && (
            <div
              role="alert"
              className="mt-6 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700 dark:border-rose-900/50 dark:bg-rose-950/40 dark:text-rose-300"
            >
              {serverError}
            </div>
          )}

          <form onSubmit={handleSubmit(onSubmit)} className="mt-7 space-y-5" noValidate>
            <div>
              <label htmlFor="identifier" className="mb-1.5 block text-sm font-medium text-ink">
                Email or Username
              </label>
              <input
                id="identifier"
                type="text"
                autoComplete="username"
                placeholder="analyst@orion.ai"
                className="orion-input"
                aria-invalid={!!errors.identifier}
                {...register('identifier')}
              />
              {errors.identifier && (
                <p className="mt-1.5 text-xs text-rose-600 dark:text-rose-400">{errors.identifier.message}</p>
              )}
            </div>

            <div>
              <label htmlFor="password" className="mb-1.5 block text-sm font-medium text-ink">
                Password
              </label>
              <div className="relative">
                <input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="current-password"
                  placeholder="Enter your password"
                  className="orion-input pr-11"
                  aria-invalid={!!errors.password}
                  {...register('password')}
                />
                <button
                  type="button"
                  onClick={() => setShowPassword((p) => !p)}
                  aria-label={showPassword ? 'Hide password' : 'Show password'}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-ink-muted hover:text-ink"
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
              {errors.password && (
                <p className="mt-1.5 text-xs text-rose-600 dark:text-rose-400">{errors.password.message}</p>
              )}
            </div>

            <button type="submit" disabled={isSubmitting} className="orion-btn-primary w-full py-3">
              {isSubmitting ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Signing in…
                </>
              ) : (
                <>
                  Sign In
                  <ArrowRight className="h-4 w-4" />
                </>
              )}
            </button>
          </form>

          <p className="mt-8 text-center text-xs text-ink-muted">
            <Link to="/" className="hover:text-ink">
              ← Back to ORION overview
            </Link>
          </p>
        </motion.div>
      </div>
    </div>
  );
};
