import { useState } from 'react';

import { create as createSuggestion } from '../../api/suggestionsApi';
import { cn } from '../../utils/classes';
import { getErrorMessage } from '../../utils/errors';
import {
  validateOptionText,
  validateOptionsUniqueness,
  validateQuestionTitle,
} from '../../utils/validation';
import { Alert } from '../ui/Alert';
import { Button } from '../ui/Button';
import { Card } from '../ui/Card';
import { Field, Select, TextInput } from '../ui/Field';
import { Icon } from '../ui/Icon';

export function SuggestionForm({ categories, onCreated }) {
  const [title, setTitle] = useState('');
  const [categoryId, setCategoryId] = useState('');
  const [options, setOptions] = useState(['', '']);
  const [errors, setErrors] = useState({});
  const [submitError, setSubmitError] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const updateOption = (index, value) => {
    setOptions((current) => current.map((option, position) => (position === index ? value : option)));
  };

  const addOption = () => {
    setOptions((current) => (current.length < 4 ? [...current, ''] : current));
  };

  const removeOption = (index) => {
    setOptions((current) =>
      current.length > 2 ? current.filter((_, position) => position !== index) : current,
    );
  };

  const validate = () => {
    const nextErrors = {};

    const titleError = validateQuestionTitle(title);
    if (titleError) {
      nextErrors.title = titleError;
    }

    if (!categoryId) {
      nextErrors.categoryId = 'Выберите категорию';
    }

    const trimmed = options.map((option) => option.trim());
    trimmed.forEach((option, index) => {
      const optionError = validateOptionText(option);
      if (optionError) {
        nextErrors[`option-${index}`] = optionError;
      }
    });

    if (!nextErrors['option-0'] && !nextErrors['option-1']) {
      const uniquenessError = validateOptionsUniqueness(trimmed);
      if (uniquenessError) {
        nextErrors.options = uniquenessError;
      }
    }

    return nextErrors;
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    const nextErrors = validate();
    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      return;
    }

    setIsSubmitting(true);
    setSubmitError(null);

    try {
      const suggestion = await createSuggestion({
        title: title.trim(),
        categoryId: Number(categoryId),
        options: options.map((option) => option.trim()),
      });
      onCreated(suggestion);
    } catch (error) {
      setSubmitError(getErrorMessage(error));
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <Card>
      <h2 className="text-lg font-semibold text-white">Новый вопрос</h2>
      <p className="mt-1 text-sm text-zinc-400">
        После модерации вопрос может стать вопросом дня. Отправить можно до пяти предложений в час.
      </p>

      <form onSubmit={handleSubmit} noValidate className="mt-5 space-y-5">
        <Field
          id="suggestion-title"
          label="Текст вопроса"
          required
          hint={`${title.trim().length}/200 символов`}
          error={errors.title}
        >
          <TextInput
            id="suggestion-title"
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            maxLength={200}
            placeholder="Например: Что вы выберете на завтрак?"
            invalid={Boolean(errors.title)}
          />
        </Field>

        <Field id="suggestion-category" label="Категория" required error={errors.categoryId}>
          <Select
            id="suggestion-category"
            value={categoryId}
            onChange={(event) => setCategoryId(event.target.value)}
            invalid={Boolean(errors.categoryId)}
          >
            <option value="">Выберите категорию</option>
            {categories.map((category) => (
              <option key={category.id} value={category.id}>
                {category.name}
              </option>
            ))}
          </Select>
        </Field>

        <fieldset className="space-y-3">
          <legend className="text-sm font-medium text-zinc-300">
            Варианты ответа <span className="text-lime-300">*</span>
          </legend>
          <p className="text-sm text-zinc-500">От 2 до 4 вариантов, каждый до 100 символов.</p>

          {options.map((option, index) => (
            <div key={index} className="flex items-start gap-2">
              <div className="min-w-0 flex-1">
                <Field
                  id={`suggestion-option-${index}`}
                  label={`Вариант ${index + 1}`}
                  error={errors[`option-${index}`]}
                >
                  <TextInput
                    id={`suggestion-option-${index}`}
                    value={option}
                    onChange={(event) => updateOption(index, event.target.value)}
                    maxLength={100}
                    placeholder={index === 0 ? 'Первый вариант' : 'Второй вариант'}
                    invalid={Boolean(errors[`option-${index}`])}
                  />
                </Field>
              </div>
              {options.length > 2 ? (
                <Button
                  variant="ghost"
                  size="sm"
                  className="mt-7 shrink-0 text-zinc-500 hover:text-red-300"
                  onClick={() => removeOption(index)}
                  aria-label={`Удалить вариант ${index + 1}`}
                >
                  <Icon name="trash" className="h-4 w-4" />
                </Button>
              ) : null}
            </div>
          ))}

          {errors.options ? <p className="text-sm text-red-300">{errors.options}</p> : null}

          {options.length < 4 ? (
            <Button variant="secondary" size="sm" onClick={addOption}>
              <Icon name="plus" className="h-4 w-4" />
              Добавить вариант
            </Button>
          ) : (
            <p className="text-xs text-zinc-500">Достигнут максимум — 4 варианта.</p>
          )}
        </fieldset>

        {submitError ? <Alert tone="error">{submitError}</Alert> : null}

        <div
          className={cn(
            'flex flex-col gap-3 border-t border-white/5 pt-5',
            'sm:flex-row sm:items-center sm:justify-between',
          )}
        >
          <p className="text-xs text-zinc-500">
            Отправляя форму, вы подтверждаете, что вопрос нейтрален и не нарушает правила.
          </p>
          <Button type="submit" disabled={isSubmitting}>
            {isSubmitting ? 'Отправляем…' : 'Отправить предложение'}
          </Button>
        </div>
      </form>
    </Card>
  );
}
