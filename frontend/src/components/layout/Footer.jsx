import { Link } from 'react-router-dom';

import { Icon } from '../ui/Icon';
import { Brand } from './Brand';

const FOOTER_LINKS = [
  { to: '/', label: 'Вопрос дня' },
  { to: '/archive', label: 'Архив' },
  { to: '/suggestions', label: 'Предложить вопрос' },
  { to: '/profile', label: 'Профиль' },
  { to: '/login', label: 'Вход' },
  { to: '/register', label: 'Регистрация' },
];

export function Footer() {
  return (
    <footer className="mt-16 border-t border-white/5 bg-ink-950/60">
      <div className="container-page grid grid-cols-1 gap-8 py-10 sm:grid-cols-[1fr_auto]">
        <div className="max-w-sm space-y-4">
          <Brand />
          <p className="text-sm leading-relaxed text-zinc-400">
            Один вопрос в день, один голос и честные результаты. Учебный full-stack проект.
          </p>
          <p className="inline-flex items-center gap-2 rounded-full border border-lime-400/20 bg-lime-400/5 px-3 py-1.5 text-xs text-lime-200">
            <Icon name="clock" className="h-3.5 w-3.5" />
            Новый вопрос каждый день в 00:00 UTC
          </p>
        </div>

        <nav aria-label="Навигация в подвале">
          <ul className="grid grid-cols-2 gap-x-8 gap-y-2 text-sm">
            {FOOTER_LINKS.map((link) => (
              <li key={link.to}>
                <Link to={link.to} className="text-zinc-400 hover:text-lime-300">
                  {link.label}
                </Link>
              </li>
            ))}
          </ul>
        </nav>
      </div>

      <div className="container-page flex flex-col gap-2 border-t border-white/5 py-5 text-xs text-zinc-500 sm:flex-row sm:items-center sm:justify-between">
        <p>© {new Date().getFullYear()} Голос дня. Учебный проект для портфолио.</p>
        <p>Время приложения — UTC</p>
      </div>
    </footer>
  );
}
