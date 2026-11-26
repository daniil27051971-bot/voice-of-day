import { Link } from 'react-router-dom';

import { Button } from '../ui/Button';
import { Icon } from '../ui/Icon';

function withNext(path, next) {
  return next ? `${path}?next=${encodeURIComponent(next)}` : path;
}

export function GuestPrompt({ next = '/', className = '' }) {
  return (
    <div
      role="status"
      className={`flex flex-col gap-4 rounded-2xl border border-lime-400/25 bg-lime-400/5 p-5 sm:flex-row sm:items-center sm:justify-between ${className}`}
    >
      <div className="flex gap-3">
        <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-lime-400/10 text-lime-300">
          <Icon name="user" className="h-5 w-5" />
        </span>
        <div>
          <p className="font-semibold text-zinc-100">Войдите, чтобы проголосовать</p>
          <p className="mt-1 text-sm text-zinc-400">
            Один голос на вопрос. После входа вы вернётесь на эту страницу.
          </p>
        </div>
      </div>
      <div className="flex shrink-0 flex-col gap-2 sm:flex-row">
        <Button as={Link} to={withNext('/login', next)} size="sm">
          Войти
        </Button>
        <Button as={Link} to={withNext('/register', next)} variant="secondary" size="sm">
          Регистрация
        </Button>
      </div>
    </div>
  );
}
