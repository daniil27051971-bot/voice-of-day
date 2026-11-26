import { useState } from 'react';
import { Link } from 'react-router-dom';

import { getMe } from '../api/authApi';
import { list as listCategories } from '../api/categoriesApi';
import { AuthPrompt } from '../components/layout/AuthPrompt';
import { SuggestionForm } from '../components/suggestions/SuggestionForm';
import { Badge } from '../components/ui/Badge';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { EmptyState } from '../components/ui/EmptyState';
import { ErrorState } from '../components/ui/ErrorState';
import { Skeleton } from '../components/ui/Skeleton';
import { useAsync } from '../hooks/useAsync';
import { usePageTitle } from '../hooks/usePageTitle';
import { isAuthError } from '../utils/errors';

const REQUIREMENTS = [
  'Текст вопроса — от 10 до 200 символов.',
  'От 2 до 4 вариантов ответа.',
  'Каждый вариант — до 100 символов.',
  'Варианты не должны повторяться.',
  'Не более пяти предложений в час.',
];

const STATUSES = [
  { label: 'На модерации', tone: 'amber', text: 'Предложение ожидает решения администратора.' },
  { label: 'Одобрено', tone: 'sky', text: 'Из предложения создан черновик вопроса.' },
  { label: 'Опубликовано', tone: 'lime', text: 'Вопрос опубликован и стал вопросом дня.' },
  { label: 'Отклонено', tone: 'red', text: 'Администратор оставил комментарий с причиной.' },
];

export function SuggestionsPage() {
  usePageTitle('Предложить вопрос');

  const [created, setCreated] = useState(null);

  const { status, data, error, reload } = useAsync(async () => {
    const user = await getMe().catch((authError) => {
      if (isAuthError(authError)) {
        return null;
      }
      throw authError;
    });
    if (!user) {
      return { user: null, categories: [] };
    }
    const categories = await listCategories();
    return { user, categories };
  }, 'suggestions');

  return (
    <div className="container-page">
      <header className="mb-6">
        <h1 className="text-3xl font-semibold tracking-tight text-white">Предложить вопрос</h1>
        <p className="mt-2 max-w-2xl text-zinc-400">
          Придумайте нейтральный вопрос с вариантами ответа. После модерации он может стать
          вопросом дня.
        </p>
      </header>

      {status === 'loading' ? <PageSkeleton /> : null}

      {status === 'error' ? <ErrorState error={error} onRetry={reload} /> : null}

      {status === 'success' && !data.user ? (
        <div className="mx-auto max-w-2xl">
          <AuthPrompt
            title="Предложить вопрос может только пользователь"
            description="Войдите или зарегистрируйтесь, чтобы отправить свой вопрос на модерацию."
            next="/suggestions"
          />
        </div>
      ) : null}

      {status === 'success' && data.user && created ? (
        <CreatedPanel suggestion={created} onReset={() => setCreated(null)} />
      ) : null}

      {status === 'success' && data.user && !created ? (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,1fr)_20rem] lg:items-start">
          <div className="min-w-0">
            {data.categories.length === 0 ? (
              <EmptyState
                icon="tag"
                title="Категории пока не созданы"
                description="Администратор ещё не добавил категории. Без категории предложение отправить нельзя."
              />
            ) : (
              <SuggestionForm categories={data.categories} onCreated={setCreated} />
            )}
          </div>

          <SuggestionsAside />
        </div>
      ) : null}
    </div>
  );
}

function CreatedPanel({ suggestion, onReset }) {
  return (
    <Card className="mx-auto max-w-2xl text-center">
      <span className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-lime-400/10 text-lime-300">
        <svg viewBox="0 0 24 24" fill="none" aria-hidden="true" className="h-7 w-7">
          <path d="M5 13l4 4L19 7" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" />
        </svg>
      </span>
      <h2 className="mt-4 text-xl font-semibold text-white">Предложение отправлено</h2>
      <p className="mx-auto mt-2 max-w-md text-sm text-zinc-400">
        «{suggestion.title}» отправлено на модерацию.
      </p>
      <div className="mt-4 flex flex-wrap justify-center gap-2">
        <Badge tone="amber">На модерации</Badge>
        <Badge tone="neutral">{suggestion.category.name}</Badge>
      </div>
      <div className="mt-6 flex flex-col justify-center gap-2 sm:flex-row">
        <Button variant="secondary" onClick={onReset}>
          Предложить ещё
        </Button>
        <Button as={Link} to="/profile">
          В профиль
        </Button>
      </div>
    </Card>
  );
}

function SuggestionsAside() {
  return (
    <aside className="space-y-4">
      <Card className="p-5">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-zinc-400">
          Требования
        </h2>
        <ul className="mt-4 space-y-2.5">
          {REQUIREMENTS.map((requirement) => (
            <li key={requirement} className="flex gap-2.5 text-sm text-zinc-300">
              <span className="mt-0.5 text-lime-300" aria-hidden="true">
                •
              </span>
              <span>{requirement}</span>
            </li>
          ))}
        </ul>
      </Card>

      <Card className="p-5">
        <h2 className="text-sm font-semibold uppercase tracking-wider text-zinc-400">
          Статусы предложения
        </h2>
        <ul className="mt-4 space-y-3">
          {STATUSES.map((status) => (
            <li key={status.label}>
              <Badge tone={status.tone}>{status.label}</Badge>
              <p className="mt-1 text-sm text-zinc-500">{status.text}</p>
            </li>
          ))}
        </ul>
      </Card>
    </aside>
  );
}

function PageSkeleton() {
  return (
    <div className="grid grid-cols-1 gap-6 lg:grid-cols-[minmax(0,1fr)_20rem]" aria-hidden="true">
      <Card className="space-y-4">
        <Skeleton className="h-6 w-40" />
        <Skeleton className="h-12 w-full" />
        <Skeleton className="h-12 w-full" />
        <Skeleton className="h-12 w-full" />
        <Skeleton className="h-11 w-48" />
      </Card>
      <div className="space-y-4">
        <Skeleton className="h-48 rounded-3xl" />
        <Skeleton className="h-64 rounded-3xl" />
      </div>
    </div>
  );
}
