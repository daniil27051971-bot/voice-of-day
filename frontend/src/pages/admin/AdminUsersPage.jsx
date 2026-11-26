import { useState } from 'react';

import { changeUserRole, getUsers } from '../../api/adminApi';
import { Alert } from '../../components/ui/Alert';
import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { EmptyState } from '../../components/ui/EmptyState';
import { ErrorState } from '../../components/ui/ErrorState';
import { Field, Select, TextInput } from '../../components/ui/Field';
import { Pagination } from '../../components/ui/Pagination';
import { Skeleton } from '../../components/ui/Skeleton';
import { useAuth } from '../../context/auth';
import { useAsync } from '../../hooks/useAsync';
import { usePageTitle } from '../../hooks/usePageTitle';
import { getErrorMessage } from '../../utils/errors';
import { formatDate } from '../../utils/format';

export function AdminUsersPage() {
  usePageTitle('Пользователи — админ-панель');

  const { user: currentUser } = useAuth();
  const [search, setSearch] = useState('');
  const [appliedSearch, setAppliedSearch] = useState('');
  const [roleFilter, setRoleFilter] = useState('');
  const [page, setPage] = useState(1);
  const [busyId, setBusyId] = useState(null);
  const [error, setError] = useState(null);
  const [notice, setNotice] = useState(null);

  const users = useAsync(
    () =>
      getUsers({
        page,
        page_size: 10,
        q: appliedSearch || undefined,
        role: roleFilter || undefined,
      }),
    `${page}-${appliedSearch}-${roleFilter}`,
  );

  const changeRole = async (target, role) => {
    setBusyId(target.id);
    setError(null);
    setNotice(null);
    try {
      await changeUserRole(target.id, role);
      setNotice(`Роль пользователя ${target.username} изменена`);
      users.reload();
    } catch (roleError) {
      setError(roleError);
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
          Пользователи
        </h1>
        <p className="mt-2 text-sm text-zinc-400">
          Список пользователей и управление ролями. Свою роль изменить нельзя.
        </p>
      </header>

      {notice ? <Alert tone="success" className="mb-4" title={notice} /> : null}
      {error ? (
        <Alert tone="error" className="mb-4">
          {getErrorMessage(error)}
        </Alert>
      ) : null}

      <Card className="mb-4 p-4">
        <form
          className="flex flex-wrap items-end gap-3"
          onSubmit={(event) => {
            event.preventDefault();
            setAppliedSearch(search.trim());
            setPage(1);
          }}
        >
          <Field id="admin-user-search" label="Поиск" className="min-w-56 flex-1">
            <TextInput
              id="admin-user-search"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
              placeholder="Email или username"
            />
          </Field>
          <Field id="admin-user-role-filter" label="Роль">
            <Select
              id="admin-user-role-filter"
              value={roleFilter}
              onChange={(event) => {
                setRoleFilter(event.target.value);
                setPage(1);
              }}
              className="w-auto min-w-36"
            >
              <option value="">Все роли</option>
              <option value="user">Пользователи</option>
              <option value="admin">Администраторы</option>
            </Select>
          </Field>
          <Button type="submit" variant="secondary">
            Найти
          </Button>
        </form>
      </Card>

      {users.status === 'loading' ? (
        <div className="space-y-3">
          {Array.from({ length: 4 }).map((_, index) => (
            <Skeleton key={index} className="h-16 rounded-2xl" />
          ))}
        </div>
      ) : null}

      {users.status === 'error' ? (
        <ErrorState error={users.error} onRetry={users.reload} />
      ) : null}

      {users.status === 'success' && users.data.items.length === 0 ? (
        <EmptyState
          icon="users"
          title="Пользователи не найдены"
          description="Измените поиск или фильтр по роли."
        />
      ) : null}

      {users.status === 'success' && users.data.items.length > 0 ? (
        <Card className="overflow-hidden p-0">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[42rem] text-sm">
              <thead className="border-b border-white/5 bg-white/[0.02] text-left text-xs uppercase tracking-wider text-zinc-500">
                <tr>
                  <th className="px-4 py-3 font-medium">Пользователь</th>
                  <th className="px-4 py-3 font-medium">Роль</th>
                  <th className="px-4 py-3 font-medium">Голоса</th>
                  <th className="px-4 py-3 font-medium">Регистрация</th>
                  <th className="px-4 py-3 text-right font-medium">Действие</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/5">
                {users.data.items.map((user) => {
                  const isSelf = user.id === currentUser?.id;
                  return (
                    <tr key={user.id}>
                      <td className="px-4 py-3">
                        <p className="font-medium text-zinc-100">
                          {user.username}
                          {isSelf ? <span className="ml-2 text-xs text-zinc-500">(вы)</span> : null}
                        </p>
                        <p className="text-xs text-zinc-500">{user.email}</p>
                      </td>
                      <td className="px-4 py-3">
                        <Badge tone={user.role === 'admin' ? 'lime' : 'neutral'}>
                          {user.role === 'admin' ? 'Администратор' : 'Пользователь'}
                        </Badge>
                      </td>
                      <td className="px-4 py-3 text-zinc-400">{user.votes_count}</td>
                      <td className="px-4 py-3 text-zinc-400">
                        {formatDate(user.created_at.slice(0, 10))}
                      </td>
                      <td className="px-4 py-3 text-right">
                        {isSelf ? (
                          <span className="text-xs text-zinc-500">Своя роль</span>
                        ) : (
                          <Button
                            variant="secondary"
                            size="sm"
                            disabled={busyId === user.id}
                            onClick={() =>
                              changeRole(
                                user,
                                user.role === 'admin' ? 'user' : 'admin',
                              )
                            }
                          >
                            {user.role === 'admin'
                              ? 'Снять администратора'
                              : 'Сделать администратором'}
                          </Button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </Card>
      ) : null}

      {users.status === 'success' ? (
        <Pagination
          page={users.data.page}
          totalPages={users.data.total_pages}
          onChange={setPage}
          className="mt-4"
        />
      ) : null}
    </div>
  );
}
