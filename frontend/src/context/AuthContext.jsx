import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import {
  apiRequest,
  clearAuthSession,
  getStoredToken,
  getStoredUser,
  setAuthSession,
} from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => getStoredUser());
  const [token, setToken] = useState(() => getStoredToken());
  const [loading, setLoading] = useState(() => Boolean(getStoredToken()));

  const logout = useCallback(async () => {
    try {
      if (getStoredToken()) {
        await apiRequest('/api/auth/logout', { method: 'POST' });
      }
    } catch {
      // Ignore network errors on logout
    } finally {
      clearAuthSession();
      setToken('');
      setUser(null);
    }
  }, []);

  useEffect(() => {
    const onUnauthorized = () => {
      clearAuthSession();
      setToken('');
      setUser(null);
    };
    window.addEventListener('mediadmin:unauthorized', onUnauthorized);
    return () => window.removeEventListener('mediadmin:unauthorized', onUnauthorized);
  }, []);

  useEffect(() => {
    let active = true;
    if (!token) {
      setLoading(false);
      return;
    }
    apiRequest('/api/auth/me')
      .then((me) => {
        if (active) {
          setUser(me);
          setAuthSession(token, me);
        }
      })
      .catch(() => {
        if (active) {
          clearAuthSession();
          setToken('');
          setUser(null);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [token]);

  const loginSuccess = (authRes) => {
    setAuthSession(authRes.access_token, authRes.user);
    setToken(authRes.access_token);
    setUser(authRes.user);
  };

  return (
    <AuthContext.Provider value={{ user, token, loading, loginSuccess, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
