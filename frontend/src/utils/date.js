export function toIsoDate(date) {
  return date.toISOString().slice(0, 10);
}

export function parseIsoDate(isoDate) {
  return new Date(`${isoDate}T00:00:00Z`);
}

export function todayIsoUtc(now = new Date()) {
  return toIsoDate(now);
}

export function addDaysIso(isoDate, days) {
  const date = parseIsoDate(isoDate);
  date.setUTCDate(date.getUTCDate() + days);
  return toIsoDate(date);
}

export function yesterdayIsoUtc(now = new Date()) {
  return addDaysIso(todayIsoUtc(now), -1);
}
