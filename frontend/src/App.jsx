import { useRoutes } from 'react-router-dom';

import { ScrollToTop } from './components/layout/ScrollToTop';
import { AuthProvider } from './context/AuthProvider';
import { routes } from './routes';

export function App() {
  const element = useRoutes(routes);

  return (
    <AuthProvider>
      <ScrollToTop />
      {element}
    </AuthProvider>
  );
}
