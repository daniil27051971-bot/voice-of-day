import { Link } from 'react-router-dom';

import { getErrorMessage } from '../../utils/errors';
import { formatShortDate } from '../../utils/format';
import { Alert } from '../ui/Alert';
import { Badge } from '../ui/Badge';
import { Button } from '../ui/Button';
import { Card } from '../ui/Card';
import { EmptyState } from '../ui/EmptyState';
import { Pagination } from '../ui/Pagination';
import { SkeletonText } from '../ui/Skeleton';

const RESULT_META = {
  with_majority: { label: 'С большинством', tone: 'lime' },
  against_majority: { label: 'Против большинства', tone: 'amber' },
  pending: { label: 'Сегодня', tone: 'sky' },
};

export function VoteHistory({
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
        <h2 className="text-lg font-semibold text-white">История голосов</h2>
      </div>

      {status === 'loading' ? (
        <div className="mt-5 space-y-5">
          {Array.from({ length: 4 }).map((_, index) => (
            <div key={index} className="space-y-2">
              <SkeletonText lines={2} />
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
            icon="list"
            title="Пока нет голосов"
            description="Проголосуйте в первом вопросе — здесь появится история."
            action={
              <Button as={Link} to="/" size="sm">
                К вопросу дня
              </Button>
            }
          />
        </div>
      ) : null}

      {status === 'success' && items.length > 0 ? (
        <ul className="mt-3 divide-y divide-white/5">
          {items.map((item) => {
            const meta = RESULT_META[item.result] ?? RESULT_META.pending;
            return (
              <li
                key={`${item.question_id}-${item.option_id}`}
                className="grid grid-cols-1 gap-2 py-4 sm:grid-cols-[6rem_1fr_auto] sm:items-center sm:gap-4"
              >
                <span className="text-sm text-zinc-500">{formatShortDate(item.publish_date)}</span>

                <div className="min-w-0">
                  <Link
                    to={`/questions/${item.slug}`}
                    className="font-medium text-zinc-100 hover:text-lime-300"
                  >
                    {item.title}
                  </Link>
                  <p className="mt-0.5 text-sm text-zinc-400">
                    Ваш выбор: <span className="text-zinc-300">{item.option_text}</span>
                  </p>
                </div>

                <Badge tone={meta.tone}>{meta.label}</Badge>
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
