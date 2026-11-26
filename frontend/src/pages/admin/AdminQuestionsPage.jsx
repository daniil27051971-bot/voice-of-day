import { useState } from 'react';

import {
  archiveQuestion,
  createQuestion,
  deleteQuestion,
  getCategories,
  getQuestions,
  publishQuestion,
  updateQuestion,
} from '../../api/adminApi';
import { FeedbackPanel } from '../../components/admin/FeedbackPanel';
import { QuestionForm } from '../../components/admin/QuestionForm';
import { Alert } from '../../components/ui/Alert';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ConfirmDialog } from '../../components/ui/ConfirmDialog';
import { EmptyState } from '../../components/ui/EmptyState';
import { ErrorState } from '../../components/ui/ErrorState';
import { Pagination } from '../../components/ui/Pagination';
import { Select } from '../../components/ui/Field';
import { Skeleton } from '../../components/ui/Skeleton';
import { useAsync } from '../../hooks/useAsync';
import { usePageTitle } from '../../hooks/usePageTitle';
import { todayIsoUtc } from '../../utils/date';
import { getErrorMessage } from '../../utils/errors';
import { formatDate } from '../../utils/format';

const PAGE_SIZE = 10;

const STATUS_META = {
  draft: { label: 'Черновик', tone: 'neutral' },
  published: { label: 'Опубликован', tone: 'lime' },
  archived: { label: 'Архив', tone: 'red' },
};

export function AdminQuestionsPage() {
  usePageTitle('Вопросы — админ-панель');

  const [statusFilter, setStatusFilter] = useState('');
  const [categoryFilter, setCategoryFilter] = useState('');
  const [page, setPage] = useState(1);
  const [editing, setEditing] = useState(null);
  const [feedbackFor, setFeedbackFor] = useState(null);
  const [isSaving, setIsSaving] = useState(false);
  const [formError, setFormError] = useState(null);
  const [actionError, setActionError] = useState(null);
  const [notice, setNotice] = useState(null);
  const [confirm, setConfirm] = useState(null);

  const categories = useAsync(getCategories, 'admin-question-categories');
  const questions = useAsync(
    () =>
      getQuestions({
        page,
        page_size: PAGE_SIZE,
        status: statusFilter || undefined,
        category_id: categoryFilter || undefined,
      }),
    `${page}-${statusFilter}-${categoryFilter}`,
  );

  const categoryList = categories.data ?? [];

  const save = async (payload) => {
    setIsSaving(true);
    setFormError(null);
    try {
      if (editing?.id) {
        await updateQuestion(editing.id, payload);
        setNotice('Вопрос обновлён');
      } else {
        await createQuestion(payload);
        setNotice('Черновик создан');
      }
      setEditing(null);
      questions.reload();
    } catch (error) {
      setFormError(error);
    } finally {
      setIsSaving(false);
    }
  };

  const runAction = async (action, successMessage) => {
    setActionError(null);
    setNotice(null);
    try {
      await action();
      setNotice(successMessage);
      questions.reload();
    } catch (error) {
      setActionError(error);
    }
  };

  const handlePublish = (question) =>
    runAction(
      () => publishQuestion(question.id, question.publish_date || todayIsoUtc()),
      'Вопрос опубликован',
    );

  const handleArchive = (question) =>
    runAction(() => archiveQuestion(question.id), 'Вопрос архивирован');

  const handleDelete = (question) =>
    runAction(() => deleteQuestion(question.id), 'Черновик удалён');

  return (
    <div>
      <header className="mb-6 flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-lime-300/80">
            Админ-панель
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-white">Вопросы</h1>
          <p className="mt-2 text-sm text-zinc-400">
            Создание, правка, публикация, архивация и удаление черновиков.
          </p>
        </div>
        <Button
          onClick={() => {
            setEditing({ mode: 'new' });
            setFormError(null);
            setFeedbackFor(null);
          }}
        >
          Новый вопрос
        </Button>
      </header>

      {notice ? (
        <Alert tone="success" className="mb-4" title={notice} />
      ) : null}
      {actionError ? (
        <Alert tone="error" className="mb-4">
          {getErrorMessage(actionError)}
        </Alert>
      ) : null}

      {editing ? (
        <QuestionForm
          key={editing.id ?? 'new'}
          categories={categoryList}
          initial={editing.id ? editing : null}
          onSave={save}
          onCancel={() => setEditing(null)}
          isSaving={isSaving}
          error={formError}
        />
      ) : null}

      {feedbackFor ? (
        <FeedbackPanel question={feedbackFor} onClose={() => setFeedbackFor(null)} />
      ) : null}

      <Card className="mb-4 p-4">
        <div className="flex flex-wrap items-center gap-3">
          <Select
            aria-label="Фильтр по статусу"
            value={statusFilter}
            onChange={(event) => {
              setStatusFilter(event.target.value);
              setPage(1);
            }}
            className="w-auto min-w-40"
          >
            <option value="">Все статусы</option>
            <option value="draft">Черновики</option>
            <option value="published">Опубликованные</option>
            <option value="archived">Архивные</option>
          </Select>

          <Select
            aria-label="Фильтр по категории"
            value={categoryFilter}
            onChange={(event) => {
              setCategoryFilter(event.target.value);
              setPage(1);
            }}
            className="w-auto min-w-44"
          >
            <option value="">Все категории</option>
            {categoryList.map((category) => (
              <option key={category.id} value={category.id}>
                {category.name}
              </option>
            ))}
          </Select>
        </div>
      </Card>

      {questions.status === 'loading' ? (
        <div className="space-y-3">
          {Array.from({ length: 4 }).map((_, index) => (
            <Skeleton key={index} className="h-16 rounded-2xl" />
          ))}
        </div>
      ) : null}

      {questions.status === 'error' ? (
        <ErrorState error={questions.error} onRetry={questions.reload} />
      ) : null}

      {questions.status === 'success' && questions.data.items.length === 0 ? (
        <EmptyState
          icon="list"
          title="Вопросов нет"
          description="Создайте первый черновик или измените фильтры."
        />
      ) : null}

      {questions.status === 'success' && questions.data.items.length > 0 ? (
        <Card className="overflow-hidden p-0">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[52rem] text-sm">
              <thead className="border-b border-white/5 bg-white/[0.02] text-left text-xs uppercase tracking-wider text-zinc-500">
                <tr>
                  <th className="px-4 py-3 font-medium">Вопрос</th>
                  <th className="px-4 py-3 font-medium">Статус</th>
                  <th className="px-4 py-3 font-medium">Дата</th>
                  <th className="px-4 py-3 font-medium">Голоса</th>
                  <th className="px-4 py-3 text-right font-medium">Действия</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {questions.data.items.map((question) => {
                  const meta = STATUS_META[question.status] ?? STATUS_META.draft;
                  return (
                    <tr key={question.id} className="align-top">
                      <td className="max-w-xs px-4 py-3">
                        <p className="font-medium text-zinc-100">{question.title}</p>
                        <p className="mt-0.5 text-xs text-zinc-500">
                          {question.category.name} · {question.slug}
                        </p>
                      </td>
                      <td className="px-4 py-3">
                        <Badge tone={meta.tone}>{meta.label}</Badge>
                      </td>
                      <td className="px-4 py-3 text-zinc-400">
                        {question.publish_date ? formatDate(question.publish_date) : '—'}
                      </td>
                      <td className="px-4 py-3 text-zinc-400">{question.votes_count}</td>
                      <td className="px-4 py-3">
                        <div className="flex flex-wrap justify-end gap-1.5">
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => {
                              setEditing(question);
                              setFeedbackFor(null);
                              setFormError(null);
                            }}
                          >
                            Правка
                          </Button>
                          {question.status === 'draft' ? (
                            <Button
                              size="sm"
                              onClick={() => handlePublish(question)}
                            >
                              Опубликовать
                            </Button>
                          ) : null}
                          {question.status === 'published' ? (
                            <Button
                              variant="secondary"
                              size="sm"
                              onClick={() => setConfirm({ type: 'archive', question })}
                            >
                              В архив
                            </Button>
                          ) : null}
                          {question.status === 'draft' ? (
                            <Button
                              variant="ghost"
                              size="sm"
                              className="text-red-300 hover:text-red-200"
                              onClick={() => setConfirm({ type: 'delete', question })}
                            >
                              Удалить
                            </Button>
                          ) : null}
                          <Button
                            variant="ghost"
                            size="sm"
                            onClick={() => setFeedbackFor(question)}
                          >
                            Оценки
                          </Button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>
      ) : null}

      {questions.status === 'success' ? (
        <Pagination
          page={questions.data.page}
          totalPages={questions.data.total_pages}
          onChange={setPage}
          className="mt-4"
        />
      ) : null}

      <ConfirmDialog
        open={Boolean(confirm)}
        title={
          confirm?.type === 'archive' ? 'Архивировать вопрос?' : 'Удалить черновик?'
        }
        description={
          confirm?.type === 'archive'
            ? 'Вопрос исчезнет из публичной части и пользовательской статистики. Вернуть его нельзя.'
            : 'Черновик и его варианты будут удалены без возможности восстановления.'
        }
        confirmLabel={confirm?.type === 'archive' ? 'Архивировать' : 'Удалить'}
        tone={confirm?.type === 'archive' ? 'primary' : 'danger'}
        onConfirm={() => {
          const current = confirm;
          setConfirm(null);
          if (current?.type === 'archive') {
            handleArchive(current.question);
          } else if (current?.type === 'delete') {
            handleDelete(current.question);
          }
        }}
        onCancel={() => setConfirm(null)}
      />
    </div>
  );
}
