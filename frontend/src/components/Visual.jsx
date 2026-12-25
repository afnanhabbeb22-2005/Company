import React from 'react';

/**
 * Decorative inline SVG artwork. No external assets are requested, so the
 * app keeps working offline and loads instantly. Colors are controlled by
 * the caller via CSS variables / classes for consistent theming.
 */

function Illustration({ variant = 'team', className = 'w-full h-full' }) {
  const common = {
    className,
    viewBox: '0 0 200 120',
    preserveAspectRatio: 'xMidYMid slice',
    'aria-hidden': true,
  };
  if (variant === 'team') {
    return (
      <svg {...common}>
        <defs>
          <linearGradient id="team-bg" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#60a5fa" stopOpacity="0.35" />
            <stop offset="100%" stopColor="#8b5cf6" stopOpacity="0.25" />
          </linearGradient>
        </defs>
        <rect width="200" height="120" fill="url(#team-bg)" />
        <circle cx="150" cy="28" r="18" fill="#ffffff" opacity="0.5" />
        <circle cx="150" cy="52" r="24" fill="#ffffff" opacity="0.75" />
        <path d="M118 92c0-14 10-24 24-24s24 10 24 24v6h-48z" fill="#ffffff" opacity="0.75" />
        <rect x="40" y="40" width="30" height="34" rx="10" fill="#ffffff" opacity="0.85" />
        <path d="M30 88c0-12 9-20 20-20s20 8 20 20v6H30z" fill="#ffffff" opacity="0.85" />
        <rect x="120" y="60" width="26" height="20" rx="6" fill="#ffffff" opacity="0.6" />
      </svg>
    );
  }
  if (variant === 'clock') {
    return (
      <svg {...common}>
        <defs>
          <linearGradient id="clock-bg" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#38bdf8" stopOpacity="0.35" />
            <stop offset="100%" stopColor="#0ea5e9" stopOpacity="0.2" />
          </linearGradient>
        </defs>
        <rect width="200" height="120" fill="url(#clock-bg)" />
        <circle cx="100" cy="60" r="34" fill="#ffffff" opacity="0.9" />
        <circle cx="100" cy="60" r="26" fill="#e0f2fe" />
        <path d="M100 60V40M100 60l16 10" stroke="#0369a1" strokeWidth="4" strokeLinecap="round" />
        <circle cx="100" cy="60" r="4" fill="#0369a1" />
        <path d="M40 96h120" stroke="#ffffff" strokeWidth="3" strokeLinecap="round" opacity="0.8" />
      </svg>
    );
  }
  if (variant === 'projects') {
    return (
      <svg {...common}>
        <defs>
          <linearGradient id="proj-bg" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#34d399" stopOpacity="0.35" />
            <stop offset="100%" stopColor="#059669" stopOpacity="0.2" />
          </linearGradient>
        </defs>
        <rect width="200" height="120" fill="url(#proj-bg)" />
        <rect x="40" y="30" width="44" height="58" rx="6" fill="#ffffff" opacity="0.9" />
        <rect x="92" y="46" width="44" height="42" rx="6" fill="#ffffff" opacity="0.7" />
        <rect x="144" y="60" width="30" height="28" rx="6" fill="#ffffff" opacity="0.5" />
        <path d="M52 50h24M52 62h24M52 74h16" stroke="#065f46" strokeWidth="3" strokeLinecap="round" opacity="0.6" />
      </svg>
    );
  }
  if (variant === 'analytics') {
    return (
      <svg {...common}>
        <defs>
          <linearGradient id="anal-bg" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#a78bfa" stopOpacity="0.35" />
            <stop offset="100%" stopColor="#6d28d9" stopOpacity="0.2" />
          </linearGradient>
        </defs>
        <rect width="200" height="120" fill="url(#anal-bg)" />
        <rect x="40" y="70" width="16" height="26" rx="3" fill="#ffffff" opacity="0.9" />
        <rect x="66" y="50" width="16" height="46" rx="3" fill="#ffffff" opacity="0.75" />
        <rect x="92" y="60" width="16" height="36" rx="3" fill="#ffffff" opacity="0.85" />
        <rect x="118" y="34" width="16" height="62" rx="3" fill="#ffffff" opacity="0.7" />
        <path d="M34 84l20-18 20 8 20-22 24 14" stroke="#ffffff" strokeWidth="3" fill="none" strokeLinecap="round" strokeLinejoin="round" opacity="0.9" />
      </svg>
    );
  }
  if (variant === 'reports') {
    return (
      <svg {...common}>
        <defs>
          <linearGradient id="rep-bg" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#f472b6" stopOpacity="0.35" />
            <stop offset="100%" stopColor="#be185d" stopOpacity="0.2" />
          </linearGradient>
        </defs>
        <rect width="200" height="120" fill="url(#rep-bg)" />
        <rect x="46" y="24" width="80" height="96" rx="6" fill="#ffffff" opacity="0.95" />
        <rect x="60" y="40" width="52" height="8" rx="4" fill="#fbcfe8" />
        <rect x="60" y="56" width="52" height="6" rx="3" fill="#fbcfe8" opacity="0.8" />
        <rect x="60" y="70" width="52" height="6" rx="3" fill="#fbcfe8" opacity="0.8" />
        <rect x="60" y="84" width="34" height="6" rx="3" fill="#fbcfe8" opacity="0.8" />
        <circle cx="150" cy="80" r="20" fill="#ffffff" opacity="0.85" />
        <path d="M150 68v16M142 76h16" stroke="#be185d" strokeWidth="3" strokeLinecap="round" />
      </svg>
    );
  }
  if (variant === 'settings') {
    return (
      <svg {...common}>
        <defs>
          <linearGradient id="set-bg" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#fbbf24" stopOpacity="0.35" />
            <stop offset="100%" stopColor="#b45309" stopOpacity="0.2" />
          </linearGradient>
        </defs>
        <rect width="200" height="120" fill="url(#set-bg)" />
        <circle cx="100" cy="60" r="30" fill="none" stroke="#ffffff" strokeWidth="8" opacity="0.9" />
        <path d="M100 34v-8M100 94v-6M66 60H58M142 60h-8" stroke="#ffffff" strokeWidth="8" strokeLinecap="round" opacity="0.9" />
        <circle cx="100" cy="60" r="10" fill="#ffffff" opacity="0.9" />
      </svg>
    );
  }
  if (variant === 'productivity') {
    return (
      <svg {...common}>
        <defs>
          <linearGradient id="prod-bg" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stopColor="#22d3ee" stopOpacity="0.35" />
            <stop offset="100%" stopColor="#0e7490" stopOpacity="0.2" />
          </linearGradient>
        </defs>
        <rect width="200" height="120" fill="url(#prod-bg)" />
        <path d="M40 92c10-40 24-44 34-18s18 26 30-10 20-24 26-8" fill="none" stroke="#ffffff" strokeWidth="4" strokeLinecap="round" opacity="0.9" />
        <circle cx="134" cy="58" r="6" fill="#ffffff" opacity="0.9" />
        <rect x="30" y="96" width="140" height="6" rx="3" fill="#ffffff" opacity="0.4" />
      </svg>
    );
  }
  return null;
}

export function SectionHero({
  title,
  subtitle,
  variant = 'analytics',
  children,
  className = '',
}) {
  return (
    <div
      className={`relative overflow-hidden rounded-2xl border border-white/40 shadow-lg mb-6 ${className}`}
    >
      <div className="absolute inset-0">
        <Illustration variant={variant} />
      </div>
      <div className="relative bg-gradient-to-r from-slate-900/80 via-slate-900/60 to-slate-900/30 px-6 py-7 lg:px-10 lg:py-9">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl lg:text-3xl font-bold text-white drop-shadow-sm">{title}</h1>
            {subtitle && (
              <p className="mt-1.5 text-sm text-slate-200/90 max-w-2xl">{subtitle}</p>
            )}
          </div>
          {children}
        </div>
      </div>
    </div>
  );
}

/**
 * Stat card with a subtle illustrative background, gradient wash, and a
 * strong solid content panel so text/numbers stay highly readable.
 */
export function StatCard({
  title,
  value,
  icon: Icon,
  variant = 'analytics',
  hint,
  className = '',
}) {
  return (
    <div
      className={`group relative overflow-hidden rounded-2xl border border-white/40 shadow-md hover:shadow-xl transition-all duration-300 hover:-translate-y-0.5 ${className}`}
    >
      <div className="absolute inset-0 opacity-80">
        <Illustration variant={variant} />
      </div>
      <div className="relative h-full w-full rounded-2xl bg-gradient-to-br from-white/95 via-white/90 to-slate-50/95 p-5">
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0">
            <div className="text-xs font-medium uppercase tracking-wide text-slate-500">{title}</div>
            <div className="mt-1.5 text-2xl lg:text-3xl font-bold text-slate-900 tabular-nums">
              {value}
            </div>
            {hint && <div className="mt-1 text-xs text-slate-400">{hint}</div>}
          </div>
          <div className="shrink-0 h-11 w-11 lg:h-12 lg:w-12 rounded-xl bg-gradient-to-br from-blue-600 to-indigo-700 text-white shadow-inner flex items-center justify-center group-hover:scale-105 transition-transform">
            {Icon && <Icon className="w-5 h-5 lg:w-6 lg:h-6" />}
          </div>
        </div>
      </div>
    </div>
  );
}

/**
 * Card/panel wrapper with a subtle background illustration and a readable
 * translucent content surface. Keeps visuals present without reducing
 * legibility of tables, charts, or forms.
 */
export function Panel({
  title,
  subtitle,
  icon: Icon,
  variant = 'analytics',
  children,
  className = '',
  actions,
}) {
  return (
    <div className={`relative overflow-hidden rounded-2xl border border-white/50 shadow-md ${className}`}>
      <div className="absolute inset-0 opacity-60">
        <Illustration variant={variant} />
      </div>
      <div className="relative h-full rounded-2xl bg-white/90 backdrop-blur-sm">
        {(title || actions) && (
          <div className="flex items-start justify-between gap-3 px-5 py-4 border-b border-slate-200/80">
            <div className="flex items-center gap-3 min-w-0">
              {Icon && (
                <div className="shrink-0 h-9 w-9 rounded-lg bg-gradient-to-br from-blue-600 to-indigo-700 text-white flex items-center justify-center">
                  <Icon className="w-4 h-4" />
                </div>
              )}
              <div className="min-w-0">
                {title && <h2 className="text-base font-bold text-slate-900">{title}</h2>}
                {subtitle && <p className="text-xs text-slate-500 mt-0.5">{subtitle}</p>}
              </div>
            </div>
            {actions && <div className="shrink-0">{actions}</div>}
          </div>
        )}
        <div className="p-5">{children}</div>
      </div>
    </div>
  );
}

export default Illustration;