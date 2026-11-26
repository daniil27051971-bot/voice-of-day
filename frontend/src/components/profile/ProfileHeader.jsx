import { Link } from 'react-router-dom';

import { formatDate } from '../../utils/format';
import { Badge } from '../ui/Badge';
import { Button } from '../ui/Button';
import { Card } from '../ui/Card';
import { Icon } from '../ui/Icon';

export function ProfileHeader({ user }) {
  const initials = user.username.slice(0, 2).toUpperCase();
  const isAdmin = user.role === 'admin';

  return (
    <Card className="flex flex-col gap-5 sm:flex-row sm:items-center sm:justify-between">
      <div className="flex items-center gap-4">
        <span className="flex h-14 w-14 shrink-0 items-center justify-center rounded-2xl bg-lime-400/15 text-lg font-bold text-lime-300">
          {initials}
        </span>
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h1 className="truncate text-xl font-semibold text-white">{user.username}</h1>
            <Badge tone={isAdmin ? 'lime' : 'neutral'}>
              {isAdmin ? 'Администратор' : 'Пользователь'}
            </Badge>
          </div>
          <p className="truncate text-sm text-zinc-400">{user.email}</p>
          <p className="mt-1 text-xs text-zinc-500">
            С нами с {formatDate(user.created_at.slice(0, 10))}
          </p>
        </div>
      </div>

      <Button as={Link} to="/suggestions" variant="secondary" size="sm" className="shrink-0">
        <Icon name="plus" className="h-4 w-4" />
        Предложить вопрос
      </Button>
    </Card>
  );
}
