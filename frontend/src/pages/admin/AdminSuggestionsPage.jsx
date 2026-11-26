import { useState } from 'react';

import {
  approveSuggestion,
  getSuggestions,
  rejectSuggestion,
} from '../../api/adminApi';
import { Alert } from '../../components/ui/Alert';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { EmptyState } from '../../components/ui/EmptyState';
import { ErrorState } from '../../components/ui/ErrorState';
import { Field, Select, Textarea } from '../../components/ui/Field';
import { Pagination } from '../../components/ui/Pagination';
import { Skeleton } from '../../components/ui/Skeleton';
import { useAsync } from '../../hooks/useAsync';
import { usePageTitle } from '../../hooks/usePageTitle';
import { getErrorMessage } from '../../utils/errors';
import { formatDate } from '../../utils/format';

const STATUS_META = {
  pending: { label: 'На модерации', tone: 'amber' },
  approved: { label: 'Одобрено', tone: 'sky' },
  rejected: { label: 'Отклонено', tone: 'red' },
  published: { label: 'Опубликовано', tone: 'lime' },
};

export function AdminSuggestionsPage() {
  usePageTitle('Предложения — админ-панель');

  const [statusFilter, setStatusFilter] = useState('pending');
  const [page, setPage] = useState(1);
  const [notes, setNotes] = useState({});
  const [busyId, setBusyId] = useState(null);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null);

  const suggestions = useAsync(
    () =>
      getSuggestions({
        page,
        page_size: 10,
        status: statusFilter || undefined,
      }),
    `${page}-${statusFilter}`,
  );

  const decide = async (suggestion, action) => {
    const note = (notes[suggestion.id] ?? '').trim();
    if (action === 'reject' && note.length < 3) {
      setError(new Error('Для отклонения нужен комментарий от 3 символов'));
      return;
    }

    setBusyId(suggestion.id);
    setError(null);
    setNotice(null);
    try {
      if (action === 'approve') {
        await approveSuggestion(suggestion.id, note || null);
        setNotice('Предложение одобрено, создан черновик вопроса');
      } else {
        await rejectSuggestion(suggestion.id, note);
        setNotice('Предложение отклонено');
      }
      setNotes((current) => ({ ...current, [suggestion.id]: '' }));
      suggestions.reload();
    } catch (actionError) {
      setError(actionError);
    } finally {
      setBusyId(null);
    }
  };

  return (
    <div>
      <header className="mb-6">
        <p className="text-xs font-semibold uppercase tracking-[0.2em] text-lime-300/80">
          Админ-панель
        </p>
        <h1 className="mt-1 text-2xl font-semibold tracking-tight text-white">
          Предложения
        </h1>
        <p className="mt-2 text-sm text-zinc-400">
          Одобрение создаёт черновик вопроса; отклонение требует комментарий.
        </p>
      </header>

      {notice ? <Alert tone="success" className="mb-4" title={notice} /> : null}
      {error ? (
        <Alert tone="error" className="mb-4">
          {getErrorMessage(error)}
        </Alert>
      ) : null}

      <Card className="mb-4 p-4">
        <Select
          aria-label="Фильтр по статусу"
          value={statusFilter}
          onChange={(event) => {
            setStatusFilter(event.target.value);
            setPage(1);
          }}
          className="w-auto min-w-44"
        >
          <option value="pending">На модерации</option>
          <option value="">Все предложения</option>
          <option value="approved">Одобренные</option>
          <option value="rejected">Отклонённые</option>
          <option value="published">Опубликованные</option>
        </Select>
      </Card>

      {suggestions.status === 'loading' ? (
        <div className="space-y-3">
          {Array.from({ length: 3 }).map((_, index) => (
            <Skeleton key={index} className="h-28 rounded-2xl" />
          ))}
        </div>
      ) : null}

      {suggestions.status === 'error' ? (
        <ErrorState error={suggestions.error} onRetry={suggestions.reload} />
      ) : null}

      {suggestions.status === 'success' && suggestions.data.items.length === 0 ? (
        <EmptyState
          icon="message"
          title="Предложений нет"
          description="Новые предложения появятся здесь после отправки пользователями."
        />
      ) : null}

      {suggestions.status === 'success' && suggestions.data.items.length > 0 ? (
        <div className="space-y-4">
          {suggestions.data.items.map((suggestion) => {
            const meta = STATUS_META[suggestion.status] ?? STATUS_META.pending;
            return (
              <Card key={suggestion.id}>
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="font-medium text-zinc-100">{suggestion.title}</p>
                    <p className="mt-1 text-sm text-zinc-500">
                      {suggestion.user.username} · {suggestion.category.name} ·{' '}
                      {formatDate(suggestion.created_at.slice(0, 10))}
                    </p>
                  </div>
                  <Badge tone={meta.tone}>{meta.label}</Badge>
                </div>

                <ul className="mt-3 flex flex-wrap gap-x-4 gap-y-1 text-sm text-zinc-400">
                  {suggestion.options.map((option) => (
                    <li key={option.position}>
                      {option.position}. {option.text}
                    </li>
                  ))}
                </ul>

                {suggestion.moderation_note ? (
                  <p className="mt-3 text-sm text-zinc-400">
                    Комментарий: {suggestion.moderation_note}
                  </p>
                ) : null}

                {suggestion.status === 'pending' ? (
                  <div className="mt-4 space-y-3 border-t border-white/5 pt-4">
                    <Field
                      id={`moderation-note-${suggestion.id}`}
                      label="Комментарий модератора"
                      hint="Обязателен при отклонении, 3–500 символов"
                    >
                      <Textarea
                        id={`moderation-note-${suggestion.id}`}
                        value={notes[suggestion.id] ?? ''}
                        onChange={(event) =>
                          setNotes((current) => ({
                            ...current,
                            [suggestion.id]: event.target.value,
                          }))
                        }
                        maxLength={500}
                        rows={2}
                      />
                    </Field>
                    <div className="flex flex-wrap gap-2">
                      <Button
                        size="sm"
                        disabled={busyId === suggestion.id}
                        onClick={() => decide(suggestion, 'approve')}
                      >
                        Одобрить
                      </Button>
                      <Button
                        variant="secondary"
                        size="sm"
                        disabled={busyId === suggestion.id}
                        onClick={() => decide(suggestion, 'reject')}
                      >
                        Отклонить
                      </Button>
                    </div>
                  </div>
                ) : null}

                {suggestion.question_id ? (
                  <p className="mt-3 text-sm text-zinc-500">
                    Связанный вопрос: #{suggestion.question_id}
                  </p>
                ) : null}
              </Card>
            );
          })}
        </div>
      ) : null}

      {suggestions.status === 'success' ? (
        <Pagination
          page={suggestions.data.page}
          totalPages={suggestions.data.total_pages}
          onChange={setPage}
          className="mt-4"
        />
      ) : null}
    </div>
  );
}
