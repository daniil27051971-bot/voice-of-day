import { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';

import { AuthShell } from '../components/layout/AuthShell';
import { Alert } from '../components/ui/Alert';
import { Button } from '../components/ui/Button';
import { Field, TextInput } from '../components/ui/Field';
import { useAuth } from '../context/auth';
import { usePageTitle } from '../hooks/usePageTitle';
import { getErrorCode, getErrorMessage } from '../utils/errors';
import { buildAuthLink, getSafeNext } from '../utils/navigation';
import {
  validateEmail,
  validatePassword,
  validatePasswordConfirmation,
  validateUsername,
} from '../utils/validation';

export function RegisterPage() {
  usePageTitle('Регистрация');

  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { register } = useAuth();

  const next = getSafeNext(searchParams.get('next'), '/');
  const loginHref = buildAuthLink('/login', next);

  const [form, setForm] = useState({
    username: '',
    email: '',
    password: '',
    confirmation: '',
  });
  const [errors, setErrors] = useState({});
  const [submitError, setSubmitError] = useState(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const update = (field) => (event) => {
    setForm((current) => ({ ...current, [field]: event.target.value }));
    setSubmitError(null);
  };

  const handleSubmit = async (event) => {
    event.preventDefault();

    const nextErrors = {};
    const usernameError = validateUsername(form.username);
    if (usernameError) {
      nextErrors.username = usernameError;
    }
    const emailError = validateEmail(form.email);
    if (emailError) {
      nextErrors.email = emailError;
    }
    const passwordError = validatePassword(form.password);
    if (passwordError) {
      nextErrors.password = passwordError;
    }
    const confirmationError = validatePasswordConfirmation(form.password, form.confirmation);
    if (confirmationError) {
      nextErrors.confirmation = confirmationError;
    }

    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      return;
    }

    setIsSubmitting(true);
    setSubmitError(null);

    try {
      await register({
        username: form.username,
        email: form.email,
        password: form.password,
      });

      const params = new URLSearchParams({ registered: '1', email: form.email });
      if (next !== '/') {
        params.set('next', next);
      }
      navigate(`/login?${params.toString()}`, { replace: true });
    } catch (error) {
      const code = getErrorCode(error);
      if (code === 'email_taken') {
        setErrors({ email: 'Этот email уже зарегистрирован' });
      } else if (code === 'username_taken') {
        setErrors({ username: 'Это имя пользователя уже занято' });
      } else {
        setSubmitError(getErrorMessage(error));
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <AuthShell
      title="Создать аккаунт"
      subtitle="Один вопрос в день, один голос и серия ежедневных голосований."
      footer={
        <>
          Уже есть аккаунт?{' '}
          <Link to={loginHref} className="font-medium text-lime-300 hover:text-lime-200">
            Войти
          </Link>
        </>
      }
    >
      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        <Field
          id="register-username"
          label="Имя пользователя"
          required
          hint="3–30 символов: латинские буквы, цифры и подчёркивание"
          error={errors.username}
        >
          <TextInput
            id="register-username"
            autoComplete="username"
            placeholder="alex"
            value={form.username}
            onChange={update('username')}
            invalid={Boolean(errors.username)}
          />
        </Field>

        <Field id="register-email" label="Email" required error={errors.email}>
          <TextInput
            id="register-email"
            type="email"
            autoComplete="email"
            inputMode="email"
            placeholder="you@example.com"
            value={form.email}
            onChange={update('email')}
            invalid={Boolean(errors.email)}
          />
        </Field>

        <Field
          id="register-password"
          label="Пароль"
          required
          hint="От 8 до 128 символов"
          error={errors.password}
        >
          <TextInput
            id="register-password"
            type="password"
            autoComplete="new-password"
            placeholder="Придумайте пароль"
            value={form.password}
            onChange={update('password')}
            invalid={Boolean(errors.password)}
          />
        </Field>

        <Field
          id="register-confirmation"
          label="Подтверждение пароля"
          required
          error={errors.confirmation}
        >
          <TextInput
            id="register-confirmation"
            type="password"
            autoComplete="new-password"
            placeholder="Повторите пароль"
            value={form.confirmation}
            onChange={update('confirmation')}
            invalid={Boolean(errors.confirmation)}
          />
        </Field>

        {submitError ? <Alert tone="error">{submitError}</Alert> : null}

        <Button type="submit" size="lg" className="w-full" disabled={isSubmitting}>
          {isSubmitting ? 'Создаём…' : 'Зарегистрироваться'}
        </Button>
      </form>

      <div className="mt-5 flex items-center justify-between text-sm">
        <Link to="/" className="text-zinc-400 hover:text-lime-300">
          ← На главную
        </Link>
        <span className="text-xs text-zinc-600">Регистрация бесплатная</span>
      </div>
    </AuthShell>
  );
}
