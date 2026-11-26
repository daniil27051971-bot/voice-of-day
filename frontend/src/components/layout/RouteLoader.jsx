import { Spinner } from '../ui/Spinner';

export function RouteLoader() {
  return (
    <div className="flex min-h-[50vh] items-center justify-center">
      <Spinner className="h-8 w-8 text-lime-300" label="Загрузка страницы" />
    </div>
  );
}
