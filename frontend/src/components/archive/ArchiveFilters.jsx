import { useEffect, useState } from 'react';

import { yesterdayIsoUtc } from '../../utils/date';
import { validateDateRange } from '../../utils/validation';
import { Button } from '../ui/Button';
import { Card } from '../ui/Card';
import { Field, Select, TextInput } from '../ui/Field';
import { Icon } from '../ui/Icon';

const EMPTY_FILTERS = { category: '', dateFrom: '', dateTo: '' };

export function ArchiveFilters({ categories, value, onSubmit, onReset, disabled = false }) {
  const [draft, setDraft] = useState(value);
  const [rangeError, setRangeError] = useState(null);
  const maxDate = yesterdayIsoUtc();

  useEffect(() => {
    setDraft(value);
    setRangeError(null);
  }, [value]);

  const update = (field, fieldValue) => {
    setDraft((current) => ({ ...current, [field]: fieldValue }));
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    const error = validateDateRange(draft.dateFrom, draft.dateTo);
    if (error) {
      setRangeError(error);
      return;
    }
    setRangeError(null);
    onSubmit(draft);
  };

  const handleReset = () => {
    setDraft(EMPTY_FILTERS);
    setRangeError(null);
    onReset();
  };

  return (
    <Card className="p-5 sm:p-6">
      <form onSubmit={handleSubmit} className="space-y-4" noValidate>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <Field id="archive-category" label="Категория">
            <Select
              id="archive-category"
              value={draft.category}
              onChange={(event) => update('category', event.target.value)}
              disabled={disabled}
            >
              <option value="">Все категории</option>
              {categories.map((category) => (
                <option key={category.id} value={category.slug}>
                  {category.name}
                </option>
              ))}
            </Select>
          </Field>

          <Field id="archive-date-from" label="С даты">
            <TextInput
              id="archive-date-from"
              type="date"
              max={maxDate}
              value={draft.dateFrom}
              onChange={(event) => update('dateFrom', event.target.value)}
              disabled={disabled}
              invalid={Boolean(rangeError)}
            />
          </Field>

          <Field id="archive-date-to" label="По дату" error={rangeError}>
            <TextInput
              id="archive-date-to"
              type="date"
              max={maxDate}
              value={draft.dateTo}
              onChange={(event) => update('dateTo', event.target.value)}
              disabled={disabled}
              invalid={Boolean(rangeError)}
            />
          </Field>
        </div>

        <div className="flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between">
          <p className="text-xs text-zinc-500">
            По умолчанию — последние 60 дней. Сегодняшний вопрос в архив не попадает.
          </p>
          <div className="flex gap-2">
            <Button type="button" variant="ghost" size="sm" onClick={handleReset} disabled={disabled}>
              <Icon name="refresh" className="h-4 w-4" />
              Сбросить
            </Button>
            <Button type="submit" size="sm" disabled={disabled}>
              Показать
            </Button>
          </div>
        </div>
      </form>
    </Card>
  );
}
