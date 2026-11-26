import { Link } from 'react-router-dom';

import { Button } from '../components/ui/Button';
import { usePageTitle } from '../hooks/usePageTitle';

export function NotFoundPage() {
  usePageTitle('Страница не найдена');

  return (
    <div className="container-page max-w-2xl py-8 text-center">
      <p className="text-7xl font-bold tracking-tight text-lime-400/80 sm:text-8xl">404</p>
      <h1 className="mt-4 text-2xl font-semibold text-white sm:text-3xl">Страница не найдена</h1>
      <p className="mx-auto mt-3 max-w-md text-zinc-400">
        Такой страницы нет или ссылка устарела. Вернитесь к вопросу дня или посмотрите архив.
      </p>
      <div className="mt-8 flex flex-col justify-center gap-2 sm:flex-row">
        <Button as={Link} to="/">
          К вопросу дня
        </Button>
        <Button as={Link} to="/archive" variant="secondary">
          В архив
        </Button>
      </div>
    </div>
  );
}
