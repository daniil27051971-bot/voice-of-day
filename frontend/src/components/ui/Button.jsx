import { cn } from '../../utils/classes';

const VARIANTS = {
  primary:
    'bg-lime-400 text-ink-950 shadow-lg shadow-lime-400/10 hover:bg-lime-300 active:bg-lime-500 disabled:bg-white/10 disabled:text-zinc-500 disabled:shadow-none',
  secondary:
    'border border-white/15 bg-white/5 text-zinc-100 hover:border-white/25 hover:bg-white/10 disabled:opacity-50',
  ghost: 'text-zinc-300 hover:bg-white/5 hover:text-white disabled:opacity-50',
  danger: 'bg-red-500 text-white hover:bg-red-400 active:bg-red-600 disabled:opacity-50',
};

const SIZES = {
  sm: 'px-3.5 py-2 text-sm',
  md: 'px-5 py-2.5 text-sm',
  lg: 'px-6 py-3.5 text-base',
};

const BASE =
  'inline-flex items-center justify-center gap-2 rounded-xl font-semibold transition disabled:pointer-events-none';

export function Button({
  as: Component = 'button',
  variant = 'primary',
  size = 'md',
  type,
  className,
  children,
  ...rest
}) {
  const isNativeButton = Component === 'button';

  return (
    <Component
      type={isNativeButton ? (type ?? 'button') : undefined}
      className={cn(BASE, VARIANTS[variant], SIZES[size], className)}
      {...rest}
    >
      {children}
    </Component>
  );
}
