import { Link } from 'react-router-dom';

import { getToday } from '../api/questionsApi';
import { getStats } from '../api/usersApi';
import { QuestionVote } from '../components/question/QuestionVote';
import { StreakBadge } from '../components/question/StreakBadge';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { EmptyState } from '../components/ui/EmptyState';
import { ErrorState } from '../components/ui/ErrorState';
import { Icon } from '../components/ui/Icon';
import { Skeleton } from '../components/ui/Skeleton';
import { useAuth } from '../context/auth';
import { useAsync } from '../hooks/useAsync';
import { usePageTitle } from '../hooks/usePageTitle';
import { formatWeekdayDate } from '../utils/format';
import { todayIsoUtc } from '../utils/date';

const RULES = [
  'Один вопрос каждый день.',
  'Один голос на вопрос — изменить нельзя.',
  'Результаты открываются после голоса.',
];

export function HomePage() {
  usePageTitle();

  const { user, status: authStatus } = useAuth();
  const { status, data, error, reload } = useAsync(
    () => getToday(),
    `home-${authStatus}-${user?.id ?? 'guest'}`,
  );
  const statsAsync = useAsync(
    () => (user ? getStats() : Promise.resolve(null)),
    `stats-${user?.id ?? 'guest'}`,
  );
  const isLoading = authStatus === 'loading' || status === 'loading';

  return (
    <div className="container-page">
      <h1 className="sr-only">Вопрос дня</h1>

      <header className="mb-6 flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-lime-300/80">
            Вопрос дня
          </p>
          <p className="mt-1 text-sm text-zinc-400">
            {formatWeekdayDate(todayIsoUtc())}
          </p>
        </div>
        <span className="inline-flex items-center gap-1.5 rounded-full border border-white/10 bg-white/5 px-3 py-1.5 text-xs text-zinc-400">
          <Icon name="clock" className="h-3.5 w-3.5" />
          Новый вопрос в 00:00 UTC
        </span>
      </header>

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,1fr)_20rem] lg:items-start">
        <div className="min-w-0 space-y-4">
          {isLoading ? <HomeSkeleton /> : null}

          {!isLoading && status === 'error' ? (
            <ErrorState error={error} onRetry={reload} />
          ) : null}

          {!isLoading && status === 'success' && !data ? (
            <EmptyState
              icon="calendar"
              title="Сегодня пока нет вопроса"
              description="Новый вопрос появится в 00:00 UTC. А пока можно посмотреть завершённые вопросы и их результаты."
              action={
                <Button as={Link} to="/archive">
                  Открыть архив
                </Button>
              }
            />
          ) : null}

          {!isLoading && status === 'success' && data ? (
            <>
              <QuestionVote
                key={`${data.id}-${data.has_voted}-${user?.id ?? 'guest'}`}
                question={data}
                isGuest={!user}
                next="/"
                headingLevel={2}
                onVoted={statsAsync.reload}
              />
              {user && statsAsync.status === 'success' && statsAsync.data ? (
                <StreakBadge
                  currentStreak={statsAsync.data.current_streak}
                  todayStatus={statsAsync.data.today_status}
                />
              ) : null}
            </>
          ) : null}
        </div>

        <HomeAside />
      </div>
    </div>
  );
}

function HomeSkeleton() {
  return (
    <Card>
      <div className="flex gap-2">
        <Skeleton className="h-6 w-28" />
        <Skeleton className="h-6 w-36" />
      </div>
      <Skeleton className="mt-5 h-9 w-4/5" />
      <div className="mt-6 space-y-3">
        {Array.from({ length: 3 }).map((_, index) => (
          <Skeleton key={index} className="h-14 w-full" />
        ))}
      </div>
      <Skeleton className="mt-6 h-12 w-48" />
    </Card>
  );
}

function HomeAside() {
  return (
    <aside className="space-y-4">
      <Card className="p-5">
        <div className="flex items-center gap-2 text-lime-300">
          <Icon name="clock" className="h-4 w-4" />
          <p className="text-sm font-semibold">Новый вопрос каждый день</p>
        </div>
        <p className="mt-3 text-3xl font-semibold tracking-tight text-white">
          00:00 <span className="text-base font-normal text-zinc-400">UTC</span>
        </p>
        <p className="mt-2 text-sm text-zinc-400">
          Следующий вопрос появится в полночь по UTC. До этого доступны архив и результаты
          прошлых дней.
        </p>
        <Button as={Link} to="/archive" variant="secondary" size="sm" className="mt-4 w-full">
          Открыть архив
        </Button>
      </Card>

      <Card className="p-5">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-zinc-400">
          Как это работает
        </h2>
        <ol className="mt-4 space-y-3">
          {RULES.map((rule, index) => (
            <li key={rule} className="flex gap-3 text-sm text-zinc-300">
              <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-lime-400/10 text-xs font-semibold text-lime-300">
                {index + 1}
              </span>
              <span>{rule}</span>
            </li>
          ))}
        </ol>
      </Card>

      <Card className="p-5">
        <h2 className="text-sm font-semibold text-white">Есть свой вопрос?</h2>
        <p className="mt-2 text-sm text-zinc-400">
          Предложите тему — лучшие вопросы попадут в следующие дни.
        </p>
        <Button as={Link} to="/suggestions" size="sm" className="mt-4 w-full">
          <Icon name="plus" className="h-4 w-4" />
          Предложить вопрос
        </Button>
      </Card>
    </aside>
  );
}
