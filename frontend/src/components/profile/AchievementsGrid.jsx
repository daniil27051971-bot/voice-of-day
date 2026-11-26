import { cn } from '../../utils/classes';
import { formatDate } from '../../utils/format';
import { Badge } from '../ui/Badge';
import { Icon } from '../ui/Icon';

export function AchievementsGrid({ achievements }) {
  return (
    <section aria-labelledby="achievements-heading">
      <h2 id="achievements-heading" className="text-lg font-semibold text-white">
        Достижения
      </h2>
      <p className="mt-1 text-sm text-zinc-400">
        Получено {achievements.filter((item) => item.earned).length} из {achievements.length}
      </p>

      <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2 xl:grid-cols-3">
        {achievements.map((achievement) => (
          <div
            key={achievement.code}
            className={cn(
              'rounded-2xl border p-4',
              achievement.earned
                ? 'border-lime-400/25 bg-lime-400/5'
                : 'border-white/5 bg-white/[0.02]',
            )}
          >
            <div className="flex items-start justify-between gap-2">
              <span
                className={cn(
                  'flex h-9 w-9 items-center justify-center rounded-xl',
                  achievement.earned
                    ? 'bg-lime-400/15 text-lime-300'
                    : 'bg-white/5 text-zinc-500',
                )}
              >
                <Icon name={achievement.earned ? 'check' : 'lock'} className="h-4 w-4" />
              </span>
              <Badge tone={achievement.earned ? 'lime' : 'neutral'}>
                {achievement.earned ? 'Получено' : 'Не получено'}
              </Badge>
            </div>

            <p
              className={cn(
                'mt-3 font-medium',
                achievement.earned ? 'text-zinc-100' : 'text-zinc-400',
              )}
            >
              {achievement.name}
            </p>
            <p className="mt-1 text-sm text-zinc-500">{achievement.description}</p>
            {achievement.earned_at ? (
              <p className="mt-2 text-xs text-zinc-500">
                Получено {formatDate(achievement.earned_at.slice(0, 10))}
              </p>
            ) : null}
          </div>
        ))}
      </div>
    </section>
  );
}
