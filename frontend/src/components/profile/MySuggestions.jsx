import { Link } from 'react-router-dom';

import { cn } from '../../utils/classes';
import { getErrorMessage } from '../../utils/errors';
import { formatDate } from '../../utils/format';
import { Alert } from '../ui/Alert';
import { Badge } from '../ui/Badge';
import { Button } from '../ui/Button';
import { Card } from '../ui/Card';
import { EmptyState } from '../ui/EmptyState';
import { Pagination } from '../ui/Pagination';
import { Skeleton } from '../ui/Skeleton';

const STATUS_META = {
  pending: { label: 'На модерации', tone: 'amber' },
  approved: { label: 'Одобрено', tone: 'sky' },
  rejected: { label: 'Отклонено', tone: 'red' },
  published: { label: 'Опубликовано', tone: 'lime' },
};

export function MySuggestions({
  items,
  status,
  error,
  reload,
  page,
  totalPages,
  onPageChange,
}) {
  return (
    <Card>
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-lg font-semibold text-white">Мои предложения</h2>
        <Link
          to="/suggestions"
          className="text-sm font-medium text-lime-300 hover:text-lime-200"
        >
          Предложить ещё
        </Link>
      </div>

      {status === 'loading' ? (
        <div className="mt-5 space-y-4" aria-hidden="true">
          {Array.from({ length: 2 }).map((_, index) => (
            <div key={index} className="space-y-2">
              <Skeleton className="h-5 w-2/3" />
              <Skeleton className="h-4 w-1/2" />
            </div>
          ))}
        </div>
      ) : null}

      {status === 'error' ? (
        <div className="mt-5 space-y-3">
          <Alert tone="error">{getErrorMessage(error)}</Alert>
          <Button variant="secondary" size="sm" onClick={reload}>
            Повторить
          </Button>
        </div>
      ) : null}

      {status === 'success' && items.length === 0 ? (
        <div className="mt-5">
          <EmptyState
            icon="message"
            title="Вы ещё не предлагали вопросы"
            description="Предложите свой вопрос — после модерации он может стать вопросом дня."
            action={
              <Button as={Link} to="/suggestions" size="sm">
                Предложить вопрос
              </Button>
            }
          />
        </div>
      ) : null}

      {status === 'success' && items.length > 0 ? (
        <ul className="mt-3 divide-y divide-white/5">
          {items.map((suggestion) => {
            const meta = STATUS_META[suggestion.status] ?? STATUS_META.pending;
            return (
              <li key={suggestion.id} className="py-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="font-medium text-zinc-100">{suggestion.title}</p>
                    <p className="mt-0.5 text-sm text-zinc-500">
                      {suggestion.category.name} ·{' '}
                      {formatDate(suggestion.created_at.slice(0, 10))}
                    </p>
                  </div>
                  <Badge tone={meta.tone}>{meta.label}</Badge>
                </div>

                <ul className="mt-2 flex flex-wrap gap-x-3 gap-y-1 text-sm text-zinc-400">
                  {suggestion.options.map((option) => (
                    <li key={option.position} className="flex gap-1">
                      <span className="text-zinc-600">{option.position}.</span>
                      {option.text}
                    </li>
                  ))}
                </ul>

                {suggestion.moderation_note ? (
                  <p
                    className={cn(
                      'mt-2 text-sm',
                      suggestion.status === 'rejected' ? 'text-red-300' : 'text-zinc-400',
                    )}
                  >
                    {suggestion.moderation_note}
                  </p>
                ) : null}

                {suggestion.question_slug ? (
                  <Link
                    to={`/questions/${suggestion.question_slug}`}
                    className="mt-2 inline-flex text-sm font-medium text-lime-300 hover:text-lime-200"
                  >
                    Открыть вопрос
                  </Link>
                ) : null}
              </li>
            );
          })}
        </ul>
      ) : null}

      {status === 'success' && totalPages > 1 ? (
        <Pagination
          page={page}
          totalPages={totalPages}
          onChange={onPageChange}
          className="mt-4 border-t border-white/5 pt-4"
        />
      ) : null}
    </Card>
  );
}
