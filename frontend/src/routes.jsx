import { AdminRoute } from './components/layout/AdminRoute';
import { AdminLayout } from './components/layout/AdminLayout';
import { ProtectedRoute } from './components/layout/ProtectedRoute';
import { RootLayout } from './components/layout/RootLayout';
import { ArchivePage } from './pages/ArchivePage';
import { HomePage } from './pages/HomePage';
import { LoginPage } from './pages/LoginPage';
import { NotFoundPage } from './pages/NotFoundPage';
import { ProfilePage } from './pages/ProfilePage';
import { QuestionPage } from './pages/QuestionPage';
import { RegisterPage } from './pages/RegisterPage';
import { SuggestionsPage } from './pages/SuggestionsPage';
import { AdminAnalyticsPage } from './pages/admin/AdminAnalyticsPage';
import { AdminCategoriesPage } from './pages/admin/AdminCategoriesPage';
import { AdminDashboardPage } from './pages/admin/AdminDashboardPage';
import { AdminQuestionsPage } from './pages/admin/AdminQuestionsPage';
import { AdminSuggestionsPage } from './pages/admin/AdminSuggestionsPage';
import { AdminUsersPage } from './pages/admin/AdminUsersPage';

export const routes = [
  {
    element: <RootLayout />,
    children: [
      { path: '/', element: <HomePage /> },
      { path: '/archive', element: <ArchivePage /> },
      { path: '/questions/:slug', element: <QuestionPage /> },
      { path: '/login', element: <LoginPage /> },
      { path: '/register', element: <RegisterPage /> },
      {
        path: '/profile',
        element: (
          <ProtectedRoute>
            <ProfilePage />
          </ProtectedRoute>
        ),
      },
      {
        path: '/suggestions',
        element: (
          <ProtectedRoute>
            <SuggestionsPage />
          </ProtectedRoute>
        ),
      },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
  {
    path: '/admin',
    element: (
      <AdminRoute>
        <AdminLayout />
      </AdminRoute>
    ),
    children: [
      { index: true, element: <AdminDashboardPage /> },
      { path: 'questions', element: <AdminQuestionsPage /> },
      { path: 'categories', element: <AdminCategoriesPage /> },
      { path: 'suggestions', element: <AdminSuggestionsPage /> },
      { path: 'users', element: <AdminUsersPage /> },
      { path: 'analytics', element: <AdminAnalyticsPage /> },
    ],
  },
];
