import { cn } from '../../utils/classes';

export function Skeleton({ className }) {
  return <div aria-hidden="true" className={cn('animate-pulse rounded-xl bg-white/5', className)} />;
}

export function SkeletonText({ lines = 3, className }) {
  return (
    <div className={cn('space-y-2', className)}>
      {Array.from({ length: lines }).map((_, index) => (
        <div
          key={index}
          aria-hidden="true"
          className={cn('h-3.5 animate-pulse rounded-full bg-white/5', index === lines - 1 ? 'w-2/3' : 'w-full')}
        />
      ))}
    </div>
  );
}
