/** @type {import('tailwindcss').Config} */
export default {
  darkMode: 'class',
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      colors: {
        cloud: '#F8FAFC',
        midnight: '#101828',
        indigo: {
          cosmic: '#4338CA',
          electric: '#6366F1',
        },
        teal: {
          muted: '#0D9488',
          soft: '#14B8A6',
        },
        lavender: '#A78BFA',
        periwinkle: '#E0E7FF',
        emerald: {
          orion: '#10B981',
        },
        surface: {
          DEFAULT: 'var(--bg-surface)',
          elevated: 'var(--bg-elevated)',
          muted: 'var(--bg-muted)',
          canvas: 'var(--bg-canvas)',
        },
        ink: {
          DEFAULT: 'var(--text-primary)',
          secondary: 'var(--text-secondary)',
          muted: 'var(--text-muted)',
        },
        line: {
          DEFAULT: 'var(--border-default)',
          subtle: 'var(--border-subtle)',
        },
      },
      fontFamily: {
        display: ['"Space Grotesk"', '"Plus Jakarta Sans"', 'Inter', 'system-ui', 'sans-serif'],
        sans: ['Inter', '"Plus Jakarta Sans"', 'system-ui', 'sans-serif'],
        mono: ['"JetBrains Mono"', 'ui-monospace', 'SFMono-Regular', 'monospace'],
      },
      boxShadow: {
        soft: '0 1px 2px rgba(16, 24, 40, 0.04), 0 8px 24px -8px rgba(67, 56, 202, 0.08)',
        card: '0 1px 3px rgba(16, 24, 40, 0.04), 0 12px 32px -12px rgba(16, 24, 40, 0.08)',
        glow: '0 0 0 1px rgba(99, 102, 241, 0.14), 0 18px 44px -12px rgba(67, 56, 202, 0.18)',
        orb: '0 12px 48px -8px rgba(13, 148, 136, 0.28)',
      },
      borderRadius: {
        '2xl': '1rem',
        '3xl': '1.25rem',
      },
      backgroundImage: {
        'orion-mesh':
          'radial-gradient(ellipse 80% 50% at 15% 10%, rgba(224, 231, 255, 0.78), transparent 60%), radial-gradient(ellipse 65% 45% at 88% 18%, rgba(13, 148, 136, 0.10), transparent 55%), radial-gradient(ellipse 50% 45% at 50% 95%, rgba(167, 139, 250, 0.12), transparent 60%)',
      },
      keyframes: {
        floatSlow: {
          '0%, 100%': { transform: 'translateY(0px)' },
          '50%': { transform: 'translateY(-10px)' },
        },
        shimmer: {
          '0%': { backgroundPosition: '-200% 0' },
          '100%': { backgroundPosition: '200% 0' },
        },
        pulseRing: {
          '0%': { transform: 'scale(0.95)', opacity: '0.7' },
          '70%': { transform: 'scale(1.12)', opacity: '0' },
          '100%': { transform: 'scale(1.12)', opacity: '0' },
        },
      },
      animation: {
        'float-slow': 'floatSlow 7s ease-in-out infinite',
        shimmer: 'shimmer 1.8s linear infinite',
        'pulse-ring': 'pulseRing 2.6s cubic-bezier(0.24, 0, 0.38, 1) infinite',
      },
    },
  },
  plugins: [],
};
