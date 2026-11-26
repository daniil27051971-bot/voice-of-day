import { api } from './client';

export async function create({ title, categoryId, options }) {
  const response = await api.post('/suggestions', {
    title,
    category_id: categoryId,
    options,
  });
  return response.data;
}

export async function getMine({ page = 1, pageSize = 10 } = {}) {
  const response = await api.get('/suggestions/me', {
    params: {
      page,
      page_size: pageSize,
    },
  });
  return response.data;
}
