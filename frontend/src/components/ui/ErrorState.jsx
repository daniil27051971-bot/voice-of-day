import { getErrorMessage } from '../../utils/errors';
import { cn } from '../../utils/classes';
import { Button } from './Button';
import { Icon } from './Icon';

export function ErrorState({ error, message, onRetry, headingLevel = 2, className }) {
  const Heading = headingLevel === 1 ? 'h1' : 'h2';

  return (
    <div
      role="alert"
      className={cn(
        'rounded-3xl border border-red-400/20 bg-red-500/5 px-6 py-12 text-center',
        className,
      )}
    >
      <span className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-red-500/10 text-red-300">
        <Icon name="alert" className="h-6 w-6" />
      </span>
      <Heading className="mt-4 text-lg font-semibold text-zinc-100">
        Не удалось загрузить данные
      </Heading>
      <p className="mx-auto mt-2 max-w-md text-sm text-zinc-400">
        {message || getErrorMessage(error)}
      </p>
      {onRetry ? (
        <div className="mt-6 flex justify-center">
          <Button variant="secondary" onClick={onRetry}>
            <Icon name="refresh" className="h-4 w-4" />
            Повторить
          </Button>
        </div>
      ) : null}
    </div>
  );
}
