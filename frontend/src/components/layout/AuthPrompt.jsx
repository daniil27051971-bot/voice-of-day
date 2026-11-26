import { Link } from 'react-router-dom';

import { Button } from '../ui/Button';
import { EmptyState } from '../ui/EmptyState';

function withNext(path, next) {
  return next ? `${path}?next=${encodeURIComponent(next)}` : path;
}

export function AuthPrompt({
  title = 'Нужно войти',
  description = 'Этот раздел доступен только авторизованным пользователям.',
  next,
}) {
  return (
    <EmptyState
      icon="lock"
      title={title}
      description={description}
      action={
        <div className="flex flex-col gap-2 sm:flex-row">
          <Button as={Link} to={withNext('/login', next)}>
            Войти
          </Button>
          <Button as={Link} to={withNext('/register', next)} variant="secondary">
            Зарегистрироваться
          </Button>
        </div>
      }
    />
  );
}
