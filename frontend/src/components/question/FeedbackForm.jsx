import { useState } from 'react';

import { create as createFeedback, getMine } from '../../api/feedbackApi';
import { cn } from '../../utils/classes';
import { getErrorMessage } from '../../utils/errors';
import { useAsync } from '../../hooks/useAsync';
import { Alert } from '../ui/Alert';
import { Button } from '../ui/Button';
import { Field, Textarea } from '../ui/Field';
import { Skeleton } from '../ui/Skeleton';

export function FeedbackForm({ questionId }) {
  const existing = useAsync(() => getMine(questionId), questionId);
  const [saved, setSaved] = useState(null);
  const [rating, setRating] = useState(null);
  const [isClear, setIsClear] = useState(null);
  const [comment, setComment] = useState('');
  const [errors, setErrors] = useState({});
  const [submitError, setSubmitError] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const feedback = saved ?? existing.data;

  const handleSubmit = async (event) => {
    event.preventDefault();

    const nextErrors = {};
    if (!rating) {
      nextErrors.rating = 'Поставьте оценку от 1 до 5';
    }
    if (isClear === null) {
      nextErrors.isClear = 'Ответьте, был ли вопрос понятен';
    }
    if (comment.trim().length > 500) {
      nextErrors.comment = 'Комментарий должен быть не длиннее 500 символов';
    }

    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      return;
    }

    setIsSubmitting(true);
    setSubmitError(null);

    try {
      const result = await createFeedback(questionId, {
        rating,
        isClear,
        comment,
      });
      setSaved(result);
    } catch (error) {
      setSubmitError(getErrorMessage(error));
    } finally {
      setIsSubmitting(false);
    }
  };

  if (existing.status === 'loading' && !saved) {
    return (
      <div className="space-y-3" aria-hidden="true">
        <Skeleton className="h-5 w-40" />
        <Skeleton className="h-11 w-64" />
        <Skeleton className="h-20 w-full" />
      </div>
    );
  }

  if (existing.status === 'error' && !saved) {
    return (
      <div className="space-y-3">
        <Alert tone="error">{getErrorMessage(existing.error)}</Alert>
        <Button variant="secondary" size="sm" onClick={existing.reload}>
          Повторить
        </Button>
      </div>
    );
  }

  if (feedback) {
    return (
      <div className="rounded-2xl border border-white/10 bg-white/[0.02] p-4">
        <p className="text-sm font-medium text-zinc-200">Вы уже оценили этот вопрос</p>
        <div className="mt-3 flex flex-wrap items-center gap-2">
          <span className="rounded-lg bg-lime-400/10 px-2.5 py-1 text-sm font-semibold text-lime-200">
            {feedback.rating} / 5
          </span>
          <span className="text-sm text-zinc-400">
            {feedback.is_clear ? 'Вопрос понятен' : 'Вопрос был непонятен'}
          </span>
        </div>
        {feedback.comment ? (
          <p className="mt-3 text-sm text-zinc-400">{feedback.comment}</p>
        ) : null}
        <p className="mt-2 text-xs text-zinc-500">Изменить оценку нельзя.</p>
      </div>
    );
  }

  return (
    <form onSubmit={handleSubmit} noValidate className="space-y-5">
      <fieldset>
        <legend className="text-sm font-medium text-zinc-300">
          Оцените вопрос <span className="text-lime-300">*</span>
        </legend>
        <div className="mt-2 flex gap-2">
          {[1, 2, 3, 4, 5].map((value) => (
            <button
              key={value}
              type="button"
              aria-pressed={rating === value}
              onClick={() => setRating(value)}
              className={cn(
                'h-11 w-11 rounded-xl border text-sm font-semibold transition',
                rating === value
                  ? 'border-lime-400 bg-lime-400 text-ink-950'
                  : 'border-white/10 bg-white/5 text-zinc-300 hover:border-white/25',
              )}
            >
              {value}
            </button>
          ))}
        </div>
        {errors.rating ? <p className="mt-1 text-sm text-red-300">{errors.rating}</p> : null}
      </fieldset>

      <fieldset>
        <legend className="text-sm font-medium text-zinc-300">
          Вопрос был понятен? <span className="text-lime-300">*</span>
        </legend>
        <div className="mt-2 flex gap-2">
          {[
            { value: true, label: 'Да' },
            { value: false, label: 'Нет' },
          ].map((option) => (
            <button
              key={option.label}
              type="button"
              aria-pressed={isClear === option.value}
              onClick={() => setIsClear(option.value)}
              className={cn(
                'rounded-xl border px-5 py-2.5 text-sm font-medium transition',
                isClear === option.value
                  ? 'border-lime-400 bg-lime-400/10 text-lime-200'
                  : 'border-white/10 bg-white/5 text-zinc-300 hover:border-white/25',
              )}
            >
              {option.label}
            </button>
          ))}
        </div>
        {errors.isClear ? <p className="mt-1 text-sm text-red-300">{errors.isClear}</p> : null}
      </fieldset>

      <Field
        id="feedback-comment"
        label="Комментарий"
        hint="Необязательно, до 500 символов"
        error={errors.comment}
      >
        <Textarea
          id="feedback-comment"
          value={comment}
          onChange={(event) => setComment(event.target.value)}
          maxLength={500}
          rows={3}
          placeholder="Что можно улучшить?"
          invalid={Boolean(errors.comment)}
        />
      </Field>

      {submitError ? <Alert tone="error">{submitError}</Alert> : null}

      <Button type="submit" disabled={isSubmitting}>
        {isSubmitting ? 'Отправляем…' : 'Отправить оценку'}
      </Button>
    </form>
  );
}
