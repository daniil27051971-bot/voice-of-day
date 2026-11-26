import { Button } from '../ui/Button';
import { Spinner } from '../ui/Spinner';

export function VoteButton({ onClick, disabled = false, loading = false }) {
  return (
    <Button size="lg" onClick={onClick} disabled={disabled || loading} className="w-full sm:w-auto sm:min-w-56">
      {loading ? <Spinner className="h-5 w-5" label="Отправка голоса" /> : null}
      {loading ? 'Отправляем…' : 'Проголосовать'}
    </Button>
  );
}
