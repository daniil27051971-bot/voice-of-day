import { Link, Navigate, Outlet, useLocation } from 'react-router-dom';

import { useAuth } from '../../context/auth';
import { getSafeNext } from '../../utils/navigation';
import { Button } from '../ui/Button';
import { EmptyState } from '../ui/EmptyState';
import { Navbar } from './Navbar';
import { RouteLoader } from './RouteLoader';

export function AdminRoute({ children }) {
  const { user, status } = useAuth();
  const location = useLocation();

  if (status === 'loading') {
    return <RouteLoader />;
  }

  if (status === 'guest') {
    const next = getSafeNext(`${location.pathname}${location.search}`, '/admin');
    return <Navigate to={`/login?next=${encodeURIComponent(next)}`} replace />;
  }

  if (user?.role !== 'admin') {
    return (
      <div className="min-h-screen">
        <Navbar />
        <main className="container-page max-w-2xl py-10">
          <EmptyState
            headingLevel={1}
            icon="lock"
            title="Нет доступа"
            description="Административная панель доступна только пользователям с ролью admin."
            action={
              <Button as={Link} to="/">
                На главную
              </Button>
            }
          />
        </main>
      </div>
    );
  }

  return children ?? <Outlet />;
}
