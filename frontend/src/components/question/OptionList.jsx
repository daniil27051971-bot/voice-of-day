import { cn } from '../../utils/classes';
import { Icon } from '../ui/Icon';

export function OptionList({ options, selectedId, onSelect, disabled = false }) {
  return (
    <div className="space-y-3">
      {options.map((option) => {
        const selected = option.id === selectedId;

        return (
          <button
            key={option.id}
            type="button"
            onClick={() => onSelect(option.id)}
            disabled={disabled}
            aria-pressed={selected}
            className={cn(
              'group flex w-full items-center gap-3 rounded-2xl border px-4 py-4 text-left transition sm:px-5',
              'disabled:cursor-not-allowed disabled:opacity-60',
              selected
                ? 'border-lime-400 bg-lime-400/10 text-white shadow-lg shadow-lime-400/5'
                : 'border-white/10 bg-white/[0.03] text-zinc-200 hover:border-white/25 hover:bg-white/[0.06]',
            )}
          >
            <span
              aria-hidden="true"
              className={cn(
                'flex h-6 w-6 shrink-0 items-center justify-center rounded-full border transition',
                selected
                  ? 'border-lime-400 bg-lime-400 text-ink-950'
                  : 'border-white/25 text-transparent group-hover:border-white/50',
              )}
            >
              <Icon name="check" className="h-3.5 w-3.5" strokeWidth={2.4} />
            </span>
            <span className="text-base font-medium">{option.text}</span>
          </button>
        );
      })}
    </div>
  );
}
