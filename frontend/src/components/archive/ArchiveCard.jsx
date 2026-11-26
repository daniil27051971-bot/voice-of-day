import { Link } from 'react-router-dom';

import { cn } from '../../utils/classes';
import { formatDate, formatPercent, formatVotes } from '../../utils/format';
import { Badge } from '../ui/Badge';
import { Card } from '../ui/Card';
import { Icon } from '../ui/Icon';

export function ArchiveCard({ item }) {
  const hasVotes = item.total_votes > 0;

  return (
    <Card className="group flex h-full flex-col gap-4 transition hover:border-white/20">
      <div className="flex flex-wrap items-center justify-between gap-2 text-sm text-zinc-400">
        <Badge tone="neutral">{item.category.name}</Badge>
        <span>{formatDate(item.publish_date)}</span>
      </div>

      <h2 className="text-lg font-semibold leading-snug text-white">
        <Link to={`/questions/${item.slug}`} className="hover:text-lime-300">
          {item.title}
        </Link>
      </h2>

      {hasVotes ? (
        <div className="space-y-2.5">
          {item.options.map((option) => (
            <div key={option.option_id}>
              <div className="flex items-center justify-between gap-2 text-xs">
                <span
                  className={cn(
                    'truncate',
                    option.is_leader ? 'font-medium text-lime-200' : 'text-zinc-400',
                  )}
                >
                  {option.text}
                </span>
                <span className="shrink-0 tabular-nums text-zinc-500">
                  {formatPercent(option.percent)}
                </span>
              </div>
              <div className="mt-1 h-1.5 overflow-hidden rounded-full bg-white/5">
                <div
                  className={cn(
                    'bar-fill h-full rounded-full',
                    option.is_leader ? 'bg-lime-400' : 'bg-zinc-600',
                  )}
                  style={{ '--bar-width': `${option.percent}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      ) : (
        <p className="text-sm text-zinc-500">Пока никто не проголосовал</p>
      )}

      <div className="mt-auto flex items-center justify-between gap-2 border-t border-white/5 pt-3 text-sm">
        <span className="text-zinc-500">{formatVotes(item.total_votes)}</span>
        <Link
          to={`/questions/${item.slug}`}
          className="inline-flex items-center gap-1 font-medium text-lime-300 hover:text-lime-200"
        >
          Открыть
          <Icon name="arrow-right" className="h-4 w-4" />
        </Link>
      </div>
    </Card>
  );
}
