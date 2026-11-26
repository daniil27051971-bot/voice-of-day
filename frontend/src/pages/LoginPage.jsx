import { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';

import { AuthShell } from '../components/layout/AuthShell';
import { Alert } from '../components/ui/Alert';
import { Button } from '../components/ui/Button';
import { Field, TextInput } from '../components/ui/Field';
import { useAuth } from '../context/auth';
import { usePageTitle } from '../hooks/usePageTitle';
import { getErrorMessage } from '../utils/errors';
import { buildAuthLink, getSafeNext } from '../utils/navigation';
import { validateEmail, validateLoginPassword } from '../utils/validation';

export function LoginPage() {
  usePageTitle('Вход');

  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { login } = useAuth();

  const next = getSafeNext(searchParams.get('next'), '/');
  const registered = searchParams.get('registered') === '1';

  const [form, setForm] = useState({
    email: searchParams.get('email') ?? '',
    password: '',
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
    const emailError = validateEmail(form.email);
    if (emailError) {
      nextErrors.email = emailError;
    }
    const passwordError = validateLoginPassword(form.password);
    if (passwordError) {
      nextErrors.password = passwordError;
    }

    setErrors(nextErrors);
    if (Object.keys(nextErrors).length > 0) {
      return;
    }

    setIsSubmitting(true);
    setSubmitError(null);

    try {
      await login({ email: form.email, password: form.password });
      navigate(next, { replace: true });
    } catch (error) {
      setSubmitError(getErrorMessage(error));
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <AuthShell
      title="С возвращением"
      subtitle="Войдите, чтобы голосовать, вести серию и предлагать вопросы."
      footer={
        <>
          Нет аккаунта?{' '}
          <Link
            to={buildAuthLink('/register', next)}
            className="font-medium text-lime-300 hover:text-lime-200"
          >
            Зарегистрироваться
          </Link>
        </>
      }
    >
      {registered ? (
        <Alert tone="success" title="Аккаунт создан" className="mb-5">
          Теперь войдите с тем же email и паролем.
        </Alert>
      ) : null}

      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        <Field id="login-email" label="Email" required error={errors.email}>
          <TextInput
            id="login-email"
            type="email"
            autoComplete="email"
            inputMode="email"
            placeholder="you@example.com"
            value={form.email}
            onChange={update('email')}
            invalid={Boolean(errors.email)}
          />
        </Field>

        <Field id="login-password" label="Пароль" required error={errors.password}>
          <TextInput
            id="login-password"
            type="password"
            autoComplete="current-password"
            placeholder="Ваш пароль"
            value={form.password}
            onChange={update('password')}
            invalid={Boolean(errors.password)}
          />
        </Field>

        {submitError ? <Alert tone="error">{submitError}</Alert> : null}

        <Button type="submit" size="lg" className="w-full" disabled={isSubmitting}>
          {isSubmitting ? 'Входим…' : 'Войти'}
        </Button>
      </form>

      <div className="mt-5 flex items-center justify-between text-sm">
        <Link to="/" className="text-zinc-400 hover:text-lime-300">
          ← На главную
        </Link>
        <span className="text-xs text-zinc-600">Вход по email и паролю</span>
      </div>
    </AuthShell>
  );
}
