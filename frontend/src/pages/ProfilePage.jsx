import { useState } from 'react';

import { getMe } from '../api/authApi';
import { getMine } from '../api/suggestionsApi';
import { getAchievements, getStats, getVotes } from '../api/usersApi';
import { AchievementsGrid } from '../components/profile/AchievementsGrid';
import { MySuggestions } from '../components/profile/MySuggestions';
import { ProfileHeader } from '../components/profile/ProfileHeader';
import { StatsGrid } from '../components/profile/StatsGrid';
import { VoteHistory } from '../components/profile/VoteHistory';
import { AuthPrompt } from '../components/layout/AuthPrompt';
import { Card } from '../components/ui/Card';
import { ErrorState } from '../components/ui/ErrorState';
import { Skeleton } from '../components/ui/Skeleton';
import { useAsync } from '../hooks/useAsync';
import { usePageTitle } from '../hooks/usePageTitle';
import { isAuthError } from '../utils/errors';

const VOTES_PAGE_SIZE = 5;
const SUGGESTIONS_PAGE_SIZE = 5;

export function ProfilePage() {
  usePageTitle('Профиль');

  const [votesPage, setVotesPage] = useState(1);
  const [suggestionsPage, setSuggestionsPage] = useState(1);

  const profile = useAsync(async () => {
    const user = await getMe().catch((authError) => {
      if (isAuthError(authError)) {
        return null;
      }
      throw authError;
    });
    if (!user) {
      return { user: null };
    }
    const [stats, achievements] = await Promise.all([getStats(), getAchievements()]);
    return { user, stats, achievements };
  }, 'profile');

  const votes = useAsync(
    () => getVotes({ page: votesPage, pageSize: VOTES_PAGE_SIZE }),
    votesPage,
  );

  const suggestions = useAsync(
    () =>
      getMine({
        page: suggestionsPage,
        pageSize: SUGGESTIONS_PAGE_SIZE,
      }),
    suggestionsPage,
  );

  if (profile.status === 'loading') {
    return <ProfileSkeleton />;
  }

  if (profile.status === 'error') {
    return (
      <div className="container-page">
        <ErrorState error={profile.error} onRetry={profile.reload} />
      </div>
    );
  }

  if (!profile.data.user) {
    return (
      <div className="container-page max-w-2xl">
        <h1 className="sr-only">Профиль</h1>
        <AuthPrompt
          title="Профиль доступен после входа"
          description="Войдите, чтобы увидеть статистику, историю голосов и достижения."
          next="/profile"
        />
      </div>
    );
  }

  return (
    <div className="container-page space-y-6">
      <ProfileHeader user={profile.data.user} />
      <StatsGrid stats={profile.data.stats} />

      <VoteHistory
        items={votes.data?.items ?? []}
        status={votes.status}
        error={votes.error}
        reload={votes.reload}
        page={votes.data?.page ?? votesPage}
        totalPages={votes.data?.total_pages ?? 0}
        onPageChange={setVotesPage}
      />

      <MySuggestions
        items={suggestions.data?.items ?? []}
        status={suggestions.status}
        error={suggestions.error}
        reload={suggestions.reload}
        page={suggestions.data?.page ?? suggestionsPage}
        totalPages={suggestions.data?.total_pages ?? 0}
        onPageChange={setSuggestionsPage}
      />

      <AchievementsGrid achievements={profile.data.achievements} />
    </div>
  );
}

function ProfileSkeleton() {
  return (
    <div className="container-page space-y-6" aria-hidden="true">
      <Card className="flex items-center gap-4">
        <Skeleton className="h-14 w-14 rounded-2xl" />
        <div className="flex-1 space-y-2">
          <Skeleton className="h-6 w-40" />
          <Skeleton className="h-4 w-56" />
        </div>
      </Card>

      <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
        {Array.from({ length: 5 }).map((_, index) => (
          <Skeleton key={index} className="h-28 rounded-2xl" />
        ))}
      </div>

      <Card className="space-y-4">
        <Skeleton className="h-6 w-40" />
        {Array.from({ length: 4 }).map((_, index) => (
          <Skeleton key={index} className="h-12 w-full" />
        ))}
      </Card>
    </div>
  );
}
