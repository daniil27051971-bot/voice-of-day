import { Link } from 'react-router-dom';

import { cn } from '../../utils/classes';

export function Brand({ to = '/', compact = false, className, ...rest }) {
  return (
    <Link
      to={to}
      className={cn('group inline-flex items-center gap-2.5 rounded-lg', className)}
      aria-label="Голос дня — на главную"
      {...rest}
    >
      <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-lime-400 text-ink-950 shadow-glow transition group-hover:bg-lime-300">
        <svg viewBox="0 0 24 24" fill="none" aria-hidden="true" className="h-5 w-5">
          <path
            d="M5 10v4M10 6v12M15 8v8M20 11v2"
            stroke="currentColor"
            strokeWidth="2.4"
            strokeLinecap="round"
          />
        </svg>
      </span>
      {compact ? null : (
        <span className="text-base font-semibold tracking-tight text-white">Голос дня</span>
      )}
    </Link>
  );
}
