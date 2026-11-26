import { api } from './client';
import { clearAccessToken, setAccessToken } from './tokenStore';

export async function register(payload) {
  const response = await api.post('/auth/register', payload);
  return response.data;
}

export async function login(payload) {
  const response = await api.post('/auth/login', payload);
  setAccessToken(response.data.access_token);
  return response.data;
}

export async function logout() {
  try {
    await api.post('/auth/logout');
  } finally {
    clearAccessToken();
  }
}

export async function getMe() {
  const response = await api.get('/auth/me');
  return response.data;
}
