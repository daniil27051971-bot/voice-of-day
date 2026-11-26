import { Link } from 'react-router-dom';

import { cn } from '../../utils/classes';
import { formatDays, formatNumber, formatShare } from '../../utils/format';
import { Icon } from '../ui/Icon';

const TODAY_STATUS_TEXT = {
  voted: 'Сегодняшний голос уже отдан — серия продлена.',
  pending: 'Сегодня вы ещё не голосовали.',
  no_question: 'Сегодня вопроса нет, поэтому серия не прервётся.',
};

export function StatsGrid({ stats }) {
  const items = [
    {
      label: 'Всего голосов',
      value: formatNumber(stats.total_votes),
      icon: 'check',
    },
    {
      label: 'Текущая серия',
      value: formatDays(stats.current_streak),
      icon: 'flame',
    },
    {
      label: 'Лучшая серия',
      value: formatDays(stats.longest_streak),
      icon: 'chart',
    },
    {
      label: 'Пропущено вопросов',
      value: formatNumber(stats.missed_questions),
      icon: 'calendar',
    },
    {
      label: 'Против большинства',
      value: formatNumber(stats.against_majority_count),
      hint: `Доля: ${formatShare(stats.against_majority_share)}`,
      icon: 'users',
    },
  ];

  return (
    <section aria-labelledby="stats-heading" className="space-y-3">
      <h2 id="stats-heading" className="text-sm font-semibold uppercase tracking-wider text-zinc-400">
        Статистика
      </h2>

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
        {items.map((item) => (
          <div
            key={item.label}
            className={cn(
              'rounded-2xl border border-white/10 bg-ink-900/60 p-4',
              items.length % 2 === 1 && item === items[items.length - 1] ? 'col-span-2 lg:col-span-1' : '',
            )}
          >
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-white/5 text-lime-300">
              <Icon name={item.icon} className="h-4 w-4" />
            </span>
            <p className="mt-3 text-lg font-semibold leading-tight text-white">{item.value}</p>
            <p className="mt-0.5 text-xs text-zinc-400">{item.label}</p>
            {item.hint ? <p className="mt-1 text-xs text-zinc-500">{item.hint}</p> : null}
          </div>
        ))}
      </div>

      <p className="flex flex-wrap items-center gap-x-2 gap-y-1 text-sm text-zinc-400">
        <Icon name="info" className="h-4 w-4 text-zinc-500" />
        {TODAY_STATUS_TEXT[stats.today_status] ?? TODAY_STATUS_TEXT.pending}
        {stats.today_status === 'pending' ? (
          <Link to="/" className="font-medium text-lime-300 hover:text-lime-200">
            Перейти к вопросу
          </Link>
        ) : null}
      </p>
    </section>
  );
}
