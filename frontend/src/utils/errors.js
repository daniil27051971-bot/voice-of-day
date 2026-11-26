// API.md §1.3 — codes are translated once, UI never shows raw backend text.
export const ERROR_MESSAGES = {
  not_authenticated: 'Войдите, чтобы продолжить.',
  invalid_token: 'Сессия истекла. Войдите снова.',
  token_expired: 'Сессия истекла. Войдите снова.',
  invalid_credentials: 'Неверный email или пароль.',
  admin_required: 'Этот раздел доступен только администратору.',
  results_hidden: 'Результаты появятся после голосования.',
  vote_required: 'Сначала проголосуйте в этом вопросе.',
  question_not_found: 'Вопрос не найден.',
  no_question_today: 'Сегодня пока нет вопроса.',
  feedback_not_found: 'Оценка не найдена.',
  suggestion_not_found: 'Предложение не найдено.',
  category_not_found: 'Категория не найдена.',
  user_not_found: 'Пользователь не найден.',
  email_taken: 'Этот email уже зарегистрирован.',
  username_taken: 'Это имя пользователя уже занято.',
  already_voted: 'Вы уже голосовали в этом вопросе.',
  voting_closed: 'Голосование в этом вопросе завершено.',
  feedback_exists: 'Вы уже оценили этот вопрос.',
  validation_error: 'Проверьте заполненные поля.',
  invalid_option: 'Выбран недоступный вариант ответа.',
  invalid_options_count: 'Должно быть от 2 до 4 вариантов.',
  invalid_date_range: 'Дата начала не может быть позже даты конца.',
  invalid_publish_date: 'Дата публикации должна быть сегодня или позже.',
  date_taken: 'На эту дату уже есть опубликованный вопрос.',
  slug_taken: 'Такой slug уже занят.',
  reserved_slug: 'Этот slug зарезервирован.',
  question_locked: 'Вопрос нельзя изменить после голосования.',
  question_not_deletable: 'Удалить можно только черновик.',
  category_in_use: 'Категория используется и не может быть удалена.',
  category_name_taken: 'Категория с таким именем уже есть.',
  category_slug_taken: 'Категория с таким slug уже есть.',
  invalid_status: 'Действие недоступно в текущем статусе.',
  cannot_change_own_role: 'Нельзя изменить собственную роль.',
  rate_limited: 'Слишком много запросов. Попробуйте позже.',
  forbidden_origin: 'Запрос отклонён: недопустимый Origin.',
  network_error: 'Не удалось загрузить данные. Проверьте подключение и попробуйте ещё раз.',
  internal_error: 'Что-то пошло не так. Попробуйте ещё раз.',
};

function getApiError(error) {
  return error?.response?.data?.error ?? null;
}

export function getErrorMessage(error) {
  const apiError = getApiError(error);
  if (apiError?.code) {
    return ERROR_MESSAGES[apiError.code] || apiError.message || ERROR_MESSAGES.internal_error;
  }
  if (error?.request && !error?.response) {
    return ERROR_MESSAGES.network_error;
  }
  if (error instanceof Error && error.message) {
    return error.message;
  }
  return ERROR_MESSAGES.internal_error;
}

export function getErrorCode(error) {
  return getApiError(error)?.code ?? null;
}

export function isAuthError(error) {
  return ['not_authenticated', 'invalid_token', 'token_expired'].includes(getErrorCode(error));
}
