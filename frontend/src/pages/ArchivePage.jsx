import { useState } from 'react';

import { list as listArchive } from '../api/archiveApi';
import { list as listCategories } from '../api/categoriesApi';
import { ArchiveCard } from '../components/archive/ArchiveCard';
import { ArchiveFilters } from '../components/archive/ArchiveFilters';
import { Button } from '../components/ui/Button';
import { Card } from '../components/ui/Card';
import { EmptyState } from '../components/ui/EmptyState';
import { ErrorState } from '../components/ui/ErrorState';
import { Pagination } from '../components/ui/Pagination';
import { Skeleton } from '../components/ui/Skeleton';
import { useAsync } from '../hooks/useAsync';
import { usePageTitle } from '../hooks/usePageTitle';

const PAGE_SIZE = 6;
const EMPTY_FILTERS = { category: '', dateFrom: '', dateTo: '' };

export function ArchivePage() {
  usePageTitle('Архив');

  const [filters, setFilters] = useState(EMPTY_FILTERS);
  const [page, setPage] = useState(1);
  const filtersKey = JSON.stringify({ filters, page });

  const categoriesAsync = useAsync(() => listCategories(), 'archive-categories');
  const archiveAsync = useAsync(
    () =>
      listArchive({
        page,
        pageSize: PAGE_SIZE,
        category: filters.category,
        dateFrom: filters.dateFrom,
        dateTo: filters.dateTo,
      }),
    filtersKey,
  );

  const categories = categoriesAsync.data ?? [];
  const hasActiveFilters = Boolean(filters.category || filters.dateFrom || filters.dateTo);

  const applyFilters = (nextFilters) => {
    setFilters(nextFilters);
    setPage(1);
  };

  const resetFilters = () => {
    setFilters(EMPTY_FILTERS);
    setPage(1);
  };

  return (
    <div className="container-page">
      <header className="mb-6">
        <h1 className="text-3xl font-semibold tracking-tight text-white">Архив вопросов</h1>
        <p className="mt-2 max-w-2xl text-zinc-400">
          Завершённые вопросы и их результаты. Проценты в архиве совпадают с результатами на
          странице вопроса.
        </p>
      </header>

      <div className="space-y-5">
        <ArchiveFilters
          categories={categories}
          value={filters}
          onSubmit={applyFilters}
          onReset={resetFilters}
          disabled={archiveAsync.status === 'loading'}
        />

        {archiveAsync.status === 'loading' ? <ArchiveSkeleton /> : null}

        {archiveAsync.status === 'error' ? (
          <ErrorState error={archiveAsync.error} onRetry={archiveAsync.reload} />
        ) : null}

        {archiveAsync.status === 'success' &&
        archiveAsync.data.items.length === 0 &&
        archiveAsync.data.total_pages > 0 ? (
          <EmptyState
            icon="alert"
            title="Страница не найдена"
            description="Запрошенная страница архива выходит за пределы доступных."
            action={
              <Button variant="secondary" onClick={() => setPage(1)}>
                На первую страницу
              </Button>
            }
          />
        ) : null}

        {archiveAsync.status === 'success' &&
        archiveAsync.data.items.length === 0 &&
        archiveAsync.data.total_pages === 0 ? (
          <EmptyState
            icon="calendar"
            title="За этот период вопросов нет"
            description={
              hasActiveFilters
                ? 'Попробуйте изменить фильтры или сбросить их.'
                : 'Завершённые вопросы появятся здесь после первых дней работы проекта.'
            }
            action={
              hasActiveFilters ? (
                <Button variant="secondary" onClick={resetFilters}>
                  Сбросить фильтры
                </Button>
              ) : null
            }
          />
        ) : null}

        {archiveAsync.status === 'success' && archiveAsync.data.items.length > 0 ? (
          <>
            <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
              {archiveAsync.data.items.map((item) => (
                <ArchiveCard key={item.id} item={item} />
              ))}
            </div>
            <Pagination
              page={archiveAsync.data.page}
              totalPages={archiveAsync.data.total_pages}
              onChange={setPage}
            />
          </>
        ) : null}
      </div>
    </div>
  );
}

function ArchiveSkeleton() {
  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2" aria-hidden="true">
      {Array.from({ length: PAGE_SIZE }).map((_, index) => (
        <Card key={index} className="space-y-4">
          <div className="flex justify-between">
            <Skeleton className="h-6 w-24" />
            <Skeleton className="h-6 w-28" />
          </div>
          <Skeleton className="h-6 w-4/5" />
          <div className="space-y-3">
            <Skeleton className="h-4 w-full" />
            <Skeleton className="h-4 w-3/4" />
          </div>
        </Card>
      ))}
    </div>
  );
}
