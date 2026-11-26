import { Button } from './Button';
import { Icon } from './Icon';

export function Pagination({ page, totalPages, onChange, disabled = false, className = '' }) {
  if (!totalPages || totalPages <= 1) {
    return null;
  }

  return (
    <nav aria-label="Пагинация" className={`flex items-center justify-between gap-3 ${className}`}>
      <Button
        variant="secondary"
        size="sm"
        disabled={disabled || page <= 1}
        onClick={() => onChange(page - 1)}
        aria-label="Предыдущая страница"
      >
        <Icon name="chevron-left" className="h-4 w-4" />
        <span className="hidden sm:inline">Назад</span>
      </Button>

      <p className="text-sm text-zinc-400" aria-live="polite">
        Страница <span className="font-semibold text-zinc-100">{page}</span> из {totalPages}
      </p>

      <Button
        variant="secondary"
        size="sm"
        disabled={disabled || page >= totalPages}
        onClick={() => onChange(page + 1)}
        aria-label="Следующая страница"
      >
        <span className="hidden sm:inline">Вперёд</span>
        <Icon name="chevron-right" className="h-4 w-4" />
      </Button>
    </nav>
  );
}
