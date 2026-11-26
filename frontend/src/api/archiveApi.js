import { api } from './client';

export async function list({
  page = 1,
  pageSize = 10,
  category = '',
  dateFrom = '',
  dateTo = '',
} = {}) {
  const params = {
    page,
    page_size: pageSize,
  };

  if (category) {
    params.category = category;
  }
  if (dateFrom) {
    params.date_from = dateFrom;
  }
  if (dateTo) {
    params.date_to = dateTo;
  }

  const response = await api.get('/questions', { params });
  return response.data;
}
