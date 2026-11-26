import { Link, NavLink, Outlet } from 'react-router-dom';

import { cn } from '../../utils/classes';
import { Badge } from '../ui/Badge';
import { Button } from '../ui/Button';
import { Icon } from '../ui/Icon';
import { Brand } from './Brand';

const ADMIN_NAV = [
  { to: '/admin', label: 'Обзор', icon: 'grid', end: true },
  { to: '/admin/questions', label: 'Вопросы', icon: 'list' },
  { to: '/admin/categories', label: 'Категории', icon: 'tag' },
  { to: '/admin/suggestions', label: 'Предложения', icon: 'message' },
  { to: '/admin/users', label: 'Пользователи', icon: 'users' },
  { to: '/admin/analytics', label: 'Аналитика', icon: 'chart' },
];

function adminLinkClass({ isActive }) {
  return cn(
    'flex shrink-0 items-center gap-2.5 rounded-xl px-3.5 py-2.5 text-sm font-medium transition',
    isActive
      ? 'bg-lime-400/10 text-lime-200'
      : 'text-zinc-400 hover:bg-white/5 hover:text-white',
  );
}

export function AdminLayout() {
  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-40 border-b border-white/5 bg-ink-950/85 backdrop-blur">
        <div className="mx-auto flex h-16 w-full max-w-7xl items-center justify-between gap-4 px-4 sm:px-6 lg:px-8">
          <div className="flex items-center gap-3">
            <Brand />
            <Badge tone="lime" className="hidden sm:inline-flex">
              Админ-панель
            </Badge>
          </div>
          <Button as={Link} to="/" variant="secondary" size="sm">
            <Icon name="arrow-left" className="h-4 w-4" />
            <span className="hidden sm:inline">На сайт</span>
          </Button>
        </div>
      </header>

      <div className="mx-auto flex w-full max-w-7xl flex-col gap-6 px-4 py-6 sm:px-6 lg:flex-row lg:gap-8 lg:px-8">
        <aside className="lg:w-60 lg:shrink-0">
          <nav
            className="-mx-1 flex gap-1 overflow-x-auto px-1 pb-2 lg:mx-0 lg:flex-col lg:overflow-visible lg:px-0"
            aria-label="Разделы админ-панели"
          >
            {ADMIN_NAV.map((item) => (
              <NavLink key={item.to} to={item.to} end={item.end} className={adminLinkClass}>
                <Icon name={item.icon} className="h-4 w-4" />
                {item.label}
              </NavLink>
            ))}
          </nav>

          <p className="mt-6 hidden rounded-2xl border border-white/5 bg-white/[0.02] p-4 text-xs leading-relaxed text-zinc-500 lg:block">
            Разделы используют защищённые endpoints <code>/api/admin/*</code>. Доступ
            проверяется на backend по роли admin.
          </p>
        </aside>

        <main className="min-w-0 flex-1">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
