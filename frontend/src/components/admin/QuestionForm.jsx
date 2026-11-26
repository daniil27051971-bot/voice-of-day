import { useState } from 'react';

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

function blankOptions() {
  return ['', ''];
}

export function QuestionForm({ categories, initial, onSave, onCancel, isSaving, error }) {
  const [title, setTitle] = useState(initial?.title ?? '');
  const [categoryId, setCategoryId] = useState(
    initial?.category?.id ? String(initial.category.id) : '',
  );
  const [slug, setSlug] = useState(initial?.slug ?? '');
  const [publishDate, setPublishDate] = useState(initial?.publish_date ?? '');
  const [options, setOptions] = useState(
    initial?.options?.length ? initial.options.map((option) => option.text) : blankOptions(),
  );
  const [errors, setErrors] = useState({});

  const updateOption = (index, value) => {
    setOptions((current) =>
      current.map((option, position) => (position === index ? value : option)),
    );
  };

  const addOption = () => {
    setOptions((current) => (current.length < 4 ? [...current, ''] : current));
  };

  const removeOption = (index) => {
    setOptions((current) =>
      current.length > 2 ? current.filter((_, position) => position !== index) : current,
    );
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    const nextErrors = {};
    const titleError = validateQuestionTitle(title);
    if (titleError) {
      nextErrors.title = titleError;
    }
    if (!categoryId) {
      nextErrors.categoryId = 'Выберите категорию';
    }

    const trimmedOptions = options.map((option) => option.trim());
    trimmedOptions.forEach((option, index) => {
      const optionError = validateOptionText(option);
      if (optionError) {
        nextErrors[`option-${index}`] = optionError;
      }
    });

    if (!nextErrors['option-0'] && !nextErrors['option-1']) {
      const uniqueError = validateOptionsUniqueness(trimmedOptions);
      if (uniqueError) {
        nextErrors.options = uniqueError;
      }
    }

    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      return;
    }

    onSave({
      title: title.trim(),
      category_id: Number(categoryId),
      options: trimmedOptions,
      slug: slug.trim() || null,
      publish_date: publishDate || null,
    });
  };

  return (
    <Card className="mb-5">
      <h2 className="text-lg font-semibold text-white">
        {initial ? 'Редактирование вопроса' : 'Новый вопрос'}
      </h2>

      <form onSubmit={handleSubmit} noValidate className="mt-4 space-y-4">
        <Field id="admin-question-title" label="Заголовок" required error={errors.title}>
          <TextInput
            id="admin-question-title"
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            maxLength={200}
            invalid={Boolean(errors.title)}
          />
        </Field>

        <div className="grid gap-4 sm:grid-cols-2">
          <Field id="admin-question-category" label="Категория" required error={errors.categoryId}>
            <Select
              id="admin-question-category"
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

          <Field
            id="admin-question-date"
            label="Дата публикации"
            hint="Можно оставить пустой для черновика"
          >
            <TextInput
              id="admin-question-date"
              type="date"
              value={publishDate}
              onChange={(event) => setPublishDate(event.target.value)}
            />
          </Field>
        </div>

        <Field
          id="admin-question-slug"
          label="Slug"
          hint="Необязательно. Если пусто — будет сгенерирован q-xxxxxxxx"
        >
          <TextInput
            id="admin-question-slug"
            value={slug}
            onChange={(event) => setSlug(event.target.value)}
            maxLength={80}
            placeholder="q-a1b2c3d4"
          />
        </Field>

        <fieldset className="space-y-3">
          <legend className="text-sm font-medium text-zinc-300">
            Варианты ответа <span className="text-lime-300">*</span>
          </legend>

          {options.map((option, index) => (
            <div key={index} className="flex items-start gap-2">
              <div className="min-w-0 flex-1">
                <Field
                  id={`admin-option-${index}`}
                  label={`Вариант ${index + 1}`}
                  error={errors[`option-${index}`]}
                >
                  <TextInput
                    id={`admin-option-${index}`}
                    value={option}
                    onChange={(event) => updateOption(index, event.target.value)}
                    maxLength={100}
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
          ) : null}
        </fieldset>

        {error ? <Alert tone="error">{getErrorMessage(error)}</Alert> : null}

        <div className="flex flex-col gap-2 border-t border-white/5 pt-4 sm:flex-row sm:justify-end">
          <Button variant="secondary" onClick={onCancel}>
            Отмена
          </Button>
          <Button type="submit" disabled={isSaving}>
            {isSaving ? 'Сохраняем…' : 'Сохранить'}
          </Button>
        </div>
      </form>
    </Card>
  );
}
