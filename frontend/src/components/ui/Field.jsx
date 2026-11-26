import { cn } from '../../utils/classes';

export function Field({ id, label, hint, error, required = false, children }) {
  return (
    <div className="space-y-1.5">
      <label htmlFor={id} className="block text-sm font-medium text-zinc-300">
        {label}
        {required ? <span className="ml-1 text-lime-300">*</span> : null}
      </label>
      {children}
      {error ? (
        <p id={`${id}-error`} className="text-sm text-red-300">
          {error}
        </p>
      ) : hint ? (
        <p id={`${id}-hint`} className="text-sm text-zinc-500">
          {hint}
        </p>
      ) : null}
    </div>
  );
}

export function TextInput({ invalid = false, className, ...rest }) {
  return (
    <input
      aria-invalid={invalid || undefined}
      className={cn('input-dark', invalid && 'border-red-400/60', className)}
      {...rest}
    />
  );
}

export function Textarea({ invalid = false, className, ...rest }) {
  return (
    <textarea
      aria-invalid={invalid || undefined}
      className={cn('input-dark min-h-24 resize-y', invalid && 'border-red-400/60', className)}
      {...rest}
    />
  );
}

export function Select({ invalid = false, className, children, ...rest }) {
  return (
    <select
      aria-invalid={invalid || undefined}
      className={cn('input-dark appearance-none pr-10', invalid && 'border-red-400/60', className)}
      {...rest}
    >
      {children}
    </select>
  );
}
