import { Navigate, Outlet, useLocation } from 'react-router-dom';

import { useAuth } from '../../context/auth';
import { getSafeNext } from '../../utils/navigation';
import { RouteLoader } from './RouteLoader';

export function ProtectedRoute({ children }) {
  const { status } = useAuth();
  const location = useLocation();

  if (status === 'loading') {
    return <RouteLoader />;
  }

  if (status === 'guest') {
    const next = getSafeNext(`${location.pathname}${location.search}`, '/');
    return <Navigate to={`/login?next=${encodeURIComponent(next)}`} replace />;
  }

  return children ?? <Outlet />;
}
