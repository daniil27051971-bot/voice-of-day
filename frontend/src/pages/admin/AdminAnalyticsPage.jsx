import { Link } from 'react-router-dom';

import { getAnalytics } from '../../api/adminApi';
import { AnalyticsContent } from '../../components/admin/AnalyticsContent';
import { Button } from '../../components/ui/Button';
import { ErrorState } from '../../components/ui/ErrorState';
import { Skeleton } from '../../components/ui/Skeleton';
import { useAsync } from '../../hooks/useAsync';
import { usePageTitle } from '../../hooks/usePageTitle';

export function AdminAnalyticsPage() {
  usePageTitle('Аналитика — админ-панель');
  const { status, data, error, reload } = useAsync(getAnalytics, 'admin-analytics');

  return (
    <div>
      <header className="mb-6 flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-lime-300/80">
            Админ-панель
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-white">Аналитика</h1>
          <p className="mt-2 text-sm text-zinc-400">
            Данные включают архивные вопросы; пользовательская статистика — нет.
          </p>
        </div>
        <Button as={Link} to="/admin" variant="secondary" size="sm">
          К обзору
        </Button>
      </header>

      {status === 'loading' ? (
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
            {Array.from({ length: 4 }).map((_, index) => (
              <Skeleton key={index} className="h-24 rounded-2xl" />
            ))}
          </div>
          <Skeleton className="h-64 rounded-3xl" />
        </div>
      ) : null}

      {status === 'error' ? <ErrorState error={error} onRetry={reload} /> : null}

      {status === 'success' ? <AnalyticsContent analytics={data} /> : null}
    </div>
  );
}
