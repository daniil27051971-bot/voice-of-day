import axios from 'axios';

import { createRefreshFlow } from './refreshFlow';
import { getAccessToken } from './tokenStore';

const api = axios.create({
  baseURL: '/api',
  withCredentials: true,
});

const refreshClient = axios.create({
  baseURL: '/api',
  withCredentials: true,
});

async function requestRefresh() {
  try {
    const response = await refreshClient.post('/auth/refresh');
    return { ok: true, data: response.data };
  } catch (error) {
    const code = error?.response?.data?.error?.code;
    return { ok: false, code: code ?? 'network_error' };
  }
}

export const refreshFlow = createRefreshFlow({
  requestRefresh,
  onSessionEnded: () => {
    window.dispatchEvent(new Event('auth:session-ended'));
  },
});

api.interceptors.request.use((config) => {
  const token = getAccessToken();
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    const authFlowUrls = ['/auth/login', '/auth/register', '/auth/refresh', '/auth/logout'];
    const isAuthFlowRequest = authFlowUrls.some((url) =>
      original?.url?.startsWith(url),
    );

    if (
      !original ||
      error.response?.status !== 401 ||
      original._retry ||
      isAuthFlowRequest
    ) {
      return Promise.reject(error);
    }

    original._retry = true;
    const result = await refreshFlow.refresh();

    if (result.status !== 'success') {
      return Promise.reject(error);
    }

    original.headers = {
      ...original.headers,
      Authorization: `Bearer ${getAccessToken()}`,
    };

    return api(original);
  },
);

export { api };
