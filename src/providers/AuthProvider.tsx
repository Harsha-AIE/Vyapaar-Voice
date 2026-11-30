import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';
import { useApi } from '@/providers/ApiProvider';
import { useI18n } from '@/providers/I18nProvider';
import { useProfile } from '@/providers/ProfileProvider';
import { AUTH_EXPIRED_EVENT, clearToken, getToken, setToken } from '@/services/auth';
import { discard, defaultStore } from '@/services/offlineQueue';
import { LANGUAGES } from '@/i18n/languages';
import type { AuthSession, LanguageCode } from '@/types';

type Status = 'checking' | 'authed' | 'anon';
interface AuthValue {
  status: Status;
  /** Each returns an error message to show, or null on success. */
  login: (phone: string, pin: string) => Promise<string | null>;
  register: (b: { phone: string; pin: string; businessName: string; language: LanguageCode }) => Promise<string | null>;
  logout: () => void;
}

const AuthContext = createContext<AuthValue | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const { api } = useApi();
  const { setLanguage } = useI18n();
  const { setBusinessName, completeOnboarding, resetProfile } = useProfile();
  const [status, setStatus] = useState<Status>(getToken() ? 'checking' : 'anon');

  const adopt = useCallback((b: AuthSession['business']) => {
    setBusinessName(b.name); completeOnboarding();
    if (LANGUAGES.some((l) => l.code === b.language && l.available)) setLanguage(b.language);
    setStatus('authed');
  }, [completeOnboarding, setBusinessName, setLanguage]);

  const logout = useCallback(() => {
    clearToken(); resetProfile(); setStatus('anon');
    void discard(defaultStore);               // never leave one business's queued requests for the next login
  }, [resetProfile]);

  useEffect(() => {
    if (!getToken()) return;
    let alive = true;
    void api.getProfile().then((r) => {
      if (!alive) return;
      if (r.ok) adopt({ id: r.value.id, name: r.value.name, language: r.value.language });
      else if (r.kind === 'network') setStatus('authed');      // offline: keep the session, data calls will report the problem
      else { clearToken(); setStatus('anon'); }
    });
    return () => { alive = false; };
  }, [api, adopt]);

  useEffect(() => {
    const onExpired = () => { clearToken(); setStatus('anon'); };
    window.addEventListener(AUTH_EXPIRED_EVENT, onExpired);
    return () => window.removeEventListener(AUTH_EXPIRED_EVENT, onExpired);
  }, []);

  const finish = useCallback((r: Awaited<ReturnType<typeof api.login>>) => {
    if (!r.ok) return r.kind === 'network' ? 'network' : r.error;
    setToken(r.value.token); adopt(r.value.business); return null;
  }, [adopt, api]);

  const value = useMemo<AuthValue>(() => ({
    status,
    login: async (phone, pin) => finish(await api.login({ phone, pin })),
    register: async (b) => finish(await api.register(b)),
    logout,
  }), [api, finish, logout, status]);

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

// eslint-disable-next-line react-refresh/only-export-components
export function useAuth(): AuthValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
