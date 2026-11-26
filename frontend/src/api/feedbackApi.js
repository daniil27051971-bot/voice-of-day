import { api } from './client';
import { getErrorCode } from '../utils/errors';

export async function create(questionId, { rating, isClear, comment }) {
  const response = await api.post(`/questions/${questionId}/feedback`, {
    rating,
    is_clear: isClear,
    comment: comment?.trim() || null,
  });
  return response.data;
}

export async function getMine(questionId) {
  try {
    const response = await api.get(`/questions/${questionId}/feedback/me`);
    return response.data;
  } catch (error) {
    if (getErrorCode(error) === 'feedback_not_found') {
      return null;
    }
    throw error;
  }
}
