import { parseIsoDate } from './date';

const dateFormatter = new Intl.DateTimeFormat('ru-RU', {
  day: 'numeric',
  month: 'long',
  year: 'numeric',
  timeZone: 'UTC',
});

const shortDateFormatter = new Intl.DateTimeFormat('ru-RU', {
  day: 'numeric',
  month: 'short',
  timeZone: 'UTC',
});

const weekdayDateFormatter = new Intl.DateTimeFormat('ru-RU', {
  weekday: 'long',
  day: 'numeric',
  month: 'long',
  timeZone: 'UTC',
});

const dateTimeFormatter = new Intl.DateTimeFormat('ru-RU', {
  day: 'numeric',
  month: 'long',
  year: 'numeric',
  hour: '2-digit',
  minute: '2-digit',
  timeZone: 'UTC',
});

const numberFormatter = new Intl.NumberFormat('ru-RU');

export function formatDate(isoDate) {
  return dateFormatter.format(parseIsoDate(isoDate));
}

export function formatShortDate(isoDate) {
  return shortDateFormatter.format(parseIsoDate(isoDate));
}

export function formatWeekdayDate(isoDate) {
  return weekdayDateFormatter.format(parseIsoDate(isoDate));
}

export function formatDateTime(isoDateTime) {
  return `${dateTimeFormatter.format(new Date(isoDateTime))} UTC`;
}

export function formatNumber(value) {
  return numberFormatter.format(value);
}

export function pluralizeRu(count, forms) {
  const absolute = Math.abs(count) % 100;
  const lastDigit = absolute % 10;

  if (absolute > 10 && absolute < 20) {
    return forms[2];
  }
  if (lastDigit > 1 && lastDigit < 5) {
    return forms[1];
  }
  if (lastDigit === 1) {
    return forms[0];
  }
  return forms[2];
}

export function formatVotes(count) {
  return `${formatNumber(count)} ${pluralizeRu(count, ['голос', 'голоса', 'голосов'])}`;
}

export function formatDays(count) {
  return `${formatNumber(count)} ${pluralizeRu(count, ['день', 'дня', 'дней'])}`;
}

export function formatPercent(percent) {
  return `${percent}%`;
}

export function formatShare(share) {
  if (share === null || share === undefined) {
    return '—';
  }
  return `${Math.round(share * 100)}%`;
}
