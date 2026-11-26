import { api } from './client';

export async function getStats() {
  const response = await api.get('/users/me/stats');
  return response.data;
}

export async function getVotes({ page = 1, pageSize = 5 } = {}) {
  const response = await api.get('/users/me/votes', {
    params: {
      page,
      page_size: pageSize,
    },
  });
  return response.data;
}

export async function getAchievements() {
  const response = await api.get('/users/me/achievements');
  return response.data;
}
