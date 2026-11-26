import { cn } from '../../utils/classes';
import { Icon } from './Icon';

export function EmptyState({
  icon = 'sparkles',
  title,
  description,
  action,
  headingLevel = 2,
  className,
}) {
  const Heading = headingLevel === 1 ? 'h1' : 'h2';

  return (
    <div
      className={cn(
        'rounded-3xl border border-dashed border-white/10 bg-ink-900/40 px-6 py-12 text-center',
        className,
      )}
    >
      <span className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-lime-400/10 text-lime-300">
        <Icon name={icon} className="h-6 w-6" />
      </span>
      <Heading className="mt-4 text-lg font-semibold text-zinc-100">{title}</Heading>
      {description ? <p className="mx-auto mt-2 max-w-md text-sm text-zinc-400">{description}</p> : null}
      {action ? <div className="mt-6 flex justify-center">{action}</div> : null}
    </div>
  );
}
