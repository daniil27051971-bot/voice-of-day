import { useState } from 'react';

import { getQuestionFeedback } from '../../api/adminApi';
import { useAsync } from '../../hooks/useAsync';
import { getErrorMessage } from '../../utils/errors';
import { formatDateTime, formatShare } from '../../utils/format';
import { Alert } from '../ui/Alert';
import { Button } from '../ui/Button';
import { Card } from '../ui/Card';
import { EmptyState } from '../ui/EmptyState';
import { Pagination } from '../ui/Pagination';
import { Skeleton } from '../ui/Skeleton';

export function FeedbackPanel({ question, onClose }) {
  const [page, setPage] = useState(1);
  const { status, data, error, reload } = useAsync(
    () => getQuestionFeedback(question.id, { page }),
    `${question.id}-${page}`,
  );

  return (
    <Card className="mb-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <h2 className="text-lg font-semibold text-white">Оценки вопроса</h2>
          <p className="mt-1 text-sm text-zinc-400">{question.title}</p>
        </div>
        <Button variant="ghost" size="sm" onClick={onClose}>
          Закрыть
        </Button>
      </div>

      {status === 'loading' ? (
        <div className="mt-4 space-y-3">
          <Skeleton className="h-20 w-full" />
          <Skeleton className="h-12 w-full" />
        </div>
      ) : null}

      {status === 'error' ? (
        <div className="mt-4 space-y-3">
          <Alert tone="error">{getErrorMessage(error)}</Alert>
          <Button variant="secondary" size="sm" onClick={reload}>
            Повторить
          </Button>
        </div>
      ) : null}

      {status === 'success' && data.summary.count === 0 ? (
        <div className="mt-4">
          <EmptyState
            icon="message"
            title="Пока нет оценок"
            description="Оценки появятся после голосования пользователей."
          />
        </div>
      ) : null}

      {status === 'success' && data.summary.count > 0 ? (
        <>
          <div className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
            {[
              ['Оценок', data.summary.count],
              ['Средняя', data.summary.average_rating],
              ['Положительных', formatShare(data.summary.positive_share)],
              ['Непонятных', formatShare(data.summary.unclear_share)],
            ].map(([label, value]) => (
              <div key={label} className="rounded-xl border border-white/10 p-3">
                <p className="text-lg font-semibold text-white">{value}</p>
                <p className="text-xs text-zinc-500">{label}</p>
              </div>
            ))}
          </div>

          <ul className="mt-4 divide-y divide-white/5">
            {data.items.map((item) => (
              <li key={`${item.username}-${item.created_at}`} className="py-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-sm font-medium text-zinc-200">
                    {item.username}
                  </span>
                  <span className="text-sm text-zinc-400">
                    {item.rating} / 5 · {item.is_clear ? 'понятен' : 'непонятен'}
                  </span>
                </div>
                {item.comment ? (
                  <p className="mt-1 text-sm text-zinc-400">{item.comment}</p>
                ) : null}
                <p className="mt-1 text-xs text-zinc-600">
                  {formatDateTime(item.created_at)}
                </p>
              </li>
            ))}
          </ul>

          <Pagination
            page={data.page}
            totalPages={data.total_pages}
            onChange={setPage}
            className="mt-4 border-t border-white/5 pt-4"
          />
        </>
      ) : null}
    </Card>
  );
}
