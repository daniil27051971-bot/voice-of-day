import { cn } from '../../utils/classes';

export function Card({ as: Component = 'div', className, children, ...rest }) {
  return (
    <Component
      className={cn(
        'rounded-3xl border border-white/10 bg-ink-900/70 p-5 shadow-xl shadow-black/20 backdrop-blur-sm sm:p-7',
        className,
      )}
      {...rest}
    >
      {children}
    </Component>
  );
}
