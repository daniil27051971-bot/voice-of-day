import { api } from './client';

export async function list() {
  const response = await api.get('/categories');
  return response.data;
}
