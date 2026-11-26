import { cn } from '../../utils/classes';

const TONES = {
  lime: 'border-lime-400/30 bg-lime-400/10 text-lime-200',
  neutral: 'border-white/10 bg-white/5 text-zinc-300',
  amber: 'border-amber-400/30 bg-amber-400/10 text-amber-200',
  red: 'border-red-400/30 bg-red-500/10 text-red-200',
  sky: 'border-sky-400/30 bg-sky-400/10 text-sky-200',
};

export function Badge({ tone = 'neutral', className, children }) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded-full border px-2.5 py-1 text-xs font-medium',
        TONES[tone],
        className,
      )}
    >
      {children}
    </span>
  );
}
