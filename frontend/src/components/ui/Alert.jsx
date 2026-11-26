import { cn } from '../../utils/classes';
import { Icon } from './Icon';

const TONES = {
  info: 'border-sky-400/20 bg-sky-400/5 text-sky-100',
  success: 'border-lime-400/25 bg-lime-400/5 text-lime-100',
  warning: 'border-amber-400/20 bg-amber-400/5 text-amber-100',
  error: 'border-red-400/20 bg-red-500/5 text-red-100',
};

const ICONS = {
  info: 'info',
  success: 'check',
  warning: 'alert',
  error: 'alert',
};

export function Alert({ tone = 'info', title, children, className }) {
  return (
    <div
      role={tone === 'error' ? 'alert' : 'status'}
      className={cn('flex gap-3 rounded-2xl border px-4 py-3 text-sm', TONES[tone], className)}
    >
      <Icon name={ICONS[tone]} className="mt-0.5 h-4 w-4 shrink-0" />
      <div className="min-w-0 space-y-1">
        {title ? <p className="font-semibold">{title}</p> : null}
        {children ? <div className="opacity-90">{children}</div> : null}
      </div>
    </div>
  );
}
