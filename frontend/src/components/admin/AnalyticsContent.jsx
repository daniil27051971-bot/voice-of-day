import { formatNumber } from '../../utils/format';
import { Badge } from '../ui/Badge';
import { Card } from '../ui/Card';

const STATUS_LABELS = {
  draft: 'Черновики',
  published: 'Опубликованы',
  archived: 'Архивные',
  pending: 'На модерации',
  approved: 'Одобрены',
  rejected: 'Отклонены',
};

const STATUS_TONES = {
  draft: 'neutral',
  published: 'lime',
  archived: 'red',
  pending: 'amber',
  approved: 'sky',
  rejected: 'red',
};

export function AnalyticsContent({ analytics }) {
  const { totals, activity_last_30_days: activity, popular_categories: popular } =
    analytics;

  const cards = [
    { label: 'Пользователи', value: formatNumber(totals.users) },
    { label: 'Голоса', value: formatNumber(totals.votes) },
    { label: 'Оценки', value: formatNumber(totals.feedback_count) },
    {
      label: 'Средняя оценка',
      value: totals.average_rating === null ? '—' : totals.average_rating.toFixed(1),
    },
  ];

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        {cards.map((card) => (
          <Card key={card.label} className="p-4">
            <p className="text-2xl font-semibold text-white">{card.value}</p>
            <p className="mt-1 text-sm text-zinc-400">{card.label}</p>
          </Card>
        ))}
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card>
          <h2 className="text-sm font-semibold uppercase tracking-wider text-zinc-400">
            Вопросы по статусам
          </h2>
          <ul className="mt-4 space-y-2">
            {Object.entries(totals.questions_by_status).map(([status, count]) => (
              <li key={status} className="flex items-center justify-between gap-3">
                <Badge tone={STATUS_TONES[status] ?? 'neutral'}>
                  {STATUS_LABELS[status] ?? status}
                </Badge>
                <span className="text-sm font-medium text-zinc-200">{count}</span>
              </li>
            ))}
          </ul>
        </Card>

        <Card>
          <h2 className="text-sm font-semibold uppercase tracking-wider text-zinc-400">
            Предложения по статусам
          </h2>
          <ul className="mt-4 space-y-2">
            {Object.entries(totals.suggestions_by_status).map(([status, count]) => (
              <li key={status} className="flex items-center justify-between gap-3">
                <Badge tone={STATUS_TONES[status] ?? 'neutral'}>
                  {STATUS_LABELS[status] ?? status}
                </Badge>
                <span className="text-sm font-medium text-zinc-200">{count}</span>
              </li>
            ))}
          </ul>
        </Card>
      </div>

      <Card className="overflow-hidden p-0">
        <div className="border-b border-white/5 p-5">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-zinc-400">
            Активность за 30 дней
          </h2>
        </div>
        <div className="max-h-96 overflow-y-auto">
          <table className="w-full text-sm">
            <thead className="sticky top-0 bg-ink-900 text-left text-xs uppercase tracking-wider text-zinc-500">
              <tr>
                <th className="px-5 py-3 font-medium">Дата</th>
                <th className="px-5 py-3 font-medium">Голосующие</th>
                <th className="px-5 py-3 font-medium">Голоса</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {activity.map((day) => (
                <tr key={day.date}>
                  <td className="px-5 py-2.5 text-zinc-300">{day.date}</td>
                  <td className="px-5 py-2.5 text-zinc-400">{day.voters}</td>
                  <td className="px-5 py-2.5 text-zinc-400">{day.votes}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>

      <Card className="p-0">
        <div className="border-b border-white/5 p-5">
          <h2 className="text-sm font-semibold uppercase tracking-wider text-zinc-400">
            Популярные категории
          </h2>
        </div>
        {popular.length === 0 ? (
          <p className="p-5 text-sm text-zinc-500">Пока нет голосов по категориям.</p>
        ) : (
          <ul className="divide-y divide-white/5">
            {popular.map((category) => (
              <li
                key={category.category_id}
                className="flex items-center justify-between gap-3 px-5 py-3"
              >
                <span className="text-sm text-zinc-200">{category.name}</span>
                <span className="text-sm text-zinc-400">
                  {formatNumber(category.votes)} голосов
                </span>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
