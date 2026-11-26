import { useState } from 'react';

import {
  createCategory,
  deleteCategory,
  getCategories,
  updateCategory,
} from '../../api/adminApi';
import { Alert } from '../../components/ui/Alert';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { ConfirmDialog } from '../../components/ui/ConfirmDialog';
import { EmptyState } from '../../components/ui/EmptyState';
import { ErrorState } from '../../components/ui/ErrorState';
import { Field, TextInput } from '../../components/ui/Field';
import { Skeleton } from '../../components/ui/Skeleton';
import { useAsync } from '../../hooks/useAsync';
import { usePageTitle } from '../../hooks/usePageTitle';
import { getErrorMessage } from '../../utils/errors';

export function AdminCategoriesPage() {
  usePageTitle('Категории — админ-панель');

  const categories = useAsync(getCategories, 'admin-categories');
  const [editing, setEditing] = useState(null);
  const [name, setName] = useState('');
  const [slug, setSlug] = useState('');
  const [isSaving, setIsSaving] = useState(false);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null);
  const [deleting, setDeleting] = useState(null);

  const startCreate = () => {
    setEditing('new');
    setName('');
    setSlug('');
    setError(null);
    setNotice(null);
  };

  const startEdit = (category) => {
    setEditing(category.id);
    setName(category.name);
    setSlug(category.slug);
    setError(null);
    setNotice(null);
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setIsSaving(true);
    setError(null);

    try {
      if (editing === 'new') {
        await createCategory({ name, slug });
        setNotice('Категория создана');
      } else {
        await updateCategory(editing, { name, slug });
        setNotice('Категория обновлена');
      }
      setEditing(null);
      categories.reload();
    } catch (saveError) {
      setError(saveError);
    } finally {
      setIsSaving(false);
    }
  };

  const handleDelete = async () => {
    const current = deleting;
    setDeleting(null);
    setError(null);
    setNotice(null);
    try {
      await deleteCategory(current.id);
      setNotice('Категория удалена');
      categories.reload();
    } catch (deleteError) {
      setError(deleteError);
    }
  };

  return (
    <div>
      <header className="mb-6 flex flex-wrap items-end justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.2em] text-lime-300/80">
            Админ-панель
          </p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight text-white">Категории</h1>
          <p className="mt-2 text-sm text-zinc-400">
            Категорию с вопросами или предложениями удалить нельзя.
          </p>
        </div>
        <Button onClick={startCreate}>Новая категория</Button>
      </header>

      {notice ? <Alert tone="success" className="mb-4" title={notice} /> : null}
      {error ? (
        <Alert tone="error" className="mb-4">
          {getErrorMessage(error)}
        </Alert>
      ) : null}

      {editing ? (
        <Card className="mb-5">
          <h2 className="text-lg font-semibold text-white">
            {editing === 'new' ? 'Новая категория' : 'Редактирование категории'}
          </h2>
          <form onSubmit={handleSubmit} className="mt-4 space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <Field id="admin-category-name" label="Название" required>
                <TextInput
                  id="admin-category-name"
                  value={name}
                  onChange={(event) => setName(event.target.value)}
                  maxLength={50}
                />
              </Field>
              <Field id="admin-category-slug" label="Slug" required>
                <TextInput
                  id="admin-category-slug"
                  value={slug}
                  onChange={(event) => setSlug(event.target.value)}
                  maxLength={60}
                  placeholder="everyday"
                />
              </Field>
            </div>
            <div className="flex justify-end gap-2 border-t border-white/5 pt-4">
              <Button variant="secondary" onClick={() => setEditing(null)}>
                Отмена
              </Button>
              <Button type="submit" disabled={isSaving}>
                {isSaving ? 'Сохраняем…' : 'Сохранить'}
              </Button>
            </div>
          </form>
        </Card>
      ) : null}

      {categories.status === 'loading' ? (
        <div className="space-y-3">
          {Array.from({ length: 4 }).map((_, index) => (
            <Skeleton key={index} className="h-16 rounded-2xl" />
          ))}
        </div>
      ) : null}

      {categories.status === 'error' ? (
        <ErrorState error={categories.error} onRetry={categories.reload} />
      ) : null}

      {categories.status === 'success' && categories.data.length === 0 ? (
        <EmptyState
          icon="tag"
          title="Категорий пока нет"
          description="Создайте категорию, чтобы добавлять вопросы."
        />
      ) : null}

      {categories.status === 'success' && categories.data.length > 0 ? (
        <Card className="overflow-hidden p-0">
          <ul className="divide-y divide-white/5">
            {categories.data.map((category) => (
              <li
                key={category.id}
                className="flex flex-wrap items-center justify-between gap-3 px-5 py-4"
              >
                <div>
                  <p className="font-medium text-zinc-100">{category.name}</p>
                  <p className="text-sm text-zinc-500">
                    {category.slug} · вопросов: {category.questions_count}
                  </p>
                </div>
                <div className="flex gap-1.5">
                  <Button variant="ghost" size="sm" onClick={() => startEdit(category)}>
                    Правка
                  </Button>
                  <Button
                    variant="ghost"
                    size="sm"
                    className="text-red-300 hover:text-red-200"
                    onClick={() => setDeleting(category)}
                  >
                    Удалить
                  </Button>
                </div>
              </li>
            ))}
          </ul>
        </Card>
      ) : null}

      <ConfirmDialog
        open={Boolean(deleting)}
        title="Удалить категорию?"
        description="Удаление возможно только если категория не используется в вопросах и предложениях."
        confirmLabel="Удалить"
        tone="danger"
        onConfirm={handleDelete}
        onCancel={() => setDeleting(null)}
      />
    </div>
  );
}
