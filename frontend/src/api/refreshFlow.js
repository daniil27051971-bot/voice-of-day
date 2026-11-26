import { clearAccessToken, setAccessToken } from './tokenStore.js';

const RETRY_DELAY_MS = 1000;

/**
 * Single-flight refresh policy from ARCHITECTURE.md §4.3.
 * `requestRefresh` resolves to { ok: true, data } or { ok: false, code }.
 * The module never touches cookies: the browser does it.
 */
export function createRefreshFlow({
  requestRefresh,
  wait = (ms) => new Promise((resolve) => setTimeout(resolve, ms)),
  onSessionEnded,
}) {
  let inFlight = null;

  async function attempt() {
    try {
      return await requestRefresh();
    } catch {
      return { ok: false, code: 'network_error' };
    }
  }

  function endSession(code) {
    clearAccessToken();
    onSessionEnded?.(code);
    return { status: 'failed', code };
  }

  async function execute() {
    const first = await attempt();

    if (first.ok) {
      setAccessToken(first.data.access_token);
      return { status: 'success', data: first.data };
    }

    if (first.code === 'refresh_race') {
      await wait(RETRY_DELAY_MS);
      const second = await attempt();

      if (second.ok) {
        setAccessToken(second.data.access_token);
        return { status: 'success', data: second.data };
      }

      return endSession(second.code ?? 'refresh_failed');
    }

    return endSession(first.code ?? 'refresh_failed');
  }

  function refresh() {
    if (!inFlight) {
      inFlight = execute().finally(() => {
        inFlight = null;
      });
    }
    return inFlight;
  }

  return { refresh };
}
