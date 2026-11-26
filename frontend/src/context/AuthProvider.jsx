import { useCallback, useEffect, useMemo, useState } from 'react';

import {
  login as requestLogin,
  logout as requestLogout,
  register as requestRegister,
} from '../api/authApi';
import { refreshFlow } from '../api/client';
import { AuthContext } from './auth';

export function AuthProvider({ children }) {
  const [state, setState] = useState({ user: null, status: 'loading' });

  useEffect(() => {
    let active = true;

    const handleSessionEnded = () => {
      if (active) {
        setState({ user: null, status: 'guest' });
      }
    };

    window.addEventListener('auth:session-ended', handleSessionEnded);

    refreshFlow
      .refresh()
      .then((result) => {
        if (!active) {
          return;
        }
        if (result.status === 'success') {
          setState({ user: result.data.user, status: 'authenticated' });
        } else {
          setState({ user: null, status: 'guest' });
        }
      })
      .catch(() => {
        if (active) {
          setState({ user: null, status: 'guest' });
        }
      });

    return () => {
      active = false;
      window.removeEventListener('auth:session-ended', handleSessionEnded);
    };
  }, []);

  const login = useCallback(async (credentials) => {
    const data = await requestLogin(credentials);
    setState({ user: data.user, status: 'authenticated' });
    return data;
  }, []);

  const register = useCallback(async (payload) => requestRegister(payload), []);

  const logout = useCallback(async () => {
    try {
      await requestLogout();
    } finally {
      setState({ user: null, status: 'guest' });
    }
  }, []);

  const value = useMemo(
    () => ({
      user: state.user,
      status: state.status,
      login,
      register,
      logout,
    }),
    [state.user, state.status, login, register, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
