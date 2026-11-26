const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;
const USERNAME_RE = /^[A-Za-z0-9_]+$/;

export function validateEmail(value) {
  const email = value.trim();
  if (!email) {
    return 'Введите email';
  }
  if (!EMAIL_RE.test(email)) {
    return 'Введите корректный email';
  }
  return null;
}

export function validateUsername(value) {
  const username = value.trim();
  if (!username) {
    return 'Введите имя пользователя';
  }
  if (username.length < 3 || username.length > 30) {
    return 'Имя пользователя должно быть от 3 до 30 символов';
  }
  if (!USERNAME_RE.test(username)) {
    return 'Только латинские буквы, цифры и подчёркивание';
  }
  return null;
}

export function validatePassword(value) {
  if (!value) {
    return 'Введите пароль';
  }
  if (value.length < 8) {
    return 'Пароль должен быть не короче 8 символов';
  }
  if (value.length > 128) {
    return 'Пароль должен быть не длиннее 128 символов';
  }
  return null;
}

export function validatePasswordConfirmation(password, confirmation) {
  if (!confirmation) {
    return 'Повторите пароль';
  }
  if (password !== confirmation) {
    return 'Пароли не совпадают';
  }
  return null;
}

export function validateLoginPassword(value) {
  if (!value) {
    return 'Введите пароль';
  }
  return null;
}

export function validateQuestionTitle(value) {
  const title = value.trim();
  if (!title) {
    return 'Введите текст вопроса';
  }
  if (title.length < 10) {
    return 'Текст вопроса должен быть не короче 10 символов';
  }
  if (title.length > 200) {
    return 'Текст вопроса должен быть не длиннее 200 символов';
  }
  return null;
}

export function validateOptionText(value) {
  const text = value.trim();
  if (!text) {
    return 'Заполните вариант ответа';
  }
  if (text.length > 100) {
    return 'Вариант ответа должен быть не длиннее 100 символов';
  }
  return null;
}

export function validateOptionsUniqueness(options) {
  const normalized = options
    .map((option) => option.trim().toLowerCase())
    .filter((option) => option.length > 0);
  const unique = new Set(normalized);
  if (unique.size !== normalized.length) {
    return 'Варианты ответов не должны повторяться';
  }
  return null;
}

export function validateDateRange(dateFrom, dateTo) {
  if (dateFrom && dateTo && dateFrom > dateTo) {
    return 'Дата начала не может быть позже даты конца';
  }
  return null;
}
