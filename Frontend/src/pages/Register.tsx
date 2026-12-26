import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { motion } from 'framer-motion';
import { ArrowRight, CheckCircle2, Circle, Eye, EyeOff, Loader2 } from 'lucide-react';
import { toast } from 'sonner';
import { OrionLogo } from '@/components/ui/OrionLogo';
import { useAuthStore } from '@/stores/authStore';
import { extractApiError } from '@/services/apiClient';
import authWorkspace from '@/assets/images/auth-workspace.webp';

const registerSchema = z.object({
  full_name: z.string().max(150).optional(),
  username: z
    .string()
    .min(3, 'Username must be at least 3 characters.')
    .max(50, 'Username must be at most 50 characters.')
    .regex(/^[A-Za-z0-9_.-]+$/, 'Only letters, numbers, underscores, dots, and hyphens.'),
  email: z.string().email('Enter a valid email address.'),
  password: z
    .string()
    .min(8, 'Password must be at least 8 characters.')
    .max(128)
    .refine((v) => /[A-Za-z]/.test(v) && /\d/.test(v), 'Include at least one letter and one digit.'),
});

type RegisterFormValues = z.infer<typeof registerSchema>;

export const Register: React.FC = () => {
  const navigate = useNavigate();
  const registerUser = useAuthStore((s) => s.register);
  const [showPassword, setShowPassword] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors, isSubmitting },
  } = useForm<RegisterFormValues>({
    resolver: zodResolver(registerSchema),
    mode: 'onTouched',
  });

  const pwd = watch('password') || '';
  const checks = [
    { label: 'At least 8 characters', ok: pwd.length >= 8 },
    { label: 'Contains a letter', ok: /[A-Za-z]/.test(pwd) },
    { label: 'Contains a number', ok: /\d/.test(pwd) },
  ];

  const onSubmit = async (values: RegisterFormValues) => {
    setServerError(null);
    try {
      const user = await registerUser(values);
      toast.success(`Workspace created for ${user.full_name || user.username}`);
      navigate('/app/dashboard', { replace: true });
    } catch (err) {
      setServerError(extractApiError(err, 'Unable to create account.'));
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
              Start uncovering patterns in minutes.
            </p>
            <p className="mt-3 text-sm leading-relaxed text-indigo-100/85">
              Upload CSV, Excel, JSON, or TSV datasets, profile quality, run AI-guided discovery,
              train predictive models, and export publication-grade PDF narratives.
            </p>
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

          <h1 className="font-display text-3xl font-bold text-ink">Create your workspace</h1>
          <p className="mt-2 text-sm text-ink-secondary">
            Already have an account?{' '}
            <Link to="/login" className="font-medium text-indigo-cosmic hover:underline dark:text-indigo-400">
              Sign in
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

          <form onSubmit={handleSubmit(onSubmit)} className="mt-7 space-y-4" noValidate>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              <div>
                <label htmlFor="full_name" className="mb-1.5 block text-sm font-medium text-ink">
                  Full Name
                </label>
                <input
                  id="full_name"
                  type="text"
                  placeholder="Ada Lovelace"
                  className="orion-input"
                  {...register('full_name')}
                />
              </div>
              <div>
                <label htmlFor="username" className="mb-1.5 block text-sm font-medium text-ink">
                  Username *
                </label>
                <input
                  id="username"
                  type="text"
                  autoComplete="username"
                  placeholder="orion_analyst"
                  className="orion-input"
                  aria-invalid={!!errors.username}
                  {...register('username')}
                />
                {errors.username && (
                  <p className="mt-1 text-xs text-rose-600 dark:text-rose-400">{errors.username.message}</p>
                )}
              </div>
            </div>

            <div>
              <label htmlFor="email" className="mb-1.5 block text-sm font-medium text-ink">
                Email Address *
              </label>
              <input
                id="email"
                type="email"
                autoComplete="email"
                placeholder="analyst@orion.ai"
                className="orion-input"
                aria-invalid={!!errors.email}
                {...register('email')}
              />
              {errors.email && (
                <p className="mt-1 text-xs text-rose-600 dark:text-rose-400">{errors.email.message}</p>
              )}
            </div>

            <div>
              <label htmlFor="password" className="mb-1.5 block text-sm font-medium text-ink">
                Password *
              </label>
              <div className="relative">
                <input
                  id="password"
                  type={showPassword ? 'text' : 'password'}
                  autoComplete="new-password"
                  placeholder="Create a strong password"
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
              <div className="mt-2.5 flex flex-wrap gap-x-4 gap-y-1">
                {checks.map((c) => (
                  <span
                    key={c.label}
                    className={`inline-flex items-center gap-1 text-xs ${
                      c.ok ? 'text-emerald-600 dark:text-emerald-400' : 'text-ink-muted'
                    }`}
                  >
                    {c.ok ? <CheckCircle2 className="h-3.5 w-3.5" /> : <Circle className="h-3.5 w-3.5" />}
                    {c.label}
                  </span>
                ))}
              </div>
            </div>

            <button type="submit" disabled={isSubmitting} className="orion-btn-primary mt-2 w-full py-3">
              {isSubmitting ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin" />
                  Creating workspace…
                </>
              ) : (
                <>
                  Create Account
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
