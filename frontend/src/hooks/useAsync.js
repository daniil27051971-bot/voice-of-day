import { useCallback, useEffect, useRef, useState } from 'react';

/**
 * Small data-fetching hook: loading / success / error + reload.
 * The loader is kept in a ref, so the request is repeated only when `key` or reload changes.
 */
export function useAsync(loader, key = 'default') {
  const loaderRef = useRef(loader);
  loaderRef.current = loader;

  const [state, setState] = useState({ status: 'loading', data: null, error: null });
  const [reloadKey, setReloadKey] = useState(0);

  const reload = useCallback(() => setReloadKey((value) => value + 1), []);

  useEffect(() => {
    let cancelled = false;
    setState({ status: 'loading', data: null, error: null });

    Promise.resolve()
      .then(() => loaderRef.current())
      .then((data) => {
        if (!cancelled) {
          setState({ status: 'success', data, error: null });
        }
      })
      .catch((error) => {
        if (!cancelled) {
          setState({ status: 'error', data: null, error });
        }
      });

    return () => {
      cancelled = true;
    };
  }, [key, reloadKey]);

  return { ...state, reload };
}
