import { api } from './client';
import { getErrorCode } from '../utils/errors';

export async function getToday() {
  try {
    const response = await api.get('/questions/today');
    return response.data;
  } catch (error) {
    if (getErrorCode(error) === 'no_question_today') {
      return null;
    }
    throw error;
  }
}

export async function getBySlug(slug) {
  const response = await api.get(`/questions/${encodeURIComponent(slug)}`);
  return response.data;
}

export async function vote(questionId, optionId) {
  const response = await api.post(`/questions/${questionId}/vote`, {
    option_id: optionId,
  });
  return response.data;
}

export async function getResults(questionId) {
  const response = await api.get(`/questions/${questionId}/results`);
  return response.data;
}
