import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api, getToken, setToken } from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [staff, setStaff] = useState(null);
  const [loading, setLoading] = useState(true);

  const refreshStaff = useCallback(async () => {
    if (!getToken()) {
      setStaff(null);
      setLoading(false);
      return;
    }
    try {
      const me = await api.get('/auth/me');
      setStaff(me);
    } catch {
      setToken(null);
      setStaff(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshStaff();
  }, [refreshStaff]);

  const login = async (email, password, totp_code) => {
    const result = await api.post('/auth/login', { email, password, totp_code: totp_code || undefined }, { auth: false });
    setToken(result.access_token);
    setStaff(result.staff);
    return result.staff;
  };

  const logout = () => {
    setToken(null);
    setStaff(null);
  };

  return (
    <AuthContext.Provider value={{ staff, loading, login, logout, refreshStaff }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used within AuthProvider');
  return ctx;
}
