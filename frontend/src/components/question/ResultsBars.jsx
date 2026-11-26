import { cn } from '../../utils/classes';
import { formatPercent, formatVotes } from '../../utils/format';
import { Badge } from '../ui/Badge';
import { Icon } from '../ui/Icon';

export function ResultsBars({ results }) {
  const { total_votes, options, user_option_id, user_choice_is_leading } = results;

  if (total_votes === 0) {
    return (
      <div className="rounded-2xl border border-white/10 bg-white/[0.02] px-5 py-8 text-center">
        <p className="text-lg font-semibold text-zinc-100">Пока никто не проголосовал</p>
        <p className="mt-1 text-sm text-zinc-400">
          Результаты появятся, когда кто-нибудь отдаст первый голос.
        </p>
      </div>
    );
  }

  return (
    <div>
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-zinc-400">Результаты</h2>
        <p className="text-sm text-zinc-400">
          Всего: <span className="font-semibold text-zinc-100">{formatVotes(total_votes)}</span>
        </p>
      </div>

      <div className="mt-4 space-y-4">
        {options.map((option) => {
          const isUserChoice = option.option_id === user_option_id;

          return (
            <div key={option.option_id}>
              <div className="flex flex-wrap items-center justify-between gap-x-3 gap-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <span
                    className={cn(
                      'text-sm font-medium',
                      isUserChoice ? 'text-lime-200' : 'text-zinc-200',
                    )}
                  >
                    {option.text}
                  </span>
                  {option.is_leader ? <Badge tone="lime">Лидер</Badge> : null}
                  {isUserChoice ? (
                    <Badge tone="neutral">
                      <Icon name="check" className="h-3 w-3" strokeWidth={2.4} />
                      Ваш выбор
                    </Badge>
                  ) : null}
                </div>
                <p className="text-sm tabular-nums text-zinc-400">
                  <span className="font-semibold text-zinc-100">{formatPercent(option.percent)}</span>
                  {' · '}
                  {formatVotes(option.votes)}
                </p>
              </div>

              <div className="mt-2 h-2.5 overflow-hidden rounded-full bg-white/5">
                <div
                  className={cn(
                    'bar-fill h-full rounded-full',
                    option.is_leader ? 'bg-lime-400' : 'bg-zinc-500',
                  )}
                  style={{ '--bar-width': `${option.percent}%` }}
                />
              </div>
            </div>
          );
        })}
      </div>

      {user_option_id !== null ? (
        <p
          className={cn(
            'mt-5 inline-flex items-center gap-2 rounded-xl px-3 py-2 text-sm',
            user_choice_is_leading
              ? 'bg-lime-400/10 text-lime-200'
              : 'bg-white/5 text-zinc-300',
          )}
        >
          <Icon
            name={user_choice_is_leading ? 'check' : 'info'}
            className="h-4 w-4 shrink-0"
          />
          {user_choice_is_leading
            ? 'Ваш выбор лидирует'
            : 'Ваш выбор пока не лидирует'}
        </p>
      ) : null}
    </div>
  );
}
