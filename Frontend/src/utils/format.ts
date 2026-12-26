import { clsx, type ClassValue } from 'clsx';
import { twMerge } from 'tailwind-merge';

export function cn(...inputs: ClassValue[]): string {
  return twMerge(clsx(inputs));
}

export function formatNumber(value: unknown, decimals = 0): string {
  if (value === null || value === undefined || value === '' || Number.isNaN(Number(value))) {
    return '—';
  }
  const num = Number(value);
  return new Intl.NumberFormat('en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals,
  }).format(num);
}

export function formatCompactNumber(value: unknown): string {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '—';
  return new Intl.NumberFormat('en-US', {
    notation: 'compact',
    maximumFractionDigits: 1,
  }).format(Number(value));
}

export function formatPercent(value: unknown, decimals = 1): string {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '—';
  return `${Number(value).toFixed(decimals)}%`;
}

export function formatBytes(bytes: number | null | undefined): string {
  if (!bytes || bytes <= 0) return '0 B';
  const units = ['B', 'KB', 'MB', 'GB'];
  const idx = Math.min(Math.floor(Math.log(bytes) / Math.log(1024)), units.length - 1);
  return `${(bytes / Math.pow(1024, idx)).toFixed(idx === 0 ? 0 : 1)} ${units[idx]}`;
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) return '—';
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return value;
  return new Intl.DateTimeFormat('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
  }).format(d);
}

export function formatRelativeTime(value: string | null | undefined): string {
  if (!value) return '—';
  const d = new Date(value);
  if (Number.isNaN(d.getTime())) return value;
  const diffSec = Math.round((Date.now() - d.getTime()) / 1000);
  if (diffSec < 60) return 'Just now';
  if (diffSec < 3600) return `${Math.floor(diffSec / 60)}m ago`;
  if (diffSec < 86400) return `${Math.floor(diffSec / 3600)}h ago`;
  if (diffSec < 604800) return `${Math.floor(diffSec / 86400)}d ago`;
  return new Intl.DateTimeFormat('en-US', { month: 'short', day: 'numeric' }).format(d);
}

export function qualityGradeColor(score: number): string {
  if (score >= 90) return 'text-emerald-600 dark:text-emerald-400 bg-emerald-50 dark:bg-emerald-950/50 border-emerald-200 dark:border-emerald-800/50';
  if (score >= 75) return 'text-indigo-cosmic dark:text-indigo-300 bg-indigo-50 dark:bg-indigo-950/50 border-indigo-200 dark:border-indigo-800/50';
  if (score >= 60) return 'text-amber-700 dark:text-amber-300 bg-amber-50 dark:bg-amber-950/50 border-amber-200 dark:border-amber-800/50';
  return 'text-rose-700 dark:text-rose-300 bg-rose-50 dark:bg-rose-950/50 border-rose-200 dark:border-rose-800/50';
}

export function safeCellDisplay(value: unknown): string {
  if (value === null || value === undefined || value === '') return '—';
  if (typeof value === 'boolean') return value ? 'true' : 'false';
  if (typeof value === 'number') {
    if (Number.isInteger(value)) return value.toString();
    return Number(value.toFixed(4)).toString();
  }
  if (typeof value === 'object') return JSON.stringify(value);
  return String(value);
}

export const NARRATIVE_STYLES = [
  { value: 'business_executive', label: 'Business Executive', desc: 'KPIs, impact, decisions' },
  { value: 'academic_researcher', label: 'Academic Researcher', desc: 'Methodology & rigor' },
  { value: 'student_friendly', label: 'Student-Friendly', desc: 'Clear & intuitive' },
  { value: 'technical_analyst', label: 'Technical Analyst', desc: 'Statistical precision' },
  { value: 'general_audience', label: 'General Audience', desc: 'Accessible story' },
] as const;

export const DETAIL_LEVELS = [
  { value: 'brief', label: 'Brief', desc: 'Executive highlights' },
  { value: 'standard', label: 'Standard', desc: 'Balanced depth' },
  { value: 'detailed', label: 'Detailed', desc: 'Comprehensive report' },
] as const;

export const SAMPLE_DATASETS = [
  {
    filename: 'synthetic_retail_sales.csv',
    title: 'Retail Sales Performance',
    category: 'Commerce',
    description: 'Regional orders, revenue, profit, discounts, and seasonal product demand.',
  },
  {
    filename: 'synthetic_ecommerce_transactions.csv',
    title: 'E-Commerce Transactions',
    category: 'Digital Retail',
    description: 'Multi-channel customer orders, payment modes, shipping times, and returns.',
  },
  {
    filename: 'synthetic_employee_analytics.csv',
    title: 'Employee Analytics',
    category: 'People Ops',
    description: 'Department compensation, tenure, performance ratings, and satisfaction.',
  },
  {
    filename: 'synthetic_healthcare_statistics.csv',
    title: 'Healthcare Statistics',
    category: 'Healthcare',
    description: 'Patient visits, treatment costs, length of stay, and clinical outcomes.',
  },
  {
    filename: 'synthetic_student_performance.csv',
    title: 'Student Performance',
    category: 'Education',
    description: 'Study hours, attendance, exam scores, and cohort demographic factors.',
  },
] as const;
