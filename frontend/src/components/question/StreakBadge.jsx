import { cn } from '../../utils/classes';
import { formatDays } from '../../utils/format';
import { Icon } from '../ui/Icon';

const CAPTIONS = {
  voted: 'Серия продлена сегодня',
  pending: 'Проголосуйте, чтобы продлить серию',
  no_question: 'Сегодня вопроса нет — серия не прервётся',
};

export function StreakBadge({ currentStreak = 0, todayStatus = 'pending', className }) {
  return (
    <div
      className={cn(
        'inline-flex items-center gap-3 rounded-2xl border border-lime-400/20 bg-lime-400/5 px-4 py-3',
        className,
      )}
    >
      <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-lime-400/10 text-lime-300">
        <Icon name="flame" className="h-5 w-5" />
      </span>
      <div>
        <p className="text-sm font-semibold text-zinc-100">{formatDays(currentStreak)}</p>
        <p className="text-xs text-zinc-400">{CAPTIONS[todayStatus] ?? CAPTIONS.pending}</p>
      </div>
    </div>
  );
}
