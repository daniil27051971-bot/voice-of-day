import { useState } from 'react';
import { Link, NavLink, useNavigate } from 'react-router-dom';

import { useAuth } from '../../context/auth';
import { cn } from '../../utils/classes';
import { Button } from '../ui/Button';
import { Icon } from '../ui/Icon';
import { Skeleton } from '../ui/Skeleton';
import { Brand } from './Brand';

const NAV_ITEMS = [
  { to: '/', label: 'Сегодня', end: true },
  { to: '/archive', label: 'Архив' },
  { to: '/suggestions', label: 'Предложить вопрос' },
];

function navLinkClass({ isActive }) {
  return cn(
    'rounded-lg px-3 py-2 text-sm font-medium transition',
    isActive
      ? 'bg-white/10 text-white'
      : 'text-zinc-400 hover:bg-white/5 hover:text-white',
  );
}

export function Navbar() {
  const [menuOpen, setMenuOpen] = useState(false);
  const [loggingOut, setLoggingOut] = useState(false);
  const { user, status, logout } = useAuth();
  const navigate = useNavigate();

  const closeMenu = () => setMenuOpen(false);

  const handleLogout = async () => {
    if (loggingOut) {
      return;
    }
    setLoggingOut(true);
    try {
      await logout();
      closeMenu();
      navigate('/');
    } finally {
      setLoggingOut(false);
    }
  };

  const authLoading = status === 'loading';
  const isAuthenticated = status === 'authenticated' && Boolean(user);

  return (
    <header className="sticky top-0 z-40 border-b border-white/5 bg-ink-950/85 backdrop-blur">
      <div className="container-page flex h-16 items-center justify-between gap-4">
        <Brand onClick={closeMenu} />

        <nav className="hidden items-center gap-1 md:flex" aria-label="Основная навигация">
          {NAV_ITEMS.map((item) => (
            <NavLink key={item.to} to={item.to} end={item.end} className={navLinkClass}>
              {item.label}
            </NavLink>
          ))}
        </nav>

        <div className="hidden items-center gap-2 md:flex">
          {authLoading ? <Skeleton className="h-9 w-40" /> : null}

          {!authLoading && !isAuthenticated ? (
            <>
              <Button as={Link} to="/login" variant="ghost" size="sm">
                Войти
              </Button>
              <Button as={Link} to="/register" size="sm">
                Регистрация
              </Button>
            </>
          ) : null}

          {isAuthenticated ? (
            <>
              {user.role === 'admin' ? (
                <NavLink to="/admin" className={navLinkClass}>
                  Админка
                </NavLink>
              ) : null}
              <NavLink to="/profile" className={navLinkClass}>
                {user.username}
              </NavLink>
              <Button
                variant="ghost"
                size="sm"
                onClick={handleLogout}
                disabled={loggingOut}
              >
                Выйти
              </Button>
            </>
          ) : null}
        </div>

        <button
          type="button"
          className="rounded-xl border border-white/10 p-2 text-zinc-300 transition hover:bg-white/5 hover:text-white md:hidden"
          aria-expanded={menuOpen}
          aria-controls="mobile-navigation"
          aria-label={menuOpen ? 'Закрыть меню' : 'Открыть меню'}
          onClick={() => setMenuOpen((value) => !value)}
        >
          <Icon name={menuOpen ? 'close' : 'menu'} className="h-5 w-5" />
        </button>
      </div>

      {menuOpen ? (
        <div id="mobile-navigation" className="border-t border-white/5 bg-ink-950 md:hidden">
          <nav className="container-page flex flex-col gap-1 py-4" aria-label="Мобильная навигация">
            {NAV_ITEMS.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={navLinkClass}
                onClick={closeMenu}
              >
                {item.label}
              </NavLink>
            ))}

            {authLoading ? <Skeleton className="mt-3 h-10 w-full" /> : null}

            {!authLoading && !isAuthenticated ? (
              <div className="mt-3 grid grid-cols-2 gap-2">
                <Button as={Link} to="/login" variant="secondary" onClick={closeMenu}>
                  Войти
                </Button>
                <Button as={Link} to="/register" onClick={closeMenu}>
                  Регистрация
                </Button>
              </div>
            ) : null}

            {isAuthenticated ? (
              <div className="mt-3 grid grid-cols-2 gap-2">
                <Button as={Link} to="/profile" variant="secondary" onClick={closeMenu}>
                  {user.username}
                </Button>
                {user.role === 'admin' ? (
                  <Button as={Link} to="/admin" variant="secondary" onClick={closeMenu}>
                    Админка
                  </Button>
                ) : null}
                <Button
                  variant="ghost"
                  onClick={handleLogout}
                  disabled={loggingOut}
                  className="col-span-2"
                >
                  Выйти
                </Button>
              </div>
            ) : null}
          </nav>
        </div>
      ) : null}
    </header>
  );
}
