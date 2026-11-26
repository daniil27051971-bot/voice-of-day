export function getSafeNext(value, fallback = '/') {
  if (typeof value !== 'string') {
    return fallback;
  }
  if (!value.startsWith('/') || value.startsWith('//')) {
    return fallback;
  }
  return value;
}

export function buildAuthLink(path, next) {
  const safeNext = getSafeNext(next, '');
  return safeNext ? `${path}?next=${encodeURIComponent(safeNext)}` : path;
}
