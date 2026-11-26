import { api } from './client';

export async function getAnalytics() {
  const response = await api.get('/admin/analytics');
  return response.data;
}

export async function getQuestions(params = {}) {
  const response = await api.get('/admin/questions', { params });
  return response.data;
}

export async function getQuestion(questionId) {
  const response = await api.get(`/admin/questions/${questionId}`);
  return response.data;
}

export async function createQuestion(payload) {
  const response = await api.post('/admin/questions', payload);
  return response.data;
}

export async function updateQuestion(questionId, payload) {
  const response = await api.put(`/admin/questions/${questionId}`, payload);
  return response.data;
}

export async function deleteQuestion(questionId) {
  await api.delete(`/admin/questions/${questionId}`);
}

export async function publishQuestion(questionId, publishDate) {
  const response = await api.post(`/admin/questions/${questionId}/publish`, {
    publish_date: publishDate,
  });
  return response.data;
}

export async function archiveQuestion(questionId) {
  const response = await api.post(`/admin/questions/${questionId}/archive`);
  return response.data;
}

export async function getQuestionFeedback(questionId, params = {}) {
  const response = await api.get(
    `/admin/questions/${questionId}/feedback`,
    { params },
  );
  return response.data;
}

export async function getCategories() {
  const response = await api.get('/admin/categories');
  return response.data;
}

export async function createCategory(payload) {
  const response = await api.post('/admin/categories', payload);
  return response.data;
}

export async function updateCategory(categoryId, payload) {
  const response = await api.put(`/admin/categories/${categoryId}`, payload);
  return response.data;
}

export async function deleteCategory(categoryId) {
  await api.delete(`/admin/categories/${categoryId}`);
}

export async function getSuggestions(params = {}) {
  const response = await api.get('/admin/suggestions', { params });
  return response.data;
}

export async function approveSuggestion(suggestionId, note) {
  const response = await api.post(
    `/admin/suggestions/${suggestionId}/approve`,
    { note: note || null },
  );
  return response.data;
}

export async function rejectSuggestion(suggestionId, note) {
  const response = await api.post(
    `/admin/suggestions/${suggestionId}/reject`,
    { note },
  );
  return response.data;
}

export async function getUsers(params = {}) {
  const response = await api.get('/admin/users', { params });
  return response.data;
}

export async function changeUserRole(userId, role) {
  const response = await api.patch(`/admin/users/${userId}/role`, { role });
  return response.data;
}
