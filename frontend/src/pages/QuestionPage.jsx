import { Link, useParams } from 'react-router-dom';

import { getBySlug } from '../api/questionsApi';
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
import { getErrorCode } from '../utils/errors';

export function QuestionPage() {
  const { slug } = useParams();
  const { user, status: authStatus } = useAuth();

  const { status, data, error, reload } = useAsync(
    () => getBySlug(slug),
    `${slug}-${authStatus}-${user?.id ?? 'guest'}`,
  );
  const statsAsync = useAsync(
    () => (user ? getStats() : Promise.resolve(null)),
    `stats-${user?.id ?? 'guest'}`,
  );

  usePageTitle(status === 'success' ? data.title : 'Вопрос');

  const isLoading = authStatus === 'loading' || status === 'loading';

  if (isLoading) {
    return (
      <div className="container-page max-w-3xl">
        <Card>
          <Skeleton className="h-6 w-28" />
          <Skeleton className="mt-5 h-9 w-4/5" />
          <div className="mt-6 space-y-3">
            {Array.from({ length: 3 }).map((_, index) => (
              <Skeleton key={index} className="h-14 w-full" />
            ))}
          </div>
        </Card>
      </div>
    );
  }

  if (status === 'error' && getErrorCode(error) === 'question_not_found') {
    return (
      <div className="container-page max-w-3xl">
        <EmptyState
          headingLevel={1}
          icon="alert"
          title="Вопрос не найден"
          description="Возможно, он ещё не опубликован, уже archived или ссылка устарела."
          action={
            <div className="flex flex-col gap-2 sm:flex-row">
              <Button as={Link} to="/archive">
                Перейти в архив
              </Button>
              <Button as={Link} to="/" variant="secondary">
                На главную
              </Button>
            </div>
          }
        />
      </div>
    );
  }

  if (status === 'error') {
    return (
      <div className="container-page max-w-3xl">
        <ErrorState error={error} onRetry={reload} headingLevel={1} />
      </div>
    );
  }

  return (
    <div className="container-page max-w-3xl">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
        <Link
          to="/archive"
          className="inline-flex items-center gap-1 text-sm text-zinc-400 hover:text-lime-300"
        >
          <Icon name="arrow-left" className="h-4 w-4" />
          Все вопросы
        </Link>
        <span className="text-xs uppercase tracking-wider text-zinc-500">
          {data.voting_state === 'open' ? 'Вопрос дня' : 'Завершённый вопрос'}
        </span>
      </div>

      <QuestionVote
        key={`${data.id}-${data.has_voted}-${user?.id ?? 'guest'}`}
        question={data}
        isGuest={!user}
        next={`/questions/${data.slug}`}
        onVoted={statsAsync.reload}
      />

      {user && statsAsync.status === 'success' && statsAsync.data ? (
        <StreakBadge
          currentStreak={statsAsync.data.current_streak}
          todayStatus={statsAsync.data.today_status}
          className="mt-4"
        />
      ) : null}
    </div>
  );
}
